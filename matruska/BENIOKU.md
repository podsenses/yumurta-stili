# Matruşka günlük paylaşım (@matruskaloji)

- Her gün 20:30'da (İstanbul) `kuyruk/` içindeki en küçük numaralı video Reels olarak paylaşılır, `paylasildi/` klasörüne taşınır. 21:00'den sonra otomatik paylaşım başlamaz, video ertesi güne kalır.
- Paket: `NNN_ad.mp4` + `NNN_ad.txt` (açıklama, 3-5 hashtag) + `NNN_ad.jpg` (kapak). Eksikse ya da kuyruk boşsa o gün paylaşım olmaz, GitHub e-posta atar.
- Kuyruğa yalnız Mehmet'in onayladığı video konur.
- Sır: `IG_TOKEN_MATRUSKA` (kafkacayevi'nin `IG_TOKEN`'ından ayrı, yaklaşık 60 günde bir yenilenir). Token başka bir hesaba aitse iş paylaşmadan durur.
- Elle: GitHub > Actions > "Matruşka günlük paylaşım" > Run workflow. deneme: sıradakini gösterir, kontrol: token'ı dener, paylas: hemen paylaşır ve günün paylaşımı sayılır.
- Saat ve paylaşım araçları kafkacayevi ile ortaktır (`tools/`), ayarları `.github/workflows/matruska.yml` içindedir.
