# Hükümdar (tepki ve tavır üzerine)

Mehmet'in metni ve kendi kaydı (VoiceStudio), Ressam hattıyla (`CIZGI_ANIMASYON.md`).
Üç eklemli karakter: hükümdar (taç), şövalye (miğfer, kılıç), bilge (sakal, asa). Ağızlar kapalı, ses iç ses.

| Grup | Sahne | Ne oluyor |
|---|---|---|
| 1 | salon | şövalye hakaret eder (öfke balonları), hükümdar tahttan kalkıp her bağırışta kılıca biraz daha uzanır |
| 2 | salon | eli kılıcın ucuna değer, mavi parıltı, şaşkınlık |
| 3 | bilge | bilge taşta sakin oturur; şövalyenin balonları karşılık bulamaz, ona döner, karalama öfke onu boynuna kadar boğar |
| 4 | ev | başkasının ateşinden yanan dalı alır, ocağına atar, ısınır; ateş evi yakar, kül kalır |
| 5 | zincir | şövalye her çektiğinde hükümdar sarsılır (tepki); "tavır almak ise" ile durur |
| 6 | zincir | ayaklarını basar, zinciri koparır, tacını düzeltir; bilge başını eğer, güneş doğar |

Üretim: `python tools/cizgi_uret.py hukumdar --ses <kayit.mp3> --metin voice/metin.txt`
(hizalama eşiği 35 dB: `--esik 35`). Sahne süreleri `kaynak/ayar.json`.
Piyano: Salamander Grand Piano, Alexander Holm, CC BY 3.0.
