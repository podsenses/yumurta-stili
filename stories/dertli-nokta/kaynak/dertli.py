# "Dertli Nokta": var olmak için dünyaya gelen nokta maddesel olarak var olamaz, sanal var olmaya çalışır; dağlara, denizlere gider.
# Metin/altyazı yok, müzik yok (arabesk müziği Mehmet koyar). Karakter yalnız bir nokta; duygu yalnız hareketle.
# Açılış ve 3B sahne girişi Nokta bölümünden aynen (nokta.py: defter → KAM 1 kulis → 3B sahne → odak geçişi), sonra hikâye (Sahne Karası).
# Kullanım (kaynak/ içinde): python3 dertli.py ../arka              tüm kareler (jpg)
#                            python3 dertli.py ../arka still 30 45   yalnız bazı anlar (png)
# Video:  ffmpeg -framerate 24 -i ../arka/%05d.jpg -f lavfi -i anullsrc=r=48000:cl=stereo -shortest -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac ../out/dertli-nokta.mp4
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import nokta as N
A = N.A
W, H, FPS = N.W, N.H, N.FPS
clamp, seg, ease, lerp = N.clamp, N.seg, N.ease, N.lerp
KARA, TEBESIR, KEHRIBAR = N.KARA, N.TEBESIR, N.KEHRIBAR
S0 = N.S0                                       # 21.5 sn: açılış + 3B giriş + odak geçişi
# sahne sınırları (hikâye içi saniye)
B = [0, 4, 18, 30, 40, 52, 62.2]
DUR = S0 + B[-1]
GEC = .6                                        # sahneler arası çapraz geçiş
GY = 1300                                       # sokakta zemin
R0 = 16                                         # noktanın yarıçapı (odak geçişindeki ile aynı)

def mixc(c, a, z=KARA): a = clamp(a); return tuple(int(z[i] + (c[i] - z[i]) * a) for i in range(3))

def isilti(im, c, r, a, renk=KEHRIBAR):
    """noktanın çevresindeki yumuşak ışık (N.nokta ile aynı görünüm, yalnız yerel bölgede)"""
    if a <= 0: return
    s = int(r * 14); m = Image.new('L', (s, s), 0); h = s / 2
    ImageDraw.Draw(m).ellipse([h - r * 4, h - r * 4, h + r * 4, h + r * 4], fill=int(min(255, 110 * a)))
    m = m.filter(ImageFilter.GaussianBlur(r * 1.6)); im.paste(Image.new('RGB', (s, s), renk), (int(c[0] - h), int(c[1] - h)), m)

def nokta(im, c, r=R0, sx=1.0, sy=1.0, renk=TEBESIR, par=0.0, prenk=KEHRIBAR):
    isilti(im, c, r * (sx + sy) / 2, par, prenk)
    if r > .3: ImageDraw.Draw(im).ellipse([c[0] - r * sx, c[1] - r * sy, c[0] + r * sx, c[1] + r * sy], fill=renk)

def zemin_nokta(x, gy, r=R0, sx=1.0, sy=1.0):
    """zemine oturan noktanın merkezi (ezilince tabanı yerde kalır)"""
    return (x, gy - r * sy)

def sicra(p0, p1, u, h):
    return (lerp(p0[0], p1[0], u), lerp(p0[1], p1[1], u) - h * math.sin(math.pi * clamp(u)))

def ezilme(L, anlar, k=.22, s=.09):
    """iniş anlarında kısa yassılma: (sx, sy)"""
    q = sum(math.exp(-(((L - a) / s) ** 2)) for a in anlar)
    return 1 + k * q, 1 - k * q

def zincir(L, t0, sureler, noktalar, h):
    """art arda sıçramalar: konum ve iniş anları"""
    a = t0; inis = []
    for d in sureler: a += d; inis.append(a)
    if L <= t0: return noktalar[0], inis
    a = t0
    for i, d in enumerate(sureler):
        if L < a + d: return sicra(noktalar[i], noktalar[i + 1], ease(seg(L, a, a + d)) * .3 + seg(L, a, a + d) * .7, h if not isinstance(h, list) else h[i]), inis
        a += d
    return noktalar[-1], inis

def yuvarlak_dikdortgen(x0, y0, x1, y1, r, n=6):
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for j in range(n + 1):
            a = math.radians(a0 + 90 * j / n); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts + [pts[0]]

