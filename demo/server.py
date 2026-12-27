"""LUNA Local Demo Server (VS Code / Browser).

Serves the interactive 3D WASD 5m2 Earthquake & Fire room (demo/index.html)
and connects it directly to the real Python components:
  - POST /api/score     -> components/scoring_engine/dag_scorer.py
  - GET  /api/mastery   -> components/mastery_tracker/baseline_metrics.json
  - GET  /api/rag       -> data/processed/afad_rag_chunks.jsonl
  - POST /api/export    -> saves telemetry JSON to demo/exports/
"""

from __future__ import annotations

import json
import os
import sqlite3
import sys
from contextlib import closing
from datetime import datetime
from functools import lru_cache
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

REPO_ROOT = Path(__file__).resolve().parents[1]
if load_dotenv is not None:
    load_dotenv(REPO_ROOT / ".env")
DEMO_DIR = Path(__file__).resolve().parent
EXPORTS_DIR = DEMO_DIR / "exports"
RAG_CHUNKS = REPO_ROOT / "data" / "processed" / "afad_rag_chunks.jsonl"
REAL_SCENARIOS_JSON = REPO_ROOT / "data" / "scenarios" / "real_life_scenarios.json"
METRICS_JSON = REPO_ROOT / "components" / "mastery_tracker" / "baseline_metrics.json"

sys.path.insert(0, str(REPO_ROOT / "components" / "scoring_engine"))
from dag_scorer import score_telemetry_session

sys.path.insert(0, str(REPO_ROOT / "components" / "mastery_tracker"))

sys.path.insert(0, str(REPO_ROOT))
from session_tracker import SessionMasteryTracker, fit_demo_model

from components.ai_director.director import evaluate_director_tick
from components.analytics.institutional import build_institutional_analytics, export_students_csv
from components.analytics.orchestrator import run_training_pipeline
from components.calibration_service.irt_elo import calibrate_trainee_proficiency
from components.curriculum_planner.planner import plan_adaptive_curriculum
from components.debrief_agent.debrief import generate_debrief
from components.scenario_lab.bootstrap import run_synthetic_bootstrap
from components.scenario_lab.compiler import (
    compile_real_case_scenario,
    compile_scenario,
)
from components.scenario_lab.critic import evaluate_scenario
from components.session_analysis import learning_plan, summarize
from components.voice_gateway.asr import detect_asr_backends, load_fleurs_tr_summary
from components.voice_gateway.assistant import handle_voice_query
from components.voice_gateway.vad import VoiceActivityDetector
from components.weakness_predictor.predictor import predict_skill_weaknesses
from data.scripts.rag_search import search_afad_rules


@lru_cache(maxsize=2)
def references(scenario):
    queries = {
        "earthquake": "deprem sarsıntı çök kapan tutun tahliye",
        "fire": "yangın alarm duman tahliye kaçış",
    }
    if not RAG_CHUNKS.exists():
        return []
    results = search_afad_rules(queries[scenario], scenario=scenario, top_k=20, backend="lexical")
    return [item for item in results if "_Sample" not in item["source_pdf"]][:3]


@lru_cache(maxsize=1)
def get_demo_model():
    return fit_demo_model()


def session_db():
    directory = REPO_ROOT / ".local"
    directory.mkdir(exist_ok=True)
    db = sqlite3.connect(directory / "training.sqlite")
    db.execute("""CREATE TABLE IF NOT EXISTS sessions (
        player TEXT, id TEXT, payload TEXT NOT NULL, PRIMARY KEY(player, id)
    )""")
    return db


def save_completion(session, report):
    if "EVACUATE_EXIT" not in report["completed_actions"]:
        raise ValueError("Session is incomplete")
    if not session.get("user_id") or not session.get("session_id"):
        raise ValueError("Missing user or session ID")
    if datetime.fromisoformat(session["started_at_utc"]).tzinfo is None:
        raise ValueError("Missing timezone")
    with closing(session_db()) as db, db:
        db.execute(
            "INSERT OR IGNORE INTO sessions VALUES (?, ?, ?)",
            (session["user_id"], session["session_id"], json.dumps(session)),
        )


