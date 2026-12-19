# LUNA Veri Toplama, AFAD PDF & RAG Bilgi Tabanı (`data/`)

Bu klasör, **Debrief Agent / Agentic AI** için resmi AFAD PDF'leri ile FAISS + ChromaDB vektör RAG bilgi tabanını ve **Mastery Tracker / Calibration Service / Feature Extraction / Voice Gateway** için gerçek Kaggle & Hugging Face alt örneklem veri setlerini barındırır.

## İçerik
- `afad-pdfs/`: `afad.gov.tr` üzerinden indirilen 9 gerçek resmi AFAD PDF'i (Deprem, Yangın, Tahliye, İlk Yardım, Yapısal Olmayan Riskler, İlk 72 Saat) + 2 rubrik örnek PDF'i ve SHA-256 kaynak kataloğu (`sources.json`).
- `processed/afad_rag_chunks.jsonl`: `pypdf` ile çıkarılmış ve temizlenmiş **1.658** AFAD RAG chunk'ı.
- `processed/afad_faiss.index`: `Xenova/multilingual-e5-small` (384-d) gömme vektörleriyle oluşturulmuş FAISS `IndexFlatIP` indeksi.
- `processed/afad_chroma/`: ChromaDB kalıcı vektör veritabanı (`afad_rules` koleksiyonu).
- `schemas/telemetry_session.schema.json`: Unity / 3D demo ile Python bileşenleri arasındaki ortak telemetri sözleşmesi.
- `samples/`:
  - `ednet_kt1_sample.csv` & `.parquet` (gerçek EdNet-KT1, 3.000 etkileşim / 66 öğrenci)
  - `assistments_2012_sample.csv` & `.parquet` (gerçek ASSISTments 2012-2013, 3.000 etkileşim / 285 öğrenci)
  - `vreed_multimodal_sample.csv` & `.parquet` (gerçek VREED Eye-Tracking + ECG + GSR, 312 deneme / 80 sütun)
  - `fleurs_tr_sample.csv` & `.parquet` (gerçek FLEURS `tr_tr`, 600 Türkçe konuşma kaydı transkripsiyonu)
  - `earthquake_session_sample.json`, `fire_session_sample.json`, `mock_kt_interactions.csv`
- `DATA_CARDS.md`: Tüm veri setleri ve RAG korpusu için ayrıntılı veri kartları.
- `dataset_manifest.json`: Resmi AFAD ve Kaggle/HF veri kataloğu.

## Çalıştırma & RAG Arama Kullanımı

```bash
# 1. Resmi AFAD PDF havuzunu indir / doğrula
python data/scripts/download_afad_pdfs.py

# 2. PDF'leri temizleyip chunk'la, FAISS + ChromaDB indekslerini oluştur
python data/scripts/ingest_pdfs_to_chunks.py

# 3. RAG Arama (CLI veya Python import)
python data/scripts/rag_search.py "Deprem anında pencere kenarından uzaklaşmalı mıyım?" --top-k 3

# 4. Gerçek Kaggle/HF örnek veri setlerini yeniden üret
python data/scripts/prepare_external_datasets.py
```

Python içinden kullanım (ör. `Debrief Agent` için):

```python
from data.scripts.rag_search import search_afad_rules

rules = search_afad_rules("Yangın söndürme tüpü PASS yöntemi", top_k=3, scenario="fire")
```
