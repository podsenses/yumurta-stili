# 3B giriş odası (tüm hikâyeler): sahne planındaki (../plan.json) mekân ve eşyalar metre cinsinden gerçek konum ve yönleriyle kurulur,
# her sabit kamera (pencere, arka, seyirci) için perspektifle izdüşürülür; karakter kapıdan oturağına yürür ve oturur.
# Kameralar: KAM 2 pencere (ters açı, aydınlık) → KAM 3 arka (oturana kadar) → KAM 4 sahne (seyirci: uzak, uzun lens, sahne ağzı).
# Çıktı: arka/kam1-3.jpg, arka/on/%04d.png (karakterin önünde kalan nesneler), kamera.json (karakterin ekrandaki yeri/ölçeği/yönü).
# Çalıştırma (giris/ içinde): python3 oda3b.py .
import os, sys, math, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'acilis', 'kaynak'))
import acilis as A
from PIL import Image, ImageDraw, ImageFilter
PAPER0 = A.paper(1)
PL = json.load(open(os.path.join(HERE, '..', 'plan.json'), encoding='utf-8')); E = set(PL.get('esya', [])); ODAK = PL.get('odak', 'masa')
W, H, FPS, DUR = 1080, 1920, 24, 8.0
INK, BLUE, GOLD = A.INK, A.BLUE, A.GOLD
RED, GREEN, WOOD, TAN, CANVAS = (176, 64, 52), (70, 140, 90), (150, 104, 60), (214, 186, 140), (251, 248, 241)
DUVAR, ZEMIN, TAVAN = (236, 228, 212), (214, 198, 172), (240, 234, 222)
OUT = sys.argv[1]
v = lambda *a: np.array(a, float)
nz = lambda a: a / np.linalg.norm(a)

# ---------------- kamera ----------------
class Kamera:
    def __init__(s, ad, poz, hedef, f, isik=1.0):
        s.ad, s.C, s.f, s.isik = ad, v(*poz), f, isik
        s.F = nz(v(*hedef) - s.C); s.R = nz(np.cross(s.F, v(0, 1, 0))); s.U = np.cross(s.R, s.F)
    def kam(s, P): d = np.asarray(P, float) - s.C; return np.array([d @ s.R, d @ s.U, d @ s.F])
    def ekran(s, q): return (W / 2 + s.f * q[0] / q[2], H / 2 - s.f * q[1] / q[2])
    def izd(s, P): return s.ekran(s.kam(P))

def kirp(qs, yakin=.05):                                          # yakın düzlem kırpma (Sutherland-Hodgman)
    out = []
    for i in range(len(qs)):
        a, b = qs[i], qs[(i + 1) % len(qs)]
        if a[2] >= yakin: out.append(a)
        if (a[2] >= yakin) != (b[2] >= yakin):
            t = (yakin - a[2]) / (b[2] - a[2]); out.append(a + (b - a) * t)
    return out

# ---------------- sahne (metre; x sağa, y yukarı, z kameraya doğru; arka duvar z=0, pencere bu duvarda) ----------------
GEN, DER, YUK = 5.0, 4.5, 2.8
def dortgen(c, u, w_, h_):                                         # merkez c, yatay birim u, genişlik, yükseklik (dikey)
    c = v(*c); u = nz(v(*u)); y = v(0, 1, 0)
    return [c - u * w_ / 2 - y * h_ / 2, c + u * w_ / 2 - y * h_ / 2, c + u * w_ / 2 + y * h_ / 2, c - u * w_ / 2 + y * h_ / 2]
def kutu(x0, x1, y0, y1, z0, z1):
    p = lambda x, y, z: v(x, y, z)
    return [[p(x0, y0, z0), p(x1, y0, z0), p(x1, y1, z0), p(x0, y1, z0)], [p(x0, y0, z1), p(x1, y0, z1), p(x1, y1, z1), p(x0, y1, z1)],
            [p(x0, y0, z0), p(x0, y0, z1), p(x0, y1, z1), p(x0, y1, z0)], [p(x1, y0, z0), p(x1, y0, z1), p(x1, y1, z1), p(x1, y1, z0)],
            [p(x0, y1, z0), p(x1, y1, z0), p(x1, y1, z1), p(x0, y1, z1)]]

