# Saklamak (Kafka Çay Evi Notları)

Gömleğindeki çay lekesini bütün gün saklayan adam ve Cornell tişört deneyi. Kilit kelime SAKLAMAK. Ses: Gemini TTS "Algieba", kayıt repoya girmez.

Giriş hızlı başlar, "Kim gördü?"ye kadar yavaşlar: `kaynak/hizli_giris.py`, `ayar.json` `durak_grup`, `tempo.py`.
Kapak durağan, kanca yalnız kapakta. Son sözden sonra takip daveti ve yorum sorusu (`kapanis`), en sonda kapak.
Bütün çizim `kaynak/render.py` içinde (`_AD` sahne sırası; `leke`, `dosya`, `koltuk`, `disari`/`icerden` asansör, `tisort`, `oda`, `kafalar`, `pabuc`, `lobi`).

Üretim (`kaynak/` içinde): hizli_giris.py, zamanla.py, music.py <süre>, mix.py, `python video.py ../out/saklamak.mp4`. Kontrol: `python kolaj.py <cikti.jpg>`.
Piyano: Salamander Grand Piano, Alexander Holm, CC BY 3.0.
