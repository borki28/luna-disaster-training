# LUNA — VR Doğal Afet Farkındalık & Eğitim Platformu

Bu depo, LUNA projesinin tüm bileşenlerini (Unity sentetik telemetri ortamı, veri toplama / AFAD RAG bilgi tabanı ve yapay zeka modelleri) tek çatı altında barındıran ortak monorepodur.

## Plan ve Dokümanlar
- [artifacts/LUNA_SLR_Method_Dataset_Plan.pdf](artifacts/LUNA_SLR_Method_Dataset_Plan.pdf) — 12 Komponent SLR Yöntem, Resmi Repo ve Mock Veri Seti Planı
- [artifacts/luna_slr_method_dataset_plan.md](artifacts/luna_slr_method_dataset_plan.md) — Planın Markdown kaynağı

## Ekip Görev Dağılımı & Repo Yapısı

| Klasör | Sorumlu | Kapsam |
|---|---|---|
| `artifacts/` | Ortak | Proje planları, SLR çıktıları, sunum ve rapor PDF'leri |
| `unity-sim/` | Öğrenci 1 & 2 | 5 m² basit oda (Deprem & Yangın), WASD walk-mode kontrol ve JSON telemetri kaydedici |
| `data/` | Öğrenci 3 | AFAD Deprem & Yangın rehber PDF'leri, RAG chunk pipeline'ı, Kaggle/HF veri hazırlama scriptleri ve ortak telemetri şeması |
| `components/` | Öğrenci 4 | Hazır/mock veri ile ilk model implementasyonları (`mastery-tracker`, `scoring-engine`) |

## Hızlı Başlangıç

```bash
# Python bağımlılıkları
pip install -r requirements.txt

# Testleri çalıştır
pytest -v
```
