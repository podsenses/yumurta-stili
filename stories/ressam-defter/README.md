# Ressam (defter açılışlı)

Sabit açılış + ilk Ressam klibi (`ressam-klasik`'in kopyası; eski hikâye değişmedi).

| Süre | Ne olur | Nerede |
|---|---|---|
| 0–2,6 sn | masada bordo "Çay evi notları" defteri, kapak yavaşça ve sessiz açılır | `kaynak/acilis.py` |
| 2,9–7,4 | tarihin altına yavaş yazı ve küçük karikatür, belirgin kalem sesi | `kaynak/acilis.py`, `kaynak/ses_acilis.py` |
| 7,4–8,3 | karikatüre dalış, canlı yayına kesme | `kaynak/acilis.py` |
| 8,3–12,9 | KAM 1 kulis: oyuncu gerinir, boynunu çevirir, bereyi takar; kamerayı fark edip camına tıklatır | `cizgi.js` (`kulisPoz`) |
| 12,9–17 | KAM 2–4 atölyeyi izleyiciye gösterir: duvardaki tablolar ve fırça rafı (kaydırma), palet ve fırça (eğik yakın), tuval ve yaslanmış tuvaller (alçak, eğik); ışık dimmer gibi açılır | `acilis.json` planlar (`aci` = eğim) |
| 17–19 | KAM 1 atölye: rolündeki ressam girer ve doğrudan taburesine oturur | `cizgi.js` (`girisPoz`) |
| 19– | ilk Ressam klibi (normal açı) | `kaynak/render.py` + `cizgi.js` |

Zamanlar `acilis.json`'da (PRE = açılış süresi), Python ve JS ortak okur.
Karakter görünümü: `node cizgi.mjs ressam-defter --q=karakter=limon` (veya `patates`; varsayılan çizgi). Yeni görünüm: `engine/src/iskelet.js` içinde `GOVDE`'ye bir satır.

Üretim (kaynak/ içinde; fontlar `fonts/Nunito.ttf`, `fonts/Caveat.ttf`):
1. `python3 acilis.py ../arka` (açılış kareleri 0..PRE*24-1)
2. `REC=1 KARAKTERSIZ=1 OFS=456 KARELER=../arka python3 render.py` (hikâye kareleri, açılıştan sonra)
3. `python3 ses_acilis.py acilis_efekt.wav`, eski miks 19000 ms geciktirilip eklenir → `../audio/mix.wav`
4. `cd ../../../engine && node cizgi.mjs ressam-defter [--q=karakter=limon --name=ressam-defter-limon]`
