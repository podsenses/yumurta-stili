# Üç gerçek bakış noktası (arka planlar, PIL). Çalıştırma: cd stories/ressam-defter/kaynak && python3 ../../kamera-deneme/acilar.py ../../kamera-deneme/arka
# 1 pencere: pencerenin dışından içeri bakış. Ters açı: tuvalin ARKASI, tabure öbür yanda, karşı duvar (kapı); güneş içeri vurur, daha aydınlık.
# 2 arka: ressamın arkasından tuvale bakış: tuvalin önü büyük, sol duvarda pencere, sağ önde palet sehpası, önde tabure.
# 3 normal: hikâyenin kendi açısı (render.py ilk kare).
import os, sys, math, numpy as np
os.environ.setdefault('REC', '1'); os.environ.setdefault('KARAKTERSIZ', '1'); sys.path.insert(0, '.')
import acilis as A
from PIL import Image, ImageDraw, ImageFilter
A.init(); W, H = 1080, 1920; INK, BLUE, GOLD = A.INK, A.BLUE, A.GOLD
RED, GREEN, WOOD, TAN = (176, 64, 52), (70, 140, 90), (150, 104, 60), (214, 186, 140)
out = sys.argv[1]; os.makedirs(out, exist_ok=True)

def kat(im, renk, alfa, poly=None, blur=0):
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).polygon(poly, fill=int(255 * alfa)) if poly else m.paste(int(255 * alfa), (0, 0, W, H))
    if blur: m = m.filter(ImageFilter.GaussianBlur(blur))
    return Image.composite(Image.new('RGB', (W, H), renk), im, m)

def palet(k, cx, cy, s=1.0, firca=True):
    P = [(-90, 20), (-82, -8), (-50, -26), (0, -30), (44, -20), (60, 0), (48, 22), (8, 30), (-52, 30)]
    k.poly([(cx + x * s, cy + y * s) for x, y in P], fill=TAN, outline=INK, w=5)
    k.circle((cx - 62 * s, cy + 8 * s), 9 * s, fill=(239, 231, 215), outline=INK, w=3)
    for i, c in enumerate([BLUE, RED, GOLD, GREEN]): k.circle((cx - 30 * s + i * 20 * s, cy - 10 * s + (i % 2) * 8 * s), 8 * s, fill=c, outline=None)
    if firca: k.line([(cx - 40 * s, cy + 18 * s), (cx + 70 * s, cy - 34 * s)], 7 * s, WOOD); k.circle((cx + 76 * s, cy - 37 * s), 7 * s, fill=BLUE, outline=None)

# ---------- 1 pencere ----------
im = Image.fromarray(np.clip(np.asarray(A.R.PAPERS[1].convert('RGB'), float) * 1.06 + 6, 0, 255).astype(np.uint8))
d = ImageDraw.Draw(im); k = A.Kalem(d, 11); Z = 1320
k.line([(0, Z), (W, Z)], 7)
k.poly([(560, 700), (820, 700), (820, Z), (560, Z)], fill=(196, 150, 104), outline=INK, w=7)          # karşı duvarda kapı
k.poly([(590, 740), (790, 740), (790, 980), (590, 980)], outline=INK, w=4); k.circle((800, 1030), 11, fill=GOLD, outline=INK, w=3)
k.line([(880, 720), (960, 720)], 7); k.poly([(900, 724), (930, 724), (960, 960), (940, 966), (915, 800), (890, 966), (870, 960)], fill=RED, outline=INK, w=4)
k.line([(70, 840), (300, 840)], 8, WOOD)                                                              # raf, kitaplar
for i, c in enumerate([BLUE, RED, GOLD, GREEN, (120, 84, 52), BLUE]): k.poly([(80 + i * 34, 838), (108 + i * 34, 838), (108 + i * 34, 740 + (i % 3) * 12), (80 + i * 34, 740 + (i % 3) * 12)], fill=c, outline=INK, w=3)
# tuvalin arkası (şasi + çapraz takviye), şövalenin direği önde
k.line([(250, Z), (390, 600)], 8); k.line([(530, Z), (390, 600)], 8); k.line([(390, 600), (400, Z)], 6, (110, 100, 92))
k.poly([(220, 660), (560, 660), (560, 1090), (220, 1090)], fill=(226, 214, 188), outline=INK, w=7)
for q in ([(220, 660), (560, 660), (560, 690), (220, 690)], [(220, 1060), (560, 1060), (560, 1090), (220, 1090)], [(220, 660), (250, 660), (250, 1090), (220, 1090)], [(530, 660), (560, 660), (560, 1090), (530, 1090)]):
    k.poly(q, fill=(190, 146, 98), outline=INK, w=3)
