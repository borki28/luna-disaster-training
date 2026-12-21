"""Download, clean, and subsample real Kaggle & Hugging Face datasets for LUNA.

Produces clean CSV and Parquet sample files in data/samples/ for:
  1. EdNet-KT1 (via Hugging Face `mgor/EDNet` + official EdNet-Contents `questions.csv`)
  2. ASSISTments 2012-2013 (via Kaggle `nicolaswattiez/skillbuilder-data-2009-2010` HTTP Range ZIP stream)
  3. VREED (via Kaggle `lumaatabbaa/vr-eyes-emotions-dataset-vreed` HTTP Range ZIP extraction)
  4. FLEURS Turkish (via Hugging Face `google/fleurs` `tr_tr` TSV splits)
"""

from __future__ import annotations

import csv
import io
import json
import zipfile
import zlib
from pathlib import Path
from typing import Dict, List, Tuple

import pandas as pd
import requests
import truststore

ROOT = Path(__file__).resolve().parents[1]
SAMPLES_DIR = ROOT / "samples"
SUMMARY_JSON = SAMPLES_DIR / "external_datasets_summary.json"

EDNET_CONTENTS_URL = "https://drive.google.com/uc?export=download&id=117aYJAWG3GU48suS66NPaB82HwFj6xWS"
EDNET_HF_ROWS_URL = "https://datasets-server.huggingface.co/rows"
ASSIST_KAGGLE_DL = "https://www.kaggle.com/api/v1/datasets/download/nicolaswattiez/skillbuilder-data-2009-2010"
VREED_KAGGLE_DL = "https://www.kaggle.com/api/v1/datasets/download/lumaatabbaa/vr-eyes-emotions-dataset-vreed"
FLEURS_BASE_URL = "https://huggingface.co/datasets/google/fleurs/resolve/main/data/tr_tr"

VREED_QUAD_LABELS = {
    0: "High Arousal High Valence",
    1: "Low Arousal High Valence",
    2: "Low Arousal Low Valence",
    3: "High Arousal Low Valence",
}


def _make_session() -> requests.Session:
    truststore.inject_into_ssl()
    session = requests.Session()
    session.headers.update({"User-Agent": "Mozilla/5.0 (LUNA-Data-Pipeline)"})
    return session


