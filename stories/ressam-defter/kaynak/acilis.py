# Sabit açılış (defter) + canlı yayın kameraları (kulis, atölye girişi): arka plan kareleri (PIL).
# 0–2,6 sn  masada kapalı günlük, kapak yavaşça açılır (sessiz)
# 2,9–7,4   tarihin altına yavaş yazı ve küçük karikatür (belirgin kalem sesi), kalem tutan el
# 7,4–8,3   karikatüre dalış, canlı yayına kesme
# 8,3–19    canlı yayın kameraları: KAM 1 kulis (oyuncu role hazırlanır, kamerayı fark edip camına tıklatır),
#           KAM 2–4 atölyeyi izleyiciye gösterir (tablolar, palet, tuval; eğik ve detay planlar), ressam girip oturur. Karakter, ışık (dimmer) ve yayın göstergeleri
#           cizgi.js'te; planlar acilis.json'da (iki taraf aynı kamera hesabını yapar)
# Kullanım (kaynak/ içinde): REC=1 KARAKTERSIZ=1 python3 acilis.py ../arka
import os, sys, math, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
os.environ.setdefault('REC', '1'); os.environ.setdefault('KARAKTERSIZ', '1')
import render as R
from multiprocessing import Pool

W, H, FPS = 1080, 1920, 24
P = json.load(open('../acilis.json'))          # zaman çizelgesi cizgi.js ile ortak
PRE = P['PRE']
INK, BLUE, GOLD, PAPER = R.INK, R.BLUE, R.GOLD, R.PAPER
RED, GREEN, WOOD, SKIN = (176, 64, 52), (70, 140, 90), (150, 104, 60), (240, 214, 186)
DESK, MAV = (190, 142, 96), (40, 52, 110)
BORDO = (122, 30, 44)                           # defter kapağı: Çay evi notları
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
    global FC, FCB, FCK, MASA, PANEL
    R.init()
    FC = ImageFont.truetype('fonts/Caveat.ttf', 78); FCB = ImageFont.truetype('fonts/Caveat.ttf', 96); FCK = ImageFont.truetype('fonts/Caveat.ttf', 60)
    for f in (FC, FCB, FCK):
        try: f.set_variation_by_axes([600])
        except Exception: pass
    MASA = masa_zemini()
    on = R.scene_img('studio', 0.0).convert('RGB')          # hikâyenin ilk karesi (altyazısız): ön duvar
    PANEL = {0: on, 'kulis': kulis()}
    if os.environ.get('PALET'): from palet import paletle; PANEL = {k: paletle(v) for k, v in PANEL.items()}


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
        d.polygon(q, fill=(236, 214, 214)); k.poly(q, outline=INK, w=5, jit=.4)
    else:
        w = (SAG - ORTA) * math.cos(fi); h = 1 + .06 * math.sin(fi)
        q = [(ORTA, UST), (ORTA + w, UST - (h - 1) * 600), (ORTA + w, ALT + (h - 1) * 600), (ORTA, ALT)]
        sh = int(30 * math.sin(fi))
        d.polygon(q, fill=tuple(max(0, c - sh) for c in BORDO)); k.poly(q, outline=INK, w=6, jit=.4)
        if w > 200:
            lx = ORTA + w * .5
            etk = [(lx - w * .36, 700), (lx + w * .36, 700), (lx + w * .36, 960), (lx - w * .36, 960)]
            k.poly(etk, fill=(250, 245, 232), outline=INK, w=4, jit=.4)
            if w > 400:
                for j_, sat in enumerate(("Çay evi", "notları")):
                    tw = d.textlength(sat, font=FCB); d.text((lx - tw / 2, 716 + j_ * 110), sat, font=FCB, fill=BORDO)
            k.line([(ORTA + w * .86, UST - 4), (ORTA + w * .86, ALT + 4)], 10, (40, 30, 30), jit=.3)   # lastik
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

def kulis():
    """tiyatro kulisi: ampullü ayna ve makyaj masası (sağda), kostüm askısı ve afiş (solda). Bere masada değil: cizgi.js çizer."""
    im = R.PAPERS[0].copy().convert('RGB')
    a = np.asarray(im, float) * np.array([.78, .72, .70]); im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))   # loş, sıcak duvar
    d = ImageDraw.Draw(im); k = Kalem(d, 7)
    k.line([(0, ZEMIN), (W, ZEMIN)], 7, INK)
    k.poly([(640, 520), (1000, 520), (1000, 980), (640, 980)], fill=(206, 214, 220), outline=INK, w=7)                 # ayna
    k.line([(680, 560), (760, 640)], 4, (240, 244, 246), jit=.3); k.line([(700, 600), (740, 640)], 4, (240, 244, 246), jit=.3)
    for i in range(6):                                                                                              # ampuller
        for x, y in [(620 + i * 0, 540 + i * 85), (1020, 540 + i * 85)]: k.circle((x, y), 15, fill=(252, 226, 140), outline=INK, w=3)
    for i in range(5): k.circle((680 + i * 70, 500), 15, fill=(252, 226, 140), outline=INK, w=3)
    k.poly([(600, 1070), (1060, 1070), (1060, 1100), (600, 1100)], fill=(150, 104, 60), outline=INK, w=6)             # masa
    k.line([(630, 1100), (630, ZEMIN)], 7); k.line([(1030, 1100), (1030, ZEMIN)], 7)
    k.poly([(700, 1068), (820, 1060), (826, 1040), (706, 1048)], fill=(250, 247, 238), outline=INK, w=3)              # senaryo
    d.text((728, 1030), "RESSAM", font=FCK.font_variant(size=34), fill=INK)
    k.poly([(900, 1070), (950, 1070), (946, 1000), (904, 1000)], fill=(200, 200, 205), outline=INK, w=4)               # fırça kavanozu
    for i, c in enumerate([BLUE, RED, GOLD]): k.line([(912 + i * 14, 1000), (900 + i * 22, 930)], 5, WOOD); k.circle((900 + i * 22, 926), 6, fill=c, outline=None)
    k.line([(80, 640), (340, 640)], 7); k.line([(100, 640), (90, ZEMIN)], 6); k.line([(320, 640), (330, ZEMIN)], 6)  # kostüm askısı
    for x0, col in [(120, (232, 226, 210)), (220, (170, 60, 50))]:
        k.line([(x0 + 40, 640), (x0 + 40, 668)], 4)
        k.poly([(x0, 668), (x0 + 80, 668), (x0 + 96, 980), (x0 - 16, 980)], fill=col, outline=INK, w=4)
    k.poly([(360, 420), (580, 420), (580, 620), (360, 620)], fill=(236, 226, 200), outline=INK, w=5)                  # afiş
    d.text((384, 440), "RESSAM", font=FCB.font_variant(size=56), fill=RED); d.text((386, 530), "perde 20:00", font=FCK.font_variant(size=48), fill=INK)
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

