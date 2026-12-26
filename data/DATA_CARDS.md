# LUNA Veri Kartları (Data Cards)

Bu belge, LUNA platformu için `feat/data-rag-pipeline` kapsamında hazırlanan **resmi AFAD RAG bilgi tabanı** ile **gerçek Kaggle & Hugging Face örnek veri setlerinin** kaynak, şema, temizleme ve kullanım sınırlamalarını özetler.

---

## 1. Resmi AFAD PDF & Vektör RAG Korpusu (`data/afad-pdfs/` & `data/processed/`)

| Alan | Detay |
|---|---|
| **Kaynak** | T.C. İçişleri Bakanlığı AFAD Resmi Yayınları (`afad.gov.tr/brosurler`, `afad.gov.tr/kitaplar`, `afad.gov.tr/temel-egitim-kitaplari`) + LUNA rubrik örnek PDF'leri |
| **Belge Sayısı** | 9 gerçek resmi AFAD PDF'i + 2 rubrik referans örnek PDF'i (toplam **11 PDF**, **653+ sayfa**) |
| **Kapsanan Konular** | Deprem (`earthquake`: 764 chunk), Yangın (`fire`: 532 chunk), Hazırlık & Sabitleme (`preparedness`: 133 chunk), Tahliye (`evacuation`: 128 chunk), İlk Yardım (`first_aid`: 101 chunk) |
| **Toplam Chunk** | **1.658 chunk** (`data/processed/afad_rag_chunks.jsonl`) — `scenario` alanı `earthquake` (1.097) ve `fire` (561) olarak `dag_scorer.py` ile uyumludur |
| **Ön İşleme & Temizlik** | `pypdf` ile sayfa bazlı metin çıkarımı; eski FreeHand/Quark Türkçe karakter kodlamalarının (`È->ı, è->ğ, ë->ş, é->İ, ê->Ş` vb.) düzeltilmesi; içindekiler nokta liderleri (`....`), baskı/kapak üstbilgileri ve tireli satır sonu kesmelerinin temizlenmesi; ~650 karakter hedef, 120 karakter örtüşmeli cümle sınırı chunking |
| **Vektör İndeksleri** | **FAISS:** `data/processed/afad_faiss.index` (`IndexFlatIP`, 384-boyutlu L2-normalize `Xenova/multilingual-e5-small` ONNX) <br>**ChromaDB:** `data/processed/afad_chroma/` (`afad_rules` koleksiyonu, kosinüs metriği) |
| **Arama Arayüzü** | `data/scripts/rag_search.py` -> `search_afad_rules(query, top_k=3, scenario=..., topic=..., backend="hybrid")` (FAISS/Chroma + Türkçe-duyarlı BM25 hibrit füzyon, çevrimdışı BM25 geri dönüşlü) |
| **Hedef Bileşenler** | Component 2 (`Scoring Engine`), Component 10 (`Debrief Agent`), Component 12 (`Agentic AI Grounded Validation`) |
| **Bilinen Sınırlamalar** | 2025 tarihli temel eğitim kitapçıklarında kurum içi eğitim ibaresi bulunabilir; metinler `afad.gov.tr` üzerinden herkese açık yayımlanmış resmi kaynaklardan alınmıştır. Sadece görsel/taranmış olan bazı afiş broşürleri metin çıkarımı düşük olduğu için hariç tutulmuştur. |

---

## 2. EdNet-KT1 Örnek Etkileşim Veri Seti (`data/samples/ednet_kt1_sample.csv` / `.parquet`)

