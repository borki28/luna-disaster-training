# LUNA Unity 5 m² Afet Simülasyonu (Öğrenci 1 & 2)

VR gözlüğü gerektirmeden **WASD + Fare** (walk-mode) ile gezilebilen, **5 m² (`2.24m × 2.24m × 2.6m`)** tek odalı **Deprem** ve **Yangın** simülasyonu ve JSON telemetri toplayıcı.

## Kurulum & Çalıştırma (1 Dakikada Demo)
1. **Unity Hub** üzerinden `unity-sim/` klasörünü proje olarak ekleyin ve açın (Unity 2022.3 LTS veya Unity 6).
2. Üst menüden **`LUNA > Generate 5m2 Disaster Room Scene`** seçeneğine tıklayın.
   - Otomatik olarak 5 m² oda, pencere, sağlam masa, sigorta kutusu, afet çantası, yangın alarmı, yangın söndürücü, çıkış kapısı ve WASD oyuncu sahnesi (`Assets/Scenes/LunaDisasterRoom.unity`) oluşturulur.
3. **Play** tuşuna basın.

## Kontroller
| Tuş | İşlev |
|---|---|
| `W A S D` | Oda içinde yürüme (walk-mode) |
| `Fare` | Bakış yönü (`Esc` ile imleci serbest bırak) |
| `C` veya `Left Ctrl` | Çömelme (*Depremde Çök-Kapan-Tutun*, *Yangında duman altı hareket*) |
| `E` | Yakındaki nesneyle etkileşim (Masa, Alarm, Söndürücü, Çıkış Kapısı vb.) |
| `1` / `2` | **Deprem** / **Yangın** senaryosunu başlat |
| `F9` | Telemetri JSON dosyasını manuel dışa aktar (çıkış kapısında otomatik aktarılır) |

## Telemetri Çıktısı
Kayıtlar `Application.persistentDataPath/telemetry/<session_id>.json` konumuna kaydedilir ve `data/schemas/telemetry_session.schema.json` şemasıyla birebir uyumludur. Bu JSON dosyası doğrudan `components/scoring-engine/` içine beslenebilir.