# ---------------- sahne 1: doğum ----------------
def s1(L):
    im, d = N.kara()
    par = .4 + .6 * math.sin(math.pi * seg(L, .2, 1.6))
    x = N.DOT0[0] - 40 * ease(seg(L, 1.8, 2.3)) + 90 * ease(seg(L, 2.6, 3.2)) - 50 * ease(seg(L, 3.4, 3.8))   # etrafına bakar
    y = N.DOT0[1] - 18 * (math.sin(math.pi * seg(L, 1.8, 2.3)) + math.sin(math.pi * seg(L, 2.6, 3.2)))
    sx, sy = ezilme(L, [2.3, 3.2], .15)
    nokta(im, (x, y), R0, sx, sy, par=par)
    return im

# ---------------- sahne 2: maddesel olamamak (yağmur, lamba, taş, terazi) ----------------
LAMBA = (300, 560)                               # lamba başı (ışığın çıktığı yer)
KONI = (40, 620)                                 # ışığın zeminde aydınlattığı aralık
TAS = [(380, GY), (392, GY - 38), (430, GY - 54), (468, GY - 42), (482, GY)]
TER = 820; KOL_Y = 1030; KEFE_Y = 1150

def yagmur(im, L, a, gy=GY, koni=True):
    if a <= 0: return
    d = ImageDraw.Draw(im); r = np.random.default_rng(5)
    n = 110; xs = r.uniform(-200, W + 60, n); hiz = r.uniform(1500, 1900, n); ph = r.uniform(0, 3000, n)
    for i in range(int(n * a)):
        span = gy + 140; yy = (L * hiz[i] + ph[i]) % span - 140; x = xs[i] + .18 * (yy + 140)
        if yy < gy - 4:
            ic = koni and KONI[0] - 20 < x < KONI[1] + 20 and yy > LAMBA[1] + (x - LAMBA[0]) * 0 and abs(x - LAMBA[0]) < (yy - LAMBA[1]) * .5 + 20
            c = mixc(KEHRIBAR if ic else TEBESIR, .75 if ic else .45)
            d.line([(x, yy), (x + 8, min(gy - 4, yy + 44))], fill=c, width=3)
        ge = (L * hiz[i] + ph[i]) % span                           # zemine yeni değdiyse küçük sıçrama
        if ge < hiz[i] * .12:
            x2 = xs[i] + .18 * (gy - 4 + 140); u = ge / (hiz[i] * .12)
            c = mixc(TEBESIR, .5 * (1 - u)); w_ = 8 + 16 * u
            d.arc([x2 - w_, gy - 10 - 8 * u, x2 + w_, gy + 4], 200, 340, fill=c, width=3)

def sokak(L):
    im, d = N.kara(); k = N.Tebesir(d, 3)
    ci = seg(L, 4.3, 6.0)                                         # sahne çizilerek belirir
    isik = ease(seg(L, 5.0, 6.2))
    if isik > 0:                                                  # ışık konisi ve aydınlık zemin
        m = Image.new('L', (W, H), 0); md = ImageDraw.Draw(m)
        md.polygon([(LAMBA[0] - 34, LAMBA[1] + 30), (LAMBA[0] + 34, LAMBA[1] + 30), (KONI[1], GY), (KONI[0], GY)], fill=int(46 * isik))
        md.ellipse([KONI[0] - 40, GY - 26, KONI[1] + 40, GY + 40], fill=int(120 * isik))
        m = m.filter(ImageFilter.GaussianBlur(14)); im.paste(Image.new('RGB', (W, H), KEHRIBAR), (0, 0), m)
        d = ImageDraw.Draw(im); k = N.Tebesir(d, 3)
        d.polygon([(482, GY + 2), (650, GY + 4), (650, GY + 22), (470, GY + 18)], fill=mixc((40, 30, 22), 1, KARA))   # taşın gölgesi (ışık soldan)
    c = TEBESIR
    k.line([(0, GY), (W, GY)], 5, mixc(c, .7), frac=ci)                                                         # zemin
    k.line([(150, GY), (150, LAMBA[1] - 70), (190, LAMBA[1] - 100), (LAMBA[0], LAMBA[1] - 100), (LAMBA[0], LAMBA[1] - 20)], 7, c, frac=seg(L, 4.3, 5.2))
    if L > 5.0:
        k.line([(LAMBA[0] - 40, LAMBA[1] + 20), (LAMBA[0] - 22, LAMBA[1] - 22), (LAMBA[0] + 22, LAMBA[1] - 22), (LAMBA[0] + 40, LAMBA[1] + 20), (LAMBA[0] - 40, LAMBA[1] + 20)], 5, c, frac=seg(L, 5.0, 5.4))
        if isik > 0: d.ellipse([LAMBA[0] - 16, LAMBA[1] + 6, LAMBA[0] + 16, LAMBA[1] + 30], fill=mixc(KEHRIBAR, isik))
    f = seg(L, 4.8, 5.6)                                                                                       # taş
    if f > 0:
        if f >= 1: d.polygon(TAS, fill=(44, 40, 38))
        k.line(TAS, 5, c, frac=f)
    ft = seg(L, 5.2, 6.3)                                                                                      # terazi (kolu hep düz)
    if ft > 0:
        k.line([(TER - 60, GY), (TER - 30, GY - 30), (TER + 30, GY - 30), (TER + 60, GY)], 6, c, frac=ft)
        k.line([(TER, GY - 30), (TER, KOL_Y)], 6, c, frac=ft)
        k.line([(TER - 120, KOL_Y), (TER + 120, KOL_Y)], 6, c, frac=seg(ft, .4, 1))
        for xk in (TER - 120, TER + 120):
            f2 = seg(ft, .55, 1)
            if f2 > 0:
                k.line([(xk, KOL_Y), (xk - 46, KEFE_Y)], 3, c, frac=f2); k.line([(xk, KOL_Y), (xk + 46, KEFE_Y)], 3, c, frac=f2)
                k.line([(xk - 56, KEFE_Y), (xk - 36, KEFE_Y + 18), (xk + 36, KEFE_Y + 18), (xk + 56, KEFE_Y)], 5, c, frac=f2)
        if ft > .3: d.polygon([(TER - 12, KOL_Y + 2), (TER + 12, KOL_Y + 2), (TER, KOL_Y - 18)], fill=c)
    return im

