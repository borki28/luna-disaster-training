# LUNA Projesi — 12 Komponent SLR Yöntem, Resmi Repo ve Mock Veri Seti Planı



---

## 12 Komponent: Seçilen Yöntemler, Resmi GitHub Repoları & Veri Setleri



| **1** | **Feature Extraction** | 18 | **1.** **LiteVR** (SHAP XAI + hafif ML ile VR özellik seçimi & cybersickness)<br>**2.** Multimodal Eye-Tracking + Fizyolojik Sinyal Özellik Çıkarımı | Kundu et al. (2023) `10.1109/vr55154.2023.00076`<br>Zhang et al. (2025) `10.1016/j.ssci.2025.106841` | [DCPS Lab GitHub](https://github.com/dependable-cps) *(LiteVR lab reposu; veri istek formu makalede)* | **Kaggle:** [VREED – VR Eye-Tracking + ECG/GSR Dataset](https://www.kaggle.com/datasets/1662971) |

| **2** | **Scoring Engine** | 8 | **1.** **Yönlü Eylem Grafı (Directed Action Graph)** tabanlı puanlama (Holo-BLSD)<br>**2.** **Çift Katmanlı Kural + Hata/Süre Cezalı** puanlama (Deprem/Sel VR) | Strada & Bottino (2021) `10.1109/TETC.2019.2925777`<br>Sparvoli & Quagliarini (2026) `10.1109/MetroLivEnv70468.2026.11659913` | Python / `networkx` DAG kural motoru *(birebir implementasyon)* | **Sentetik Event Log (JSON):** Deprem & Yangın senaryoları için tanımlı aksiyon dizileri *(Unity geldiğinde aynı şema bağlanacak)* |

| **3** | **Calibration Service** | 8 | **1.** **QUESTA:** 2PL IRT + Thompson Sampling (MAB) cold-start kalibrasyonu<br>**2.** **Dynamic Elo** (dinamik K-faktörü) + Etik Destek Sınırı | Dimitriadis et al. (2025) `10.1109/IISA66859.2025.11311229`<br>Alshaikh & Alhindi (2026) `10.1007/978-3-032-08614-3_12` | [douglasrizzo/catsim](https://github.com/douglasrizzo/catsim) *(Python IRT/CAT simülatörü)* + Thompson Sampling | **Kaggle:** [EdNet-KT1](https://www.kaggle.com/datasets/terenceshin/ednet-kt1), [ASSISTments 2012-2013](https://www.kaggle.com/datasets/new-world/assistments-data-set-2012-2013) |

| **4** | **Mastery Tracker** | 12 | **1.** **FDKT** (Fuzzy Reasoning ile Yorumlanabilir Deep KT)<br>**2.** **BKT / BDKT** (Bayesian + Deep LSTM KT) ve **DGMN** (Unutma-Dirençli KT) | Liu et al. (2024) `10.1145/3656167`<br>Narovanjanahary et al. (2026) `10.1109/codit70676.2026.11630778`<br>Abdelrahman & Wang (2022) `10.1109/tkde.2022.3206447` | **Resmi Makale Reposu:** [DMiC-Lab-HFUT/FDKT](https://github.com/DMiC-Lab-HFUT/FDKT)<br>[pykt-team/pykt-toolkit](https://github.com/pykt-team/pykt-toolkit), [CAHLR/pyBKT](https://github.com/CAHLR/pyBKT) | **Kaggle / pyKT:** [EdNet-KT1](https://www.kaggle.com/datasets/terenceshin/ednet-kt1), [ASSISTments 2012-2013](https://www.kaggle.com/datasets/new-world/assistments-data-set-2012-2013) |

| **5** | **Persona Encoder** | 10 | **1.** **Anchored Log-Based User Personas** (Tipoloji güdümlü kümeleme)<br>**2.** **İki Aşamalı Kümeleme + Tahmin Modeli** (VR davranış/duygu profili) | Skalka et al. (2026) `10.1109/access.2026.3657676`<br>Kizhevska et al. (2026) `10.1109/access.2026.3668967` | `scikit-learn` / UMAP + K-Means/HDBSCAN + sınıflandırıcı pipeline | **Kaggle:** [OULAD](https://www.kaggle.com/datasets/sikukira/open-university-learning-analytics-dataset), [EdNet-KT3 Micro-Behaviors](https://www.kaggle.com/datasets/itsmethetardis/ednet-kt3-micro-behaviors-dataset), [VREED](https://www.kaggle.com/datasets/1662971) |

| **6** | **Curriculum Planner** | 12 | **1.** **CurriculumTutor** (MAB + Change-Point Detection ile adaptif sıralama)<br>**2.** **Fuzzy Cognitive Maps (FCM) + Flow Theory** tabanlı VR görev sıralama | Shabana et al. (2022) `10.1007/978-3-031-11644-5_26`<br>Marougkas et al. (2025) `10.1186/s40561-025-00392-3` | Python MAB + önkoşul DAG sıralayıcı *(CurriculumTutor algoritması)* | **Sentetik Beceri Grafı + Öğrenci Simülatörü:** Deprem & Yangın alt-beceri DAG'ı + BKT/IRT öğrenci simülasyonu |

| **7** | **Weakness Predictor** | 14 | **1.** **GNN / Graph-Regularized NMF** ile performans & zayıflık tahmini<br>**2.** **KANOptiKT** (Matrix Factorization + Attention) / **HKGEduRec** (KG Hibrit) | Tan et al. (2025) `10.1016/j.eswa.2025.128724`<br>Wang et al. (2025) `10.1109/IJCNN64981.2025.11228236` | [jhljx/GKT](https://github.com/jhljx/GKT), [pykt-team/pykt-toolkit](https://github.com/pykt-team/pykt-toolkit) + PyTorch NMF/GNN | **Kaggle:** [EdNet-KT1](https://www.kaggle.com/datasets/terenceshin/ednet-kt1), [EdNet-contents](https://www.kaggle.com/datasets/ryanxjhan/ednet-contents), [OULAD](https://www.kaggle.com/datasets/sikukira/open-university-learning-analytics-dataset) |

| **8** | **Hint Policy Compiler** | 8 | **1.** **AdaptiveCoPilot** (Bilişsel yük & kural tabanlı ipucu modülasyonu)<br>**2.** **Delayed Signaling & Adaptive Scaffolding** (gecikmeli ipucu eşikleri) | Wen et al. (2025) `10.1109/VR59515.2025.00088`<br>De Bruyne et al. (2026) `10.1016/j.compedu.2025.105553` | **Resmi Makale Reposu:** [ShaoyueWen/AdaptiveCopilot](https://github.com/ShaoyueWen/AdaptiveCopilot) *(adaptif kurallar, checklist & promptlar)* | **Mock Politika & Durum Akışı (JSON/YAML):** Bilişsel yük, tereddüt süresi ve hata sayısına göre ipucu seviyesi (0–3) simülasyonu |

| **9** | **Runtime Hint Agent** | 14 | **1.** **AMMA** (Otomatik Durum Takibi + Kullanıcı Modeli Güdümlü Rehberlik)<br>**2.** **CARED-VR / SpatialTutor** (Bağlam-farkında gerçek zamanlı ipucu ajanı) | Wang et al. (2024) `10.1109/VR58804.2024.00108`<br>Zhang et al. (2026) `10.1109/VRW70859.2026.00159` | **Proje Sayfası:** [AMMA (Stanford)](https://jackieyang.me/amma) / [stanford-oval](https://github.com/stanford-oval) + [AdaptiveCopilot](https://github.com/ShaoyueWen/AdaptiveCopilot) | **HF / Mock Sahne Durumu:** Açık kaynak LLM + sahte Unity sahne durumu (JSON state stream) üzerinde gerçek zamanlı ipucu testi |


| **10** | **Debrief Agent** | 14 | **1.** **RAG + LLM Kişiselleştirilmiş Debriefing** (Rubrik & yönetmelik temelli)<br>**2.** **ReVeRse** (İncele & Tekrarla yansıtıcı debriefing) + **CReaTe-LM** | Martinez et al. (2025) `10.1016/j.ecns.2025.101843`<br>Wong et al. (2026) `10.1016/j.autcon.2025.106745` | LangChain/LangGraph RAG + Chroma/FAISS + Rubrik değerlendirme | **RAG Bilgi Tabanı + Mock Oturum Logu:** AFAD Deprem & Yangın rehberleri (PDF) + Scoring Engine oturum özet JSON'u |

| **11** | **Voice Gateway** | 15 | **1.** **Türkçe ASR:** Fine-tuned **Whisper** (`large-v3` / `medium`)<br>**2.** **Düşük Gecikmeli VAD + Turn-Taking + TTS:** **Silero VAD** + **Easy Turn** + **VoXtream** | Gokcimen et al. (2024) `10.1109/ubmk63289.2024.10773523`<br>Li et al. (2026) `10.1109/icassp55912.2026.11463929`<br>Torgashov et al. (2026) `10.1109/icassp55912.2026.11464944` | **Resmi Makale Repoları:** [herimor/voxtream](https://github.com/herimor/voxtream), [ASLP-lab/Easy-Turn](https://github.com/ASLP-lab/Easy-Turn), [snakers4/silero-vad](https://github.com/snakers4/silero-vad) | **Hugging Face (Hazır):** [BuzzASR/turkish](https://huggingface.co/BuzzASR/turkish), [google/fleurs (tr_tr)](https://huggingface.co/datasets/google/fleurs), [Common Voice 17 TR](https://huggingface.co/datasets/ysdede/commonvoice_17_tr_fixed) |

| **12** | **Agentic AI (Orchestration)** | 18 | **1.** **LangGraph** Çok-Ajanlı İş Akışı Orkestrasyonu<br>**2.** **Hibrit FSM-LLM Acil Durum Ajanı** + **Grounded Validation** (halüsinasyon kontrolü) | Kuhail (2026) `10.1145/3770855.3816469`<br>Klein & Kiam (2026) `10.1145/3806774.3827975`<br>Schall (2026) `10.1007/s43684-026-00136-1` | **Resmi Framework:** [langchain-ai/langgraph](https://github.com/langchain-ai/langgraph) + FSM durum makinesi | **Mock Araç Uç Noktaları:** Diğer 11 komponentin Python mock API'leri + AFAD kural doğrulayıcı test senaryoları |

---

## Dönem Sonu Hedefi İçin Uygulama Sırası ("En Az 2 Felaket Senaryosu")

> [!TIP]
> Dönem sonu sunumu için **Senaryo 1: Deprem Tahliyesi** ve **Senaryo 2: Yangın Müdahalesi / Tahliyesi** seçilerek aşağıdaki 3 dalgada ilerlenmesi en düşük riskli ve en hızlı sonuç veren plandır.

### Dalga 1 — Hazır Kod & Hazır Veri Seti (Hemen Replike Edilebilir)
1. **Mastery Tracker (`FDKT` + `pyKT` / `pyBKT`)** $\rightarrow$ EdNet-KT1 & ASSISTments
2. **Calibration Service (`catsim` 2PL IRT + QUESTA Thompson Sampling / Dynamic Elo)** $\rightarrow$ EdNet-KT1 & ASSISTments
3. **Weakness Predictor (`GKT` / GNN + NMF)** $\rightarrow$ EdNet-KT1 & OULAD
4. **Voice Gateway (`BuzzASR/turkish` Whisper + `Silero VAD` + `Easy Turn` + `VoXtream`)** $\rightarrow$ FLEURS TR & Common Voice 17 TR
5. **Debrief Agent + Agentic AI (`LangGraph` + RAG + FSM doğrulayıcı)** $\rightarrow$ AFAD Deprem & Yangın rehberleri

### Dalga 2 — 2 Felaket Senaryosu İçin Kural & Politika Motorları
6. **Scoring Engine** $\rightarrow$ Deprem & Yangın Directed Action Graph + hata/süre cezalı puanlama
7. **Hint Policy Compiler & Runtime Hint Agent (`AdaptiveCoPilot` kuralları + `AMMA` durum takibi)** $\rightarrow$ Gecikmeli ipucu politikası + mock Unity JSON state stream
8. **Curriculum Planner (`CurriculumTutor` MAB + DAG)** $\rightarrow$ Deprem & Yangın alt-görev sıralama simülatörü

### Dalga 3 — VR Telemetri & Biyometrik Mock Katmanı
9. **Feature Extraction (`LiteVR` XAI yaklaşımı)** & **Persona Encoder (`Anchored Log-Based Personas`)** $\rightarrow$ Kaggle **VREED** (VR eye-tracking + ECG/GSR) ve **OULAD / EdNet-KT3**