| Alan | Detay |
|---|---|
| **Kaynak** | Riiid EdNet-KT1 ([github.com/riiid/ednet](https://github.com/riiid/ednet)) — Hugging Face [`mgor/EDNet`](https://huggingface.co/datasets/mgor/EDNet) (`kt1`) + resmi `EdNet-Contents` `questions.csv` |
| **Lisans** | Creative Commons Attribution-NonCommercial 4.0 (CC BY-NC 4.0) |
| **Alt Örneklem Boyutu** | **3.000 etkileşim**, **66 gerçek öğrenci**, **2.231 tekil soru**, **184 beceri etiketi (`skill_id`)**, ortalama doğruluk oranı **0.6147** |
| **Sütunlar** | `user_id`, `timestamp` (epoch ms), `solving_id`, `item_id`, `skill_id` (`ednet_part{part}_tag{primary_tag}`), `part` (TOEIC 1–7), `tags`, `user_answer`, `correct_answer`, `correct` (`0`/`1`), `elapsed_ms` |
| **Temizleme Adımları** | 30 eşit aralıklı ofsetten (`0..101500`) çoklu öğrenci örneklemi; `questions.csv` ile `part` ve `tags` birleştirme; negatif `elapsed_time` değerlerinin sıfıra sabitlenmesi; `(user_id, timestamp, solving_id)` sırasına göre sıralama ve tekilleştirme |
| **Hedef Bileşenler** | Component 3 (`Calibration Service`), Component 4 (`Mastery Tracker` — `BKTMasteryTracker`, `pyBKT`, `FDKT`), Component 7 (`Weakness Predictor`) |
| **Etik & Gizlilik** | Öğrenci kimlikleri (`u564440` vb.) kaynak veri setinde zaten anonimleştirilmiştir; kişisel veri (PII) içermez. |

---

## 3. ASSISTments 2012-2013 Örnek Veri Seti (`data/samples/assistments_2012_sample.csv` / `.parquet`)

| Alan | Detay |
|---|---|
| **Kaynak** | WPI ASSISTments 2012–2013 School Data with Affect Predictions — Kaggle [`nicolaswattiez/skillbuilder-data-2009-2010`](https://www.kaggle.com/datasets/nicolaswattiez/skillbuilder-data-2009-2010) (`2012-2013-data-with-predictions-4-final.csv`) |
| **Lisans** | Araştırma ve eğitim amaçlı açık akademik kullanım (WPI ASSISTments Data) |
| **Alt Örneklem Boyutu** | **3.000 etkileşim**, **285 öğrenci** (her biri en az 5 etkileşimli), **2.706 soru**, **122 beceri**, ortalama doğruluk oranı **0.7180** |
| **Sütunlar** | `user_id`, `problem_log_id`, `start_time`, `item_id`, `skill_id`, `skill_name`, `problem_type`, `correct` (`0`/`1`), `elapsed_ms`, `attempt_count`, `hint_count`, `bottom_hint`, `overlap_time`, `frustrated_conf`, `confused_conf`, `concentrating_conf`, `bored_conf` |
| **Temizleme Adımları** | Sıkıştırılmış ZIP akışından ilk 6 MB alınarak boş `skill_id`/`skill` ve ikili olmayan `correct` satırlarının elenmesi; en az 5 etkileşimli tam öğrenci geçmişlerinin kronolojik olarak seçilmesi |
| **Hedef Bileşenler** | Component 3 (`Calibration Service`), Component 4 (`Mastery Tracker`), Component 8 (`Hint Policy Compiler` — `hint_count`, `bottom_hint`, `frustrated_conf`/`confused_conf`) |
| **Bilinen Sınırlamalar** | Duygu durum sütunları (`*_conf`) gerçek etiket değil, ASSISTments araştırmacılarının ürettiği model kestirim olasılıklarıdır. |

---

## 4. VREED Multimodal VR Biyometrik & Göz Takibi Örneği (`data/samples/vreed_multimodal_sample.csv` / `.parquet`)

| Alan | Detay |
|---|---|
| **Kaynak** | Tabbaa et al. (2021), *VREED: Virtual Reality Emotion Recognition Dataset using Eye Tracking & Physiological Measures* — Kaggle [`lumaatabbaa/vr-eyes-emotions-dataset-vreed`](https://www.kaggle.com/datasets/lumaatabbaa/vr-eyes-emotions-dataset-vreed) |
| **Alt Örneklem Boyutu** | **312 çok kipli deneme**, **80 sütun** (`EyeTracking` + `ECG` + `GSR` çıkarılmış özniteliklerin tamamı), 4 duygu çeyreği arasında tam dengeli (**78'er örnek**) |
| **Etiket Eşlemesi (`quad_cat`)** | `0`: High Arousal High Valence, `1`: Low Arousal High Valence, `2`: Low Arousal Low Valence, `3`: High Arousal Low Valence (ayrıca türetilmiş `arousal_high`, `valence_positive` sütunları) |
| **Öznitelik Grupları** | `eye_*` (49 göz takibi: fiksasyon, sakkad, göz kırpma, mikro-sakkad), `ecg_*` (18 EKG/HRV: `MeanRR`, `Bpm`, `Sdnn`, `Rmssd`, `LF`, `HF` vb.), `gsr_*` (8 deri iletkenliği: `Mean`, `SD`, tepe/vadi sayıları) |
| **Eksik Değer Notu** | Toplam **96 yapısal eksik değer (`NaN`)** bulunur; tamamı hiç göz kırpma gerçekleşmeyen (`eye_Mean_Blink_Duration`: 11, `eye_Max_Blink_Duration`: 11) veya <=2 kırpma olan (`eye_SD_Blink_Duration`: 37, `eye_Skew_Blink_Duration`: 37) denemelerden kaynaklanır. |
| **Hedef Bileşenler** | Component 1 (`Feature Extraction` — LiteVR XAI / fizyolojik özellik seçimi), Component 5 (`Persona Encoder`) |

---

## 5. FLEURS Türkçe ASR Örnek Veri Seti (`data/samples/fleurs_tr_sample.csv` / `.parquet`)

| Alan | Detay |
|---|---|
| **Kaynak** | Hugging Face [`google/fleurs`](https://huggingface.co/datasets/google/fleurs) (`tr_tr` yapılandırması — `train.tsv`, `dev.tsv`, `test.tsv`) |
| **Lisans** | CC BY 4.0 |
| **Alt Örneklem Boyutu** | **600 Türkçe konuşma kaydı meta verisi & transkripsiyonu** (`train`: 250, `test`: 200, `dev`: 150), toplam **7.189,5 saniye** (~2 saat) ses süresi karşılığı |
| **Cinsiyet Dağılımı** | `MALE`: 419, `FEMALE`: 181 |
| **Sütunlar** | `utterance_id`, `split`, `file_name`, `raw_transcription`, `transcription` (küçük harf, noktalama temiz), `phonemes`, `num_samples` (16 kHz), `duration_sec`, `gender`, `char_len`, `word_count` |
| **Bilinen Sınırlamalar** | Git deposunu büyütmemek için ham `.wav` ses dosyaları yerine transkripsiyon, fonem ve süre meta verileri örneklenmiştir; ses dosyaları gerektiğinde `google/fleurs` deposundaki `data/tr_tr/audio/*.tar.gz` üzerinden `file_name` ile eşleştirilebilir. |
| **Hedef Bileşenler** | Component 11 (`Voice Gateway` — Türkçe Whisper ASR / normalizasyon & değerlendirme) |

---

## 6. Gerçek Yaşanmış Deprem & Yangın Senaryoları (`data/scenarios/` & `data/processed/real_scenarios_*`)

| Alan | Detay |
|---|---|
| **Kaynak** | Birincil basın röportajları, savcılık/tanık beyanları, resmi itfaiye açıklamaları ve afet sonrası tanıklık yayınları (Anadolu Ajansı, TRT Haber, Hürriyet/DHA, Sabah, Burdur Yenigün, Kitsap Sun, American Red Cross, Executive Support Magazine, Business Insider) — her senaryo doğrulanmış kanonik kaynak URL'si (`HTTP 200`) ile kayıtlıdır |
| **Kapsam & Boyut** | **20 gerçek afet senaryosu** (**10 Deprem**: 6 Şubat 2023 Kahramanmaraş/Gaziantep/Antakya, 23 Ekim 2011 Van Erciş, 17 Ağustos 1999 Gölcük/Yalova, 30 Ekim 2020 İzmir Rıza Bey & Yılmaz Erbek market, 11 Mart 2011 Yokohama, 17 Ekim 1989 Loma Prieta; **10 Yangın**: Burdur apartman yangını, Silverdale Wellington Apt., Bolu Kartalkaya Grand Kartal Otel misafir & personel tanıklıkları, İstanbul Gayrettepe, İstanbul Esenyurt, İstanbul Avcılar, Trenton Missouri ev yangını, Adana Aladağ yurt yangını) |
| **Veri Yapısı (`data/scenarios/real_life_scenarios.json`)** | Her kayıt; `narrator`, `event_name`, `event_date`, `location`, `setting`, `survivor_testimony_summary`, `verified_quotes` (orijinal röportaj alıntıları), `human_behavior_timeline`, `dag_actions_observed`, `critical_errors_or_hazards`, `afad_rules_alignment`, `training_lessons_tr` ve `source` alanlarını içerir |
| **Telemetri Rekonstrüksiyonları (`data/scenarios/telemetry_sessions/`)** | `telemetry_session.schema.json` (`1.0.0`) şemasına tam uyumlu **12 adet rekonstrüksiyon JSON oturumu** (6 deprem + 6 yangın: gece uykuda koruma, mutfakta ocak kapatma, market yaşam üçgeni, sarsıntı sürerken kaçış kritik hatası, ofis tahliyesi, dumanlı merdivene karşı ıslak havluyla güvenli oda, sıcak kapı kontrolü, yoğun dumanda sürünme, boş yangın tüpü sonrası tahliye) |
| **RAG İndeksleri (`40 chunk`)** | **JSONL:** `data/processed/real_scenarios_rag_chunks.jsonl` (senaryo başına `survivor_testimony` + `behavioral_analysis` olmak üzere 2 chunk)<br>**FAISS:** `data/processed/real_scenarios_faiss.index` (`IndexFlatIP`, 384-d `Xenova/multilingual-e5-small`)<br>**ChromaDB:** `data/processed/real_scenarios_chroma/` (`real_disaster_scenarios` koleksiyonu) |
| **Arama Arayüzü** | `data/scripts/rag_search.py` -> `search_real_scenarios(...)` ve `search_combined_knowledge(...)` (`--corpus scenarios` veya `--corpus all`) |
| **Hedef Bileşenler** | Component 2 (`Scoring Engine` test/kalibrasyon), Component 4 (`Mastery Tracker`), Component 6 (`Curriculum Planner`), Component 10 (`Debrief Agent`), Component 12 (`Agentic AI`) |
| **Etik & Kullanım Notu** | Anlatımlar kurgulanmamış, gerçek kişilerin kamuya açık röportaj ve ifadelerinden derlenmiştir; yeniden oluşturulmuş telemetri oturumları gerçek zaman çizelgelerinin LUNA oda şemasına pedagojik uyarlamasıdır (`user_id="real_case_reconstruction"`). |

---

## 7. Afete Yakalanma Durumları ve Ortam Profilleri (`data/scenarios/disaster_situations.json` & `data/processed/disaster_situations_*`)

| Alan | Detay |
|---|---|
| **Kaynak** | AFAD Resmi Eğitim Rehberleri (`AFAD_Ilk_72_Saat_Rehberi.pdf`, `AFAD_Yapisal_Olmayan_Riskler_Kitabi.pdf`, `AFAD_Yangin_Temel_Egitimi_2025.pdf`), `afad.gov.tr`, Ready.gov / FEMA, Great ShakeOut, NFPA İstatistik Raporları (`Home Cooking Fires`, `Smoke Alarms`, `Electrical Safety`, `High-Rise Fires`) ve American Red Cross rehberleri |
| **Kapsam & Boyut** | **20 gerçekçi yakalanma durumu** (**10 Deprem**: gece uykuda yatakta, evde salonda uyanık, mutfakta ocak başında, yüksek katlı ofiste, okulda/yurtta, market/AVM/kalabalıkta, araç kullanırken trafikte, asansör/merdiven boşluğunda, sokakta/dış mekânda, banyoda veya tekerlekli sandalyeyle; **10 Yangın**: gece uykuda, mutfakta kızgın yağ/ocak, elektrik prizi/şarj/ısıtıcı, evde uyanık hızlı yayılma, çok katlı bina dumanlı merdiven, iş yeri/atölye, okul/yurt elektrik kesintisi, kapalı otopark/bodrum, kalabalık restoran/mekân, giysi tutuşması/deprem sonrası ikincil yangın) |
| **Veri Yapısı (`data/scenarios/disaster_situations.json`)** | Her durum; `environment`, `initial_cues_and_perception` (normalleşme yanlılığı & ilk belirtiler), `key_physical_hazards`, `correct_actions_step_by_step`, `critical_mistakes_to_avoid`, `luna_dag_relevance`, `related_real_cases` ve doğrulanmış `official_references` içerir |
| **RAG İndeksleri (`40 chunk`)** | **JSONL:** `data/processed/disaster_situations_rag_chunks.jsonl` (durum başına `situation_hazards` + `situation_protocol` olmak üzere 2 chunk)<br>**FAISS:** `data/processed/disaster_situations_faiss.index`<br>**ChromaDB:** `data/processed/disaster_situations_chroma/` (`disaster_situations` koleksiyonu) |
| **Arama Arayüzü** | `data/scripts/rag_search.py` -> `search_disaster_situations(...)` ve `search_combined_knowledge(...)` (`--corpus situations` veya `--corpus all`) |
| **Hedef Bileşenler** | Component 6 (`Curriculum Planner`), Component 8 (`Hint Policy Compiler`), Component 9 (`Runtime Hint Agent`), Component 10 (`Debrief Agent`), Component 12 (`Agentic AI`) |