def s2(L):
    im = sokak(L)
    # noktanın yolu
    p_ = N.DOT0
    if L < 4.7: x, y = N.DOT0[0], lerp(N.DOT0[1], GY - R0, ease(seg(L, 4.0, 4.7)) ** 2 if L > 4.0 else 0); inis = [4.7]
    else:
        noktalar = [(540, GY - R0), (420, GY - R0), (280, GY - R0)]
        (x, y), inis = zincir(L, 6.0, [.6, .6], noktalar, 60); inis = [4.7] + inis
        if L > 7.2:                                                   # gölgesini arar: sağa sola bakar
            x = 280 - 34 * math.sin(math.pi * 2 * seg(L, 7.4, 8.8)) * (1 - seg(L, 8.4, 8.8))
        if L > 9.0:
            (x, y), i2 = zincir(L, 9.0, [.6], [(280, GY - R0), (350, GY - R0)], 40); inis += i2
        if L > 10.2:                                                  # teraziye: kefeye zıplar
            (x, y), i3 = zincir(L, 10.2, [.6, .9], [(350, GY - R0), (560, GY - R0), (TER - 120, KEFE_Y - R0)], [50, 180]); inis += i3
        if L > 11.9:                                                  # kefede tepinir: kefe kıpırdamaz
            (x, y), i4 = zincir(L, 11.9, [.55, .55, .7], [(TER - 120, KEFE_Y - R0)] * 4, [40, 50, 70]); inis += i4
        if L > 14.0:                                                  # iner
            (x, y), i5 = zincir(L, 14.0, [.9], [(TER - 120, KEFE_Y - R0), (600, GY - R0)], 60); inis += i5
    sx, sy = ezilme(L, inis)
    cok = ease(seg(L, 15.2, 17.6))                                    # çöküş: ağır ağır yassılır
    sx *= 1 + .5 * cok; sy *= 1 - .48 * cok
    if L > 4.7 and abs(y - (GY - R0)) < 1: y = GY - R0 * sy
    elif L > 4.7 and abs(y - (KEFE_Y - R0)) < 1: y = KEFE_Y - R0 * sy
    nokta(im, (x, y), R0, sx, sy, par=.35 * (1 - cok * .6))
    yagmur(im, L, ease(seg(L, 5.5, 7.0)))
    return im

# ---------------- sahne 3: sanal var olmak (telefon) ----------------
TEL = (260, 380, 820, 1420); PROF = (540, 620); BAL = (390, 1110, 690, 1230); YUVA = [(470, 1170), (540, 1170), (610, 1170)]

