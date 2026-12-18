# LUNA Veri Toplama & RAG Bilgi Tabanı (Öğrenci 3)

Bu klasör, hem **Debrief Agent / Agentic AI** için AFAD rehber PDF'lerini hem de **Mastery Tracker / Calibration Service / Scoring Engine** için veri şemalarını ve mock veri üretim scriptlerini barındırır.

## İçerik
- `afad-pdfs/`: Deprem ve Yangın eğitim rehberi PDF'leri (RAG kaynağı).
- `processed/afad_rag_chunks.jsonl`: PDF'lerden çıkarılmış RAG chunk verisi.
- `schemas/telemetry_session.schema.json`: Unity (`unity-sim/`) ile Python (`components/`) arasındaki ortak telemetri sözleşmesi.
- `samples/`: Örnek Deprem/Yangın oturum JSON'ları ve EdNet-KT1/ASSISTments uyumlu mock etkileşim CSV'si (`mock_kt_interactions.csv`).
- `dataset_manifest.json`: Resmi AFAD bağlantıları ve Kaggle/HF veri setleri kataloğu.

## Çalıştırma
```bash
python data/scripts/generate_sample_afad_pdfs.py
python data/scripts/ingest_pdfs_to_chunks.py
python data/scripts/generate_mock_kt_dataset.py
```
