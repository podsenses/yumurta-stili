# Instagram günlük paylaşım (kafkacayevi)

- Videoları `kuyruk/` içine sıra numarasıyla koy: `001_nokta.mp4`, `002_dertli-nokta.mp4` ...
- Her video bir PAKET: `NNN_ad.mp4` + `NNN_ad.txt` (açıklama + 3-5 hashtag) + `NNN_ad.jpg` (kapak). Paket eksikse o gün paylaşılmaz, GitHub e-posta atar.
- Paketi tek komutla hazırla: `python3 tools/instagram_paket.py <paket.md> <video.mp4> <kapak.png> NNN_ad`
- Her gün 21:00'de (İstanbul) en küçük numaralı video Reels olarak paylaşılır, `paylasildi/` klasörüne taşınır.
- Saat: GitHub zamanlanmış işleri saatlerce geciktirdiği için iş her saat kurulur; 06:00-21:00 arasında başlayan ilk işler 21:00'i bekler ve paylaşır. 21:25'ten sonra otomatik paylaşım başlamaz (21:30 sınırı), video ertesi güne kalır. Saatler `tools/paylasim_saati.py` içinde.
- Günde bir paylaşım: gün, paylaşımdan hemen önce `son_gun.txt`'ye yazılır. Paylaşım yarıda kalırsa kendiliğinden yinelenmez; hesabı kontrol edip elle başlat (deneme=0). Elle paylaşım da günün paylaşımı sayılır.
- Kuyruk boşsa iş hata verir ve GitHub sana e-posta atar; o gün paylaşım olmaz.
- Elle deneme: GitHub > Actions > "Instagram günlük paylaşım" > Run workflow (deneme=1 göndermez, 0 hemen paylaşır, bekle 21:00'de paylaşır).
- Gerekli sırlar (Settings > Secrets > Actions): `IG_TOKEN` (zorunlu), `IG_USER_ID` (isteğe bağlı).
- Aynı paket YouTube Shorts'a da yüklenir (tools/youtube_paylas.py, youtube/token.enc varsa). Sırlar: `YT_CLIENT_ID`, `YT_CLIENT_SECRET`. Yüklenenler `youtube/paylasildi.txt`.
- Yalnız resmî Instagram Graph API kullanılır; gayriresmî giriş yok.
