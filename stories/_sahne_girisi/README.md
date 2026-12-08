# Nokta girişi (ortak): hikâyenin çizgi adamıyla

Nokta bölümündeki girişin aynısı (Mehmet 2026-12-08): "Kafka Çay Evi Notları" defteri → KAM 1 kulis (hikâyenin çizgi adamı
gerinir, kostümünü takar, kamerayı fark edip camına tıklatır) → 3B boş tiyatro sahnesi (KAM 2 kulis yanı: spota yürür, KAM 3 salon,
KAM 4 sahne + seyirci, ışık dimmer) → adama yakınlaşan odak geçişi (bulanık → net) → hikâyenin onaylı, elle kurulmuş videosu.
Titreme yok: çizgiler, kâğıt dokusu ve iskelet her karede aynı (KAYNAMA=1 / ?kaynama=1 eski "kaynayan çizgi").

Hikâye klasöründe: `plan.json` (rol, afis, karikatur: taht|masa|sovale|nokta, kostum: tac|bere|null, defter),
`acilis/acilis.json` + `acilis/kaynak/acilis.py` (stories/nokta'dan kopya), `out/<ad>.mp4`, `audio/mix.wav`.

```bash
python tools/sahne_girisi.py arka stories/<ad>        # giris/arka + giris.json + giris/audio/mix.wav (+ bu klasörün cizgi.js kopyası)
cd engine && node cizgi.mjs <ad>/giris                # giris/out/giris.mp4
python tools/sahne_girisi.py birlestir stories/<ad>   # out/<ad>-tam.mp4
```
Hükümdar ve Fıtrat (2026-12-08): hikâye sesi eski onaylı videodan alındı
(`ffmpeg -i <eski>.mp4 -vn -ac 2 -ar 44100 stories/<ad>/audio/mix.wav`), sahne zamanlaması (sahne.json) aynen.
Hikâye kareleri: `cd stories/<ad>/kaynak && REC=1 KARAKTERSIZ=1 KARELER=../arka python render.py && cd ../../../engine && node cizgi.mjs <ad>`.
