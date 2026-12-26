# LUNA — 12 Bileşenli Sistematik Literatür Taraması (SLR) Arşivi

Bu klasör, LUNA (VR Doğal Afet Farkındalık & Eğitim Platformu) projesinin **12 mimari bileşeni (`S2–S20`)** için yürütülen Sistematik Literatür Taramalarının (SLR) tam paketini — **6.761 taranmış kayıt (`archive.bib`)**, **305 dahil edilmiş çalışma (`bibliography.bib`)**, 12 akademik SLR makalesi (`.pdf`, `.tex`, `.html`), 12 adet 22-sütunlu karşılaştırma matrisi (`.xlsx`), arama sorguları (`search_strings.txt`) ve Zotero dışa aktarımlarını içerir.

## 1. 12 Mimari Bileşen SLR İndeksi (`slr/components/`)

| Bileşen | Klasör | Dahil Edilen (`bibliography.bib`) | Taranan Havuz (`archive.bib`) | SLR Makalesi & 22-Sütun Matris |
|---|---|---:|---:|---|
| **S2 Feature Extractor** | [`S02_Feature_Extractor/`](./components/S02_Feature_Extractor/) | 31 | 825 | [PDF](./components/S02_Feature_Extractor/S2_Feature_Extraction_SLR_Paper.pdf) · [Matris](./components/S02_Feature_Extractor/S2_Feature_Extraction_22_Column_Matrix.xlsx) |
| **S3 Scoring Engine** | [`S03_Scoring_Engine/`](./components/S03_Scoring_Engine/) | 19 | 338 | [PDF](./components/S03_Scoring_Engine/S3_Scoring_Engine_SLR_Paper.pdf) · [Matris](./components/S03_Scoring_Engine/S3_Scoring_Engine_22_Column_Matrix.xlsx) |
| **S4 Mastery Tracker** | [`S04_Mastery_Tracker/`](./components/S04_Mastery_Tracker/) | 25 | 357 | [PDF](./components/S04_Mastery_Tracker/S4_Mastery_Tracker_SLR_Paper.pdf) · [Matris](./components/S04_Mastery_Tracker/S4_Mastery_Tracker_22_Column_Matrix.xlsx) |
| **S5 Calibration Service** | [`S05_Calibration_Service/`](./components/S05_Calibration_Service/) | 17 | 179 | [PDF](./components/S05_Calibration_Service/S5_Calibration_Service_SLR_Paper.pdf) · [Matris](./components/S05_Calibration_Service/S5_Calibration_Service_22_Column_Matrix.xlsx) |
| **S6 Persona Encoder** | [`S06_Persona_Encoder/`](./components/S06_Persona_Encoder/) | 25 | 511 | [PDF](./components/S06_Persona_Encoder/S6_Persona_Encoder_SLR_Paper.pdf) · [Matris](./components/S06_Persona_Encoder/S6_Persona_Encoder_22_Column_Matrix.xlsx) |
| **S7 Weakness Predictor** | [`S07_Weakness_Predictor/`](./components/S07_Weakness_Predictor/) | 25 | 780 | [PDF](./components/S07_Weakness_Predictor/S7_Weakness_Predictor_SLR_Paper.pdf) · [Matris](./components/S07_Weakness_Predictor/S7_Weakness_Predictor_22_Column_Matrix.xlsx) |
| **S8 Curriculum Planner** | [`S08_Curriculum_Planner/`](./components/S08_Curriculum_Planner/) | 25 | 512 | [PDF](./components/S08_Curriculum_Planner/S8_Curriculum_Planner_SLR_Paper.pdf) · [Matris](./components/S08_Curriculum_Planner/S8_Curriculum_Planner_22_Column_Matrix.xlsx) |
| **S9 Hint Policy Compiler** | [`S09_Hint_Policy_Compiler/`](./components/S09_Hint_Policy_Compiler/) | 25 | 362 | [PDF](./components/S09_Hint_Policy_Compiler/S9_Hint_Policy_Compiler_SLR_Paper.pdf) · [Matris](./components/S09_Hint_Policy_Compiler/S9_Hint_Policy_Compiler_22_Column_Matrix.xlsx) |
| **S10 Runtime Hint Agent** | [`S10_Runtime_Hint_Agent/`](./components/S10_Runtime_Hint_Agent/) | 25 | 1.024 | [PDF](./components/S10_Runtime_Hint_Agent/S10_Runtime_Hint_Agent_SLR_Paper.pdf) · [Matris](./components/S10_Runtime_Hint_Agent/S10_Runtime_Hint_Agent_22_Column_Matrix.xlsx) |
| **S11 Debrief Agent** | [`S11_Debrief_Agent/`](./components/S11_Debrief_Agent/) | 25 | 528 | [PDF](./components/S11_Debrief_Agent/S11_Debrief_Agent_SLR_Paper.pdf) · [Matris](./components/S11_Debrief_Agent/S11_Debrief_Agent_22_Column_Matrix.xlsx) |
| **S12 Voice Gateway** | [`S12_Voice_Gateway/`](./components/S12_Voice_Gateway/) | 29 | 701 | [PDF](./components/S12_Voice_Gateway/S12_Voice_Gateway_SLR_Paper.pdf) · [Matris](./components/S12_Voice_Gateway/S12_Voice_Gateway_22_Column_Matrix.xlsx) |
| **S14–S20 Agentic AI** | [`S14_S20_Agentic_AI/`](./components/S14_S20_Agentic_AI/) | 34 | 644 | [PDF](./components/S14_S20_Agentic_AI/Agentic_AI_S14_S20_SLR_Paper.pdf) · [Matris](./components/S14_S20_Agentic_AI/Agentic_AI_S14_S20_22_Column_Matrix.xlsx) |
| **TOPLAM (12 Bileşen)** | — | **305** | **6.761** | Tüm bileşenlerde `.pdf`, `.tex`, `.html`, `.xlsx`, `.bib`, `search_strings.txt` |

> **Özet Plan & Doğrulama:** 12 bileşenin sentezlenmiş yöntem ve veri seti tablosu [`../artifacts/luna_slr_method_dataset_plan.md`](../artifacts/luna_slr_method_dataset_plan.md) ve [`../artifacts/LUNA_SLR_Method_Dataset_Plan.pdf`](../artifacts/LUNA_SLR_Method_Dataset_Plan.pdf) dosyalarındadır.

## 2. Zotero Web Kütüphanesi Dışa Aktarımı (`slr/zotero/`)

- [`luna_slr_all_dedup.bib`](./luna_slr_all_dedup.bib), [`luna_slr_papers.json`](./luna_slr_papers.json), [`luna_slr_papers.csv`](./luna_slr_papers.csv): Zotero (`https://www.zotero.org/bork1/library`) `feature extraction` koleksiyonlarından (ACM S2, IEEE S2, SpringerNature Query3, Identification Phase) tekilleştirilmiş **590 makale** (2020–2026).
- [`zotero_collection_tree.json`](./zotero_collection_tree.json): Zotero PRISMA ve bileşen klasör hiyerarşisi.
- [`Raw_Component_Plan.docx`](./Raw_Component_Plan.docx): Ham bileşen planlama dokümanı.
