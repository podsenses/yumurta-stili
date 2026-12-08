# Sabit açılış (defter) + 360° kamera geçişi: arka plan kareleri (PIL).
# 0–1,7 sn  masada kapalı günlük, kapak açılır (sayfa sesi)
# 1,7–4,2   tarihin altına yazı ve küçük karikatür (kalem sesi), kalem tutan el
# 4,2–5,1   karikatüre dalış, defterden çıkış: sayfa atölyeye dönüşür
# 5,1–7,9   atölyede 360° kamera (dört duvar panoraması + dönen halı); karakter cizgi.js'te
# 7,9–9,0   kamera durur, ressam taburesine yürüyüp oturur (arka = hikâyenin ilk karesi)
# Kullanım (kaynak/ içinde): REC=1 KARAKTERSIZ=1 python3 acilis.py ../arka
import os, sys, math, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
os.environ.setdefault('REC', '1'); os.environ.setdefault('KARAKTERSIZ', '1')
import render as R
from multiprocessing import Pool

W, H, FPS = 1080, 1920, 24
P = json.load(open('../acilis.json'))          # zaman çizelgesi cizgi.js ile ortak
PRE = P['PRE']
INK, BLUE, GOLD, PAPER = R.INK, R.BLUE, R.GOLD, R.PAPER
RED, GREEN, WOOD, SKIN = (176, 64, 52), (70, 140, 90), (150, 104, 60), (240, 214, 186)
DESK, MAV = (190, 142, 96), (40, 52, 110)
ZEMIN = 1320                                    # ekrandaki zemin çizgisi (render.py: FLOOR + OY)
clamp, seg, ease, lerp = R.clamp, R.seg, R.ease, R.lerp


class Kalem:                                    # render.Pen'in OY kaydırmasız eşi
    def __init__(s, d, seed): s.d = d; s.r = np.random.default_rng(seed)
    def j(s, p, a): return (p[0] + s.r.normal(0, a), p[1] + s.r.normal(0, a))
    def line(s, pts, w=7, c=INK, jit=1.4, frac=1.0):
        pts = R.partial(pts, frac)
        if len(pts) < 2: return
        pts = [s.j(p, jit) for p in pts]; s.d.line(pts, fill=c, width=int(w), joint='curve')
        for p in (pts[0], pts[-1]): s.d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=c)
    def poly(s, pts, fill=None, outline=INK, w=6, jit=1.0):
        pts = [s.j(p, jit) for p in pts]
        if fill: s.d.polygon(pts, fill=fill)
        if outline: s.d.line(pts + [pts[0]], fill=outline, width=int(w), joint='curve')
    def circle(s, c, r, fill=None, outline=INK, w=5):
        pts = [(c[0] + r * math.cos(a), c[1] + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 40)]
        s.poly(pts, fill=fill, outline=outline, w=w, jit=.5)


def init():
    global FC, FCB, FCK, MASA, PANEL, STRIP
    R.init()
    FC = ImageFont.truetype('fonts/Caveat.ttf', 78); FCB = ImageFont.truetype('fonts/Caveat.ttf', 96); FCK = ImageFont.truetype('fonts/Caveat.ttf', 60)
    for f in (FC, FCB, FCK):
        try: f.set_variation_by_axes([600])
        except Exception: pass
    MASA = masa_zemini()
    on = R.scene_img('studio', 0.0).convert('RGB')          # hikâyenin ilk karesi (altyazısız): ön duvar
    PANEL = [on, kitaplik(), kapi(), tuvaller()]
    STRIP = np.concatenate([np.asarray(p) for p in PANEL + [on]], axis=1)


# ---------------- masa ve defter ----------------
def masa_zemini():
    r = np.random.default_rng(5); y = np.arange(H)[:, None]; x = np.arange(W)[None, :]
    lif = np.sin(y / 9 + 3 * np.sin(x / 210) + r.normal(0, .02, (1, W))) * 6 + r.normal(0, 3, (H, W))
    vig = 1 - .25 * (((x - W / 2) / (W / 2)) ** 2 + ((y - H / 2) / (H / 2)) ** 2)
    a = (np.array(DESK)[None, None, :] + lif[:, :, None]) * vig[:, :, None]
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    k = Kalem(d, 3)
    for yy in (180, 610, 1580, 1790): k.line([(0, yy), (W, yy + 6)], 3, (160, 112, 70), jit=.6)
    return im

