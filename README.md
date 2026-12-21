# LUNA — VR Doğal Afet Farkındalık & Eğitim Platformu

Bu depo, **LUNA** bitirme projesinin 20 bileşenli mimarisini (**80 m² 3B WebXR + Fizik Simülasyonu**, **Unity 5 m² Eşleniği**, **1.658 Chunk AFAD RAG Bilgi Tabanı**, **S1–S20 Yapay Zeka Modülleri** ve **Kurumsal Analitik Paneli**) tek çatı altında barındıran ortak monorepodur.

## Plan ve Doğrulama Dokümanları
- [artifacts/LUNA_SLR_Method_Dataset_Plan.pdf](artifacts/LUNA_SLR_Method_Dataset_Plan.pdf) — 12 Komponent SLR Yöntem, Resmi Repo ve Veri Seti Planı
- [artifacts/luna_slr_method_dataset_plan.md](artifacts/luna_slr_method_dataset_plan.md) — SLR Planının Markdown kaynağı
- [artifacts/LUNA_Validation_Report.md](artifacts/LUNA_Validation_Report.md) — Akademik Doğrulama, BKT Benchmark, Guardian Testi ve Fiziksel VR Test Protokolü

## Hızlı Başlangıç (3B Simülasyon + Kurumsal Panel)

```bash
# 1. Python bağımlılıklarını kur
pip install -r requirements.txt

# 2. Tüm otomatik testleri çalıştır (21 test + 8 alt test)
pytest -v

# 3. 3B Web / WebXR Simülasyonunu ve Python API sunucusunu başlat
python demo/server.py 8787
```

Tarayıcıdan erişim:
- **3B Deprem & Yangın Simülasyonu (WebXR + Fizik + Sesli Asistan):** `http://127.0.0.1:8787`
- **Kurumsal & Eğitmen Analitik Paneli (`S19–S20`):** `http://127.0.0.1:8787/dashboard.html`

Akademik doğrulama raporunu yeniden üretmek için:
```bash
python scripts/run_academic_validation.py
```

## Repo Yapısı & 20 Bileşen Eşlemesi

| Klasör / Modül | Bileşenler | Kapsam |
|---|---|---|
| `demo/` | `3B WebXR`, `S6`, `S10`, `S12`, `S14`, `S20` | 80 m² 3B daire + dış dünya depremi, 3B rijit-gövde/sarkaç fizik motoru (`physics.js`), PBR dokular, WebXR VR (`vr.js`), Türkçe sesli koç (`voice.js`), Kurumsal Panel (`dashboard.html`) |
| `unity-sim/` | `Unity Sim` | WASD walk-mode 5 m² Deprem & Yangın sahnesi ve ortak şemalı JSON telemetri kaydedici |
| `data/` | `AFAD RAG & Veri` | 9 resmi AFAD PDF'i, 1.658 chunk FAISS + ChromaDB + Türkçe BM25 hibrit RAG, EdNet-KT1, ASSISTments 2012, VREED, FLEURS-TR örnek veri setleri ve JSON şeması |
| `components/scoring_engine/` | `S3 Scoring Engine` | Yönlü Eylem Grafı (DAG), sıra/süre cezaları, kritik hata barajı ve beceri gözlemleri |
| `components/mastery_tracker/` | `S4 Mastery Tracker` | 6 afet becerisi için kişisel Bayesian Knowledge Tracing (BKT) |
| `components/session_analysis.py` | `S1, S2, S5, S7, S8, S9` | SQLite oturum kaydı, hareket/tepki çıkarımı, Dynamic Elo kalibrasyonu, zayıf beceri tespiti ve adaptif ipucu profili |
| `components/voice_gateway/` | `S12 Voice Gateway` | Enerji+ZCR VAD, barge-in turn-taking, Türkçe ASR/WER metrikleri ve AFAD kaynaklı sesli komut/soru motoru |
| `components/debrief_agent/` & `components/guardian/` | `S11 Debrief`, `S13 Guardian` | ReVeRse yansıtıcı AFAD debrief üretimi (+ opsiyonel Gemini LLM) ve halüsinasyon/güvenlik doğrulama filtresi |
| `components/scenario_lab/` | `S15–S18` | Otomatik senaryo derleyici, 4 personalı AI oyuncu ajanı, senaryo eleştirmeni ve sentetik BKT kohort üretici |
| `components/analytics/` | `S19–S20` | Çoklu veri seti BKT eğitim orkestratörü ve kurumsal risk/ustalık analitiği + CSV dışa aktarım |