def _parse_kaggle_zip_cd(session: requests.Session, download_url: str) -> Tuple[str, Dict[str, Tuple[int, int, int, int]]]:
    resp = session.get(download_url, allow_redirects=False, timeout=20)
    if "Location" not in resp.headers:
        raise RuntimeError(f"Expected redirect for {download_url}, got HTTP {resp.status_code}")
    loc = resp.headers["Location"]

    head = session.head(loc, timeout=20)
    head.raise_for_status()
    total_size = int(head.headers["Content-Length"])

    tail_start = max(0, total_size - 65536)
    tail = session.get(loc, headers={"Range": f"bytes={tail_start}-{total_size - 1}"}, timeout=30).content
    eocd = tail.rfind(b"PK\x05\x06")
    if eocd < 0:
        raise RuntimeError("Could not locate ZIP End of Central Directory")

    cd_size = int.from_bytes(tail[eocd + 12 : eocd + 16], "little")
    cd_offset = int.from_bytes(tail[eocd + 16 : eocd + 20], "little")
    if cd_offset == 0xFFFFFFFF:
        e64_loc = tail.rfind(b"PK\x06\x07")
        e64_off = int.from_bytes(tail[e64_loc + 8 : e64_loc + 16], "little")
        e64 = session.get(loc, headers={"Range": f"bytes={e64_off}-{e64_off + 55}"}, timeout=20).content
        cd_size = int.from_bytes(e64[40:48], "little")
        cd_offset = int.from_bytes(e64[48:56], "little")

    cd = session.get(loc, headers={"Range": f"bytes={cd_offset}-{cd_offset + cd_size - 1}"}, timeout=30).content
    entries: Dict[str, Tuple[int, int, int, int]] = {}
    pos = 0
    while pos < len(cd) and cd[pos : pos + 4] == b"PK\x01\x02":
        method = int.from_bytes(cd[pos + 10 : pos + 12], "little")
        comp = int.from_bytes(cd[pos + 20 : pos + 24], "little")
        uncomp = int.from_bytes(cd[pos + 24 : pos + 28], "little")
        fn_len = int.from_bytes(cd[pos + 28 : pos + 30], "little")
        ex_len = int.from_bytes(cd[pos + 30 : pos + 32], "little")
        cm_len = int.from_bytes(cd[pos + 32 : pos + 34], "little")
        lh_off = int.from_bytes(cd[pos + 42 : pos + 46], "little")
        name = cd[pos + 46 : pos + 46 + fn_len].decode("utf-8", errors="replace")
        extra = cd[pos + 46 + fn_len : pos + 46 + fn_len + ex_len]

        ep = 0
        while ep + 4 <= len(extra):
            tag = int.from_bytes(extra[ep : ep + 2], "little")
            sz = int.from_bytes(extra[ep + 2 : ep + 4], "little")
            if tag == 0x0001:
                vals = extra[ep + 4 : ep + 4 + sz]
                vp = 0
                if uncomp == 0xFFFFFFFF and vp + 8 <= len(vals):
                    uncomp = int.from_bytes(vals[vp : vp + 8], "little")
                    vp += 8
                if comp == 0xFFFFFFFF and vp + 8 <= len(vals):
                    comp = int.from_bytes(vals[vp : vp + 8], "little")
                    vp += 8
                if lh_off == 0xFFFFFFFF and vp + 8 <= len(vals):
                    lh_off = int.from_bytes(vals[vp : vp + 8], "little")
                    vp += 8
            ep += 4 + sz

        entries[name] = (method, comp, uncomp, lh_off)
        pos += 46 + fn_len + ex_len + cm_len
    return loc, entries


def _extract_zip_entry(
    session: requests.Session,
    loc: str,
    entry: Tuple[int, int, int, int],
    max_compressed_bytes: int | None = None,
) -> bytes:
    method, comp, _uncomp, lh_off = entry
    lh = session.get(loc, headers={"Range": f"bytes={lh_off}-{lh_off + 29}"}, timeout=20).content
    fn_len = int.from_bytes(lh[26:28], "little")
    ex_len = int.from_bytes(lh[28:30], "little")
    data_start = lh_off + 30 + fn_len + ex_len
    to_read = min(comp, max_compressed_bytes) if max_compressed_bytes else comp
    chunk = session.get(loc, headers={"Range": f"bytes={data_start}-{data_start + to_read - 1}"}, timeout=60).content
    if method == 0:
        return chunk
    return zlib.decompressobj(-zlib.MAX_WBITS).decompress(chunk)


def _save_dual(df: pd.DataFrame, stem: str) -> dict:
    csv_path = SAMPLES_DIR / f"{stem}.csv"
    pq_path = SAMPLES_DIR / f"{stem}.parquet"
    df.to_csv(csv_path, index=False, encoding="utf-8")
    df.to_parquet(pq_path, index=False)
    return {
        "csv": str(csv_path.relative_to(ROOT.parent)),
        "parquet": str(pq_path.relative_to(ROOT.parent)),
        "rows": int(len(df)),
        "columns": list(df.columns),
    }


