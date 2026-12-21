# LUNA — Proje Devam & Devir Notu (HANDOFF)

> **Son Güncelleme:** 2026-12-21  
> **GitHub Deposu:** https://github.com/borki28/luna-disaster-training  
> **Aktif Dal:** `feature/luna-vr-apartment`  
> **Test Durumu:** `pytest -v` → **30 passed, 8 subtests passed**

Bu dosya, başka bir bilgisayarda veya yeni bir oturumda çalışmaya başladığında projeyi sıfırdan kurmadan kaldığın yerden doğrudan devam edebilmen için hazırlanmıştır.

---

## 1. Başka Bilgisayarda Hızlı Başlangıç

```bash
git clone https://github.com/borki28/luna-disaster-training.git
cd luna-disaster-training
git checkout feature/luna-vr-apartment

python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
pytest -v
python demo/server.py 8787
```

- **3B Simülasyon & AI Yönetmen:** `http://127.0.0.1:8787`
- **Kurumsal Analitik Paneli:** `http://127.0.0.1:8787/dashboard.html`
- **Önemli Git Kuralı:** `pytest` sırasında güncellenen `data/processed/afad_chroma/` ve `data/processed/real_scenarios_chroma/` içindeki binary dosyaları **commit etme**.

---

## 2. Bugün Tamamlananlar (Commit Geçmişi)

### A. Hibrit Grafik Yükseltmesi — Faz B (`dc06ed0`)
- **9 adet CC0 1.0 Poly Haven 3B `.glb` PBR modeli** (`demo/models/`) tek dosya GLB v2 (~3 MB toplam) olarak paketlenip [demo/models.js](demo/models.js) ile mevcut `apartment.json` koordinatlarını, AABB çarpışmalarını, `physics.js` etkileşimlerini ve WebXR VR uyumluluğunu bozmadan sahneye bağlandı (`sofa`, `desk`, `dining_chair`, `coffee_table`, `bookshelf`, `plant`, `extinguisher`, `vase`, `pendant_lamp`).
- Three.js r170 `GLTFLoader` + `EffectComposer` + `UnrealBloomPass` + `OutputPass` çevrimdışı çalışacak şekilde `demo/vendor/` altına eklendi (WebXR VR modunda ve `Grafik: Akıcı` modunda otomatik `renderer.render` kullanılır).
- [demo/themes.js](demo/themes.js) içine dinamik **Gündüz / Gün Batımı / Alacakaranlık / Gece Boğaz Gökyüzü GLSL Shader'ı** (güneş/ay diski, dairesel yıldızlar, su yansıması) ve [demo/neighborhood.js](demo/neighborhood.js) dış cephe/sokak lambası tema uyumu eklendi.

### B. Gerçek Zamanlı Adaptif AI Afet Yönetmeni & 18 Gerçek Vaka Derleyici (`f1cec73`)
- **[components/ai_director/director.py](components/ai_director/director.py)** + `POST /api/director/tick`: Oyun sırasında her `1.8 sn`de bir canlı poz, bakış savrulması, hareketsizlik (`normalcy bias`), tehlike mesafesi ve BKT ustalığını analiz eder; yüksek ustalıkta gerçekçi sürprizler (`INJECT_BLACKOUT`, `INJECT_AFTERSHOCK`, `INJECT_SMOKE_SURGE`), panik/donma halinde ise S13 Guardian onaylı sakin Türkçe koçluk (`COACH_CALM_INTERVENTION`) uygular.
- **[components/scenario_lab/compiler.py](components/scenario_lab/compiler.py)** + `POST /api/scenario/compile-real`: Demir'in 18 doğrulanmış Türkiye afet vakasının tamamını (`data/scenarios/real_life_scenarios.json`) saat/ortam/risk profiline göre 3B fizik ve ışık parametrelerine derler; sağ paneldeki **AI Yönetmen** kartından doğrudan oynanabilir.
- **[components/session_analysis.py](components/session_analysis.py)** & **[components/debrief_agent/debrief.py](components/debrief_agent/debrief.py)**: Oturum sonu raporuna **Davranışsal & bilişsel analiz** (stres altında yön istikrarı, tehlike maruziyeti, ilk tepki gecikmesi) ve oynanan gerçek vakanın doğrudan eşleştirmesi eklendi.
- **[components/voice_gateway/assistant.py](components/voice_gateway/assistant.py)**: Elektrik kesintisi, fener, artçı sarsıntı ve sıcak kapı durumunu bilen bağlamsal sesli koç (+ `GEMINI_API_KEY` varsa AFAD RAG + S13 Guardian korumalı Gemini yanıt sentezi).

### C. Çoklu Karar Dallı & Fiziksel Sonuçlu Kriz Motoru (`43aac91`)
- **Sıcak Çıkış Kapısı → AFAD Oda İzolasyonu (`Shelter-in-Place`):** `Yoğun Duman · Sıcak Kapı İzolasyonu` veya Kartalkaya/Burdur vakalarında kapı aşırı sıcak çıkarsa kırmızı termal uyarı yanar; kapıyı açmaya çalışmak `HOT_DOOR_OPENED` (`-25` kritik hata + duman baskını) tetikler. Doğru karar yolu: `SEAL_DOOR_GAP` (kapı altına 3B ıslak havlu bariyeri) → `SIGNAL_AT_WINDOW` (pencereden 112/itfaiyeye sinyal) → tam puan (`100/100`).
- **Boş Çıkan Yangın Tüpü Sürprizi (Esenyurt Vakası):** `EXTINGUISHER_EMPTY_BYPASS` kaydıyla tüp arızası simüle edilir ve oyuncu eşyasız hızlı tahliyeye yönlendirilir.
- **Artçı Sarsıntı Refleksi (`AFTERSHOCK_PROTECTED`):** Artçı sırasında anında çömelme pozitif refleks olarak kaydedilir.
- **[components/scoring_engine/dag_scorer.py](components/scoring_engine/dag_scorer.py)**: Dallanan AFAD tamamlanma yolları (`shelter_in_place_hot_door`, `empty_extinguisher_evacuation`) ve pozitif refleksler yerel S3 DAG puanlayıcıya işlendi.

