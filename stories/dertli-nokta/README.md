# Dertli Nokta (2026-12-09): metinsiz, müziksiz (arabesk müziği Mehmet koyar)

Var olmak için dünyaya gelen nokta maddesel olarak var olamaz (yağmur içinden geçer, gölgesi düşmez, terazi kıpırdamaz),
sanal var olmaya çalışır (telefon: beğeni 0, "yazıyor..." balonunda öbür iki nokta söner), dağlara gider (yankı boş döner),
denize gider (dalga ıslatamaz; v2: çayın yanındaki sigaranın közüne girer, bir nefesle dumana karışıp denizin üstünde süzülür), gökte yıldız olur; defterde "geldi..." cümlesinin tek noktası kalır.
Açılış ve 3B giriş Nokta bölümünden aynen (kaynak/nokta.py, acilis/; plan.json: rol, afis, tarih). Titreme yok.

```bash
cd stories/dertli-nokta/kaynak && python3 dertli.py ../arka          # 2009 kare (~1 dk, 4 çekirdek)
python3 dertli.py /tmp/x still 12.5 36.5                              # hikâye içi saniyeden tek kareler
cd .. && ffmpeg -framerate 24 -i arka/%05d.jpg -f lavfi -i anullsrc=r=48000:cl=stereo -shortest \
  -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -movflags +faststart out/dertli-nokta.mp4   # sessiz ses izi
```
Fontlar kaynak/fonts/ (Nunito, Caveat; google/fonts, repoya girmez). Sahne süreleri dertli.py başındaki B listesi.

Keman müziği (2026-12-09, Mehmet: Farid Farjad havası; onun eseri/kaydı yok, özgün beste): `kaynak/keman.py` → `audio/keman.wav`.
Hicaz (Re), solo keman portamentolu + yaylı grubu + arp; sahnelere oturur. Örnekler VSCO-2-CE (CC0):
`git clone --depth 1 --filter=blob:none --sparse https://github.com/sgossner/VSCO-2-CE ~/vsco && cd ~/vsco && git sparse-checkout set "Strings/Solo Violin/Arco Vib" "Strings/Cello Section/susvib" "Strings/Viola Section/susvib" "Strings/Violin Section/susVib" "Strings/Harp"`
Dikkat: VSCO yaylı GRUP örneklerinin dosya adı gerçek sesinden bir oktav pes (C2 adlı dosya C3 çalar); keman.py +12 düzeltir.
`ffmpeg -i out/dertli-nokta.mp4 -i audio/keman.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest out/dertli-nokta-keman.mp4`
Defter kapağında bölüm adı: plan.json "bolum" (yoksa rol başlık harfli). Kapak 1,0 sn'ye kadar kapalı kalır (acilis.json kapak [1.0, 2.8]).