def kalp(cx, cy, s):
    return [(cx + s * 16 * math.sin(a) ** 3, cy - s * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a))) for a in np.linspace(0, 2 * math.pi, 50)]

def s3(L):
    im, d = N.kara(); k = N.Tebesir(d, 4)
    acik = ease(seg(L, 19.0, 19.6)) * (1 - ease(seg(L, 27.8, 28.8)))
    if acik > 0: d.polygon(yuvarlak_dikdortgen(*TEL, 56), fill=mixc((44, 52, 66), acik))
    sol = 1 - ease(seg(L, 28.6, 29.6))
    k.line(yuvarlak_dikdortgen(*TEL, 56), 6, mixc(TEBESIR, sol), frac=seg(L, 18.0, 19.2))
    if L > 18.8: k.line([(500, TEL[1] + 28), (580, TEL[1] + 28)], 4, mixc(TEBESIR, sol))
    zem = mixc((44, 52, 66), acik)
    def c_(a): return mixc(TEBESIR, a, zem)
    ui = seg(L, 19.6, 20.4) * (1 - seg(L, 27.8, 28.6))
    if ui > 0:
        k.line([(PROF[0] + 100 * math.cos(a), PROF[1] + 100 * math.sin(a)) for a in np.linspace(-math.pi / 2, 1.5 * math.pi, 60)], 5, c_(ui), frac=ui)
        k.line(kalp(474, 800, 2.4), 5, c_(ui), frac=ui)                          # boş kalp: beğeni gelmez
        f = N.FC.font_variant(size=80); d.text((540, 752), '0', font=f, fill=c_(ui))
        ys = seg(L, 20.6, 24.0)                                                 # bekleme halkası döner, bir şey gelmez
        if 0 < ys < 1:
            a0 = L * 300
            d.arc([510, 900, 570, 960], a0, a0 + 260, fill=c_(ui * .7 * math.sin(math.pi * ys)), width=5)
    bl = seg(L, 24.0, 24.6) * (1 - seg(L, 27.6, 28.4))
    if bl > 0:
        k.line(yuvarlak_dikdortgen(*BAL, 40)[:-1] + [yuvarlak_dikdortgen(*BAL, 40)[0]], 5, c_(bl), frac=bl)
        k.line([(BAL[0] + 40, BAL[3] - 4), (BAL[0] + 10, BAL[3] + 30), (BAL[0] + 70, BAL[3] - 4)], 5, c_(bl))
    # yazıyor... : iki nokta + noktamız
    def zipla(j): return 14 * max(0.0, math.sin(2 * math.pi * 1.3 * L - j * 1.1)) if 25.9 < L < 27.4 else 0
    for j in (1, 2):
        a = bl * seg(L, 24.5, 24.9) * (1 - seg(L, 26.6 + (j - 1) * .5, 27.0 + (j - 1) * .5))
        if a > 0: d.ellipse([YUVA[j][0] - 13, YUVA[j][1] - 13 - zipla(j), YUVA[j][0] + 13, YUVA[j][1] + 13 - zipla(j)], fill=c_(a))
    # noktamız
    alt = (540, 1560)
    if L < 19.4:
        sy = .52 + .48 * ease(seg(L, 18.8, 19.4)); x, y = alt[0], alt[1] + R0 * (1 - sy); sx = 1.5 - .5 * ease(seg(L, 18.8, 19.4)); r = R0
    else:
        (x, y), inis = zincir(L, 19.4, [1.1], [alt, PROF], 160); sx, sy = ezilme(L, inis, .15); r = R0 + 14 * ease(seg(L, 20.0, 20.6))
        if L > 24.9:
            (x, y), i2 = zincir(L, 24.9, [.9], [PROF, YUVA[0]], 90); sx, sy = ezilme(L, i2, .15); r = lerp(R0 + 14, 13, ease(seg(L, 24.9, 25.6)))
            y -= zipla(0)
            r = lerp(r, R0, ease(seg(L, 28.6, 29.6)))
    bek = .35 + .4 * math.sin(math.pi * seg(L, 20.6, 22.6)) - .2 * seg(L, 23.0, 24.0)
    nokta(im, (x, y), r, sx, sy, par=max(.15, bek))
    return im