SOL, ORTA, SAG, UST, ALT = 70, 150, 960, 330, 1600   # ORTA = sırt; sayfa ORTA..SAG, kapak sırtın etrafında sola döner

def sayfa_cizgileri(d, x0, x1, a=1.0):
    for y in range(UST + 150, ALT - 30, 80): d.line([(x0 + 24, y), (x1 - 24, y)], fill=R.mix((150, 178, 214), a, base=(250, 247, 238)), width=3)
    d.line([(x0 + 90, UST + 20), (x0 + 90, ALT - 20)], fill=R.mix((222, 120, 110), a, base=(250, 247, 238)), width=3)

TARIH = "8 Aralık 2026"
SATIR = ["Bugün aklıma", "bir ressam geldi..."]

def yazi_ucu(d, metin, font, x, y, n):
    return (x + d.textlength(metin[:n], font=font), y + font.size * .78)

def el_kalem(k, uc, t):
    """yandan kalem tutan el; uc = kalemin ucu"""
    aci = math.radians(-34)
    ca, sa = math.cos(aci), math.sin(aci)
    T = lambda p: (uc[0] + p[0] * ca - p[1] * sa, uc[1] + p[0] * sa + p[1] * ca)
    k.line([T((26, 0)), T((300, 0))], 16, GOLD, jit=.2)
    k.line([T((240, 0)), T((300, 0))], 16, (222, 120, 110), jit=.2)
    k.d.polygon([T((0, 0)), T((28, -8)), T((28, 8))], fill=(232, 205, 160)); k.d.polygon([T((0, 0)), T((10, -3)), T((10, 3))], fill=INK)
    el = [T(p) for p in [(120, -18), (180, -52), (260, -50), (310, -14), (300, 44), (226, 60), (164, 38), (112, 20), (96, 0)]]
    k.poly(el, fill=SKIN, outline=INK, w=6, jit=.4)
    for i in range(3): k.line([T((180 + i * 26, 42)), T((170 + i * 26, 30)), T((178 + i * 26, 20))], 4, INK, jit=.2)
    k.line([T((300, -40)), T((760, -190))], 7, INK, jit=.3); k.line([T((300, 42)), T((760, -60))], 7, INK, jit=.3)
    k.poly([T(p) for p in [(300, -40), (760, -190), (760, -60), (300, 42)]], fill=(47, 109, 181), outline=None, jit=0)   # kazak kolu (mavi)

def karikatur(k, u):
    """sağ sayfada küçük karikatür: tabure, ressam, şövale, palet"""
    parca = [
        ([(640, 1270), (740, 1270)], 6), ([(652, 1270), (644, 1350)], 5), ([(728, 1270), (736, 1350)], 5),
        ([(690, 1262), (700, 1170)], 6), ([(700, 1186), (760, 1226), (800, 1212)], 5), ([(690, 1262), (744, 1268), (750, 1344)], 5),
        ([(800, 1350), (850, 1030), (900, 1350)], 6), ([(790, 1060), (920, 1060), (920, 1210), (790, 1210), (790, 1060)], 6),
    ]
    for i, (pts, w) in enumerate(parca):
        f = seg(u, i / (len(parca) + 1), (i + 1) / (len(parca) + 1))
        if f > 0: k.line(pts, w, MAV, jit=.6, frac=f)
    if u > 6 / 9:
        f = seg(u, 6 / 9, 8 / 9); k.circle((704, 1130), 34 * (.4 + .6 * f), outline=MAV, w=5)
    if u > 8 / 9: k.d.ellipse([840, 1126, 860, 1146], fill=BLUE)
    return (720, 1200)

