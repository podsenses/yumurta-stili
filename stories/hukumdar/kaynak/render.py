# Hükümdar — sahneler (PIL): kâğıt, kalem çizgisi, taht salonu, bilge, ev ve ateş, zincir, altyazı.
# Karakterler (hükümdar, şövalye, bilge) ve onlara takılı eşyalar (taç, miğfer, kılıç, meşale, zincir, öfke balonları)
# ayrı katmanda: stories/hukumdar/cizgi.js. Bu dosya ressam-klasik/kaynak/render.py kalıbından türedi.
#   REC=1 KARAKTERSIZ=1 SAHNE=../sahne.json KARELER=../arka python render.py
import numpy as np, math, subprocess, sys, json, os
KAYNAMA = os.environ.get('KAYNAMA') == '1'      # 2026-12-08: titreme varsayılan kapalı
from PIL import Image, ImageDraw, ImageFont
from multiprocessing import Pool

W, H, FPS = 1080, 1920, 24
OY = 70
PAPER = (239, 231, 215); INK = (43, 38, 34); BLUE = (47, 109, 181)
GOLD = (205, 160, 55); GOLDL = (238, 210, 128); CANVAS = (251, 248, 241)
GREY = (150, 145, 138); TAN = (222, 203, 168); SUN = (232, 150, 84); FIRE = (226, 108, 52)

GROUPS = [
    (["Hükümdar,", "kendisine hakaret eden şövalyeye", "her bağırdığında"], 1.0),
    (["aslında onun kılıcına", "kendi elini uzatıyordu."], 2.0),
    (["Bilge ise sessiz kalarak,", "şövalyenin kendi öfkesinde", "boğulmasını izledi."], 1.0),
    (["Başkasının yaktığı ateşle", "ısınmaya kalkan,", "evini kül eder."], 2.0),
    (["Tepki vermek", "zincire vurulmaktır;", "tavır almak ise"], 1.0),
    (["o zinciri koparacak", "iradeyi kuşanmaktır."], 0.0),
]
NG = len(GROUPS)
LEAD, SLASH, TAIL = 1.6, 0.45, 5.0
T, C, E = [], [], []          # grup başı, parça başları, konuşma sonu (kayıt yoksa tahmini)
t = LEAD
for chunks, pause in GROUPS:
    T.append(t); cs = []
    for i, ch in enumerate(chunks):
        cs.append(t); t += 0.6 + 0.36 * len(ch.split())
        if i < len(chunks) - 1: t += SLASH
    C.append(cs); E.append(t); t += pause
DUR = E[-1] + TAIL
KS = os.environ.get('KARAKTERSIZ')
if os.environ.get('REC'):     # kayda hizalı zamanlama (zamanla.py)
    _j = json.load(open('timing_rec.json')); T, C, E, DUR = _j['T'], _j['C'], _j['E'], _j['DUR']
KEY = {"kılıcına", "elini", "sessiz", "öfkesinde", "ateşle", "kül", "zincire", "tavır", "iradeyi"}

def clamp(x, a=0., b=1.): return max(a, min(b, x))
def seg(t, a, b): return clamp((t - a) / (b - a)) if b > a else float(t >= a)
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def lerp(a, b, x): return a + (b - a) * x
def lp(p, q, x): return (lerp(p[0], q[0], x), lerp(p[1], q[1], x))
def mix(c, a, base=PAPER): a = clamp(a); return tuple(int(base[i] + (c[i] - base[i]) * a) for i in range(3))

# ---------------- sahne sabitleri (cizgi.js bunları sahne.json'dan okur) ----------------
FLOOR = 1250
THRONE_X = 250                 # hükümdarın oturduğu yer (kalça x); oturma yüksekliği bacak boyundan gelir
STONE_X = 300                  # bilgenin taşı
CAMP = (175, FLOOR)            # şövalyenin yaktığı kamp ateşi
HEARTH = (770, FLOOR - 84)     # meşalenin atıldığı ocak (taş ocağın üstü)
HOUSE = (575, 965)             # evin duvarları x aralığı
S_EV = None                    # ev sahnesinin olay zamanları (init'te T/C'den)
def ev_zaman():
    t0 = T[3]
    return dict(al=t0 + .45, yuru0=t0 + .85, yuru1=t0 + 1.6, birak=C[3][1] + .2, yan=C[3][2] - .05, coz=C[3][2] + .8, kul=C[3][2] + 2.0)
