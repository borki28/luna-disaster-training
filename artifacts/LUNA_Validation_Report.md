# LUNA — Akademik Doğrulama ve Fiziksel VR Test Raporu

> **Oluşturulma Tarihi:** 2026-12-22 19:41 UTC  
> **Kapsam:** 20/20 Mimari Bileşen (`S1–S20`), 80 m² 3B WebXR + Fizik Simülasyonu, AFAD RAG (1.658 chunk), S12 Sesli Asistan, S13 Guardian

---

## 1. Senaryo Çözülebilirlik & Ayırt Edicilik Doğrulaması (S3, S15–S17)

| Senaryo | Zorluk | Uzman | Acemi | Aceleci | Panik | Ayırt Edicilik Farkı | S17 Onay |
|---|---|---:|---:|---:|---:|---:|---|
| earthquake | beginner | 100.0 | 88.78 | 47.22 | 0.0 | 100.0 | ✅ Onaylı |
| earthquake | standard | 100.0 | 88.78 | 47.22 | 0.0 | 100.0 | ✅ Onaylı |
| earthquake | advanced | 100.0 | 88.78 | 47.22 | 0.0 | 100.0 | ✅ Onaylı |
| fire | beginner | 100.0 | 80.0 | 42.5 | 0.0 | 100.0 | ✅ Onaylı |
| fire | standard | 100.0 | 80.0 | 42.5 | 0.0 | 100.0 | ✅ Onaylı |
| fire | advanced | 100.0 | 80.0 | 42.5 | 0.0 | 100.0 | ✅ Onaylı |

## 2. Çoklu Veri Seti BKT Ustalık Modeli Karşılaştırması (S4, S18, S19)

| Veri Seti | Eğitim / Test Kullanıcı | Beceri | ROC-AUC | Doğruluk | Brier | RMSE |
|---|---:|---:|---:|---:|---:|---:|
| LUNA Disaster Mock KT | 48 / 12 | 6 | **0.7231** | 69.4% | 0.1913 | 0.4374 |
| EdNet-KT1 (Kaggle) | 9 / 3 | 88 | **0.4629** | 55.5% | 0.2748 | 0.5243 |
| ASSISTments 2012 (Kaggle) | 48 / 12 | 94 | **0.5599** | 72.1% | 0.2073 | 0.4553 |
| S18 Synthetic AI Cohort | 16 / 16 | 6 | **0.7019** | 76.5% | 0.1821 | 0.4267 |

## 3. SLR Temelli Psikometrik & Bilişsel AI Doğrulaması (S4–S10)

| Bileşen | Yöntem / Formül | Doğrulama Çıktısı | Durum |
|---|---|---|---|
| **S3 Branching DAG** | Sıcak Kapı İzolasyonu (`shelter_in_place_hot_door`) | Puan: `100.0/100`, Yol: `shelter_in_place_hot_door` | ✅ |
| **S4 Forgetting BKT** | Ebbinghaus aralıklı tekrar unutma eğrisi (15 gün) | Ustalık düşüşü: `-0.1109`, Unutma riski: `0.111` | ✅ |
| **S5 2PL-IRT + Dyn-Elo** | Sürpriz-orantılı $K_{\text{dyn}} \in [16, 48]$ & $\theta_u$ | Global $\theta_u$: `0.091`, $P(Y=1\mid\theta_u, \beta=0.15)$: `0.482`, Son $K$: `{'earthquake': 29.4, 'fire': 41.3}` | ✅ |
| **S6 Persona Encoder** | 4 Çapalı Soft-GMM + Shannon Entropisi | Kanonik arketip ayrımı: `4/4` (`%100`), Örnek entropi (`thorough`): `0.109` | ✅ |
| **S7 Weakness Predictor** | Önkoşul Grafı + Yan-Bilgili MF | En zayıf beceri: `fire_pass_extinguisher` (skor: `0.623`) | ✅ |
| **S8 Curriculum Planner** | Akış (Flow) + Bağlamsal UCB (18 gerçek vaka) | Önerilen vaka: `Trenton Konut Yangını (American Red Cross Belgelenmiş Vaka)` (IRT tahmin: `%50`, UCB: `1.6121`) | ✅ |
| **S9/S10 AdaptiveCoPilot** | Gecikmeli İpucu + Assistance Fading + L3 Override | İlk ipucu gecikmesi (`hesitant`): `3.19 sn`, Fading (`m=0.90`): `L1`, Cooldown engel: `✅`, L3 Override: `L3` | ✅ |

## 4. Güvenlik, Halüsinasyon Engelleme & AFAD Kaynak Doğrulaması (S11, S12, S13)

- **S13 Guardian Adversarial Engelleme Oranı:** `5/5` (`%100`) tehlikeli öneri / sahte kaynak engellendi.
- **S11 Debrief Agent Kaynak Doğrulaması:** `status=VERIFIED`, doğrulanmış AFAD PDF alıntı sayısı: `3`.
- **S12 Voice Gateway:** VAD konuşma/sessizlik algılama: `✅`, Barge-in kesme: `✅`, Türkçe WER normalizasyon: `0.0`, FLEURS-TR veri seti: `600` kayıt (`7189.5 sn`), sesli yanıt gecikmesi: `4.1 ms`, AFAD lexical RAG top-3 sonuç: `3`.

---

## 5. Fiziksel VR Gözlük Test Protokolü (WebXR & Unity)

Fiziksel VR başlık (Meta Quest 2/3, Pico 4 veya PCVR OpenXR) ile doğrulama yapılırken aşağıdaki kontrol listesi uygulanır:

1. **WebXR Oturumu (`demo/vr.js`):**
   - [ ] Tarayıcıda `http://127.0.0.1:8787` (veya yerel HTTPS tüneli) açılır, sağ üstteki **`VR`** butonu görünür ve `immersive-vr` (`local-floor`) oturumu başlar.
   - [ ] Sol analog çubuk ile 80 m² dairede akıcı hareket, sağ analog çubuk ile **30° snap-turn** (hareket bulantısını azaltmak için) çalışır.
   - [ ] Tetik (`select`) ile nesne etkileşimi, kavrama (`squeeze`) veya fiziksel diz çökme (`y < 1.18 m`) ile **Çök-Kapan-Tutun / duman altı çömelme** tetiklenir.
   - [ ] **Konfor / Cybersickness Kontrolü:** VR modunda yapay kamera sarsıntısı kapalıdır (`!inVR`); deprem hissi dış binalar, avize sarkacı, düşen kitaplar ve devrilen eşyalarla verilir.
2. **Unity Eşleniği (`unity-sim/` + `demo/apartment.json`):**
   - [ ] `demo/apartment.json` koordinat şeması ve `data/schemas/telemetry_session.schema.json` telemetri çıktısı Unity `TelemetryRecorder.cs` ile birebir uyumludur.
   - [ ] Unity'den dışa aktarılan JSON telemetri dosyası `POST /api/complete` veya `components/scoring_engine/run_scorer.py` ile puanlanır.
3. **Kullanıcı Çalışması & Akademik Değerlendirme:**
   - [ ] Katılımcıların ön-test / son-test skorları `http://127.0.0.1:8787/dashboard.html` üzerinden takip edilir ve **`CSV İndir`** ile istatistiksel analiz (SPSS / Python) için dışa aktarılır.