def defter(t):
    im = MASA.copy(); d = ImageDraw.Draw(im); k = Kalem(d, int(t * 8))
    ac = ease(seg(t, P['kapak'][0], P['kapak'][1])); fi = ac * math.pi
    d.rectangle([ORTA + 14, UST + 18, SAG + 14, ALT + 18], fill=(120, 84, 52))
    # sağ sayfa (bugünün sayfası)
    d.rectangle([ORTA, UST, SAG, ALT], fill=(250, 247, 238)); sayfa_cizgileri(d, ORTA, SAG)
    k.line([(ORTA, UST), (SAG, UST), (SAG, ALT), (ORTA, ALT)], 4, INK, jit=.4)
    uc = None
    # tarih ve satırlar yazılarak belirir
    x0, y0 = ORTA + 140, UST + 50
    nt = int(len(TARIH) * seg(t, *P['tarih']))
    d.text((x0, y0), TARIH[:nt], font=FCB, fill=MAV)
    if 0 < nt < len(TARIH) or P['tarih'][0] < t < P['tarih'][1]: uc = yazi_ucu(d, TARIH, FCB, x0, y0, nt)
    if t > P['tarih'][1]:
        ul = seg(t, P['tarih'][1], P['tarih'][1] + .25)
        k.line([(x0 - 4, y0 + 104), (x0 + 150, y0 + 100), (x0 + 360 * ul + .1, y0 + 106)], 5, (222, 120, 110), jit=.5)
    a, b = P['satir']; L = sum(len(s) for s in SATIR); n = int(L * seg(t, a, b)); yy = UST + 218
    for s in SATIR:
        m = max(0, min(len(s), n)); d.text((x0, yy), s[:m], font=FC, fill=MAV)
        if a < t < b and 0 < n <= len(s): uc = yazi_ucu(d, s, FC, x0, yy, m)
        n -= len(s); yy += 80
    ku = seg(t, *P['karikatur'])
    nk = karikatur(k, ku) if ku > 0 else (720, 1200)
    if P['karikatur'][0] < t < P['karikatur'][1]:
        uc = (lerp(660, 860, (math.sin(t * 7) + 1) / 2), lerp(1260, 1080, seg(t, *P['karikatur'])))
    # sol taraf: kapak içi / kapalı kapak
    if ac > .5:
        w = (SAG - ORTA) * -math.cos(fi); h = 1 + .06 * math.sin(fi)
        q = [(ORTA - w, UST - (h - 1) * 600), (ORTA, UST), (ORTA, ALT), (ORTA - w, ALT + (h - 1) * 600)]
        d.polygon(q, fill=(208, 224, 240)); k.poly(q, outline=INK, w=5, jit=.4)
    else:
        w = (SAG - ORTA) * math.cos(fi); h = 1 + .06 * math.sin(fi)
        q = [(ORTA, UST), (ORTA + w, UST - (h - 1) * 600), (ORTA + w, ALT + (h - 1) * 600), (ORTA, ALT)]
        sh = int(30 * math.sin(fi))
        d.polygon(q, fill=tuple(max(0, c - sh) for c in BLUE)); k.poly(q, outline=INK, w=6, jit=.4)
        if w > 200:
            lx = ORTA + w * .5
            etk = [(lx - w * .32, 760), (lx + w * .32, 760), (lx + w * .32, 900), (lx - w * .32, 900)]
            k.poly(etk, fill=(250, 247, 238), outline=INK, w=4, jit=.4)
            if w > 330: d.text((lx - 105, 770), "GÜNLÜK", font=FCB, fill=MAV)
            k.line([(ORTA + w * .86, UST - 4), (ORTA + w * .86, ALT + 4)], 10, RED, jit=.3)   # lastik
    k.line([(ORTA, UST), (ORTA, ALT)], 6, INK, jit=.3)
    # masadaki kalem (el almadan önce)
    if t < P['tarih'][0] - .2: k.line([(200, 1640), (520, 1700)], 16, GOLD, jit=.2)
    elif uc is None: uc = (lerp(x0 + 400, 860, seg(t, P['satir'][1], P['karikatur'][0])), UST + 330) if t < P['karikatur'][0] else (900, 1300)
    if t >= P['tarih'][0] - .2 and t < P['cikis'][0] + .3:
        gir = seg(t, P['tarih'][0] - .2, P['tarih'][0] + .1)
        hx, hy = uc[0] + 2.5 * math.sin(t * 41), uc[1] + 2.5 * math.cos(t * 37)
        el_kalem(k, (lerp(hx + 500, hx, gir), lerp(hy + 400, hy, gir)), t)
    return im, nk

