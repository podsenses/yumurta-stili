# İki Kat Arası (Kafka Çay Evi Notları)

Kilit kelime İSTEMEK; zamansız hikâye Avianca 52 (New York, 1990). Ses: Gemini TTS "Algieba", kayıt repoya girmez.

Eşlenen kareler: "hallettim sayılır" ↔ "herhalde", telefon ↔ telsiz, iki kat arası ↔ havada tur.
Uçağın düşüşü çizilmez: radardaki nokta söner, müzik susar. Merdiven ışığı sönünce müzik yine susar, son sözden sonra ışık yanar.
Bütün çizim `kaynak/render.py` içinde (`SC` sahne sırası, `fig` karakter, `merdiven`, `dolap`, `tutus`).

Üretim: `python tools/cizgi_uret.py iki-kat-arasi --adim ses`, sonra `kaynak/` içinde `python video.py ../out/iki-kat-arasi.mp4`.
Piyano: Salamander Grand Piano, Alexander Holm, CC BY 3.0.
`voice/words.json` grup_hizala ile hizalanıp dökümle denetlendi; `hizala` adımını yeniden çalıştırma. Giriş normal tempoda.