def prepare_ednet_sample(session: requests.Session) -> dict:
    # 1. Official EdNet-Contents question metadata (part & tags)
    q_meta: Dict[str, Tuple[int, str]] = {}
    r_cnt = session.get(EDNET_CONTENTS_URL, timeout=30)
    r_cnt.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(r_cnt.content)) as zf:
        q_text = zf.read("contents/questions.csv").decode("utf-8", errors="replace")
        for row in csv.DictReader(io.StringIO(q_text)):
            qid = row["question_id"].strip()
            part = int(row["part"]) if row.get("part", "").isdigit() else 0
            tags = row.get("tags", "").strip()
            q_meta[qid] = (part, tags)

    # 2. Sample real student interactions from Hugging Face mgor/EDNet across 30 spaced offsets
    raw_rows: List[dict] = []
    for i in range(30):
        offset = i * 3500
        resp = session.get(
            EDNET_HF_ROWS_URL,
            params={"dataset": "mgor/EDNet", "config": "kt1", "split": "train", "offset": offset, "length": 100},
            timeout=30,
        )
        resp.raise_for_status()
        for item in resp.json().get("rows", []):
            r = item["row"]
            qid = str(r["question_id"]).strip()
            part, tags = q_meta.get(qid, (0, ""))
            primary_tag = tags.split(";")[0] if tags and tags != "-1" else "unknown"
            elapsed = r.get("elapsed_time")
            elapsed_ms = max(0, int(elapsed)) if elapsed is not None else 0
            raw_rows.append(
                {
                    "user_id": str(r["subject_id"]).strip(),
                    "timestamp": int(r["timestamp"]),
                    "solving_id": int(r["solving_id"]),
                    "item_id": qid,
                    "skill_id": f"ednet_part{part}_tag{primary_tag}",
                    "part": int(part),
                    "tags": tags,
                    "user_answer": str(r.get("user_answer", "")).strip(),
                    "correct_answer": str(r.get("correct_answer", "")).strip(),
                    "correct": int(bool(r["is_correct"])),
                    "elapsed_ms": elapsed_ms,
                }
            )

    df = pd.DataFrame(raw_rows)
    df = df.dropna(subset=["user_id", "item_id", "correct"])
    df = df.drop_duplicates(subset=["user_id", "timestamp", "solving_id", "item_id"])
    df = df.sort_values(["user_id", "timestamp", "solving_id"]).reset_index(drop=True)

    meta = _save_dual(df, "ednet_kt1_sample")
    meta.update(
        {
            "source": "Hugging Face mgor/EDNet (kt1) + Riiid EdNet-Contents questions.csv",
            "unique_users": int(df["user_id"].nunique()),
            "unique_items": int(df["item_id"].nunique()),
            "unique_skills": int(df["skill_id"].nunique()),
            "mean_correct_rate": round(float(df["correct"].mean()), 4),
        }
    )
    print(f"Prepared EdNet-KT1 sample: {len(df)} rows, {df['user_id'].nunique()} users")
    return meta


