# LUNA — VR Doğal Afet Farkındalık & Eğitim Platformu

![LUNA simulation](artifacts/simulation.gif)

LUNA, deprem ve yangında doğru davranmayı 3B bir evde yaşayarak öğreten bir eğitim platformudur. Broşür okumak doğru adımı öğretir ama onu baskı altında denetmez. LUNA'da kişi sarsıntıyı veya dumanı simülasyonda yaşar, kararları kaydedilir ve AFAD kurallarına dayanan bir puan ile geri bildirim alır. Sistem her beceriyi ayrı izler ve sıradaki senaryoyu kişinin zayıf olduğu konuya göre önerir.

Bu depo bir bitirme projesidir ve simülasyonları, AFAD bilgi tabanını ve yapay zekâ bileşenlerini bir arada tutar.

## Hızlı başlangıç

[uv](https://docs.astral.sh/uv/getting-started/installation/) kurulu olmalı.

```bash
git clone https://github.com/borki28/luna-disaster-training.git
cd luna-disaster-training
uv sync --all-extras
uv run poe demo
```

Simülasyon <http://127.0.0.1:8787>, kurumsal panel <http://127.0.0.1:8787/dashboard.html> adresinde açılır. Kurulumun tamamı, Windows notları ve sorun giderme [SETUP.md](SETUP.md) dosyasındadır.

## Parçalar nasıl bağlanıyor

```mermaid
flowchart LR
    sim["Simülasyon<br/>demo/ veya unity-sim/"] --> json["Telemetri JSON"]
    json --> score["Puanlama motoru<br/>scoring_engine"]
    score --> mastery["Ustalık takibi<br/>mastery_tracker"]
    mastery --> plan["Sıradaki senaryo önerisi"]
    plan --> sim
    rag["AFAD bilgi tabanı<br/>data/"] -->|kaynak listesi| score
    rag --> feedback["Debrief ve sesli koç"]
    score --> feedback
```

1. Simülasyon, kişinin hareketlerini ve eylemlerini [ortak şemaya](data/schemas/telemetry_session.schema.json) uyan bir JSON olarak kaydeder.
2. Puanlama motoru eylemlerin sırasını, süresini ve kritik hataları değerlendirir. Rapora, senaryonun türündeki (deprem veya yangın) bütün AFAD parçalarının listesini kaynak olarak ekler.
3. Ustalık takibi, rapordaki beceri gözlemleriyle kişinin altı becerideki düzeyini günceller.
4. AFAD RAG araması, debrief ve sesli koç yanıtlarına da kaynak sağlar.

Web demosu bu zinciri kendiliğinden çalıştırır. Unity'nin JSON dosyası şimdilik komutla puanlanır.

## Klasörler

| Klasör | İçerik |
|---|---|
| `demo/` | 80 m² dairenin tarayıcıda çalışan 3B simülasyonu, WebXR desteği, kurumsal panel ve Python sunucusu |
| `unity-sim/` | Unity'de 5 m² deprem ve yangın odası, telemetri kaydedici ([README](unity-sim/README.md)) |
| `data/` | AFAD PDF'leri, 1.658 parçalık RAG indeksi, 20 gerçek vaka, afete yakalanma durumunu anlatan 20 profil, örnek veri setleri ve telemetri şeması ([README](data/README.md)) |
| `components/` | Yapay zekâ bileşenleri (aşağıdaki tablo) |
| `notebooks/` | Bileşenlerin baştan sona anlatımı, çıktılarıyla |
| `tests/` | Otomatik testler |
| `scripts/` | Doğrulama raporunu üreten betik |
| `artifacts/` | Simülasyon GIF'i, [doğrulama raporu](artifacts/LUNA_Validation_Report.md) ve [yöntem planı](artifacts/luna_slr_method_dataset_plan.md) |
| `slr/` | Literatür taraması arşivi ([README](slr/README.md)) |

### Bileşenler

| Modül | Görevi |
|---|---|
| `scoring_engine` | Oturumu eylem grafına göre puanlar (S3) |
| `mastery_tracker` | Altı beceriyi Bayesian Knowledge Tracing ile izler (S4) |
| `calibration_service` | Kişinin düzeyini ve senaryonun zorluğunu eşler (S5) |
| `persona_encoder` | Davranış profilini çıkarır (S6) |
| `weakness_predictor` | Zayıf becerileri tahmin eder (S7) |
| `curriculum_planner` | Sıradaki vakayı önerir (S8) |
| `hint_policy` | İpucunun zamanını ve düzeyini seçer (S9, S10) |
| `debrief_agent` | Oturum sonu geri bildirimini yazar (S11) |
| `voice_gateway` | Türkçe sesli koçu çalıştırır (S12) |
| `guardian` | Yanıtları güvenlik ve kaynak açısından denetler (S13) |
| `scenario_lab` | Senaryo derler, yapay oyuncularla dener (S15–S18) |
| `analytics` | Model eğitimini ve kurumsal paneli besler (S19, S20) |
| `ai_director` | Simülasyonun zorluğunu oyun sırasında ayarlar |
| `session_analysis.py` | Oturumdan hareket ve tepki ölçülerini çıkarır |

## Notebook'lar

- [Veri ve AFAD RAG araması](notebooks/afad_rag.ipynb)
- [Puanlama motoru](notebooks/scoring_engine.ipynb)
- [Ustalık takibi](notebooks/mastery_tracker.ipynb)

## Durum

**Bugün çalışanlar**

- Tarayıcıda deprem ve yangın senaryoları, 20 gerçek vakadan derlenen senaryolar ve kurumsal panel
- Puanlama, kişisel ustalık takibi ve sıradaki senaryo önerisi
- AFAD belgelerinde, gerçek vakalarda ve yakalanma durumlarında arama
- API anahtarı olmadan çalışan debrief ve sesli koç, isteğe bağlı Gemini desteği
- Unity'de 5 m² oda ve telemetri kaydı

**Sıradakiler**

- Fiziksel VR gözlükte test ([kontrol listesi](artifacts/LUNA_Validation_Report.md))
- Katılımcılarla ön test ve son test çalışması
- Ustalık modelinin gerçek afet eğitimi verisiyle eğitilmesi. Model şu an yapay veriyle eğitiliyor.

## Katkı

Çalışma düzeni [CONTRIBUTING.md](CONTRIBUTING.md), davranış kuralları [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) dosyasındadır.