SNAP = None                    # zincirin koptuğu an
def kopma(): return C[5][1] - .35

# ---------------- kağıt ----------------
def paper(seed):
    r = np.random.default_rng(seed); base = np.array(PAPER, float)
    n = r.normal(0, 1, (H // 4, W // 4))
    img = Image.fromarray(((n - n.min()) / (n.max() - n.min()) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
    a = np.asarray(img, float) / 255 - .5
    fine = r.normal(0, 1, (H, W)) * 2.2
    yy, xx = np.mgrid[0:H, 0:W]; vig = 1 - .10 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    out = (base[None, None, :] + (a * 14 + fine)[:, :, None]) * vig[:, :, None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
PAPERS = None

# ---------------- kalem (titreşen çizgi) ----------------
def partial(pts, f):
    if f >= 1: return list(pts)
    if f <= 0 or len(pts) < 2: return []
    d = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]; L = sum(d) * f; out = [pts[0]]
    for i, s in enumerate(d):
        if L <= s:
            out.append(lp(pts[i], pts[i + 1], L / s if s else 0)); return out
        L -= s; out.append(pts[i + 1])
    return out

class Pen:
    def __init__(s, d, seed): s.d = d; s.r = np.random.default_rng(seed)
    # Titreme yok (Mehmet 2026-12-08): her çizgi saniyede 8 kez rastgele sapmayla yeniden çizilmez; KAYNAMA=1 eski davranış
    def j(s, p, a=1.8): return (p[0] + s.r.normal(0, a), p[1] + OY + s.r.normal(0, a)) if KAYNAMA else (p[0], p[1] + OY)
    def line(s, pts, w=8, c=INK, jit=1.8, frac=1.0):
        pts = partial(pts, frac)
        if len(pts) < 2: return
        pts = [s.j(p, jit) for p in pts]; s.d.line(pts, fill=c, width=int(w), joint='curve')
        for p in (pts[0], pts[-1]): s.d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=c)
    def poly(s, pts, fill=None, outline=INK, w=6, jit=1.2):
        pts = [s.j(p, jit) for p in pts]
        if fill: s.d.polygon(pts, fill=fill)
        if outline: s.d.line(pts + [pts[0]], fill=outline, width=int(w), joint='curve')
    def circle(s, c, r, fill=None, outline=INK, w=6, frac=1.0):
        n = 40; k = s.r.normal(0, 1, 3) if KAYNAMA else np.zeros(3)
        a = np.linspace(-math.pi / 2, -math.pi / 2 + 2 * math.pi * frac, max(2, int(n * frac) + 1))
        pts = [(c[0] + (r + k[0] * math.sin(2 * t + k[1])) * math.cos(t), c[1] + (r + k[0] * math.sin(2 * t + k[2])) * math.sin(t)) for t in a]
        pts = [s.j(p, .5) for p in pts]
        if fill and frac >= 1: s.d.polygon(pts, fill=fill)
        if outline: s.d.line(pts, fill=outline, width=int(w), joint='curve')

def rect(pen, x0, y0, x1, y1, w=7, c=INK, frac=1.0, fill=None):
    if fill and frac >= 1: pen.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill=fill, outline=None)
    pen.line([(x0, y1), (x0, y0), (x1, y0), (x1, y1), (x0, y1)], w, c, frac=frac)

# ---------------- ateş ----------------
def flame(pen, x, y, h, t, seed, a=1.0):
    """kalemle çizilmiş alev: dalgalanan damla, içte sarı; h = boy"""
    if h < 4 or a <= 0: return
    r = np.random.default_rng(seed)
    for k, (col, s) in enumerate(((FIRE, 1.0), (GOLDL, .55))):
        hh = h * s; ww = hh * .42; sw = math.sin(t * 9 + seed) * ww * .35 + math.sin(t * 15.3 + seed * 2) * ww * .15
        pts = []
        for i in range(19):
            u = i / 18 * math.pi * 2
            px = math.sin(u) * ww * (1 - .25 * math.cos(u)); py = -hh * .5 * (1 - math.cos(u)) * (1 + .05 * r.normal())
            lean = (-py / hh) ** 1.6 * sw
            pts.append((x + px * (1 + py / hh * .55) + lean, y + py * .9))
        pen.poly(pts, fill=mix(col, a), outline=mix(INK, a * .8) if k == 0 else None, w=4, jit=.8)

STICK = ((206, FLOOR - 10), (262, 1082))   # ateşe yaslanmış, ucu yanan dal: hükümdar bunu alır (cizgi.js meşale)
def campfire(pen, t, a=1.0, dal=True):
    x, y = CAMP
    if dal:
        pen.line(list(STICK), 8, (120, 84, 52)); flame(pen, STICK[1][0] + 2, STICK[1][1] - 4, 54 + 6 * math.sin(t * 8), t, 77)
    for i, (dx, ang) in enumerate(((-34, -18), (34, 18), (0, 0))):    # odunlar
        pen.line([(x + dx - 40 * math.cos(math.radians(ang)), y - 4 + 14 * math.sin(math.radians(ang)) * 0), (x - dx * .2 + 40, y - 18)], 9, mix((120, 84, 52), a))
    for i in range(3):
        flame(pen, x - 22 + 22 * i, y - 14, 92 + 26 * math.sin(t * 5 + i * 2) - 20 * abs(i - 1), t, 30 + i, a)
    for i in range(4):                                                  # kıvılcım
        p = (t * .9 + i / 4) % 1
        if p < .8: pen.circle((x - 30 + 60 * ((i * .37) % 1) + 12 * math.sin(t * 4 + i), y - 120 - 220 * p), 3.5, fill=mix(SUN, a * (1 - p)), outline=None)

# ---------------- SALON (grup 1-2) ----------------
def hall(pen, t, a, throne=True):
    pen.line([(40, FLOOR), (1040, FLOOR)], 7, mix(INK, a))
    for x in (95, 985):                                                   # sütunlar
        rect(pen, x - 34, 330, x + 34, FLOOR, 6, mix(INK, a * .85))
        rect(pen, x - 50, 300, x + 50, 330, 6, mix(INK, a * .85))
        rect(pen, x - 48, FLOOR - 24, x + 48, FLOOR, 6, mix(INK, a * .85))
        for k in (-14, 0, 14): pen.line([(x + k, 345), (x + k, FLOOR - 32)], 2.5, mix(INK, a * .3), jit=.6)
    sc = []                                                               # perde: saçaklı kemer
    for i in range(9):
        x0 = 145 + i * 88.9; sc += [(x0 + 88.9 * u, 300 + 46 * math.sin(math.pi * u)) for u in np.linspace(0, 1, 8)]
    pen.poly([(145, 250)] + sc + [(945, 250)], fill=mix(BLUE, a * .22), outline=None)
    pen.line(sc, 6, mix(BLUE, a * .8)); pen.line([(130, 250), (960, 250)], 7, mix(INK, a))
    # sancak: ortada asılı, altın taç arması
    bx = 540; pen.poly([(bx - 70, 350), (bx + 70, 350), (bx + 70, 560), (bx, 610), (bx - 70, 560)], fill=mix(BLUE, a * .28), outline=mix(INK, a * .8), w=5)
    pen.line([(bx - 90, 350), (bx + 90, 350)], 6, mix(INK, a))
    crown_icon(pen, bx, 470, 40, a)
    if throne:                                                            # taht: yüksek arkalık, altın uçlar, oturak
        x = THRONE_X; sy = FLOOR - 100
        pen.poly([(x - 95, sy), (x - 95, 800), (x - 70, 760), (x - 45, 800), (x - 20, 745), (x + 5, 800), (x + 30, 760), (x + 30, sy)],
                 fill=mix(GOLD, a * .28), outline=mix(INK, a), w=7)
        for px in (-70, -20, 30): pen.circle((x + px, 750 if px == -20 else 765), 9, fill=mix(GOLD, a), outline=mix(INK, a), w=3)
        pen.poly([(x - 110, sy), (x + 110, sy), (x + 110, sy + 22), (x - 110, sy + 22)], fill=mix(BLUE, a * .5), outline=mix(INK, a), w=6)
        for px in (-100, 100): pen.line([(x + px, sy + 22), (x + px, FLOOR)], 8, mix(INK, a))

def crown_icon(pen, x, y, s, a):
    pts = [(x - s, y + s * .5), (x - s, y - s * .3), (x - s * .5, y + s * .05), (x, y - s * .55), (x + s * .5, y + s * .05), (x + s, y - s * .3), (x + s, y + s * .5)]
    pen.poly(pts, fill=mix(GOLD, a), outline=mix(INK, a), w=5)

def scene_salon(t, d):
    pen = Pen(d, int(t * 8))
    hall(pen, t, ease(seg(t, .05, 1.2)))
    # kılıç ucunda temas anı: mavi parıltı izi kağıtta kalır (cizgi.js'de ışık)

# ---------------- BİLGE (grup 3) ----------------
def scene_bilge(t, d):
    pen = Pen(d, int(t * 8) + 7)
    hall(pen, t, 1.0, throne=False)
    x = STONE_X; y = FLOOR                                               # bilgenin taşı
    pen.poly([(x - 95, y), (x - 85, y - 70), (x - 40, y - 102), (x + 45, y - 98), (x + 80, y - 62), (x + 90, y)], fill=mix(GREY, .45), outline=INK, w=6)
    pen.line([(x - 40, y - 60), (x - 5, y - 52)], 3, mix(INK, .5), jit=.6); pen.line([(x + 20, y - 30), (x + 50, y - 40)], 3, mix(INK, .5), jit=.6)

# ---------------- EV (grup 4) ----------------
def house_segments():
    x0, x1, yb, yt, ap = HOUSE[0], HOUSE[1], FLOOR, 930, 745
    xm = (x0 + x1) / 2
    S = [((x0, yb), (x0, yt)), ((x1, yb), (x1, yt)), ((x0 - 30, yt + 8), (xm, ap)), ((xm, ap), (x1 + 30, yt + 8)), ((x0, yt), (x1, yt)),
         ((x1 - 90, 850), (x1 - 90, 775)), ((x1 - 50, 812), (x1 - 50, 775)), ((x1 - 98, 775), (x1 - 42, 775)),       # baca
         ((x0 + 40, 1010), (x0 + 130, 1010)), ((x0 + 40, 1080), (x0 + 130, 1080)), ((x0 + 40, 1010), (x0 + 40, 1080)), ((x0 + 130, 1010), (x0 + 130, 1080)), ((x0 + 85, 1010), (x0 + 85, 1080)),   # pencere
         ((xm - 10, 1050), (xm + 40, 1050))]
    return S

def scene_ev(t, d):
    pen = Pen(d, int(t * 8) + 13); ez = ev_zaman()
    pen.line([(40, FLOOR), (1040, FLOOR)], 7)
    # gece: ay ve yıldızlar (ısınma ihtiyacı)
    pen.circle((905, 340), 46, fill=(238, 232, 214), outline=INK, w=5)
    pen.circle((925, 328), 40, fill=PAPERS_COL, outline=None)
    for i, (sx, sy) in enumerate(((160, 300), (300, 410), (470, 270), (640, 380), (760, 250), (120, 520))):
        tw = .55 + .45 * math.sin(t * 3 + i * 1.7); s = 9 * tw + 4
        pen.line([(sx - s, sy), (sx + s, sy)], 3.5, mix(INK, .7), jit=.4); pen.line([(sx, sy - s), (sx, sy + s)], 3.5, mix(INK, .7), jit=.4)
    campfire(pen, t, dal=t < ev_zaman()['al'])
    # ev: yanana kadar sağlam, sonra çizgiler tek tek düşüp külleşir
    S = house_segments(); coz = ez['coz']; r = np.random.default_rng(5)
    burn = seg(t, ez['yan'], coz + .2)
    for i, (p, q) in enumerate(S):
        dl = coz + .07 * i + .05 * r.random(); k = ease(seg(t, dl, dl + .7)) if t > dl else 0
        col = mix(lerp_col(INK, (80, 70, 64), burn), 1 - .75 * seg(t, dl + .5, dl + 1.1))
        if k <= 0: pen.line([p, q], 8, col); continue
        m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2); ang = (r.random() - .5) * 2.4 * k
        drop = (FLOOR - 10 - max(p[1], q[1])) * k ** 1.6; sx = (r.random() - .5) * 120 * k
        def tr(v): dx, dy = v[0] - m[0], v[1] - m[1]; c_, s_ = math.cos(ang), math.sin(ang); return (m[0] + dx * c_ - dy * s_ + sx, m[1] + dx * s_ + dy * c_ + drop)
        pen.line([tr(p), tr(q)], 8 - 3 * k, col)
    # taş ocak: dal buraya atılır
    if t < coz + .4:
        oa = 1 - seg(t, coz, coz + .4); hx_, hy_ = HEARTH
        pen.poly([(hx_ - 58, FLOOR), (hx_ - 52, hy_), (hx_ + 52, hy_), (hx_ + 58, FLOOR)], fill=mix(GREY, .5 * oa), outline=mix(INK, oa), w=6)
        for yy in (hy_ + 28, hy_ + 56): pen.line([(hx_ - 50, yy), (hx_ + 50, yy)], 3, mix(INK, .45 * oa), jit=.6)
    # kapı: içerisi
    if t < coz: rect(pen, (HOUSE[0] + HOUSE[1]) / 2 + 60, 1060, (HOUSE[0] + HOUSE[1]) / 2 + 140, FLOOR, 6, mix(INK, .8))
    # ocaktaki ateş: meşale bırakılınca yanar, sonra duvarlara ve çatıya yayılır
    hx, hy = HEARTH
    if t > ez['birak']:
        g0 = ease(seg(t, ez['birak'], ez['birak'] + .4)); spread = ease(seg(t, ez['yan'], coz + .6)); fade = 1 - ease(seg(t, ez['kul'] - .5, ez['kul'] + .6))
        flame(pen, hx, hy, (95 + 40 * spread) * g0, t, 51, fade)
        if spread > 0:
            for i, (fx, fy, fh) in enumerate(((HOUSE[0] + 15, FLOOR, 220), (HOUSE[1] - 15, FLOOR, 240), (HOUSE[0] + 120, 935, 150), (HOUSE[1] - 130, 935, 170), ((HOUSE[0] + HOUSE[1]) / 2, 790, 140), (HOUSE[0] + 230, FLOOR, 180))):
                lk = ease(seg(spread, i * .12, i * .12 + .4))
                flame(pen, fx, fy, fh * lk * (1 + .12 * math.sin(t * 7 + i)), t, 60 + i, fade)
    # kül yığını ve duman
    ak = ease(seg(t, coz + .5, ez['kul']))
    if ak > 0:
        xm = (HOUSE[0] + HOUSE[1]) / 2; pts = [(xm - 230 + 460 * u, FLOOR - 70 * ak * math.sin(math.pi * u) ** .8 * (1 + .1 * math.sin(u * 23))) for u in np.linspace(0, 1, 24)]
        pen.poly(pts, fill=mix(GREY, .75 * ak), outline=mix(INK, .6 * ak), w=5)
        rr = np.random.default_rng(9)
        for i in range(26): pen.circle((xm - 210 + 420 * rr.random(), FLOOR - 8 - 50 * ak * rr.random()), 3 + 3 * rr.random(), fill=mix(INK, .45 * ak), outline=None)
        for i in range(3):                                               # duman kıvrımları
            p = (t * .35 + i / 3) % 1; base = (xm - 80 + 80 * i, FLOOR - 60)
            pts = [(base[0] + 26 * math.sin(v * 7 + t * 2 + i), base[1] - 420 * p * v) for v in np.linspace(0, 1, 12)]
            pen.line(pts, 6, mix(GREY, ak * (1 - p) * .9), jit=.8)

def lerp_col(a, b, x): return tuple(int(lerp(a[i], b[i], clamp(x))) for i in range(3))
PAPERS_COL = (236, 228, 211)

# ---------------- ZİNCİR (grup 5-6) ----------------
def scene_zincir(t, d):
    pen = Pen(d, int(t * 8) + 21)
    tk = kopma()
    pen.line([(40, FLOOR), (1040, FLOOR)], 7)
    # ufukta tepeler; zincir kopunca güneş doğar
    hills = [(40 + 1000 * u, 1080 - 40 * math.sin(u * 5.2) - 30 * math.sin(u * 2.1 + 1)) for u in np.linspace(0, 1, 30)]
    pen.line(hills, 4, mix(INK, .35), jit=.8)
    s = ease(seg(t, tk + .3, tk + 3.2))
    if s > 0:                                              # zincir kopunca güneş doğar (tepelerin üstünde, yavaşça belirir)
        cy = lerp(700, 560, s); cx = 560
        for i in range(10):
            a = i / 10 * math.pi * 2 + t * .2; r0, r1 = 82, 82 + 40 * s
            pen.line([(cx + r0 * math.cos(a), cy + r0 * math.sin(a)), (cx + r1 * math.cos(a), cy + r1 * math.sin(a))], 5, mix(SUN, s * .9), jit=.6)
        pen.circle((cx, cy), 62, fill=mix(SUN, s * .8), outline=mix(INK, s * .7), w=5)

# ---------------- altyazı ----------------
def subtitle(img, t):
    d = ImageDraw.Draw(img)
    for g, (chunks, _) in enumerate(GROUPS):
        nxt = T[g + 1] if g < NG - 1 else DUR
        if not (T[g] <= t < nxt): continue
        endfade = 1 - seg(t, nxt - .3, nxt) if g < NG - 1 else 1 - seg(t, DUR - 1.0, DUR - .3)
        words = []
        for i, ch in enumerate(chunks):
            for w in ch.split(): words.append((w, i))
        lines = [[]]; cur = 0; sp = d.textlength(" ", font=FT)
        for w, i in words:
            wl = d.textlength(w, font=FT)
            if lines[-1] and cur + sp + wl > 940: lines.append([]); cur = 0
            cur += (sp if lines[-1] else 0) + wl; lines[-1].append((w, i, wl))
        y0 = 1540 - len(lines) * 86 / 2 + 40
        for li, line in enumerate(lines):
            tot = sum(x[2] for x in line) + sp * (len(line) - 1); x = W / 2 - tot / 2
            for w, i, wl in line:
                a = ease(seg(t, C[g][i], C[g][i] + .35)) * endfade
                if a > 0:
                    key = w.strip(",.;").lower() in KEY
                    d.text((x, y0 + li * 86), w, font=FT, fill=mix(BLUE if key else INK, a, base=(236, 228, 211)))
                x += wl + sp

# ---------------- kare ----------------
def scene_img(name, t):
    img = PAPERS[int(t * 8) % 3 if KAYNAMA else 0].copy().convert('RGBA'); d = ImageDraw.Draw(img)
    {'salon': scene_salon, 'bilge': scene_bilge, 'ev': scene_ev, 'zincir': scene_zincir}[name](t, d)
    return img

def scenes(): return [('salon', 0), ('bilge', T[2]), ('ev', T[3]), ('zincir', T[4])]

def frame(t):
    sc = scenes()
    idx = max(i for i, (_, s) in enumerate(sc) if t >= s)
    img = scene_img(sc[idx][0], t)
    if idx > 0 and t < sc[idx][1] + .5:
        prev = scene_img(sc[idx - 1][0], t); img = Image.blend(prev, img, ease(seg(t, sc[idx][1], sc[idx][1] + .5)))
    if t > DUR - 1.0:   # kapanış
        a = seg(t, DUR - 1.0, DUR - .2); img = Image.blend(img, PAPERS[0].convert('RGBA'), a * .85)
    if t < .25: img = Image.blend(PAPERS[0].convert('RGBA'), img, t / .25)
    subtitle(img, t)
    return img.convert('RGB')

def init():
    global PAPERS, FT
    PAPERS = [paper(s) for s in (1, 2, 3)]
    FT = ImageFont.truetype('fonts/Nunito.ttf', 62); FT.set_variation_by_axes([800])

def work(i): return frame(i / FPS).tobytes()

if __name__ == '__main__':
    init()
    if len(sys.argv) > 1 and sys.argv[1] == 'still':
        for ts in sys.argv[2:]:
            frame(float(ts)).save(f'still_{ts}.png')
        sys.exit()
    n = int(DUR * FPS)
    if os.environ.get('SAHNE'):     # karakter katmanı için zamanlar ve sahne noktaları
        json.dump(dict(T=T, C=C, E=E, DUR=DUR, FPS=FPS, OY=OY, FLOOR=FLOOR, THRONE_X=THRONE_X, STONE_X=STONE_X, CAMP=CAMP, HEARTH=HEARTH,
                       HOUSE=HOUSE, STICK=STICK, EV=ev_zaman(), KOPMA=kopma()), open(os.environ['SAHNE'], 'w'), indent=1)
    if os.environ.get('KARELER'):   # kareleri jpg olarak yaz (karakter katmanı bunların üstüne çizer)
        d = os.environ['KARELER']; os.makedirs(d, exist_ok=True)
        with Pool(4, initializer=init) as pool:
            for i, b in enumerate(pool.imap(work, range(n), chunksize=6)):
                Image.frombytes('RGB', (W, H), b).save(f'{d}/{i:05d}.jpg', quality=93)
        print('ok kareler', n, DUR); sys.exit()
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-crf', '19', '-preset', 'medium', '-pix_fmt', 'yuv420p', os.environ.get('OUT', 'video.mp4')], stdin=subprocess.PIPE)
    with Pool(4, initializer=init) as pool:
        for b in pool.imap(work, range(n), chunksize=6): ff.stdin.write(b)
    ff.stdin.close(); ff.wait(); print('ok', n, DUR)
