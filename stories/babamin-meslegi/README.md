# Babamın Mesleği (Kafka Çay Evi Notları)

Eski Fıtrat'ın yeniden yazımı. Kilit kelime YORULMAK. Ses: Gemini TTS "Algieba", kayıt repoya girmez.

Tek masa: baba (bilgisayar) ve kızı (ödev). Babanın son satıra yazdığı kelime gösterilmez, eli kapatır.
Son sözden sonra seslendirmesiz "Kafka Çayevi Gazetesi" açılır (`gazete` fonksiyonu, `MANSET`) ve izleyeni açıklamaya yönlendirir.
Bütün çizim `kaynak/render.py` içinde (`SC` sahne sırası, `mutfak`, `kagit`, `fig`).

Üretim: `python tools/cizgi_uret.py babamin-meslegi --adim ses`, sonra `kaynak/` içinde `python video.py ../out/babamin-meslegi.mp4`.
`voice/words.json` elle düzeltildi; `hizala` adımını yeniden çalıştırma.
Piyano: Salamander Grand Piano, Alexander Holm, CC BY 3.0.
