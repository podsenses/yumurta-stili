# Çıkmayan Mont (Kafka Çay Evi Notları)

Kilit kelime BAKMAK; zamansız hikâye Michelangelo'nun çizmesi. Ses: Gemini TTS "Algieba", kayıt repoya girmez.

İlk 4 grup hızlı (`kaynak/hizli_giris.py`, `ayar.json` `durak_grup`); "oturacağım" deyince müzik kesilir.
`voice/words.json` grup_hizala ile hizalanıp dökümle denetlendi; `hizala` adımını yeniden çalıştırma.
Figürler dahil bütün çizim `kaynak/render.py` içinde (`SC` sahne sırası, `fig` karakter).

Üretim: `python tools/cizgi_uret.py cikmayan-mont --adim ses`, sonra `kaynak/` içinde `python video.py ../out/cikmayan-mont.mp4` (yaklaşık 1 dk).
Piyano: Salamander Grand Piano, Alexander Holm, CC BY 3.0.