TUVAL_C = v(3.1, 1.35, 1.5); TUVAL_N = nz(v(-1, 0, 1))             # tuval 45°: önü tabureye ve izleyiciye verev bakar
TUVAL_U = nz(np.cross(v(0, 1, 0), TUVAL_N))
TABURE = TUVAL_C + TUVAL_N * 1.45; TABURE[1] = 0                   # tabure tuvalin önünde
SEHPA = TABURE + TUVAL_U * .75 + TUVAL_N * -.25; SEHPA[1] = 0
PENCERE = (3.5, 4.6, 1.2, 2.3)                                     # x0, x1, y0, y1 (arka duvarda, sağda: içeri bakınca tuvalin arkası görünür)

def sahne(kam, t):
    """(derinlik, çiz) listesi; çiz(d, k) PIL'e çizer"""
    L = []
    def poly(P, fill, w=5, out=INK, sabit=None):
        Q = kirp([kam.kam(p) for p in P])
        if len(Q) < 3: return
        S = [kam.ekran(q) for q in Q]; z = sabit if sabit is not None else np.mean([q[2] for q in Q])
        L.append((z, lambda d, k, S=S: k.poly(S, fill=fill, outline=out, w=w, jit=.5)))
    def cizgi(a, b, w, col=INK):
        Q = kirp([kam.kam(a), kam.kam(b), kam.kam(b)])
        if len(Q) < 2: return
        S = [kam.ekran(q) for q in Q[:2]]; z = (Q[0][2] + Q[1][2]) / 2
        L.append((z, lambda d, k, S=S: k.line(S, max(2, min(22, w * 3.0 / max(z, .5))), col, jit=.6)))
    # oda kabuğu (hep en arkada)
    kab = [([v(0, 0, 0), v(GEN, 0, 0), v(GEN, 0, DER), v(0, 0, DER)], ZEMIN), ([v(0, 0, 0), v(GEN, 0, 0), v(GEN, YUK, 0), v(0, YUK, 0)], DUVAR),
           ([v(0, 0, DER), v(GEN, 0, DER), v(GEN, YUK, DER), v(0, YUK, DER)], DUVAR), ([v(0, 0, 0), v(0, 0, DER), v(0, YUK, DER), v(0, YUK, 0)], (230, 221, 204)),
           ([v(GEN, 0, 0), v(GEN, 0, DER), v(GEN, YUK, DER), v(GEN, YUK, 0)], (230, 221, 204)), ([v(0, YUK, 0), v(GEN, YUK, 0), v(GEN, YUK, DER), v(0, YUK, DER)], TAVAN)]
    ic = [kam.C[1] > 0, kam.C[2] > 0, kam.C[2] < DER, kam.C[0] > 0, kam.C[0] < GEN, kam.C[1] < YUK]   # kamera duvarın iç yanında mı
    gor = dict(zemin=ic[0], arka=ic[1], on=ic[2], sol=ic[3], sag=ic[4])
    for (P, c), g in zip(kab, ic):
        if g: poly(P, c, 6, sabit=1e6)
    # pencere (arka duvar): gökyüzü + kasa
    x0, x1, y0, y1 = PENCERE
    if 'pencere' not in E: gor = {**gor, 'pencere': False}
    if gor['arka'] and 'pencere' in E: poly([v(x0, y0, .01), v(x1, y0, .01), v(x1, y1, .01), v(x0, y1, .01)], (205, 224, 236), 7, sabit=9e5)
    if gor['arka'] and 'pencere' in E: cizgi(v((x0 + x1) / 2, y0, .02), v((x0 + x1) / 2, y1, .02), 8); cizgi(v(x0, (y0 + y1) / 2, .02), v(x1, (y0 + y1) / 2, .02), 8)
    # arka duvarda tablolar, sol duvarda eskizler, karşı duvarda kapı ve atkı
    if gor['arka'] and 'duvar_tablolari' in E:
        poly(dortgen((1.3, 1.75, .02), (1, 0, 0), .7, .5), GOLD, 5, sabit=8e5); poly(dortgen((1.3, 1.75, .03), (1, 0, 0), .56, .38), (170, 200, 222), 2, sabit=7.9e5)
        poly(dortgen((.75, 1.2, .02), (1, 0, 0), .4, .45), WOOD, 5, sabit=8e5); poly(dortgen((.75, 1.2, .03), (1, 0, 0), .3, .35), (236, 214, 180), 2, sabit=7.9e5)
    if gor['sol'] and 'eskizler' in E: poly(dortgen((.02, 1.5, 1.6), (0, 0, 1), .32, .42), (250, 247, 238), 3, sabit=8e5); poly(dortgen((.02, 1.45, 2.1), (0, 0, 1), .3, .4), (250, 247, 238), 3, sabit=8e5)
    if gor['on']:
        poly(dortgen((2.6, 1.0, DER - .01), (1, 0, 0), .9, 2.0), (196, 150, 104), 6, sabit=8e5)
        poly(dortgen((3.5, 1.4, DER - .02), (1, 0, 0), .16, .7), RED, 4, sabit=7.9e5)
    # açık perde: pencerenin iki yanında toplanmış iki kanat (desen dokusu ayrıca eşlenir)
    for xa, xb in ((x0 - .42, x0 - .02), (x1 + .02, x1 + .42)):
        P = [v(xa, .55, .06), v(xb, .55, .06), v(xb, 2.5, .06), v(xa, 2.5, .06)]
        Q = [kam.kam(p) for p in P]
        if gor['arka'] and 'pencere' in E and min(q[2] for q in Q) > .05: L.append((np.mean([q[2] for q in Q]) - .01, ('perde', [kam.ekran(q) for q in Q])))
    if gor['arka'] and 'pencere' in E: cizgi(v(x0 - .5, 2.52, .06), v(x1 + .5, 2.52, .06), 7, WOOD)
    # odak nesnesi: şövale (45° tuval) | masa | taht | piyano
    if ODAK == 'sovale':
        on = (kam.C - TUVAL_C) @ TUVAL_N > 0
        tep, ay = TUVAL_C + v(0, .85, 0) - TUVAL_N * .08, []
        for p in (TUVAL_C + TUVAL_U * .45 - TUVAL_N * .05 - v(0, 1.35, 0), TUVAL_C - TUVAL_U * .45 - TUVAL_N * .05 - v(0, 1.35, 0), TUVAL_C - TUVAL_N * .55 - v(0, 1.35, 0)):
            cizgi(tep, p, 9)
        cizgi(TUVAL_C - v(0, .6, 0) + TUVAL_U * .55 + TUVAL_N * .04, TUVAL_C - v(0, .6, 0) - TUVAL_U * .55 + TUVAL_N * .04, 10)   # tuval rafı
        T = dortgen(TUVAL_C, TUVAL_U, .9, 1.1)
        if on: poly(T, CANVAS, 7)
        else:
            poly(T, (226, 214, 188), 6)                                 # arkası: ham bez, ahşap şasi, çapraz takviye
            for (a, b) in ((T[0], T[1]), (T[1], T[2]), (T[2], T[3]), (T[3], T[0])):
                cizgi(a - TUVAL_N * .02, b - TUVAL_N * .02, 12, (190, 146, 98))
            cizgi((T[0] + T[1]) / 2 - TUVAL_N * .03, (T[2] + T[3]) / 2 - TUVAL_N * .03, 9, (176, 132, 86))
    elif ODAK in ('masa', 'piyano'):
        for P in kutu(TUVAL_C[0] - .55, TUVAL_C[0] + .55, .72, .78, TUVAL_C[2] - .35, TUVAL_C[2] + .35): poly(P, WOOD if ODAK == 'masa' else (40, 36, 34), 4)
        for dx, dz in ((-.5, -.3), (.5, -.3), (.5, .3), (-.5, .3)): cizgi(v(TUVAL_C[0] + dx, .72, TUVAL_C[2] + dz), v(TUVAL_C[0] + dx, 0, TUVAL_C[2] + dz), 7)
        for P in kutu(TUVAL_C[0] - .3, TUVAL_C[0] + .05, .78, .8, TUVAL_C[2] - .2, TUVAL_C[2] + .1): poly(P, CANVAS, 2)
        if 'lamba' in E: cizgi(v(TUVAL_C[0] + .4, .78, TUVAL_C[2]), v(TUVAL_C[0] + .4, 1.2, TUVAL_C[2]), 6); poly(dortgen((TUVAL_C[0] + .4, 1.25, TUVAL_C[2]), (1, 0, 0), .3, .16), GOLD, 4)
    # tabure, palet sehpası (palet ve fırça)
    if ODAK == 'taht':
        for P in kutu(TABURE[0] - .35, TABURE[0] + .35, 0, .62, TABURE[2] - .3, TABURE[2] + .3): poly(P, (150, 40, 50), 4)
        poly(dortgen(TABURE - TUVAL_N * .3 + v(0, 1.2, 0), TUVAL_U, .7, 1.2), GOLD, 6)
    else:
        for P in kutu(TABURE[0] - .18, TABURE[0] + .18, .62, .67, TABURE[2] - .18, TABURE[2] + .18): poly(P, (130, 96, 60), 4)
        for dx, dz in ((-.15, -.15), (.15, -.15), (.15, .15), (-.15, .15)): cizgi(v(TABURE[0] + dx, .62, TABURE[2] + dz), v(TABURE[0] + dx * 1.2, 0, TABURE[2] + dz * 1.2), 7)
        if PL.get('oturak') == 'sandalye': poly(dortgen(TABURE - TUVAL_N * .18 + v(0, 1.0, 0), TUVAL_U, .36, .6), (130, 96, 60), 5)
    if 'palet' not in E: SEHPA_YOK = True
    else:
     for P in kutu(SEHPA[0] - .22, SEHPA[0] + .22, .72, .76, SEHPA[2] - .16, SEHPA[2] + .16): poly(P, (196, 160, 110), 4)
     for dx, dz in ((-.19, -.13), (.19, -.13), (.19, .13), (-.19, .13)): cizgi(v(SEHPA[0] + dx, .72, SEHPA[2] + dz), v(SEHPA[0] + dx, 0, SEHPA[2] + dz), 6)
     pal = [SEHPA + v(.17 * math.cos(a), .775, .12 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 14)[:-1]]
     poly(pal, TAN, 4)
     for i, c in enumerate([BLUE, RED, GOLD, GREEN]):
         poly([SEHPA + v(-.09 + i * .06 + .02 * math.cos(a), .78, -.04 + .02 * math.sin(a)) for a in np.linspace(0, 6.28, 7)[:-1]], c, 1, out=c)
     cizgi(SEHPA + v(-.12, .79, .08), SEHPA + v(.2, .8, -.06), 6, WOOD); cizgi(SEHPA + v(.2, .8, -.06), SEHPA + v(.24, .8, -.08), 8, BLUE)
    # yere yaslanmış tuvaller, fırça kovası
    if 'yasli_tuvaller' in E:
        for P in kutu(4.55, 4.62, 0, .8, 2.6, 3.3): poly(P, TAN, 4)
    if 'firca_kavanozu' in E:
        for P in kutu(.25, .45, 0, .35, 3.4, 3.6): poly(P, (150, 160, 170), 4)
        for i, c in enumerate([GREEN, BLUE, RED]): cizgi(v(.3 + i * .06, .35, 3.5), v(.28 + i * .08, .75, 3.5), 5, WOOD)
    if 'kitaplik' in E:
        for P in kutu(.02, .4, 0, 2.0, 1.0, 2.4): poly(P, TAN, 5)
        for yy in (.5, 1.0, 1.5): cizgi(v(.4, yy, 1.0), v(.4, yy, 2.4), 5)
        for i, c in enumerate([BLUE, RED, GOLD, GREEN, WOOD] * 3):
            yy = .5 + (i // 5) * .5; z = 1.1 + (i % 5) * .25
            for P in kutu(.1, .38, yy, yy + .38, z, z + .12): poly(P, c, 2)
    if 'sutunlar' in E:
        for x in (.6, GEN - .6):
            for P in kutu(x - .2, x + .2, 0, YUK, .1, .5): poly(P, (230, 222, 205), 5)
    # ek eşyalar: duvarda üçüncü tablo ve iğneli eskizler, fırça rafı, sol duvarda boya masası, yaslı tuvaller
    if gor['arka'] and 'duvar_tablolari' in E:
        poly(dortgen((2.35, 1.7, .02), (1, 0, 0), .5, .62), (120, 84, 56), 5, sabit=8e5); poly(dortgen((2.35, 1.7, .03), (1, 0, 0), .38, .5), (232, 176, 120), 2, sabit=7.9e5)
    if gor['arka'] and 'eskizler' in E:
        for i, (x, y) in enumerate(((1.95, 2.3), (2.4, 2.38), (2.85, 2.28), (3.0, 1.55))):
            poly(dortgen((x, y, .03), (1, 0, 0), .3, .24), (250, 247, 238), 3, sabit=7.8e5)
    if gor['arka'] and 'firca_kavanozu' in E:
        for P in kutu(.25, 1.6, .95, .99, .0, .22): poly(P, WOOD, 4)                      # raf
        for i, c in enumerate([BLUE, RED, GOLD, GREEN, (120, 120, 130)]):
            x = .4 + i * .27
            for P in kutu(x - .06, x + .06, .99, 1.13, .06, .16): poly(P, (196, 204, 210) if i % 2 else (176, 150, 120), 3)
            cizgi(v(x - .02, 1.1, .11), v(x - .05, 1.32, .11), 5, WOOD); cizgi(v(x + .02, 1.1, .11), v(x + .05, 1.3, .11), 5, c)
    if gor['arka'] and 'yasli_tuvaller' in E:
        for i, h in enumerate((.95, .8, .7)):                                              # arka duvara yaslı tuvaller
            x = .35 + i * .14
            P = [v(x, 0, .4), v(x + .7, 0, .4), v(x + .7, h, .08), v(x, h, .08)]; poly(P, CANVAS if i == 2 else TAN, 4)
    if 'palet' in E and 'kitaplik' not in E:
        for P in kutu(.05, .55, .72, .77, 1.1, 2.3): poly(P, (176, 132, 86), 4)                # sol duvarda boya masası
        for x, z in ((.1, 1.15), (.5, 1.15), (.5, 2.25), (.1, 2.25)): cizgi(v(x, .72, z), v(x, 0, z), 6)
        for i, c in enumerate([RED, BLUE, GOLD, GREEN, (60, 60, 70)]):
            for P in kutu(.15 + (i % 2) * .18, .25 + (i % 2) * .18, .77, .8, 1.25 + i * .2, 1.38 + i * .2): poly(P, c, 2)
        for P in kutu(.2, .4, .77, 1.0, 2.0, 2.2): poly(P, (190, 200, 206), 3)
        for i, c in enumerate([BLUE, RED, GOLD]): cizgi(v(.25 + i * .06, .98, 2.1), v(.22 + i * .09, 1.28, 2.1), 5, c)
    if kam.ad.endswith('SAHNE'):                                   # seyirci: sahne ağzı (önde döşeme, yan perdeler, üst saçak)
        poly([v(-.8, 0, DER), v(GEN + .8, 0, DER), v(GEN + .8, 0, DER + .9), v(-.8, 0, DER + .9)], (150, 104, 60), 6, sabit=1e6 + 1)
        poly([v(-.8, -.6, DER + .9), v(GEN + .8, -.6, DER + .9), v(GEN + .8, 0, DER + .9), v(-.8, 0, DER + .9)], (96, 64, 40), 6, sabit=.5)
        for xa, xb in ((-1.4, .35), (GEN - .35, GEN + 1.4)):
            poly([v(xa, -.6, DER + .5), v(xb, -.6, DER + .5), v(xb, 3.6, DER + .5), v(xa, 3.6, DER + .5)], (112, 28, 36), 7, sabit=.4)
        poly([v(-1.4, 2.62, DER + .45), v(GEN + 1.4, 2.62, DER + .45), v(GEN + 1.4, 3.6, DER + .45), v(-1.4, 3.6, DER + .45)], (128, 34, 42), 7, sabit=.3)
    return L

# ---------------- perde dokusu (krem zemin, turuncu çiçek, koyu kahve örgü bordür, püskül; benzer ama özgün) ----------------
def perde_doku():
    w_, h_ = 300, 1400; im = Image.new('RGB', (w_, h_), (234, 230, 206)); d = ImageDraw.Draw(im); r = np.random.default_rng(4)
    KAH, TUR = (74, 48, 36), (226, 104, 44)
    for cy in range(80, 1050, 230):                                 # sap ve çiçekler
        cx = 70 + (cy // 230 % 2) * 150
        d.line([(cx - 60, cy + 120), (cx, cy + 40), (cx + 40, cy - 30)], fill=KAH, width=7)
        d.line([(cx, cy + 40), (cx - 40, cy + 10)], fill=KAH, width=5)
        d.polygon([(cx + 40, cy - 30), (cx + 100, cy - 70), (cx + 120, cy - 20), (cx + 95, cy + 15), (cx + 60, cy + 5)], fill=TUR)
        for k in range(3): d.line([(cx + 60 + k * 12, cy - 40 + k * 8), (cx + 110, cy - 30 + k * 18)], fill=(250, 170, 110), width=3)
    yb = 1120; d.rectangle([0, yb, w_, yb + 150], fill=(238, 234, 220))
    for x in range(0, w_ + 60, 60):                                 # örgü bordür (iç içe halkalar, noktalı)
        for yy in (yb, yb + 130):
            d.ellipse([x - 34, yy - 24, x + 34, yy + 24], outline=KAH, width=7)
            d.ellipse([x - 14, yy - 10, x + 14, yy + 10], outline=KAH, width=3)
    for x in range(10, w_, 22): d.line([(x, yb + 30), (x, yb + 105)], fill=KAH, width=2)
    for x in range(20, w_, 44):                                     # püsküller
        d.ellipse([x - 9, yb + 160, x + 9, yb + 180], fill=KAH)
        for k in range(-3, 4): d.line([(x, yb + 178), (x + k * 3, yb + 240)], fill=KAH, width=3)
    for x in range(0, w_, 26): d.line([(x, 0), (x, yb)], fill=(214, 208, 184), width=6)   # kıvrım gölgeleri
    return im
PERDE = perde_doku()

def perspektif(src, dst4, im):
    """src görüntüyü ekrandaki dörtgene (sol alt, sağ alt, sağ üst, sol üst) yerleştir"""
    w_, h_ = src.size; S = [(0, h_), (w_, h_), (w_, 0), (0, 0)]
    M = []; B = []
    for (x, y), (u, w2) in zip(dst4, S):
        M += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -w2 * x, -w2 * y]]; B += [u, w2]
    c = np.linalg.solve(np.array(M), np.array(B))
    tr = src.transform((W, H), Image.PERSPECTIVE, tuple(c), Image.BICUBIC)
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).polygon(dst4, fill=255)
    im.paste(tr, (0, 0), m)
    k = A.Kalem(ImageDraw.Draw(im), 3); k.poly(dst4, outline=INK, w=4, jit=.4)