def kamera(im, z, cx, cy, aci=0.0):
    """yakınlaşma z, merkez (cx, cy), eğim aci (derece, Hollanda açısı); kenara taşmaz. cizgi.js'teki kam() ile aynı hesap"""
    z = max(z, 1.0)
    if abs(aci) < .01:
        w, h = W / z, H / z; x0, y0 = clamp(cx - w / 2, 0, W - w), clamp(cy - h / 2, 0, H - h)
        return im.copy() if z == 1.0 else im.crop((int(x0), int(y0), int(x0 + w), int(y0 + h))).resize((W, H), Image.BICUBIC)
    a = math.radians(abs(aci)); f = math.cos(a) + H / W * math.sin(a)        # eğik planda köşeler boş kalmasın: daha geniş kırp, döndür, ortadan kes
    w, h = W * f / z, H * f / z; x0, y0 = clamp(cx - w / 2, 0, W - w), clamp(cy - h / 2, 0, H - h)
    big = im.crop((int(x0), int(y0), int(x0 + w), int(y0 + h))).resize((int(W * f), int(H * f)), Image.BICUBIC)
    big = big.rotate(aci, resample=Image.BICUBIC)
    l, u = (big.width - W) // 2, (big.height - H) // 2
    return big.crop((l, u, l + W, u + H))

def eskiz(im):
    """hayal hâli: renkli karenin kenarları mavi mürekkep çizgisi, zemin defter sayfası"""
    g = im.convert('L').filter(ImageFilter.GaussianBlur(3)).filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 9 else 0).filter(ImageFilter.MaxFilter(3))
    sayfa = Image.new('RGB', im.size, (250, 247, 238)); d = ImageDraw.Draw(sayfa)
    for y in range(40, H, 80): d.line([(0, y), (W, y)], fill=(214, 224, 238), width=2)
    return Image.composite(Image.new('RGB', im.size, MAV), sayfa, g)

def sarsinti(t, el):
    """elde kamera kayması + parmak tıklamasında sarsıntı (cizgi.js'te aynısı)"""
    dx = el * (5 * math.sin(2.1 * t) + 3 * math.sin(3.7 * t + 1)); dy = el * (4 * math.sin(1.7 * t + 2) + 2 * math.sin(4.3 * t))
    for ti in P['dokun']:
        if t > ti: k = math.exp(-(t - ti) * 14); dx += 9 * k * math.sin(70 * (t - ti)); dy += 6 * k * math.cos(55 * (t - ti))
    return dx, dy

def plan(t):
    for p in P['planlar']:
        if p['t'][0] <= t < p['t'][1]: return p
    return P['planlar'][-1]

def plan_kamera(p, t):
    u = ease(seg(t, *p['t'])); dx, dy = sarsinti(t, p['el'])
    return lerp(*p['z'], u), lerp(p['c'][0][0], p['c'][1][0], u) + dx, lerp(p['c'][0][1], p['c'][1][1], u) + dy, lerp(*p.get('aci', [0, 0]), u)

def kare(i):
    t = i / FPS
    d0, d1 = P['dalis']
    if t < d1:
        im, nk = defter(t)
        z = lerp(1.0, 1.18, ease(seg(t, P['kapak'][1], P['tarih'][0] + .3)))
        cy = lerp(960, 900, ease(seg(t, P['kapak'][1], P['tarih'][0] + .3)))
        dz = ease(seg(t, d0, d1))                                 # karikatüre dalış, sonra canlı yayına kesme
        im = kamera(im, lerp(z, 4.2, dz), lerp(540, nk[0], dz), lerp(cy, nk[1] - 40, dz))
        if t > d1 - .25: im = Image.blend(im, Image.new('RGB', (W, H), (250, 247, 238)), seg(t, d1 - .25, d1))
        return im
    p = plan(t); z, cx, cy, aci = plan_kamera(p, t)
    return kamera(PANEL[p['panel']], z, cx, cy, aci)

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
