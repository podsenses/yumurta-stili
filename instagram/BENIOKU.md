# Instagram günlük paylaşım (kafkacayevi)

- Videoları `kuyruk/` içine sıra numarasıyla koy: `001_nokta.mp4`, `002_dertli-nokta.mp4` ...
- Açıklama için aynı adlı `.txt` (`001_nokta.txt`); yoksa `aciklama_sablon.txt` kullanılır.
- Her gün 21:00'de (İstanbul) en küçük numaralı video Reels olarak paylaşılır, `paylasildi/` klasörüne taşınır.
- Kuyruk boşsa iş hata verir ve GitHub sana e-posta atar; o gün paylaşım olmaz.
- Elle deneme: GitHub > Actions > "Instagram günlük paylaşım" > Run workflow (deneme=1 göndermez).
- Gerekli sırlar (Settings > Secrets > Actions): `IG_TOKEN` (zorunlu), `IG_USER_ID` (isteğe bağlı).
- Yalnız resmî Instagram Graph API kullanılır; gayriresmî giriş yok.