def isik_lekesi(kam, im, guc):
    """pencereden giren güneş: pencere köşeleri güneş yönünde yere izdüşer"""
    d = nz(v(-.45, -.6, 1)); x0, x1, y0, y1 = PENCERE
    pts = []
    for p in (v(x0, y0, 0), v(x1, y0, 0), v(x1, y1, 0), v(x0, y1, 0)):
        tt = -p[1] / d[1]; pts.append(p + d * tt)
    Q = kirp([kam.kam(p) for p in pts])
    if len(Q) < 3: return im
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).polygon([kam.ekran(q) for q in Q], fill=int(255 * guc)); m = m.filter(ImageFilter.GaussianBlur(10))
    return Image.composite(Image.new('RGB', (W, H), (255, 238, 186)), im, m)

def ciz(kam, t=0):
    im = Image.new('RGB', (W, H), (34, 28, 26) if kam.ad.endswith('SAHNE') else DUVAR); d = ImageDraw.Draw(im); k = A.Kalem(d, 7)
    L = sorted(sahne(kam, t), key=lambda e: -e[0])
    yer = False
    for z, f in L:
        if not yer and z < 1e5: im = isik_lekesi(kam, im, .5); d = ImageDraw.Draw(im); k = A.Kalem(d, 8); yer = True
        if isinstance(f, tuple): perspektif(PERDE, f[1], im); d = ImageDraw.Draw(im); k = A.Kalem(d, 9)
        else: f(d, k)
    if kam.ad.endswith('SAHNE'):                                    # önde seyirci başları (karanlık siluet)
        d = ImageDraw.Draw(im)
        for i in range(9):
            x = 40 + i * 128 + (i % 2) * 30; y = 1700 + (i % 3) * 22
            d.ellipse([x - 62, y - 70, x + 62, y + 70], fill=(18, 15, 14)); d.rectangle([x - 110, y + 40, x + 110, H], fill=(18, 15, 14))
    if kam.ad.endswith('PENCERE'):                                  # kameranın önünde pencere kasası ve iki yana açılmış perde
        perspektif(PERDE, [(0, 1850), (150, 1850), (170, 70), (0, 70)], im); perspektif(PERDE, [(930, 1850), (1080, 1850), (1080, 70), (910, 70)], im)
        d = ImageDraw.Draw(im); k = A.Kalem(d, 31)
        for q in ([(0, 0), (W, 0), (W, 60), (0, 60)], [(0, 1860), (W, 1860), (W, H), (0, H)], [(0, 0), (40, 0), (40, H), (0, H)], [(W - 40, 0), (W, 0), (W, H), (W - 40, H)]):
            k.poly(q, fill=(236, 232, 222), outline=INK, w=6, jit=.5)
    # kâğıt dokusu ve ışık seviyesi (pencere tarafı daha aydınlık)
    doku = np.asarray(PAPER0.convert('L'), float) / 235
    a = np.asarray(im, float) * doku[:, :, None] * kam.isik
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

