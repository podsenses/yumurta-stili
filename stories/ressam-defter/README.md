# Ressam (defter açılışlı)

Sabit açılış + ilk Ressam klibi (`ressam-klasik`'in kopyası; eski hikâye değişmedi).

| Süre | Ne olur | Nerede |
|---|---|---|
| 0–1,7 sn | masada kapalı günlük, kapak açılır | `kaynak/acilis.py` |
| 1,7–4,2 | tarihin altına yazı ve küçük karikatür, kalem sesi | `kaynak/acilis.py`, `kaynak/ses_acilis.py` |
| 4,2–6,4 | karikatüre yavaş dalış; karikatür mavi eskiz atölyeye, eskiz renge dönüşür | `kaynak/acilis.py` |
| 6,4–11,1 | canlı yayın kameraları (KAM 1–4): pencere, kitaplık, palet-fırça, tuval; her plan eskizden renge | `acilis.json` planlar |
| 11,1–13,6 | ressam kameraya bakar, yaklaşır, işaret parmağıyla camına iki kez tıklatır | `cizgi.js` (`acilisPoz`) |
| 13,6–15 | geniş plan: tabureye yürür ve oturur | `cizgi.js` |
| 15– | ilk Ressam klibi (palet ve fırça büyütüldü, eller ve belirgin mimik) | `kaynak/render.py` + `cizgi.js` |

Zamanlar `acilis.json`'da (PRE = açılış süresi), Python ve JS ortak okur.
Karakter görünümü: `node cizgi.mjs ressam-defter --q=karakter=limon` (veya `patates`; varsayılan çizgi). Yeni görünüm: `engine/src/iskelet.js` içinde `GOVDE`'ye bir satır.

Üretim (kaynak/ içinde; fontlar `fonts/Nunito.ttf`, `fonts/Caveat.ttf`):
1. `python3 acilis.py ../arka` (açılış kareleri 0..PRE*24-1)
2. `REC=1 KARAKTERSIZ=1 OFS=360 KARELER=../arka python3 render.py` (hikâye kareleri, açılıştan sonra)
3. `python3 ses_acilis.py acilis_efekt.wav`, eski miks 15000 ms geciktirilip eklenir → `../audio/mix.wav`
4. `cd ../../../engine && node cizgi.mjs ressam-defter [--q=karakter=limon --name=ressam-defter-limon]`
