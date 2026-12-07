# Çizgi animasyon motoru

**Eklemli çöp adam, kâğıt ve titrek kalem. Hikâye metni + ses kaydı → dikey (1080×1920) çizgi animasyon.**

Onaylanan videolar: **Ressam** (`stories/ressam-klasik`), **Hükümdar** (`stories/hukumdar`), **Fıtrat** (`stories/fitrat`).
Tekniğin tamamı: [`CIZGI_ANIMASYON.md`](CIZGI_ANIMASYON.md).

## Tek komut

```
python tools/cizgi_uret.py <ad> --ses kayit.mp3 --metin metin.txt
```

Şablondan (`stories/_sablon`) hikâyeyi kurar, metni kayda hizalar, müziği ve miksi yapar, sahne arka planlarını (PIL) çizer, karakter katmanını tarayıcıda kare kare yakalar: `stories/<ad>/out/<ad>.mp4`.

## İçindekiler

| Yol | Ne |
|---|---|
| `engine/src/iskelet.js` | eklemli çöp adam: kemikler, ileri kinematik, kol IK, titreyen kalem, yüz |
| `engine/src/hareket.js` | nefes, gecikmeli takip, iki kemikli IK, yürüme |
| `engine/src/duygu.js` | yüz parametreleri, 8 hazır duygu, metin etiketinden duygu anahtarı |
| `engine/src/kagit.js`, `engine/src/sekans.js` | kâğıt dokusu; Theatre.js anahtar kareleri |
| `engine/iskelet.html` | kaydırıcılı poz / duygu / takip ayar sayfası (`node engine/serve.mjs`) |
| `engine/cizgi.html`, `engine/cizgi.mjs` | hikâyeyi kare kare çizip yakalar, ffmpeg ile mp4 yapar |
| `tools/` | `cizgi_uret.py` (tek komut), `hizala.py` (Whisper'sız hizalama), `ses_ozellik.py` (ses zarfı, vurgu), `kelime_saat.py` (isteğe bağlı Whisper) |
| `stories/` | `_sablon`, onaylı hikâyeler ve motorun geliştirme adımları (`iskelet-deneme`, `iskelet-dogal`, `duygular`, `ressam-ses`, `ressam-ses2`, `ressam-yasar`) |

## Kurulum

`cd engine && npm install`, `pip install -r requirements.txt`, ffmpeg. Tarayıcı: Playwright Chromium, yoksa `CHROME_PATH` ile Chrome.
