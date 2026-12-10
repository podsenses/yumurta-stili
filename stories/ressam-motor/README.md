# Şablon: hikâye metni + ses kaydı → çizgi animasyon

Bu klasör doğrudan kullanılmaz. Yeni bir hikâye şöyle başlatılır:

```bash
python tools/cizgi_uret.py <ad> --ses kayit.mp3 --metin metin.txt
```

Komut bu klasörü `stories/<ad>` olarak kopyalar ve baştan sona üretir.

Klasördeki dosyalar:
- `kaynak/render.py`: kağıt, yer çizgisi, altyazı ve sahneler (`scene_*`, `SAHNELER`). Gruplar `voice/metin.txt` dosyasından okunur.
- `kaynak/zamanla.py`: kayıttaki grupları zaman çizelgesine yerleştirir. Sahne süreleri isteğe bağlı olarak `kaynak/ayar.json` içine `{"minsahne": [...]}` diye yazılır.
- `kaynak/music.py`, `kaynak/mix.py`: piyano (Salamander, CC BY 3.0) ve ducking ile miks.
- `cizgi.js`: eklemli karakter katmanı. Duygular metindeki `[duygu]` etiketlerinden gelir.

Ayrıntı için: `CIZGI_ANIMASYON.md`.