# ---------------- sahne 4: dağlara ----------------
YAKIN = [(-20, 1600), (140, 1536), (300, 1336), (420, 1196), (520, 1016), (600, 896), (700, 1016), (820, 1176), (960, 1316), (1100, 1380)]
UZAK = [(-20, 1180), (120, 1040), (230, 1110), (360, 930), (470, 1010), (560, 960), (680, 1060), (790, 900), (900, 990), (1100, 860)]
AY = (870, 420)
YOL = [(140, 1536), (220, 1436), (300, 1336), (360, 1266), (420, 1196), (470, 1106), (520, 1016), (560, 956), (600, 896)]
ZIRVE = (600, 896 - R0)

def ay(im, c, r, a):
    if a <= 0: return
    isilti(im, c, r * .55, .9 * a); ImageDraw.Draw(im).ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=mixc(KEHRIBAR, a))

def s4(L):
    im, d = N.kara(); k = N.Tebesir(d, 6)
    ay(im, AY, 64, ease(seg(L, 30.6, 31.8))); d = ImageDraw.Draw(im); k = N.Tebesir(d, 6)
    fu, fy = seg(L, 30.2, 31.4), seg(L, 30.0, 31.2)
    if fu >= 1: d.polygon(UZAK + [(1100, H), (-20, H)], fill=(30, 28, 27))
    k.line(UZAK, 5, mixc(TEBESIR, .4), frac=fu)
    if fy >= 1 or L > 31.2: d.polygon(YAKIN + [(1100, H), (-20, H)], fill=KARA)
    k.line(YAKIN, 6, TEBESIR, frac=fy)
    # nokta: telefondan aşağı süzülür, yamacı tırmanır (gittikçe yorulur)
    bas = YUVA[0]
    if L < 31.2: x, y = lerp(bas[0], 140, ease(seg(L, 30.0, 31.2))), lerp(bas[1], 1536 - R0, ease(seg(L, 30.0, 31.2))); inis = []
    else:
        sur = [.42, .44, .46, .5, .56, .62, .7, .8]
        (x, y), inis = zincir(L, 31.5, sur, [(p[0], p[1] - R0) for p in YOL], 42)
    sx, sy = ezilme(L, inis, .16)
    nefes = math.sin(math.pi * seg(L, 35.6, 36.4)) * .28                     # derin nefes
    hay = math.exp(-(((L - 36.45) / .25) ** 2))                               # haykırış: parlar
    son = ease(seg(L, 38.4, 39.6))                                           # yankı boş döner: söner, yassılır
    sx *= 1 + nefes + .35 * hay + .25 * son; sy *= 1 + nefes + .35 * hay - .3 * son
    if L > 35.5: x, y = ZIRVE[0], 896 - R0 * sy
    for kk in range(3):                                                       # haykırış halkaları
        u = seg(L, 36.3 + kk * .25, 37.9 + kk * .25)
        if 0 < u < 1:
            rr = 30 + 820 * ease(u); d.ellipse([ZIRVE[0] - rr, ZIRVE[1] - rr * .8, ZIRVE[0] + rr, ZIRVE[1] + rr * .8], outline=mixc(TEBESIR, .8 * (1 - u)), width=max(2, int(7 * (1 - u))))
    for kk in range(2):                                                       # yankı: dağlardan geri gelir, sönük
        u = seg(L, 37.9 + kk * .45, 39.3 + kk * .45)
        if 0 < u < 1:
            rr = 640 * (1 - u) + 20; d.ellipse([ZIRVE[0] - rr, ZIRVE[1] - rr * .8, ZIRVE[0] + rr, ZIRVE[1] + rr * .8], outline=mixc(TEBESIR, .35 * math.sin(math.pi * u)), width=3)
    nokta(im, (x, y), R0, sx, sy, par=.35 + .9 * hay - .2 * son)
    return im

# ---------------- sahne 5: denizlere ----------------
UFUK = 1080; AY2 = (760, 560)
def kiyi_y(x): return 1500 + .6 * x                                         # kıyı çizgisi: altı-solu kum, üstü-sağı deniz
CAY = (318, 1736)                                                           # çay bardağının tabanı