### D. 12 Bileşenli Tam SLR Arşivi (`3227568`, `82e63ec`)
- **[slr/](slr/README.md)** klasörü oluşturuldu:
  - `slr/components/` altında 12 bileşenin tamamı (`S02_Feature_Extractor` – `S14_S20_Agentic_AI`): **6.761 taranan makale**, **305 dahil edilen çalışma**, 12 SLR makalesi (`.pdf`, `.tex`, `.html`), 12 adet 22-sütunlu matris (`.xlsx`), `search_strings.txt` ve `bibliography.bib`/`archive.bib`.
  - `slr/zotero/` altında Zotero Web Kütüphanesinden tekilleştirilmiş **590 makale** (`.bib`, `.json`, `.csv`).

### E. SLR Temelli Psikometrik & Bilişsel AI Yükseltmeleri (`2a49488`, `2b2f7c8`)
- **S6 Soft-GMM Persona Encoder** ([components/persona_encoder/gmm_persona.py](components/persona_encoder/gmm_persona.py)): S6 SLR Bayesçi Soft-GMM formülüyle 4 çapalı persona (`thorough`, `hasty`, `hesitant`, `risk_blind`) olasılık dağılımı + Shannon entropi belirsizliği.
- **S9/S10 AdaptiveCoPilot 4 Seviyeli İpucu Motoru** ([components/hint_policy/adaptive_copilot.py](components/hint_policy/adaptive_copilot.py)): S9 İlk İpucu Gecikmesi denklemi ($\Delta t_{\text{hint}}$), Assistance Fading (ustalık $\ge 0.85$), $\ge 12\text{ sn}$ soğuma süresi ve `L0–L3` merdiveni (`L1` 3B turuncu mekânsal işaret halkası, `L3` sert güvenlik müdahalesi).
- **S4 Unutma-Farkındalıklı BKT** ([components/mastery_tracker/session_tracker.py](components/mastery_tracker/session_tracker.py)): Çok günlü boşluklarda Ebbinghaus aralıklı tekrar unutma eğrisi (`forgetting_risk_by_skill`).
- **S5 Hibrit 2PL-IRT + Sürpriz-Orantılı Dinamik Elo** ([components/calibration_service/irt_elo.py](components/calibration_service/irt_elo.py)): Standartlaştırılmış gizil yetenek $\theta_u \in [-3, +3]$ ve $K_{\text{dyn}} \in [16, 48]$.
- **S7 Önkoşul Grafı + Yan-Bilgili MF Zayıflık Tahmini** ([components/weakness_predictor/predictor.py](components/weakness_predictor/predictor.py)): Soğuk başlangıç senaryolarında bile hata olasılığı tahmini.
- **S8 Akış (Flow) + Bağlamsal UCB Müfredat Planlayıcı** ([components/curriculum_planner/planner.py](components/curriculum_planner/planner.py)): **"AI Önersin (BKT)"** butonu artık doğrudan S4→S5→S7→S8 zinciriyle 18 gerçek vaka arasından en uygun vakayı açık XAI gerekçesiyle seçer.

---

## 3. Sıradaki Adımlar (Devamında Ne Yapılacak?)

1. **S4→S5→S7→S8 Canlı Tarayıcı Testi & Akademik Rapor Güncellemesi**
   - `http://127.0.0.1:8787` üzerinde **"AI Önersin (BKT)"** butonunun S8 Akış+UCB gerekçesini ve `Çalışma planı` kartındaki `S5 2PL-IRT θ` + `S7 Odak` göstergesini canlı doğrulamak.
   - `scripts/run_academic_validation.py` ve `artifacts/LUNA_Validation_Report.md` raporunu yeni S4/S5/S6/S7/S8/S9/S10 bileşenlerinin metrikleriyle güncellemek.
2. **S12 Sesli Asistan & S11 Debrief İçin Canlı Gemini LLM + Hibrit FSM-LLM Orkestrasyonu**
   - `GEMINI_API_KEY` ortam değişkeni ile serbest diyaloglu Türkçe afet koçluğunu (S14–S20 SLR'deki Hibrit FSM-LLM mimarisiyle) test edip akışa bağlamak.
3. **Kurumsal Panel (`demo/dashboard.html`) & S20 Analitik Zenginleştirmesi**
   - Kurumsal panele S6 Persona dağılımı, S5 2PL-IRT $\theta$ grafiği ve dallanan kriz (`Shelter-in-Place` / `Empty Extinguisher`) başarı oranlarını eklemek.
4. **Fiziksel VR Gözlük (Meta Quest / WebXR) & Bitirme Tezi / Jüri Demo Hazırlığı**
   - `artifacts/LUNA_Validation_Report.md` içindeki WebXR kontrol listesiyle fiziksel VR testi yapmak ve `feature/luna-vr-apartment` dalını `main` ile merge için hazırlamak.
