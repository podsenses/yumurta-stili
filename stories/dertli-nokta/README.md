# Dertli Nokta (2026-12-09): metinsiz, müziksiz (arabesk müziği Mehmet koyar)

Var olmak için dünyaya gelen nokta maddesel olarak var olamaz (yağmur içinden geçer, gölgesi düşmez, terazi kıpırdamaz),
sanal var olmaya çalışır (telefon: beğeni 0, "yazıyor..." balonunda öbür iki nokta söner), dağlara gider (yankı boş döner),
denize gider (dalga ıslatamaz, ay yolunda yansıma olur), gökte yıldız olur; defterde "geldi..." cümlesinin tek noktası kalır.
Açılış ve 3B giriş Nokta bölümünden aynen (kaynak/nokta.py, acilis/; plan.json: rol, afis, tarih). Titreme yok.

```bash
cd stories/dertli-nokta/kaynak && python3 dertli.py ../arka          # 2009 kare (~1 dk, 4 çekirdek)
python3 dertli.py /tmp/x still 12.5 36.5                              # hikâye içi saniyeden tek kareler
cd .. && ffmpeg -framerate 24 -i arka/%05d.jpg -f lavfi -i anullsrc=r=48000:cl=stereo -shortest \
  -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -movflags +faststart out/dertli-nokta.mp4   # sessiz ses izi
```
Fontlar kaynak/fonts/ (Nunito, Caveat; google/fonts, repoya girmez). Sahne süreleri dertli.py başındaki B listesi.