def deniz(L, a=1.0):
    im, d = N.kara(); ay(im, AY2, 74, a); d = ImageDraw.Draw(im); k = N.Tebesir(d, 8)
    k.line([(0, UFUK), (W, UFUK)], 4, mixc(TEBESIR, .55 * a))
    for i, y in enumerate(range(UFUK + 30, H, 30)):                         # ay yolu
        w_ = 26 + (y - UFUK) * .2; xc = AY2[0] + 7 * math.sin(L * 1.4 + y * .045)
        if y < kiyi_y(xc - w_): d.line([(xc - w_ / 2, y), (xc + w_ / 2, y)], fill=mixc(KEHRIBAR, a * (.85 - .45 * (y - UFUK) / (H - UFUK))), width=5)
    for j in range(8):                                                       # dalgalar
        y0 = UFUK + 70 + j * 100
        pts = [(x, y0 + 6 * math.sin(x / 70 + L * 1.1 + j)) for x in range(0, W + 20, 20)]
        pts = [p for p in pts if p[1] < kiyi_y(p[0]) - 10 and not abs(p[0] - AY2[0]) < 26 + (p[1] - UFUK) * .1]
        if len(pts) > 1:
            parca = [[pts[0]]]
            for p in pts[1:]:
                if p[0] - parca[-1][-1][0] > 25: parca.append([p])
                else: parca[-1].append(p)
            for pp in parca:
                if len(pp) > 1: k.line(pp, 3, mixc(TEBESIR, .3 * a))
    d.polygon([(0, kiyi_y(0)), (W, kiyi_y(W)), (W, H), (0, H)], fill=(34, 31, 29))   # kum
    k.line([(0, kiyi_y(0)), (720, kiyi_y(720))], 5, mixc(TEBESIR, .75 * a))
    return im, d, k

def cay(im, d, k, L, a):
    """ince belli çay bardağı (Kafka Çay Evi), içinde kehribar çay, buhar"""
    x, y = CAY; s = 1.0
    sol = [(x - 22, y), (x - 26, y - 30), (x - 16, y - 56), (x - 28, y - 92), (x - 30, y - 104)]
    sag = [(2 * x - p[0], p[1]) for p in sol]
    d.polygon(sol[:4] + sag[:4][::-1], fill=mixc((170, 70, 40), a))
    d.polygon([sol[3], sol[2], sag[2], sag[3]], fill=mixc((190, 90, 46), a))
    k.line(sol, 4, mixc(TEBESIR, a)); k.line(sag, 4, mixc(TEBESIR, a)); k.line([sol[0], sag[0]], 4, mixc(TEBESIR, a))
    k.line([(x - 46, y + 4), (x + 46, y + 4)], 4, mixc(TEBESIR, .7 * a))       # tabak
    for j in range(2):                                                         # buhar
        u = (L * .35 + j * .5) % 1.0
        pts = [(x - 8 + j * 16 + 10 * math.sin(v * 5 + L * 1.6 + j), y - 116 - v * 90 - u * 40) for v in np.linspace(0, 1, 10)]
        k.line(pts, 3, mixc(TEBESIR, a * .45 * math.sin(math.pi * u)))

def s5(L):
    a = ease(seg(L, 40.0, 40.8))
    im, d, k = deniz(L, a)
    # dalga kıyıya vurur (44-46): noktanın üstünden geçer, onu ıslatamaz
    u = seg(L, 44.0, 46.4)
    if 0 < u < 1:
        dy = 120 * math.sin(math.pi * u)
        pts = [(x, kiyi_y(x) + dy + 5 * math.sin(x / 40 + L * 3)) for x in range(0, 760, 20)]
        d.polygon([(0, kiyi_y(0))] + pts + [(760, kiyi_y(760))], fill=(40, 44, 50))
        k.line(pts, 5, TEBESIR)
    if L > 46.4:                                                              # ıslak kumun izi (noktanın üstünde iz yok)
        k.line([(x, kiyi_y(x) + 118) for x in range(0, 640, 20)], 2, mixc(TEBESIR, .25 * (1 - seg(L, 47, 50))))
    cay(im, d, k, L, a); sigara(im, d, k, L, a)
    # nokta
    oturan = (190, kiyi_y(190) - R0)
    nef = math.sin(math.pi * seg(L, 41.6, 42.8)) * .18 - math.sin(math.pi * seg(L, 42.8, 44.0)) * .12     # iç çekiş
    if L < 46.4:
        x, y = oturan; sx = sy = 1 + nef; y = kiyi_y(190) - R0 * sy; r = R0; inis = []
        nokta(im, (x, y), r, sx, sy, par=.3 * a)
    elif L < 47.9:                                                               # sigaraya gider, bir nefes olur
        (x, y), inis = zincir(L, 46.6, [.8], [oturan, YAKIN_SIG], 80)
        sx, sy = ezilme(L, inis, .15)
        g = ease(seg(L, 47.4, 47.9)); x, y = lerp(x, SIG[1][0], g), lerp(y, SIG[1][1], g)
        nokta(im, (x, y), lerp(R0, 4, g), sx, sy, par=.3 + .4 * g)
    if L >= 47.9: duman(im, L, 1.0)
    return im