# ---------------- atölye panelleri (hikâyenin ilk karesiyle aynı kâğıt ve zemin) ----------------
def bos_panel(seed):
    im = R.PAPERS[seed % 3].copy().convert('RGB'); d = ImageDraw.Draw(im); k = Kalem(d, seed)
    k.line([(0, ZEMIN), (W, ZEMIN)], 7, INK); return im, d, k

def kitaplik():
    im, d, k = bos_panel(1)
    k.poly([(160, 520), (560, 520), (560, ZEMIN), (160, ZEMIN)], fill=(214, 186, 140), outline=INK, w=7)
    r = np.random.default_rng(2); renk = [BLUE, RED, GOLD, GREEN, (120, 84, 52), (230, 222, 205)]
    for i, y in enumerate([700, 880, 1060, 1240]):
        k.line([(166, y), (554, y)], 7, INK)
        x = 180
        while x < 530:
            bw = int(r.integers(22, 40)); bh = int(r.integers(110, 165)); egik = (x > 470 and i == 1)
            q = [(x, y), (x + bw, y), (x + bw, y - bh), (x, y - bh)] if not egik else [(x, y), (x + bw, y), (x + bw + 50, y - bh + 10), (x + 50, y - bh)]
            k.poly(q, fill=renk[int(r.integers(len(renk)))], outline=INK, w=3, jit=.4); x += bw + 2
    # duvarda küçük çerçeve ve saksı
    R.golden_frame(R.Pen(d, 4), 800, 560 - R.OY, 120, 86, 0, 1.0, sparkle=False)
    k.poly([(760, ZEMIN), (840, ZEMIN), (850, 1210), (750, 1210)], fill=(196, 110, 70), outline=INK, w=5)
    for a in (-50, -20, 10, 40): k.line([(800, 1210), (800 + 120 * math.sin(math.radians(a)), 1210 - 150 * math.cos(math.radians(a)))], 7, GREEN)
    return im

def kapi():
    im, d, k = bos_panel(2)
    k.poly([(400, 640), (700, 640), (700, ZEMIN), (400, ZEMIN)], fill=(196, 150, 104), outline=INK, w=7)
    k.poly([(430, 680), (670, 680), (670, 940), (430, 940)], outline=INK, w=4); k.poly([(430, 990), (670, 990), (670, 1280), (430, 1280)], outline=INK, w=4)
    k.circle((662, 1010), 12, fill=GOLD, outline=INK, w=3)
    k.line([(820, 700), (900, 700)], 7, INK); k.line([(850, 700), (850, 740)], 5, INK)
    k.poly([(838, 736), (866, 736), (900, 980), (880, 990), (850, 800), (820, 990), (800, 980)], fill=RED, outline=INK, w=4)   # askıda atkı
    k.line([(200, 600), (200, 700)], 6, INK); k.poly([(150, 700), (250, 700), (230, 640), (170, 640)], fill=GOLD, outline=INK, w=5)   # duvar lambası
    return im

def tuvaller():
    im, d, k = bos_panel(3)
    for x0, w_, h_, eg in [(160, 300, 420, 10), (380, 240, 330, 14), (640, 360, 520, 8)]:   # duvara yaslanmış, hiç başlanmamış tuvaller
        q = [(x0, ZEMIN), (x0 + w_, ZEMIN), (x0 + w_ + eg * 6, ZEMIN - h_), (x0 + eg * 6, ZEMIN - h_)]
        k.poly(q, fill=(251, 248, 241), outline=INK, w=6)
    k.poly([(620, 380), (900, 380), (900, 560), (620, 560)], fill=(210, 224, 233), outline=INK, w=7)
    k.line([(760, 384), (760, 556)], 6); k.line([(624, 470), (896, 470)], 6)
    k.poly([(900, ZEMIN), (990, ZEMIN), (1000, 1190), (890, 1190)], fill=(150, 160, 170), outline=INK, w=5)   # fırça kovası
    for i, c in enumerate([BLUE, RED, GOLD, GREEN]): k.line([(915 + i * 18, 1190), (900 + i * 26, 1060)], 6, WOOD); k.circle((900 + i * 26, 1056), 7, fill=c, outline=None)
    return im

