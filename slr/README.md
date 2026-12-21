# LUNA — Sistematik Literatür Taraması (SLR) Arşivi

Bu klasör, LUNA (VR Doğal Afet Farkındalık & Eğitim Platformu) projesinin mimari tasarımından önce **Zotero** (`https://www.zotero.org/bork1/library`) üzerinde yürütülen Sistematik Literatür Taraması (SLR) çalışmasının tam dışa aktarımı ve tekilleştirilmiş (deduplicated) araştırma korpusunu içerir.

## 1. Dosya Yapısı

| Dosya | Açıklama | Kayıt Sayısı |
|---|---|---:|
| [`luna_slr_all_dedup.bib`](./luna_slr_all_dedup.bib) | Tüm Zotero koleksiyonlarından DOI/başlık bazlı tekilleştirilmiş ana BibTeX korpusu | **590** |
| [`luna_slr_papers.json`](./luna_slr_papers.json) | Yapılandırılmış JSON indeks (başlık, yazar, yıl, dergi/konferans, DOI, URL, özet, kaynak koleksiyonlar) | **590** |
| [`luna_slr_papers.csv`](./luna_slr_papers.csv) | Excel / SPSS / Python pandas uyumlu CSV tablosu | **590** |
| [`zotero_collection_tree.json`](./zotero_collection_tree.json) | Zotero kütüphanesi PRISMA aşamaları ve bileşen klasör hiyerarşisi | — |
| [`zotero/ACM_S2_Zotero_Export.bib`](./zotero/ACM_S2_Zotero_Export.bib) | ACM Digital Library arama sonuçları (S2 sorgusu) | 200 |
| [`zotero/IEEE_S2_Zotero_Export.bib`](./zotero/IEEE_S2_Zotero_Export.bib) | IEEE Xplore arama sonuçları (S2 sorgusu) | 192 |
| [`zotero/SpringerNature_Query3_Zotero_Export.bib`](./zotero/SpringerNature_Query3_Zotero_Export.bib) | Springer Nature arama sonuçları (Query 3) | 192 |
| [`zotero/identification_phase_825_papers.bib`](./zotero/identification_phase_825_papers.bib) | PRISMA Tanımlama (Identification) aşaması havuzu | 440 |
| [`zotero/references.bib`](./zotero/references.bib) | Zotero `references` alt koleksiyonu şablon kayıtları | 18 |

> **12 Komponent Yöntem & Veri Seti Planı:** SLR sentezinden çıkarılan 12 bileşenlik yöntem, resmi GitHub reposu ve mock veri seti tablosu [`../artifacts/luna_slr_method_dataset_plan.md`](../artifacts/luna_slr_method_dataset_plan.md) ve [`../artifacts/LUNA_SLR_Method_Dataset_Plan.pdf`](../artifacts/LUNA_SLR_Method_Dataset_Plan.pdf) dosyalarında yer almaktadır.

## 2. Tekilleştirilmiş Korpus Yıl Dağılımı (590 Makale)

| Yayın Yılı | Makale Sayısı |
|---|---:|
| 2026 | 94 |
| 2025 | 152 |
| 2024 | 84 |
| 2023 | 113 |
| 2022 | 60 |
| 2021 | 44 |
| 2020 | 43 |

## 3. Zotero Kütüphane & PRISMA Yapısı

- **PRISMA Aşamaları:** `01_Identification_Stage`, `02_Screening_Stage`, `03_Eligibility_Stage`, `04_Included_Studies`, `05_Excluded_Studies`
- **Bileşen Klasörleri:** `feature extraction`, `Scoring Engine`, `Calibration Service`, `Mastery Tracker`, `Curriculum Planner`, `Hint Policy Compiler`, `Voice Gateway`, `agentic-ai`
- **Veri Tabanı Kaynakları:** ACM Digital Library, IEEE Xplore, Springer Nature (`feature extraction` alt koleksiyonları üzerinden dışa aktarılmıştır).