def get_saved_mastery(user_id):
    tracker = SessionMasteryTracker(get_demo_model())
    skipped_files = []

    with closing(session_db()) as db:
        sessions = dict(db.execute("SELECT id, payload FROM sessions WHERE player = ?", (user_id,)))
    for path in sorted(EXPORTS_DIR.glob("*.json")):
        try:
            raw = path.read_text(encoding="utf-8")
            session = json.loads(raw)
            if isinstance(session, dict) and session.get("user_id") == user_id:
                sessions.setdefault(session["session_id"], raw)
        except (ValueError, KeyError, TypeError, OSError):
            skipped_files.append(path.name)

    history = []
    for sid, raw in sessions.items():
        try:
            session = json.loads(raw)
            report = score_telemetry_session(session)
            tracker.record_session(report, session["started_at_utc"])
            if "EVACUATE_EXIT" in report["completed_actions"]:
                history.append((datetime.fromisoformat(session["started_at_utc"]), report, summarize(session)))
        except (ValueError, KeyError, TypeError, AttributeError):
            skipped_files.append(sid)
    history.sort(key=lambda row: row[0])
    result = tracker.get_mastery(user_id)
    pairs = [(r, f) for _, r, f in history]
    result["plan"] = learning_plan(pairs, result)
    result["calibration_s5"] = calibrate_trainee_proficiency(pairs, result["mastery_by_skill"])
    result["weakness_s7"] = predict_skill_weaknesses(
        result["mastery_by_skill"],
        forgetting_risk_by_skill=result.get("forgetting_risk_by_skill"),
    )
    result["skipped_files"] = skipped_files

    return result