# sigara: çay tabağına yaslanmış; nokta közüne girer, bir nefesle dumana karışıp süzülür (Mehmet, 2026-12-09)
SIG = ((350, 1744), (430, 1792)); YAKIN_SIG = (404, 1758)
def duman_yol(u):
    return (lerp(SIG[1][0], 700, u ** 1.15) + 34 * math.sin(u * 5.5), lerp(SIG[1][1], 1180, u) - 20 * math.sin(u * 3))
NEFES = 47.9                                                                     # nokta köze girer, kor parlar
def sigara(im, d, k, L, a):
    (x0, y0), (x1, y1) = SIG; L_ = math.dist(SIG[0], SIG[1]); ux, uy = (x1 - x0) / L_, (y1 - y0) / L_
    d.line([(x0, y0), (x1, y1)], fill=mixc((228, 222, 210), a), width=11)
    d.line([(x0, y0), (x0 + ux * 24, y0 + uy * 24)], fill=mixc((190, 122, 66), a), width=11)
    kor = math.exp(-(((L - NEFES) / .35) ** 2)) + .25 * (L >= NEFES) * math.exp(-(L - NEFES) / 3)
    isilti(im, (x1, y1), 6, (.5 + 1.6 * kor) * a)
    ImageDraw.Draw(im).ellipse([x1 - 6, y1 - 6, x1 + 6, y1 + 6], fill=mixc(lerp_c((200, 90, 40), (255, 200, 110), clamp(kor)), a))
    for j in range(2):                                                           # ince duman ipliği
        u = (L * .3 + j * .5) % 1.0
        pts = [(x1 + 4 + 12 * math.sin(v * 6 + L * 1.3 + j * 2) * v, y1 - 8 - v * 150 - u * 30) for v in np.linspace(0, 1, 12)]
        k.line(pts, 2, mixc(TEBESIR, a * .35 * math.sin(math.pi * u)))
def lerp_c(c1, c2, u): return tuple(int(lerp(a_, b_, u)) for a_, b_ in zip(c1, c2))
def duman(im, L, a, nok=True):
    """nefes: közden çıkan duman bulutu yükselip denizin üstünde süzülür; nokta içinde parlar"""
    u = ease(seg(L, NEFES, 52.2)); cx, cy = duman_yol(u)
    m = Image.new('L', (W, H), 0); md = ImageDraw.Draw(m)
    for j in range(7):
        aci = j * 2.4 + L * .4; rr = (26 + 80 * u) * (.6 + .4 * ((j * 37) % 5) / 4); dd = (10 + 60 * u) * ((j % 3) / 2)
        px, py = cx + dd * math.cos(aci), cy + dd * math.sin(aci) * .7
        md.ellipse([px - rr, py - rr * .8, px + rr, py + rr * .8], fill=int(255 * a * (.7 - .38 * u) * min(1, (L - NEFES) / .3)))
    m = m.filter(ImageFilter.GaussianBlur(10 + 14 * u)); im.paste(Image.new('RGB', (W, H), (196, 192, 184)), (0, 0), m)
    if nok: nokta(im, (cx, cy), lerp(4, 12, ease(seg(L, NEFES, NEFES + 1.2))), par=.55 * a)

# ---------------- sahne 6: yıldız ve defter ----------------
YILD = None
def yildizlar():
    global YILD
    if YILD is None:
        r = np.random.default_rng(21); Y = []
        while len(Y) < 95:
            x, y = r.uniform(30, W - 30), r.uniform(60, H - 60)
            if math.dist((x, y), (540, 960)) > 90: Y.append((x, y, r.uniform(1.6, 3.8), r.uniform(.5, 1.3), r.uniform(0, 6.28), r.uniform(0, 1)))
        YILD = Y
    return YILD

DZ0 = (1.7, 760, 1200)                                                    # defter: nokta ekranın ortasında (540, 960)
DZ1 = (1.18, 540, 900)                                                    # açılıştaki defter görünüşü