def panorama(th, guc=.28):
    """th: 0..360. Silindir içinde dönen kamera: kenarlar sıkışır, ortadaki duvar yakın."""
    N = 4 * W; X = np.arange(W) - W / 2
    src = (th / 360 * N + W / 2 + X * (1 + guc * (X / (W / 2)) ** 2)).astype(int) % N
    return Image.fromarray(STRIP[:, src])

def hali(im, th, a):
    if a <= 0: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); k = Kalem(d, int(th))
    cx, cy, rx, ry = 540, ZEMIN + 30, 330, 64
    al = int(255 * a)
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=RED + (al,))
    d.ellipse([cx - rx * .8, cy - ry * .8, cx + rx * .8, cy + ry * .8], fill=(196, 92, 70, al))
    for i in range(12):                                         # halının ışınları kamerayla döner
        ang = math.radians(i * 30 - th)
        p = (cx + rx * .8 * math.cos(ang), cy + ry * .8 * math.sin(ang))
        d.line([(cx, cy), p], fill=GOLD + (al,), width=4)
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=INK + (al,), width=5)
    im.paste(lay, (0, 0), lay)

def kamera(im, z, cx, cy):
    if z <= 1.001: return im
    w, h = W / z, H / z; x0, y0 = clamp(cx - w / 2, 0, W - w), clamp(cy - h / 2, 0, H - h)
    return im.crop((int(x0), int(y0), int(x0 + w), int(y0 + h))).resize((W, H), Image.BICUBIC)

def kare(i):
    t = i / FPS
    c0, c1 = P['cikis']; o0, o1 = P['orbit']
    if t < c0 + (c1 - c0) * .6:
        im, nk = defter(t)
        z = lerp(1.0, 1.18, ease(seg(t, P['kapak'][1], P['tarih'][0] + .3)))
        cx, cy = 540, lerp(960, 900, ease(seg(t, P['kapak'][1], P['tarih'][0] + .3)))
        dz = ease(seg(t, c0, c1)) ** 1.6
        im = kamera(im, lerp(z, 5.5, dz), lerp(cx, nk[0], dz), lerp(cy, nk[1], dz))
        if t > c0 + (c1 - c0) * .35:                            # defterden çıkış: sayfa beyazlaşır ve atölye belirir
            b = seg(t, c0 + (c1 - c0) * .35, c0 + (c1 - c0) * .6)
            im = Image.blend(im, PANEL[0], b)
        return im
    if t < o0 or t >= o1: return PANEL[0].copy()
    u = ease(seg(t, o0, o1)); th = 360 * u
    im = panorama(th, .28 * math.sin(math.pi * u)).copy()       # bükülme baştan ve sondan sıfır: hikâyenin ilk karesine dikişsiz bağlanır
    hali(im, th, seg(t, o0, o0 + .3) * (1 - seg(t, o1 - .3, o1)))
    return im

def work(i): return kare(i).convert('RGB').tobytes()

if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    if len(sys.argv) > 2 and sys.argv[2] == 'still':
        init()
        for ts in sys.argv[3:]: kare(int(float(ts) * FPS)).convert('RGB').save(f'{out}/acilis_{ts}.png')
        sys.exit()
    n = int(round(PRE * FPS))
    with Pool(4, initializer=init) as pool:
        for i, b in enumerate(pool.imap(work, range(n), chunksize=4)):
            Image.frombytes('RGB', (W, H), b).save(f'{out}/{i:05d}.jpg', quality=93)
    print('ok acilis', n)
