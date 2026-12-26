# Kurulum

Bu rehber, boş bir bilgisayardan çalışan bir LUNA'ya kadar olan adımları sırayla anlatır. Komutlar aksi belirtilmedikçe deponun kök klasöründe çalıştırılır.

## 1. Ön koşullar

| Araç | Ne için | Resmi kurulum sayfası |
|---|---|---|
| Git | Depoyu indirmek | [git-scm.com/downloads](https://git-scm.com/downloads) |
| uv | Python'u ve paketleri kurmak | [docs.astral.sh/uv](https://docs.astral.sh/uv/getting-started/installation/) |
| direnv | Klasöre girince ortamı açmak (macOS ve Linux) | [direnv.net/docs/installation](https://direnv.net/docs/installation.html) |
| Unity **6000.7.1f1** | Yalnızca `unity-sim/` için | [Unity sürüm arşivi](https://unity.com/releases/editor/archive) |

Python'u ayrıca kurman gerekmez. Proje Python 3.13 veya üstünü ister, bilgisayarında yoksa uv indirir.

## 2. Depoyu indir

Depo özel olduğu için GitHub hesabının erişimi olmalı.

```bash
git clone https://github.com/borki28/luna-disaster-training.git
cd luna-disaster-training
```

## 3. Paketleri kur

```bash
uv sync --all-extras
```

Bu komut `.venv` klasörünü oluşturur ve `uv.lock` içindeki sürümleri kurar. Kurulum yaklaşık 850 MB yer kaplar.

Düz `uv sync` bileşenlere özel paketleri (extras) atlar, kuruluysa da kaldırır. Tek bir bileşenin paketleri yeterliyse yalnızca onu kurabilirsin:

```bash
uv sync --extra rag
```

| Extra | İçerik |
|---|---|
| `rag` | AFAD PDF'leri, FAISS ve ChromaDB araması |
| `demo` | Demo sunucusunun `.env` dosyasını okuması |
| `datasets` | Kaggle ve Hugging Face örnek verilerinin hazırlanması |

Testler `rag` paketlerini de kullanır. Bu yüzden geliştirme yaparken `--all-extras` kullan.

## 4. direnv'i ayarla (macOS ve Linux)

Windows kullanıyorsan bu adımı atla ve [Windows](#windows) bölümüne bak.

1. direnv'i kabuğuna bağla. zsh için `~/.zshrc` dosyasının sonuna şu satırı ekle, sonra yeni bir terminal aç:

   ```bash
   eval "$(direnv hook zsh)"
   ```

   Diğer kabukların satırları [direnv.net/docs/hook](https://direnv.net/docs/hook.html) sayfasındadır.

2. Örnek dosyayı kopyala ve izin ver:

   ```bash
   cp .envrc.example .envrc
   direnv allow
   ```

Artık klasöre girince `.venv` kendiliğinden açılır. `.envrc` commit edilmez.

## 5. `.env` dosyası (isteğe bağlı)

LUNA anahtar olmadan da çalışır ve yerel yanıtlarını kullanır. Sesli koçun ve debrief'in Gemini kullanmasını istiyorsan:

```bash
cp .env.example .env
```

Sonra `.env` içindeki `GEMINI_API_KEY` satırını doldur. `.env` commit edilmez, anahtarını kimseyle paylaşma.

## 6. Git hook'larını kur

```bash
uv run prek install
```

Hook'lar her commit'ten önce ruff'ı çalıştırır ve Conventional Commits biçiminde olmayan mesajları reddeder.

## 7. Kurulumu kontrol et

```bash
uv run poe test
```

Son satırda `passed` yazmalı, `failed` veya `error` olmamalı.

İlk çalıştırmada internet gerekir, çünkü RAG testi arama modelini Hugging Face'ten indirir. Model inmemişse ve internet yoksa `test_real_scenarios_rag_indexes_and_search` testi başarısız olur.

## Bölümleri çalıştırma

### Demo sunucusu

```bash
uv run poe demo
```

- Simülasyon: <http://127.0.0.1:8787>
- Kurumsal panel: <http://127.0.0.1:8787/dashboard.html>

Durdurmak için `Ctrl+C`'ye bas. Başka bir port için numarayı sona ekle: `uv run poe demo 8790`.

### Puanlama motoru

```bash
uv run poe score
```

Örnek deprem ve yangın oturumlarını puanlar. Kendi oturumun için dosya yolunu ekle: `uv run poe score oturum.json`.

### Ustalık takibi

```bash
uv run poe mastery
uv run python components/mastery_tracker/run_session_assessment.py
```

İlk komut BKT modelini eğitir, ölçer ve `baseline_metrics.json` dosyasını yeniden yazar. İkincisi örnek oturumları puanlayıp kişisel ustalığı hesaplar.

### Diğer bileşenler

`components/` altındaki diğer modüllerin ayrı bir komutu yoktur. Demo sunucusu ve testler onları kullanır. Hepsini kapsayan doğrulama raporunu şu komut yeniden üretir ve `artifacts/LUNA_Validation_Report.md` dosyasının üzerine yazar:

```bash
uv run python scripts/run_academic_validation.py
```

### RAG araması

```bash
uv run poe rag-search "Deprem anında ne yapmalıyım?" --top-k 3
```

Gerçek vakalarda aramak için `--corpus scenarios`, afete yakalanma durumlarında aramak için `--corpus situations`, üç kaynakta birden aramak için `--corpus all` ekle. İndeksler depoda hazır gelir. AFAD PDF'leri değişirse onları `uv run poe rag-build` ile yeniden oluştur. Ayrıntılar [data/README.md](data/README.md) dosyasındadır.

### Notebook'lar

```bash
uv run jupyter lab notebooks/
```

Bir notebook'u baştan sona çalıştırmak için **Restart Kernel and Run All** seçeneğini kullan.

### Unity projesi

1. Unity Hub'da **Add project from disk** ile `unity-sim/` klasörünü seç ve 6000.7.1f1 sürümüyle aç.
2. Üst menüden **LUNA > Generate 5m2 Disaster Room Scene** seçeneğine tıkla.
3. **Play** tuşuna bas.

Kontroller ve telemetri dosyasının yeri [unity-sim/README.md](unity-sim/README.md) dosyasındadır. Oluşan JSON dosyasını `uv run poe score <dosya>` ile puanlayabilirsin.

## Windows

- uv'yi PowerShell'de `winget install --id=astral-sh.uv -e` ile kurabilirsin.
- direnv'e ihtiyacın yok. Bu rehberdeki `uv run ...` komutları `.venv` klasörünü kendisi bulur. Demo sunucusu `.env` dosyasını da kendisi okur.
- Dosya kopyalamak için PowerShell'de `Copy-Item .env.example .env` kullan.
- Ortamı elle açmak istersen `.venv\Scripts\Activate.ps1` dosyasını çalıştır.
- Paketleri kurduktan sonra demoyu `LUNA_Baslat.bat` dosyasına çift tıklayarak da başlatabilirsin.

## Sorun giderme

**`ModuleNotFoundError: No module named 'chromadb'`**
Düz `uv sync` çalıştırılmış ve extras kaldırılmıştır. `uv sync --all-extras` çalıştır.

**`Address already in use` veya sayfa açılmıyor**
8787 portu doludur. Eski sunucuyu kapat ya da `uv run poe demo 8790` ile başka bir port kullan.

**İlk RAG araması yavaş veya internet istiyor**
Arama modeli (`Xenova/multilingual-e5-small`) ilk kullanımda Hugging Face'ten indirilir, sonra bilgisayardaki kopyası kullanılır.

**`data/processed/` altındaki Chroma dosyaları değişmiş görünüyor**
ChromaDB yalnızca okurken bile kendi dosyalarına yazabilir. İndeksleri bilerek yenilemediysen bu dosyaları commit etme, `git restore data/processed` ile geri al.

**`baseline_metrics.json` değişmiş görünüyor**
`uv run poe mastery` bu dosyayı yeniden yazar. Windows'ta ve macOS'ta dosya yolu farklı eğik çizgiyle kaydedildiği için tek satırlık bir fark çıkabilir. Metrikler aynıysa commit etme.

**direnv: `.envrc is blocked`**
`.envrc` yeni veya değişmiştir. İçeriğine bakıp `direnv allow` çalıştır.

**Unity projesi paket hatası veriyor**
Editör sürümünün 6000.7.1f1 olduğunu kontrol et. `unity-sim/Packages/manifest.json` bu sürümün modüllerine göre hazırlandı.