def defter_son(L):
    A.SATIR = ["Bugün aklıma", "bir dertli nokta geldi"]
    im, _ = A.defter(9.0)
    d = ImageDraw.Draw(im); k = A.Kalem(d, 2)
    x0, yy = A.ORTA + 140, A.UST + 218 + 80
    xe = x0 + d.textlength(A.SATIR[1], font=A.FC); yb = yy + A.FC.size * .74
    for j in range(3):                                                    # "..." → iki nokta söner, biri kalır
        a = 1 - ease(seg(L, 57.6 + (2 - j) * .45, 58.0 + (2 - j) * .45)) if j else 1.0
        r = 5.5 + (2.5 * ease(seg(L, 59.0, 59.15)) if j == 0 else 0)
        if a > 0: d.ellipse([xe + 8 + j * 15 - r, yb - r, xe + 8 + j * 15 + r, yb + r], fill=mixc(A.MAV, a, (250, 247, 238)))
    gir = ease(seg(L, 58.3, 58.9)) * (1 - ease(seg(L, 59.3, 60.0)))       # kalem gelir, son noktaya bastırır, gider
    if gir > 0:
        bas = math.exp(-(((L - 59.05) / .12) ** 2))
        uc = (xe + 8, yb - 2 + 6 * (1 - bas))
        A.el_kalem(k, (lerp(uc[0] + 500, uc[0], gir), lerp(uc[1] + 400, uc[1], gir)), L)
    z = ease(seg(L, 56.0, 57.4))
    return A.kamera(im, lerp(DZ0[0], DZ1[0], z), lerp(DZ0[1], DZ1[1], z), lerp(DZ0[2], DZ1[2], z))

def s6(L):
    if L >= 55.8: im = defter_son(L)
    else:
        im, d = N.kara()
        dn = 1 - ease(seg(L, 52.2, 53.8))
        if dn > 0:
            dz, dd, dk = deniz(L); cay(dz, dd, dk, L, 1.0); sigara(dz, dd, dk, L, 1.0); im = Image.blend(im, dz, dn)
        if L < 53.4: duman(im, 52.2, 1 - ease(seg(L, 52.0, 53.4)), nok=False)
        d = ImageDraw.Draw(im)
        for i, (x, y, r, w_, ph, gec) in enumerate(yildizlar()):
            a = ease(seg(L, 52.8 + gec * 1.8, 53.6 + gec * 1.8)) * (.65 + .35 * math.sin(L * w_ + ph))
            if a > 0: d.ellipse([x - r, y - r, x + r, y + r], fill=mixc(TEBESIR, a))
        u = ease(seg(L, 52.2, 54.4))
        bas = duman_yol(1.0)
        x, y = lerp(bas[0], 540, u), lerp(bas[1], 960, u) - 60 * math.sin(math.pi * u)
        sx = sy = 1.0
        r = lerp(12, 40, ease(seg(L, 53.6, 55.4)))
        renk = TEBESIR
        nokta(im, (x, y), r, sx, sy, renk=renk, par=.8 - .3 * u + .25 * math.sin(L * 2.2) * seg(L, 54.4, 55))
        if L > 55.2:                                                      # deftere çözülür: gökteki nokta, sayfadaki nokta olur
            im = Image.blend(im, defter_son(L), ease(seg(L, 55.2, 55.8)))
    if L > 61.0: im = Image.blend(im, Image.new('RGB', (W, H), (0, 0, 0)), ease(seg(L, 61.0, 62.2)))
    return im

SAHNE = [s1, s2, s3, s4, s5, s6]
def hikaye(L):
    g = next(i for i in range(6) if L < B[i + 1] or i == 5)
    im = SAHNE[g](L)
    if g > 1 and L < B[g] + GEC and g != 1:                               # önceki sahneden çapraz geçiş
        im = Image.blend(SAHNE[g - 1](L), im, ease((L - B[g]) / GEC))
    return im

def kare(i):
    t = i / FPS
    if t < S0: return N.kare(i)
    return hikaye(t - S0)

def init(): N.init()
def work(i): return kare(i).convert('RGB').tobytes()

if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    if len(sys.argv) > 2 and sys.argv[2] == 'still':
        init()
        for ts in sys.argv[3:]: kare(int(round((S0 + float(ts)) * FPS))).convert('RGB').save(f'{out}/still_{ts}.png')
        sys.exit()
    n = int(round(DUR * FPS)); bas = int(os.environ.get('BAS', 0))
    with Pool(4, initializer=init) as pool:
        for j, b in enumerate(pool.imap(work, range(bas, n), chunksize=4)):
            Image.frombytes('RGB', (W, H), b).save(f'{out}/{bas + j:05d}.jpg', quality=92)
    print('ok', n, 'kare', round(DUR, 1), 'sn')