KAMERALAR = [
    Kamera('KAM 2 · PENCERE', (4.5, 1.8, .12), (1.5, .6, 3.0), 700, isik=1.1),      # pencereden içeri: tuvalin arkası, aydınlık
    Kamera('KAM 3 · ARKA', (TABURE[0] - .9, 1.7, TABURE[2] + 1.6), (TUVAL_C[0], 1.15, TUVAL_C[2]), 1000, isik=.97),
    Kamera('KAM 4 · SAHNE', (2.5, 1.3, 13.0), (2.65, 1.0, 1.85), 2600, isik=1.0),   # seyirci: uzaktan uzun lens, 4. duvardan bakış
]
SEYIRCI = 2
PLAN = [(0, 1.8, 0), (1.8, 5.4, 1), (5.4, DUR + 1, 2)]           # arka kamera oturana kadar, oturunca seyirci açısı
YURU, OTUR_T = 4.6, .8

# ---------------- karakter yolu (3B) ----------------
KAPI = v(2.6, 0, DER - .3)
def yol(t):
    """dünya konumu (ayak), bakış yönü (xz), hal"""
    if t < YURU:
        u = min(1, t / YURU); u = u * u * (3 - 2 * u)
        p = KAPI + (TABURE + v(.1, 0, .35) - KAPI) * u
        yon = nz((TABURE - KAPI) * v(1, 0, 1)); return p, yon, 'yuru', t
    k = min(1, (t - YURU) / OTUR_T)
    return TABURE.copy(), nz((TUVAL_C - TABURE) * v(1, 0, 1)), 'otur', k

