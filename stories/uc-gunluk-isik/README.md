# Üç Günlük Işık (Kafka Çay Evi Notları)

Kaynak: Psikolog Tülay Kök, "Kişisel Gelişim Hakkında Ne Düşünüyorum?" (paylaşım açıklamasına yazılmaz). Kilit kelime DÖNMEK; zamansız hikâye Buda'nın Yaşodhara'nın odasına gidişi. Ses: Gemini TTS "Algieba", kayıt repoya girmez.

**Kurgu testi:** ilk 5 grup hızlı (`kaynak/hizli_giris.py` sesi 1,20→1,04 hızlandırır; `ayar.json` `durak_grup` boşlukları kısaltır; sahneler sert kesilir). Telefon ters dönünce müzik ve efekt durur, sonra normal tempo.
`voice/words.json` tools/grup_hizala mantığıyla hizalanıp dökümle denetlendi; `hizala` adımını yeniden çalıştırma.

Sahne sırası: `kaynak/render.py` → `SC`. Karakterli sahneler (`cizgi.js`): ates, gece, donus, oda, golge. Efektler: `kaynak/efekt.py` (sentez).

Üretim: `python tools/cizgi_uret.py uc-gunluk-isik --adim ses,arka,video`
Piyano: Salamander Grand Piano, Alexander Holm, CC BY 3.0.
