# Atamamak (Kafka Çay Evi Notları)

Adam kendi kendine konuşur, duvardaki gitar canlanıp çay koyar ve cevap verir. Anlatıcı yok. Kilit kelime ATAMAMAK. Sesler Gemini TTS: Algieba (adam), Algenib (gitar), Sulafat (karısı); kayıtlar repoya girmez.

`kaynak/gitar.py` gitar karakteri; `kurgu.py` diyaloğu satırlara böler, zaman çizelgesini ve ağız hareketini (`agiz.npy`) üretir; `render.py` sahneler, kanca `KANCA` satırında; `efekt.py` gitar akorları dahil efektler.

Üretim (`kaynak/` içinde): kurgu.py <diyalog.wav> <karisi.wav>, music.py <süre>, mix.py, `python video.py ../out/atamamak.mp4`. Kontrol: `python kolaj.py <cikti.jpg>`.
Piyano: Salamander Grand Piano, Alexander Holm, CC BY 3.0.