def prepare_assistments_sample(session: requests.Session) -> dict:
    loc, entries = _parse_kaggle_zip_cd(session, ASSIST_KAGGLE_DL)
    target_name = next(k for k in entries if k.endswith(".csv"))
    raw_bytes = _extract_zip_entry(session, loc, entries[target_name], max_compressed_bytes=6_000_000)

    # Drop incomplete trailing line caused by range truncation
    text = raw_bytes.decode("utf-8", errors="replace")
    last_nl = text.rfind("\n")
    if last_nl > 0:
        text = text[:last_nl]

    reader = csv.DictReader(io.StringIO(text))
    cleaned: List[dict] = []
    for row in reader:
        skill_id = (row.get("skill_id") or "").strip()
        skill_name = (row.get("skill") or "").strip()
        correct_raw = (row.get("correct") or "").strip()
        user_id = (row.get("user_id") or "").strip()
        problem_id = (row.get("problem_id") or "").strip()
        if not (skill_id and skill_name and user_id and problem_id):
            continue
        if correct_raw not in ("0", "1", "0.0", "1.0"):
            continue
        cleaned.append(
            {
                "user_id": f"assist_{user_id}",
                "problem_log_id": int(float(row["problem_log_id"])),
                "start_time": (row.get("start_time") or "").strip(),
                "item_id": f"prob_{problem_id}",
                "skill_id": f"assist_skill_{skill_id}",
                "skill_name": skill_name,
                "problem_type": (row.get("problem_type") or "").strip(),
                "correct": int(float(correct_raw)),
                "elapsed_ms": max(0, int(float(row.get("ms_first_response") or 0))),
                "attempt_count": int(float(row.get("attempt_count") or 0)),
                "hint_count": int(float(row.get("hint_count") or 0)),
                "bottom_hint": int(float(row.get("bottom_hint") or 0)),
                "overlap_time": max(0, int(float(row.get("overlap_time") or 0))),
                "frustrated_conf": round(float(row.get("Average_confidence(FRUSTRATED)") or 0.0), 4),
                "confused_conf": round(float(row.get("Average_confidence(CONFUSED)") or 0.0), 4),
                "concentrating_conf": round(float(row.get("Average_confidence(CONCENTRATING)") or 0.0), 4),
                "bored_conf": round(float(row.get("Average_confidence(BORED)") or 0.0), 4),
            }
        )

    df_all = pd.DataFrame(cleaned)
    # Keep full histories of users with >= 5 interactions up to ~3000 rows
    counts = df_all["user_id"].value_counts()
    valid_users = counts[counts >= 5].index.tolist()
    chosen_users: List[str] = []
    running_rows = 0
    for uid in valid_users:
        chosen_users.append(uid)
        running_rows += int(counts[uid])
        if running_rows >= 3000:
            break

    df = df_all[df_all["user_id"].isin(chosen_users)].copy()
    df = df.sort_values(["user_id", "start_time", "problem_log_id"]).reset_index(drop=True)

    meta = _save_dual(df, "assistments_2012_sample")
    meta.update(
        {
            "source": "Kaggle nicolaswattiez/skillbuilder-data-2009-2010 (2012-2013-data-with-predictions-4-final.csv)",
            "unique_users": int(df["user_id"].nunique()),
            "unique_items": int(df["item_id"].nunique()),
            "unique_skills": int(df["skill_id"].nunique()),
            "mean_correct_rate": round(float(df["correct"].mean()), 4),
        }
    )
    print(f"Prepared ASSISTments 2012 sample: {len(df)} rows, {df['user_id'].nunique()} users")
    return meta


def prepare_vreed_sample(session: requests.Session) -> dict:
    loc, entries = _parse_kaggle_zip_cd(session, VREED_KAGGLE_DL)
    eye_bytes = _extract_zip_entry(
        session,
        loc,
        entries["04 Eye Tracking Data/02 Eye Tracking Data (Features Extracted)/EyeTracking_FeaturesExtracted.csv"],
    )
    ecg_bytes = _extract_zip_entry(
        session,
        loc,
        entries["05 ECG-GSR Data/02 ECG-GSR (Features Extracted)/ECG_FeaturesExtracted.csv"],
    )
    gsr_bytes = _extract_zip_entry(
        session,
        loc,
        entries["05 ECG-GSR Data/02 ECG-GSR (Features Extracted)/GSR_FeaturesExtracted.csv"],
    )

    df_eye = pd.read_csv(io.BytesIO(eye_bytes))
    df_ecg = pd.read_csv(io.BytesIO(ecg_bytes))
    df_gsr = pd.read_csv(io.BytesIO(gsr_bytes))

    for df_mod in (df_eye, df_ecg, df_gsr):
        df_mod.columns = [c.strip().replace(" ", "_") for c in df_mod.columns]

    if not (df_eye["Quad_Cat"].equals(df_ecg["Quad_Cat"]) and df_eye["Quad_Cat"].equals(df_gsr["Quad_Cat"])):
        raise RuntimeError("VREED modality Quad_Cat labels are not aligned row-by-row")

    quad_cat = df_eye["Quad_Cat"].astype(int)
    df_eye_feat = df_eye.drop(columns=["Quad_Cat"]).add_prefix("eye_")
    df_ecg_feat = df_ecg.drop(columns=["Quad_Cat"]).add_prefix("ecg_")
    df_gsr_feat = df_gsr.drop(columns=["Quad_Cat"]).add_prefix("gsr_")

    df = pd.concat(
        [
            pd.DataFrame(
                {
                    "sample_id": range(len(quad_cat)),
                    "quad_cat": quad_cat,
                    "emotion_quadrant": quad_cat.map(VREED_QUAD_LABELS),
                    "arousal_high": quad_cat.isin([0, 3]).astype(int),
                    "valence_positive": quad_cat.isin([0, 1]).astype(int),
                }
            ),
            df_eye_feat,
            df_ecg_feat,
            df_gsr_feat,
        ],
        axis=1,
    )

    meta = _save_dual(df, "vreed_multimodal_sample")
    meta.update(
        {
            "source": "Kaggle lumaatabbaa/vr-eyes-emotions-dataset-vreed (EyeTracking + ECG + GSR extracted features)",
            "quadrant_counts": {str(k): int(v) for k, v in df["quad_cat"].value_counts().sort_index().items()},
            "missing_values": int(df.isna().sum().sum()),
        }
    )
    print(f"Prepared VREED multimodal sample: {len(df)} rows, {len(df.columns)} columns")
    return meta