class LunaDemoHandler(SimpleHTTPRequestHandler):
    extensions_map = {  # noqa: RUF012
        **SimpleHTTPRequestHandler.extensions_map,
        ".glb": "model/gltf-binary",
        ".gltf": "model/gltf+json",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(DEMO_DIR), **kwargs)

    def _send_json(self, payload: object, status: int = 200) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)

        if parsed.path == "/api/mastery":
            user_id = parse_qs(parsed.query).get("user_id", ["vscode_demo_user"])[0]

            payload = json.loads(METRICS_JSON.read_text(encoding="utf-8")) if METRICS_JSON.exists() else {}

            payload["personal_mastery"] = get_saved_mastery(user_id)

            self._send_json(payload)
            return

        if parsed.path == "/api/references":
            scenario = parse_qs(parsed.query).get("scenario", [""])[0]
            if scenario not in ("fire", "earthquake"):
                self._send_json({"error": "Unknown scenario"}, 400)
                return
            self._send_json({"chunks": references(scenario)})
            return

        if self.path == "/api/rag":
            chunks = []
            if RAG_CHUNKS.exists():
                for line in RAG_CHUNKS.read_text(encoding="utf-8").splitlines():
                    if line.strip():
                        chunks.append(json.loads(line))
            self._send_json({"chunks": chunks})
            return

        if self.path == "/api/health":
            self._send_json({"status": "ok", "service": "luna-demo-server"})
            return

        if parsed.path == "/api/voice/status":
            llm_ready = bool(os.environ.get("GEMINI_API_KEY", "").strip())
            self._send_json(
                {
                    "status": "ok",
                    "component": "S12 Voice Gateway",
                    "backends": detect_asr_backends(),
                    "fleurs_tr": load_fleurs_tr_summary(),
                    "rag_ready": RAG_CHUNKS.exists(),
                    "llm_ready": llm_ready,
                    "llm_model": os.environ.get("LUNA_VOICE_MODEL", "gemini-3.5-flash-lite"),
                    "orchestration_mode": "hybrid_fsm_llm" if llm_ready else "deterministic_fsm_rag",
                }
            )
            return

        if parsed.path == "/api/real-scenarios":
            scenario = parse_qs(parsed.query).get("scenario", [None])[0]
            if not REAL_SCENARIOS_JSON.exists():
                self._send_json({"scenarios": []})
                return
            payload = json.loads(REAL_SCENARIOS_JSON.read_text(encoding="utf-8"))
            items = payload.get("scenarios", [])
            if scenario in ("earthquake", "fire"):
                items = [s for s in items if s.get("scenario") == scenario]
            compact = [
                {
                    "scenario_id": s["scenario_id"],
                    "scenario": s["scenario"],
                    "title": s["title"],
                    "event_name": s["event_name"],
                    "event_date": s["event_date"],
                    "location": s["location"],
                    "setting": s.get("setting", ""),
                    "narrator": s["narrator"],
                    "summary": s["survivor_testimony_summary"],
                    "quote": s["verified_quotes"][0] if s.get("verified_quotes") else "",
                    "lessons": s.get("training_lessons_tr", []),
                    "publisher": s.get("source", {}).get("publisher", ""),
                    "source_url": s.get("source", {}).get("url", ""),
                    "blackout_risk": any(
                        k in (s.get("setting", "") + " " + s["title"]).lower() for k in ("gece", "karanlık", "elektrik")
                    ),
                    "dense_smoke": any(
                        k in (s.get("setting", "") + " " + s["title"]).lower()
                        for k in ("duman", "otel", "otopark", "yurt")
                    ),
                }
                for s in items
            ]
            self._send_json({"scenarios": compact, "total": len(compact)})
            return

        if parsed.path == "/api/analytics/institutional":
            self._send_json(build_institutional_analytics())
            return

        if parsed.path == "/api/analytics/export.csv":
            csv_text = export_students_csv().encode("utf-8-sig")
            self.send_response(200)
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="luna_institutional_analytics.csv"')
            self.send_header("Content-Length", str(len(csv_text)))
            self.end_headers()
            self.wfile.write(csv_text)
            return

        super().do_GET()

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
        try:
            data = json.loads(body)
        except json.JSONDecodeError as exc:
            self._send_json({"error": f"Invalid JSON: {exc}"}, status=400)
            return

        if self.path in ("/api/live", "/api/summary", "/api/complete", "/api/debrief"):
            try:
                lang = data.pop("lang", "tr")
                report = score_telemetry_session(data)
                if isinstance(data.get("real_case"), dict):
                    report["real_case"] = data["real_case"]
                if self.path != "/api/live":
                    report["metrics"] = summarize(data)
                if self.path == "/api/complete":
                    save_completion(data, report)
                    report["plan"] = get_saved_mastery(data["user_id"])["plan"]
                if self.path in ("/api/summary", "/api/complete", "/api/debrief"):
                    report["debrief"] = generate_debrief(
                        report,
                        metrics=report.get("metrics"),
                        plan=report.get("plan"),
                        chunks_path=RAG_CHUNKS,
                        # Gemini writes Turkish and Guardian only checks Turkish; demo/i18n.js translates the fixed text
                        use_llm=lang != "en",
                    )
                self._send_json(report)
            except (KeyError, TypeError, ValueError) as exc:
                self._send_json({"error": str(exc)}, 400)
            return

        if self.path == "/api/score":
            try:
                report = score_telemetry_session(data, rag_chunks_path=RAG_CHUNKS)
                self._send_json(report)
            except Exception as exc:
                self._send_json({"error": str(exc)}, status=400)
            return

        if self.path == "/api/export":
            EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
            sid = str(data.get("session_id", "session")).replace("/", "_").replace("\\", "_")
            out_path = EXPORTS_DIR / f"{sid}.json"
            out_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
            report = score_telemetry_session(data, rag_chunks_path=RAG_CHUNKS)
            self._send_json({"saved_to": str(out_path.relative_to(REPO_ROOT)), "score_report": report})
            return

        if self.path == "/api/voice/query":
            transcript = str(data.get("transcript", ""))
            state = data.get("state") if isinstance(data.get("state"), dict) else {}
            reply = handle_voice_query(transcript, state=state, chunks_path=RAG_CHUNKS)
            self._send_json(reply)
            return

        if self.path == "/api/voice/vad":
            samples = data.get("samples", [])
            if not isinstance(samples, list):
                self._send_json({"error": "samples must be a list of floats"}, status=400)
                return
            vad = VoiceActivityDetector()
            res = vad.analyze_frame(samples)
            self._send_json(
                {
                    "is_speech": res.is_speech,
                    "energy_rms": res.energy_rms,
                    "zcr": res.zcr,
                    "speech_prob": res.speech_prob,
                }
            )
            return

        if self.path == "/api/director/tick":
            try:
                decision = evaluate_director_tick(data)
                self._send_json(decision)
            except (KeyError, TypeError, ValueError) as exc:
                self._send_json({"error": str(exc)}, status=400)
            return

        if self.path == "/api/scenario/compile-real":
            try:
                sid = str(data.get("scenario_id", "auto"))
                if sid == "auto":
                    user_id = str(data.get("user_id", "vscode_demo_user"))
                    saved = get_saved_mastery(user_id)
                    s8_plan = plan_adaptive_curriculum(
                        mastery_by_skill=saved.get("mastery_by_skill", {}),
                        theta_by_scenario=saved.get("calibration_s5", {}).get("theta_by_scenario", {}),
                        forgetting_risk_by_skill=saved.get("forgetting_risk_by_skill", {}),
                        total_sessions=int(saved.get("session_count", 0)),
                        scenario_filter=data.get("scenario"),
                    )
                    spec = s8_plan["compiled_spec"]
                    spec["recommended_for_skill"] = s8_plan["weakness_summary"]["top_weakness_skill"]
                    spec["curriculum_s8"] = {
                        "rationale_tr": s8_plan["rationale_tr"],
                        "irt_success_prob": s8_plan["recommended"]["irt_success_prob"],
                        "weakness_score": s8_plan["recommended"]["weakness_score"],
                        "flow_gap": s8_plan["recommended"]["flow_gap"],
                        "theta_u": s8_plan["recommended"]["theta_u"],
                        "item_beta": s8_plan["recommended"]["item_beta"],
                    }
                else:
                    spec = compile_real_case_scenario(sid)
                critic = evaluate_scenario(spec, chunks_path=RAG_CHUNKS)
                self._send_json({"spec": spec, "critic": critic})
            except (KeyError, TypeError, ValueError) as exc:
                self._send_json({"error": str(exc)}, status=400)
            return

        if self.path == "/api/scenario/compile":
            try:
                scenario = str(data.get("scenario", "earthquake"))
                difficulty = str(data.get("difficulty", "standard"))
                focus_skill = data.get("focus_skill")
                spec = compile_scenario(scenario=scenario, difficulty=difficulty, focus_skill=focus_skill)
                critic = evaluate_scenario(spec, chunks_path=RAG_CHUNKS)
                self._send_json({"spec": spec, "critic": critic})
            except (KeyError, TypeError, ValueError) as exc:
                self._send_json({"error": str(exc)}, status=400)
            return

        if self.path == "/api/scenario/bootstrap":
            try:
                difficulty = str(data.get("difficulty", "standard"))
                students = int(data.get("students_per_persona", 4))
                result = run_synthetic_bootstrap(students_per_persona=students, difficulty=difficulty)
                self._send_json(result)
            except (KeyError, TypeError, ValueError) as exc:
                self._send_json({"error": str(exc)}, status=400)
            return

        if self.path == "/api/training/run":
            try:
                include_ext = bool(data.get("include_external", True))
                students = int(data.get("students_per_persona", 3))
                run_res = run_training_pipeline(include_external=include_ext, students_per_persona=students)
                self._send_json(run_res)
            except (KeyError, TypeError, ValueError) as exc:
                self._send_json({"error": str(exc)}, status=400)
            return

        self._send_json({"error": "Not found"}, status=404)


def run(port: int = 8787) -> None:
    server = ThreadingHTTPServer(("127.0.0.1", port), LunaDemoHandler)
    print(f"[LUNA Demo] Running at http://127.0.0.1:{port}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[LUNA Demo] Stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    p = int(sys.argv[1]) if len(sys.argv) > 1 else 8787
    run(p)
