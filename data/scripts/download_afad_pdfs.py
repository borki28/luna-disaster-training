"""Download official AFAD PDF documents into data/afad-pdfs/ and record provenance.

All URLs come directly from T.C. İçişleri Bakanlığı AFAD official portals:
  - https://www.afad.gov.tr/brosurler
  - https://www.afad.gov.tr/kitaplar
  - https://www.afad.gov.tr/temel-egitim-kitaplari
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Dict, List
from urllib.parse import quote, urlsplit, urlunsplit

import requests
import truststore
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
PDF_DIR = ROOT / "afad-pdfs"
SOURCES_JSON = PDF_DIR / "sources.json"

AFAD_OFFICIAL_SOURCES: List[Dict[str, object]] = [
    {
        "filename": "AFAD_Deprem_Nedir_Brosuru.pdf",
        "title": "AFAD — Deprem Nedir? Broşürü",
        "url": "https://www.afad.gov.tr/kurumlar/afad.gov.tr/39500/xfiles/deprem_nedir.pdf",
        "source_page": "https://www.afad.gov.tr/brosurler",
        "primary_scenario": "earthquake",
        "topics": ["earthquake", "hazard_awareness"],
    },
    {
        "filename": "AFAD_Toplanma_Alanlari_Brosuru.pdf",
        "title": "AFAD — Afet ve Acil Durum Toplanma Alanları Broşürü",
        "url": "https://www.afad.gov.tr/kurumlar/afad.gov.tr/39521/xfiles/toplanma_alanlari.pdf",
        "source_page": "https://www.afad.gov.tr/brosurler",
        "primary_scenario": "earthquake",
        "topics": ["evacuation", "assembly_area", "earthquake", "fire"],
    },
    {
        "filename": "AFAD_Yonetmelik_Deprem_Brosuru.pdf",
        "title": "AFAD — Türkiye Bina Deprem Yönetmeliği Broşürü",
        "url": "https://www.afad.gov.tr/kurumlar/afad.gov.tr/39505/xfiles/yonetmelik_brosur.pdf",
        "source_page": "https://www.afad.gov.tr/brosurler",
        "primary_scenario": "earthquake",
        "topics": ["earthquake", "structural_safety"],
    },
    {
        "filename": "AFAD_Yapisal_Olmayan_Riskler_Kitabi.pdf",
        "title": "AFAD — Yapısal Olmayan Risklerin Azaltılması",
        "url": "https://www.afad.gov.tr/kurumlar/afad.gov.tr/3478/xfiles/yapisalolmayanriskler.pdf",
        "source_page": "https://www.afad.gov.tr/kitaplar",
        "primary_scenario": "earthquake",
        "topics": ["earthquake", "non_structural_safety", "preparedness"],
    },
    {
        "filename": "AFAD_Ilk_72_Saat_Rehberi.pdf",
        "title": "AFAD — Afete Hazırlık ve İlk 72 Saat Rehberi",
        "url": "https://www.afad.gov.tr/kurumlar/afad.gov.tr/3473/xfiles/ilk72saat1.pdf",
        "source_page": "https://www.afad.gov.tr/kitaplar",
        "primary_scenario": "earthquake",
        "topics": ["earthquake", "fire", "evacuation", "preparedness", "first_aid"],
    },
    {
        "filename": "AFAD_Olagandisi_Durumlarda_Hayatta_Kalma.pdf",
        "title": "AFAD — Olağandışı Durumlarda Hayatta Kalma",
        "url": "https://www.afad.gov.tr/kurumlar/afad.gov.tr/3475/xfiles/olagandisi.pdf",
        "source_page": "https://www.afad.gov.tr/kitaplar",
        "primary_scenario": "earthquake",
        "topics": ["earthquake", "fire", "evacuation", "first_aid"],
    },
    {
        "filename": "AFAD_Olay_Yeri_Yonetimi_2025.pdf",
        "title": "AFAD — Olay Yeri Yönetimi Temel Eğitimi (2025)",
        "url": (
            "https://www.afad.gov.tr/kurumlar/afad.gov.tr/e_Kutuphane/Egitim_Dokumanalari/"
            "Temel-Egitim-Kitaplari/OLAY-YERI\u0307-YO\u0308NETI\u0307MI\u0307-TEMEL-EG\u0306I\u0307TI\u0307MI\u0307-220925.pdf"
        ),
        "source_page": "https://www.afad.gov.tr/temel-egitim-kitaplari",
        "primary_scenario": "earthquake",
        "topics": ["evacuation", "first_aid", "incident_command"],
    },
    {
        "filename": "AFAD_Yangin_Temel_Egitimi_2025.pdf",
        "title": "AFAD — Yangın Temel Eğitimi (2025)",
        "url": (
            "https://www.afad.gov.tr/kurumlar/afad.gov.tr/e_Kutuphane/Egitim_Dokumanalari/"
            "Temel-Egitim-Kitaplari/YANGIN-TEMEL-EG\u0306I\u0307TI\u0307MI\u0307.pdf"
        ),
        "source_page": "https://www.afad.gov.tr/temel-egitim-kitaplari",
        "primary_scenario": "fire",
        "topics": ["fire", "evacuation", "extinguisher", "first_aid"],
    },
    {
        "filename": "AFAD_Enkazda_Arama_Kurtarma_2025.pdf",
        "title": "AFAD — Enkazda Arama ve Kurtarma Temel Eğitimi (2025)",
        "url": (
            "https://www.afad.gov.tr/kurumlar/afad.gov.tr/e_Kutuphane/Egitim_Dokumanalari/"
            "Temel-Egitim-Kitaplari/ENKAZDA-ARAMA-VE-KURTARMA-TEMEL-EG\u0306I\u0307TI\u0307MI\u0307-2025-.pdf"
        ),
        "source_page": "https://www.afad.gov.tr/temel-egitim-kitaplari",
        "primary_scenario": "earthquake",
        "topics": ["earthquake", "first_aid", "evacuation", "search_rescue"],
    },
]


def _encode_url(url: str) -> str:
    parts = urlsplit(url)
    return urlunsplit((parts.scheme, parts.netloc, quote(parts.path, safe="/-_.~%"), parts.query, parts.fragment))


def download_all(force: bool = False) -> List[dict]:
    truststore.inject_into_ssl()
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    session.headers.update({"User-Agent": "Mozilla/5.0 (LUNA-Disaster-Training-DataPipeline)"})

    manifest_entries: List[dict] = []
    for item in AFAD_OFFICIAL_SOURCES:
        dest = PDF_DIR / str(item["filename"])
        if force or not dest.exists() or dest.stat().st_size == 0:
            encoded = _encode_url(str(item["url"]))
            resp = session.get(encoded, timeout=120)
            resp.raise_for_status()
            if not resp.content.startswith(b"%PDF"):
                raise ValueError(f"Downloaded file is not a valid PDF: {item['filename']}")
            dest.write_bytes(resp.content)

        data = dest.read_bytes()
        sha256 = hashlib.sha256(data).hexdigest()
        reader = PdfReader(str(dest))
        manifest_entries.append(
            {
                **item,
                "size_bytes": len(data),
                "pages": len(reader.pages),
                "sha256": sha256,
            }
        )
        print(f"Verified PDF: {dest.name} ({len(data) / 1e6:.2f} MB, {len(reader.pages)} pages)")

    SOURCES_JSON.write_text(json.dumps(manifest_entries, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote provenance manifest: {SOURCES_JSON}")
    return manifest_entries


if __name__ == "__main__":
    download_all()