def prepare_fleurs_tr_sample(session: requests.Session) -> dict:
    rows: List[dict] = []
    split_limits = [("train", 250), ("dev", 150), ("test", 200)]

    for split_name, limit in split_limits:
        resp = session.get(f"{FLEURS_BASE_URL}/{split_name}.tsv", timeout=30)
        resp.raise_for_status()
        taken = 0
        for line in resp.text.splitlines():
            if not line.strip():
                continue
            parts = line.split("\t")
            if len(parts) < 7:
                continue
            utt_id, file_name, raw_tr, norm_tr, phonemes, num_samples_s, gender = parts[:7]
            try:
                num_samples = int(num_samples_s)
            except ValueError:
                continue
            raw_clean = " ".join(raw_tr.split())
            norm_clean = " ".join(norm_tr.split())
            rows.append(
                {
                    "utterance_id": utt_id.strip(),
                    "split": split_name,
                    "file_name": file_name.strip(),
                    "raw_transcription": raw_clean,
                    "transcription": norm_clean,
                    "phonemes": phonemes.strip(),
                    "num_samples": num_samples,
                    "duration_sec": round(num_samples / 16000.0, 3),
                    "gender": gender.strip(),
                    "char_len": len(raw_clean),
                    "word_count": len(norm_clean.split()),
                }
            )
            taken += 1
            if taken >= limit:
                break

    df = pd.DataFrame(rows)
    meta = _save_dual(df, "fleurs_tr_sample")
    meta.update(
        {
            "source": "Hugging Face google/fleurs (tr_tr train/dev/test TSV metadata & transcripts)",
            "split_counts": {str(k): int(v) for k, v in df["split"].value_counts().items()},
            "gender_counts": {str(k): int(v) for k, v in df["gender"].value_counts().items()},
            "total_duration_sec": round(float(df["duration_sec"].sum()), 2),
        }
    )
    print(f"Prepared FLEURS TR sample: {len(df)} rows ({meta['total_duration_sec']}s total audio metadata)")
    return meta


def main() -> None:
    SAMPLES_DIR.mkdir(parents=True, exist_ok=True)
    session = _make_session()

    summary = {
        "ednet_kt1": prepare_ednet_sample(session),
        "assistments_2012": prepare_assistments_sample(session),
        "vreed": prepare_vreed_sample(session),
        "fleurs_tr": prepare_fleurs_tr_sample(session),
    }
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote dataset summary: {SUMMARY_JSON}")


if __name__ == "__main__":
    main()
