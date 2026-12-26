# Katkı rehberi

Başlamadan önce [SETUP.md](SETUP.md) ile projeyi kur. Projedeki herkes [davranış kurallarına](CODE_OF_CONDUCT.md) uyar.

## Branch ve pull request

`main` branch'ine doğrudan push yapılmaz. Her değişiklik bir pull request ile girer.

Branch adı, işin türü ve kısa bir konudan oluşur:

| Örnek | Ne zaman |
|---|---|
| `feat/rag-scenario-filter` | Yeni özellik |
| `fix/exit-door-score` | Hata düzeltmesi |
| `docs/setup-guide` | Belge |
| `chore/uv-migration` | Araç, paket veya düzen değişikliği |

1. Güncel `main`'den bir branch aç.
2. Değişikliği yap ve commit et.
3. `uv run poe check` komutunu çalıştır.
4. Branch'i push'la ve pull request aç. İlgili issue varsa açıklamaya `Closes #<numara>` yaz.
5. Bir ekip arkadaşının onayından sonra merge et.

## Commit mesajları

Mesajlar [Conventional Commits](https://www.conventionalcommits.org/) biçimindedir. Mesajı soru cevapla yazmak için:

```bash
uv run poe commit
```

Örnek: `feat(rag): add scenario filter`

`uv run prek install` ile kurulan hook, bu biçime uymayan mesajları reddeder.

## Pull request açmadan önce

```bash
uv run poe check
```

Bu komut sırayla ruff ile kodu düzeltir ve biçimlendirir, ty ile tipleri kontrol eder ve testleri çalıştırır. Ruff dosya değiştirdiyse bu değişiklikleri de commit et.

## Paket ekleme

| Komut | Ne zaman |
|---|---|
| `uv add <paket>` | Paketi her bileşen kullanıyorsa |
| `uv add --optional rag <paket>` | Paketi yalnızca bir bileşen kullanıyorsa |
| `uv add --group dev <paket>` | Paket yalnızca geliştirme içinse |

`uv add` hem `pyproject.toml` hem `uv.lock` dosyasını değiştirir. İkisini aynı commit'e koy. `uv.lock` dosyasını elle düzenleme.

## Notebook'lar

Bir pull request aşağıdaki kodlardan birini değiştiriyorsa ilgili notebook'u da günceller. Notebook'u **Restart Kernel and Run All** ile baştan çalıştır ve çıktılarıyla commit et.

| Kod | Notebook |
|---|---|
| `data/scripts/` (aşağıdaki iki dosya dışında) | `notebooks/afad_rag.ipynb` |
| `data/scripts/generate_mock_kt_dataset.py` | `notebooks/mastery_tracker.ipynb` |
| `data/scripts/ingest_real_scenarios.py` | Hiçbiri, bu kod notebook'larda yok |
| `components/scoring_engine/` | `notebooks/scoring_engine.ipynb` ve `notebooks/mastery_tracker.ipynb` |
| `components/mastery_tracker/` | `notebooks/mastery_tracker.ipynb` |

Notebook'lar kendi kodumuzu import etmez, `.py` dosyalarındaki kodun aynısını içerir. Mastery tracker notebook'unda puanlama kodunun da bir kopyası bulunur.

## Kim neyi inceler

| Bölüm | İnceleyen |
|---|---|
| `demo/`, `unity-sim/`, `slr/` ve aşağıda adı geçmeyen `components/` modülleri | @borki28 |
| `components/scoring_engine/`, `components/mastery_tracker/` | @Kivancakay |
| `data/` | @calisird-netizen |

Kimse kendi pull request'ini onaylamaz. Bölümün sorumlusu değişikliği yapan kişiyse diğer iki kişiden biri inceler. Birden fazla bölüme dokunan bir pull request'i her bölümün sorumlusu inceler.
