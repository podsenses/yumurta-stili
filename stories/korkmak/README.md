# Korkmak (Kafka Çay Evi Notları)

Sınav kaygısı kıssası. Kilit kelime KORKMAK. Ses: Gemini TTS "Algieba", kayıt repoya girmez.

Giriş hızlı ve gergin başlar, araba okulun önünde durana kadar kademeli yavaşlar: `kaynak/hizli_giris.py` (ses), `ayar.json` `durak_grup` (boşluklar), `tempo.py` (kalp atışı ve müziğin ortak nabzı, 132'den 60'a).
Son sözden sonra gazete (`gazete`), ardından takip daveti ve yorum sorusu (`kapanis`: `DAVET`, `SORU`), en sonda kapak.
Bütün çizim `kaynak/render.py` içinde (`SC` sahne sırası, `kabin`, `bust`).

Üretim: `python tools/cizgi_uret.py korkmak --adim ses`, sonra `kaynak/` içinde `python video.py ../out/korkmak.mp4`. Kontrol: `python kolaj.py <cikti.jpg>`.
`voice/words.json` hazır; `hizala` adımını yeniden çalıştırma.
Piyano: Salamander Grand Piano, Alexander Holm, CC BY 3.0.