def karakter_bilgisi():
    out = []
    for i in range(int(DUR * FPS)):
        t = i / FPS; ci = [c for a, b, c in PLAN if a <= t < b][0]; kam = KAMERALAR[ci]
        p, yon, hal, x = yol(t)
        q = kam.kam(p)
        ayak = kam.ekran(q); pxm = kam.f / q[2]                       # metre başına piksel (o derinlikte)
        kalca = kam.izd(p + v(0, .66, 0))
        sx, sz = yon @ kam.R, yon @ kam.F                           # yüz yönü: ekranda sağa mı, kameradan uzağa mı
        out.append(dict(t=t, kam=ci, ad=kam.ad, ayak=ayak, kalca=kalca, pxm=pxm, sx=float(sx), sz=float(sz), hal=hal, x=float(x)))
    return out

def ciz_on(kam, zc):
    """karakterden daha yakın nesneler (saydam katman): karakterin önünde kalırlar"""
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); k = A.Kalem(d, 7)
    for z, f in sorted(sahne(kam, 0), key=lambda e: -e[0]):
        if z >= zc - .05 or isinstance(f, tuple): continue
        f(d, k)
    a = np.asarray(im, float); doku = np.asarray(PAPER0.convert('L'), float) / 235
    a[:, :, :3] *= doku[:, :, None] * kam.isik
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')

if __name__ == '__main__':
    os.makedirs(f'{OUT}/arka', exist_ok=True)
    for i, kam in enumerate(KAMERALAR): ciz(kam).save(f'{OUT}/arka/kam{i + 1}.jpg', quality=93)
    K = karakter_bilgisi(); json.dump(K, open(f'{OUT}/kamera.json', 'w'))
    os.makedirs(f'{OUT}/arka/on', exist_ok=True)
    for i, k in enumerate(K):                                       # her kare: karakterin önünde kalan nesneler
        kam = KAMERALAR[k['kam']]; p, _, _, _ = yol(k['t']); ciz_on(kam, kam.kam(p + v(0, .8, 0))[2]).save(f'{OUT}/arka/on/{i:04d}.png')
    print('ok')