k.line([(250, 875), (530, 875)], 14, (176, 132, 86)); k.line([(390, 690), (390, 1060)], 14, (176, 132, 86))
k.line([(230, 1100), (550, 1100)], 9)
d.text((420, 940), "1/1", font=A.FCK, fill=(140, 120, 100))
# palet sehpası (aradaki), tabure (sağda)
k.line([(600, 1220), (712, 1220)], 8); k.line([(612, 1220), (606, Z)], 6); k.line([(700, 1220), (706, Z)], 6); palet(k, 656, 1198, .8)
k.line([(724, 1142), (840, 1142)], 9); k.line([(740, 1142), (724, Z)], 7); k.line([(824, 1142), (840, Z)], 7)
# güneş: içeri vuran ışık, yerde pencere gölgeli ışık lekesi
im = kat(im, (255, 238, 190), .28, [(0, 0), (420, 0), (1080, 1180), (1080, 1600), (700, 1920), (0, 1920)], 60)
lk = [(140, 1340), (760, 1340), (980, 1720), (40, 1720)]
im = kat(im, (255, 236, 176), .45, lk, 8)
d = ImageDraw.Draw(im); k = A.Kalem(d, 12)
im = kat(im, (200, 170, 120), .25, [(440, 1340), (470, 1340), (520, 1720), (490, 1720)], 3)
im = kat(im, (200, 170, 120), .25, [(110, 1520), (870, 1520), (880, 1540), (100, 1540)], 3)
# ön planda pencere çerçevesi (kameranın önünde): kalın kasa, kayıt, perde
d = ImageDraw.Draw(im); k = A.Kalem(d, 13)
for q in ([(0, 0), (W, 0), (W, 70), (0, 70)], [(0, 1850), (W, 1850), (W, H), (0, H)], [(0, 0), (60, 0), (60, H), (0, H)], [(W - 60, 0), (W, 0), (W, H), (W - 60, H)], [(0, 300), (W, 300), (W, 330), (0, 330)]):
    k.poly(q, fill=(236, 232, 222), outline=INK, w=6, jit=.5)
k.poly([(W - 60, 70), (W - 200, 70), (W - 170, 900), (W - 230, 1850), (W - 60, 1850)], fill=(222, 120, 110), outline=INK, w=5)   # perde
im.save(f'{out}/pencere.jpg', quality=93)

# ---------- 2 ressamın arkası ----------
im = A.R.PAPERS[2].copy().convert('RGB'); d = ImageDraw.Draw(im); k = A.Kalem(d, 21); Z2 = 1180
k.line([(0, Z2), (W, Z2)], 7)
k.poly([(20, 330), (210, 380), (210, 800), (20, 860)], fill=(210, 224, 233), outline=INK, w=7)              # sol duvarda pencere (perspektif)
k.line([(115, 355), (115, 830)], 6); k.line([(20, 600), (210, 590)], 6)
im = kat(im, (255, 238, 190), .22, [(210, 380), (210, 800), (700, 1700), (1080, 1700), (1080, 1400)], 50)
d = ImageDraw.Draw(im); k = A.Kalem(d, 22)
k.poly([(840, 420), (1000, 420), (1000, 560), (840, 560)], fill=GOLD, outline=INK, w=5)                     # karşı duvarda tablolar
k.poly([(856, 436), (984, 436), (984, 544), (856, 544)], fill=(170, 200, 222), outline=None); k.circle((950, 470), 14, fill=A.R.SUN, outline=None)
k.poly([(860, 600), (980, 600), (980, 720), (860, 720)], fill=WOOD, outline=INK, w=5); k.circle((920, 650), 22, fill=(214, 170, 130), outline=INK, w=3)
k.line([(380, Z2 + 60), (560, 330)], 9); k.line([(740, Z2 + 60), (560, 330)], 9)                               # şövale ve tuvalin önü (büyük, boş)
k.poly([(330, 420), (790, 420), (790, 1040), (330, 1040)], fill=(251, 248, 241), outline=INK, w=8)
k.line([(320, 1052), (800, 1052)], 10)
k.line([(560, 1040), (566, Z2 + 40)], 7, (110, 100, 92))
k.line([(760, 1380), (1000, 1380)], 9); k.line([(780, 1380), (760, 1760)], 7); k.line([(980, 1380), (1000, 1760)], 7)   # sağ önde palet sehpası
palet(k, 880, 1350, 1.3)
k.poly([(390, 1560), (650, 1560), (640, 1600), (400, 1600)], fill=(130, 96, 60), outline=INK, w=7)          # önde tabure
k.line([(410, 1600), (380, 1920)], 9); k.line([(630, 1600), (660, 1920)], 9); k.line([(520, 1600), (520, 1920)], 7)
im.save(f'{out}/arka.jpg', quality=93)

# ---------- 3 normal ----------
A.PANEL[0].save(f'{out}/normal.jpg', quality=93)
