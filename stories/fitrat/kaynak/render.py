# Fıtrat — sahneler (PIL, Ressam/Hükümdar kâğıt-kalem stili): ofis, bahçe, tepe, yol. Karakter ve elindeki eşyalar: ../cizgi.js
# Şablon arka plan (1080x1920, 24 fps): kağıt + yer çizgisi + altyazı. Ressam klasik render.py'nin genel hâli.
# Gruplar ve duygular ../voice/metin.txt dosyasından okunur (hizala.py ile aynı ayrıştırma); *kelime* altyazıda mavi olur.
# Hikâyeye özel sahneler: scene_* fonksiyonu yaz, SAHNELER listesine (grup sırasıyla) adını koy. Ayrıntı: CIZGI_ANIMASYON.md §6
import numpy as np, math, subprocess, sys, json, os, re
KAYNAMA = os.environ.get('KAYNAMA') == '1'      # 2026-12-08: titreme varsayılan kapalı
from PIL import Image, ImageDraw, ImageFont
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 24
OY = 0                       # karakter katmanı bu kadar aşağı kayar (render.py ile aynı çizim düzlemi)
FLOOR = 1250                 # yer çizgisi; karakterler buna basar
PAPER = (239, 231, 215); INK = (43, 38, 34); BLUE = (47, 109, 181)
GOLD = (205, 160, 55); GOLDL = (238, 210, 128); SUN = (232, 150, 84); GREEN = (96, 150, 92); WOOD = (150, 108, 70); GREY = (150, 145, 138); RED = (200, 80, 66)

# ---------------- metin → gruplar ( / parça, // grup sonu 1 sn, /// grup sonu 2 sn ) ----------------
def metni_oku(p=os.path.join(HERE, '..', 'voice', 'metin.txt')):
    toks = re.findall(r'\[[^\]]+\]|/{1,3}|[^\s/\[\]]+', open(p, encoding='utf-8').read())
    G, cur, ch, duygu, D = [], [], [], None, []
    def parca():
        nonlocal cur
        if cur: ch.append(' '.join(cur)); D.append(duygu); cur = []
    def grup(p):
        nonlocal ch
        parca()
        if ch: G.append((ch, p)); ch = []
    for t in toks:
        if t.startswith('['): parca(); d = t[1:-1].strip(); duygu = None if d in ('notr', 'nötr') else d
        elif t == '/': parca()
        elif t.startswith('//'): grup({2: 1.0, 3: 2.0}[len(t)])
        else: cur.append(t)
    grup(0.0)
    G[-1] = (G[-1][0], 0.0)
    return G, D
GROUPS, DUYGU_PARCA = metni_oku()
KEY = set()                  # altyazıda mavi kelimeler: metinde *kelime* diye yazılır
for chunks, _ in GROUPS:
    for c in chunks: KEY |= {w.strip('*,.;:!?').lower() for w in c.split() if w.startswith('*')}

# ---------------- zamanlama: kayıt varsa timing_rec.json (zamanla.py), yoksa tahmini ----------------
LEAD, SLASH, TAIL = 1.6, 0.45, 5.5
T, C, E = [], [], []
t = LEAD
for chunks, pause in GROUPS:
    T.append(t); cs = []
    for i, ch in enumerate(chunks):
        cs.append(t); t += 0.6 + 0.36 * len(ch.split())
        if i < len(chunks) - 1: t += SLASH
    C.append(cs); E.append(t); t += pause
DUR = E[-1] + TAIL
_tj = os.path.join(HERE, 'timing_rec.json')
if os.path.exists(_tj) and not os.environ.get('TAHMINI'):
    _j = json.load(open(_tj)); T, C, E, DUR = _j['T'], _j['C'], _j['E'], _j['DUR']
NG = len(GROUPS)

def clamp(x, a=0., b=1.): return max(a, min(b, x))
def seg(t, a, b): return clamp((t - a) / (b - a)) if b > a else float(t >= a)
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def lerp(a, b, x): return a + (b - a) * x
def mix(c, a, base=PAPER): a = clamp(a); return tuple(int(base[i] + (c[i] - base[i]) * a) for i in range(3))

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

# ---------------- titreşen kalem çizgisi ----------------
def wobble(pts, seed, amp=1.6):
    r = np.random.default_rng(seed); return [(x + r.normal(0, amp), y + r.normal(0, amp)) for x, y in pts]
def ink(d, pts, w, col=INK, seed=0, amp=1.6):
    p = wobble(pts, seed, amp); d.line(p, fill=col, width=w, joint='curve')
    for q in (p[0], p[-1]): d.ellipse([q[0] - w / 2, q[1] - w / 2, q[0] + w / 2, q[1] + w / 2], fill=col)

# ---------------- kalem ----------------
def lp(p, q, x): return (lerp(p[0], q[0], x), lerp(p[1], q[1], x))
def partial(pts, f):
    if f >= 1: return list(pts)
    if f <= 0 or len(pts) < 2: return []
    d = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]; L = sum(d) * f; out = [pts[0]]
    for i, s in enumerate(d):
        if L <= s: out.append(lp(pts[i], pts[i + 1], L / s if s else 0)); return out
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
    def circle(s, c, r, fill=None, outline=INK, w=6, frac=1.0, ry=None):
        ry = ry or r; n = 40; k = s.r.normal(0, 1, 3) if KAYNAMA else np.zeros(3)
        a = np.linspace(-math.pi / 2, -math.pi / 2 + 2 * math.pi * frac, max(2, int(n * frac) + 1))
        pts = [(c[0] + (r + k[0] * math.sin(2 * t + k[1])) * math.cos(t), c[1] + (ry + k[0] * math.sin(2 * t + k[2])) * math.sin(t)) for t in a]
        pts = [s.j(p, .5) for p in pts]
        if fill and frac >= 1: s.d.polygon(pts, fill=fill)
        if outline: s.d.line(pts, fill=outline, width=int(w), joint='curve')
def rect(pen, x0, y0, x1, y1, w=7, c=INK, frac=1.0, fill=None):
    if fill and frac >= 1: pen.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill=fill, outline=None)
    pen.line([(x0, y1), (x0, y0), (x1, y0), (x1, y1), (x0, y1)], w, c, frac=frac)
def sun(pen, c, r, t, a=1.0, rays=True):
    if rays:
        for i in range(12):
            q = i / 12 * math.pi * 2 + t * .15; r0, r1 = r + 18, r + 46 + 6 * math.sin(t * 2 + i)
            pen.line([(c[0] + r0 * math.cos(q), c[1] + r0 * math.sin(q)), (c[0] + r1 * math.cos(q), c[1] + r1 * math.sin(q))], 5, mix(SUN, a * .8), jit=.6)
    pen.circle(c, r, fill=mix(SUN, a * .75), outline=mix(INK, a * .6), w=5)
def hills(pen, y, a=1.0, f=0.0, amp=26):
    pen.line([(40 + 1000 * u, y - amp * (.6 * math.sin(u * 5 + f) + .4 * math.sin(u * 11 + 2 * f))) for u in np.linspace(0, 1, 30)], 4, mix(INK, .45 * a), jit=1)
def stick(pen, x, y, k, t, a=1.0, ph=0):         # küçük çöp adam (pencerede çalışan insanlar)
    h = (x, y - 46 * k); pen.circle(h, 9 * k, outline=mix(INK, a), w=3)
    pen.line([(x, y - 37 * k), (x, y - 12 * k)], 3, mix(INK, a), jit=.4)
    sw = math.sin(t * 6 + ph)
    pen.line([(x, y - 30 * k), (x + 16 * k, y - 22 * k - 10 * k * sw)], 3, mix(INK, a), jit=.4); pen.line([(x, y - 30 * k), (x - 12 * k, y - 18 * k)], 3, mix(INK, a), jit=.4)
    pen.line([(x - 8 * k, y), (x, y - 12 * k), (x + 8 * k, y)], 3, mix(INK, a), jit=.4)
    pen.line([(h[0] - 4 * k, h[1] + 2 * k), (h[0], h[1] + 5 * k), (h[0] + 4 * k, h[1] + 2 * k)], 2, mix(INK, a), jit=.2)   # gülen ağız

# ---------------- sahne sabitleri (cizgi.js bunları sahne.json'dan okur) ----------------
TEZ = (600, 920, 1080)            # tezgâh: x0, x1, üst y
DELIK = (785, 1050)               # delikli tahtadaki yuvarlak delik
TAKOZ = (690, 1030)               # kare takozun merkezi (yerinde)
AYNA = (150, 700)                 # ayna merkezi
SAKSI = (560, 1000, 1150)         # bahçe yatağı x0, x1, üst y
KUREK = (628, 1148)               # toprağa saplı küreğin ucu
CICEK = [(690, 0.0), (770, .35), (850, .7), (930, 1.05), (610, 1.4)]
def olay():                       # sahne olaylarının zamanları (cizgi.js ile ortak)
    return dict(ofis=dict(yuru=[.2, T[0] + 1.3], it=[T[0] + 1.5, C[0][1] + 2.4], ter=C[0][1] + 2.5, terSil=[C[0][1] + 2.6, C[0][1] + 3.4], egil=[E[0] - .2, E[0] + .6],
                          yumruk=C[1][0], kafa=C[1][1], pencere=C[1][2], ayna=C[1][3], cevir=C[1][3] + .9),
                bahce=dict(yuru=[T[2] - .3, C[2][0] + .8], fark=C[2][0] + .5, al=[C[2][1] + .7, C[2][1] + 1.4], kaz=[C[2][2] - .1, E[2] + 1.6], cicek0=C[2][3] + .1),
                tepe=dict(dur=C[3][0] - .1, nefes=[C[3][0] + .2, C[3][0] + 1.6], isik=C[3][0] + .9, bak=C[3][2] - .2, yol=[C[3][2] - .2, C[3][2] + 2.2]),
                yol=dict(dik=[T[4] - .2, T[4] + .5], dus=[C[4][1], C[4][1] + .6], gul=C[4][2], yuru=[C[4][3] - .2, DUR - .6], hiz=112, x0=250))
EV = None
def yol_x(t):                      # yoldaki adamın x'i (cizgi.js'deki yolX ile aynı)
    Y = EV['yol']; x = lerp(Y['x0'], Y['x0'] + 50, ease(seg(t, C[4][1] + .3, C[4][2])))
    if t > Y['yuru'][0]: x += (t - Y['yuru'][0]) * Y['hiz'] * ease(seg(t, Y['yuru'][0], Y['yuru'][0] + .6))
    return x

# ---------------- OFİS (grup 1-2) ----------------
def scene_ofis(t, d, img):
    pen = Pen(d, int(t * 8)); O = EV['ofis']
    pen.line([(40, FLOOR), (1040, FLOOR)], 7)
    # pencere: gece, karşı binada keyifle çalışan insanlar
    x0, y0, x1, y1 = 330, 250, 650, 560
    rect(pen, x0, y0, x1, y1, 7, fill=mix(BLUE, .16))
    pen.circle((x1 - 50, y0 + 45), 20, outline=INK, w=4, frac=.7)
    for (sx, sy) in ((x0 + 50, y0 + 40), (x0 + 120, y0 + 70), (x0 + 210, y0 + 35)): pen.line([(sx - 6, sy), (sx + 6, sy)], 2.5, mix(INK, .6)); pen.line([(sx, sy - 6), (sx, sy + 6)], 2.5, mix(INK, .6))
    rect(pen, x0 + 30, y0 + 120, x1 - 30, y1, 5)
    ins = .35 + .65 * ease(seg(t, O['pencere'] - .4, O['pencere'] + .4))
    for k in range(3):
        wx = x0 + 50 + k * 82
        rect(pen, wx, y0 + 150, wx + 72, y0 + 240, 4, fill=mix(GOLDL, .7))
        stick(pen, wx + 30, y0 + 236, 1.0, t, ins, k * 1.7)
    pen.line([(x0, y1), (x1, y1)], 10); pen.line([((x0 + x1) / 2, y0), ((x0 + x1) / 2, y0 + 120)], 5)
    # ayna
    a = AYNA; pen.circle(a, 92, ry=136, fill=mix(GOLD, .35), outline=INK, w=7); pen.circle(a, 74, ry=116, fill=mix(BLUE, .12), outline=mix(INK, .7), w=4)
    pen.line([(a[0] - 40, a[1] - 60), (a[0] - 14, a[1] - 92)], 4, mix((255, 255, 255), .8), jit=.5)
    ref = .3 + .5 * ease(seg(t, O['ayna'] - .3, O['ayna'] + .3))
    pen.circle((a[0] + 6, a[1] + 6), 26, outline=mix(INK, ref * .6), w=4); pen.line([(a[0] + 6, a[1] + 34), (a[0] + 6, a[1] + 100)], 4, mix(INK, ref * .6))
    # lamba
    lx, ly = 760, 760
    pen.line([(lx, 0), (lx, ly - 40)], 4)
    pen.poly([(lx - 22, ly - 40), (lx + 22, ly - 40), (lx + 64, ly + 6), (lx - 64, ly + 6)], fill=mix(GOLD, .55), outline=INK, w=5)
    for k in range(5):
        q = math.radians(-50 + k * 25); L0, L1 = 40, 130 + 10 * math.sin(t * 3 + k)
        pen.line([(lx + L0 * math.sin(q), ly + 20 + L0 * math.cos(q)), (lx + L1 * math.sin(q), ly + 20 + L1 * math.cos(q))], 3, mix(GOLD, .5), jit=.5)
    # tezgâh ve delikli tahta
    tx0, tx1, ty = TEZ
    rect(pen, tx0, ty, tx1, ty + 26, 7, fill=mix(WOOD, .45))
    for x in (tx0 + 20, tx1 - 20): pen.line([(x, ty + 26), (x, FLOOR)], 8)
    rect(pen, 735, ty - 34, 900, ty, 6, fill=mix(WOOD, .3))
    pen.circle((DELIK[0] + 30, ty - 17), 34, ry=11, fill=INK, outline=INK, w=4)

# ---------------- BAHÇE (grup 3) ----------------
def bed(pen, t):
    x0, x1, y = SAKSI
    rect(pen, x0, y, x1, FLOOR, 7, fill=mix(WOOD, .4))
    pen.line([(x0 + 10, y + 14), (x1 - 10, y + 14)], 10, (110, 80, 60))
    for x in range(x0 + 70, x1, 100): pen.line([(x, y + 30), (x, FLOOR - 8)], 3, mix(INK, .35), jit=.6)
def flower(pen, x, y, k, col, t):
    if k <= 0: return
    h = 120 * k; sw = math.sin(t * 2 + x) * 4 * k; top = (x + sw, y - h)
    pen.line([(x, y), (x - 8, y - h * .5), top], 6, (70, 120, 70), jit=.8)
    pen.circle((x + 14, y - h * .42), 14 * k, ry=7 * k, fill=mix(GREEN, .8), outline=INK, w=3)
    r = 26 * min(1.12, k * 1.12)
    for i in range(5):
        q = i * 1.2566 + t * .3; pen.circle((top[0] + math.cos(q) * r * .7, top[1] + math.sin(q) * r * .7), r * .45, fill=mix(col, .85), outline=INK, w=3)
    pen.circle(top, r * .32, fill=mix(GOLD, .9), outline=INK, w=3)
def scene_bahce(t, d, img):
    pen = Pen(d, int(t * 8) + 3); B = EV['bahce']
    hills(pen, FLOOR - 180, f=1.0, amp=34); hills(pen, FLOOR - 90, f=3.0, amp=20)
    sun(pen, (880, FLOOR - 250), 58, t)
    for (cx, cy) in ((180, 420), (620, 330)): pen.line([(cx, cy), (cx + 40, cy - 20), (cx + 90, cy - 8), (cx + 130, cy)], 4, mix(INK, .4), jit=.8)
    pen.line([(40, FLOOR), (1040, FLOOR)], 7)
    for k in range(14):
        gx = 60 + k * 72 + 20 * math.sin(k * 3.1); pen.line([(gx - 8, FLOOR), (gx - 2, FLOOR - 18)], 3, mix(GREEN, .9), jit=.5); pen.line([(gx + 6, FLOOR), (gx + 2, FLOOR - 15)], 3, mix(GREEN, .9), jit=.5)
    bed(pen, t)
    pen.line([(700, SAKSI[2] + 8), (700, SAKSI[2] - 40)], 5, (70, 120, 70))   # fide
    for sg in (-1, 1): pen.circle((700 + sg * 14, SAKSI[2] - 44), 14, ry=7, fill=mix(GREEN, .8), outline=INK, w=3)
    cols = [RED, BLUE, SUN, (190, 90, 160), (245, 240, 230)]
    for (x, dd), col in zip(CICEK, cols):
        k = seg(t, B['cicek0'] + dd * 1.6, B['cicek0'] + dd * 1.6 + .5)
        flower(pen, x, SAKSI[2] + 8, ease(k) * 1.08 if k < 1 else 1.0, col, t)
        if 0 < k < 1:
            for i in range(6):
                q = i * 1.05; rr = 40 + 60 * k
                pen.circle((x + math.cos(q) * rr, SAKSI[2] - 110 + math.sin(q) * rr), 5, fill=mix(GOLD, 1 - k), outline=None)

# ---------------- TEPE (grup 4) ----------------
def path_pts(k):
    pts = []
    for i in range(41):
        u = i / 40; pts.append((lerp(470, 860, u) + 80 * math.sin(u * 5) * (1 - u), lerp(FLOOR + 90, FLOOR - 300, u ** .7), lerp(150, 10, u)))
    return pts[:max(2, int(round(len(pts) * k)))]
def scene_tepe(t, d, img):
    pen = Pen(d, int(t * 8) + 5); P = EV['tepe']
    sun(pen, (860, FLOOR - 330), 66, t)
    hills(pen, FLOOR - 300, f=2.0, amp=30); hills(pen, FLOOR - 160, f=4.0, amp=26)
    pen.line([(40, FLOOR), (1040, FLOOR)], 7)
    k = ease(seg(t, *P['yol']))
    if k > 0:
        pts = path_pts(k)
        L = [(x - w / 2, y) for x, y, w in pts]; R = [(x + w / 2, y) for x, y, w in pts]
        pen.poly(L + R[::-1], fill=mix(GOLDL, .75), outline=None)
        pen.line(L, 5); pen.line(R, 5)

# ---------------- YOL (grup 5) ----------------
def scene_yol(t, d, img):
    pen = Pen(d, int(t * 8) + 9); Y = EV['yol']
    dus = ease(seg(t, *Y['dus'])) * (1 - ease(seg(t, Y['gul'] - .4, Y['gul'] + .3)))
    sy = FLOOR - 160 - 260 * ease(seg(t, T[4], DUR))
    sun(pen, (860, sy), 60, t, 1 - .75 * dus, rays=dus < .5)
    if dus > 0:   # bulut güneşi örter
        cx = 860 - 60 * (1 - dus); pen.poly([(cx - 120, sy + 30), (cx - 90, sy - 30), (cx - 20, sy - 50), (cx + 60, sy - 35), (cx + 120, sy + 20)], fill=mix(GREY, .5 * dus), outline=mix(INK, .6 * dus), w=4)
    hills(pen, FLOOR - 220, f=5.0, amp=30); hills(pen, FLOOR - 110, f=6.0, amp=20)
    pen.line([(40, FLOOR), (1040, FLOOR)], 7)
    x = yol_x(t); ileri = 260 * ease(seg(t, Y['gul'], Y['yuru'][0])) if t > Y['gul'] else -999
    for i in range(12):
        tx = 40 + i * 92; on = ease(seg(x + ileri, tx - 120, tx)) if ileri > -999 else 0
        pen.circle((tx, FLOOR + 34 + (i % 2) * 8), 38, ry=13, fill=mix(GOLD if on > 0 else GREY, .25 + .5 * on), outline=mix(INK, .7), w=4)
        if on > .5:
            for q in (-.6, 0, .6): pen.line([(tx + 46 * math.sin(q), FLOOR + 20 - 30 * math.cos(q)), (tx + 62 * math.sin(q), FLOOR + 20 - 46 * math.cos(q))], 3, mix(GOLD, on * .8), jit=.4)

SAHNELER = ['ofis', 'ofis', 'bahce', 'tepe', 'yol']

def scene_img(name, t):
    img = PAPERS[int(t * 8) % 3 if KAYNAMA else 0].copy().convert('RGBA'); d = ImageDraw.Draw(img)
    globals()['scene_' + name](t, d, img)
    return img

# ---------------- altyazı ----------------
def subtitle(img, t):
    d = ImageDraw.Draw(img)
    for g, (chunks, _) in enumerate(GROUPS):
        last = g == NG - 1; nxt = DUR if last else T[g + 1]
        if not (T[g] <= t < nxt): continue
        endfade = 1 - seg(t, DUR - 1.0, DUR - .3) if last else 1 - seg(t, nxt - .3, nxt)
        words = [(w, i) for i, ch in enumerate(chunks) for w in ch.split()]
        lines = [[]]; cur = 0; sp = d.textlength(" ", font=FT)
        for w, i in words:
            w = w.replace('*', ''); wl = d.textlength(w, font=FT)
            if lines[-1] and cur + sp + wl > 940: lines.append([]); cur = 0
            cur += (sp if lines[-1] else 0) + wl; lines[-1].append((w, i, wl))
        y0 = 1520 - len(lines) * 86 / 2 + 40
        for li, line in enumerate(lines):
            tot = sum(x[2] for x in line) + sp * (len(line) - 1); x = W / 2 - tot / 2
            for w, i, wl in line:
                a = ease(seg(t, C[g][i], C[g][i] + .35)) * endfade
                if a > 0:
                    key = w.strip(",.;:!?").lower() in KEY
                    d.text((x, y0 + li * 86), w, font=FT, fill=mix(BLUE if key else INK, a, base=(236, 228, 211)))
                x += wl + sp

# ---------------- kare ----------------
def frame(t):
    sc = [(SAHNELER[0], 0)] + [(SAHNELER[g], T[g]) for g in range(1, NG) if SAHNELER[g] != SAHNELER[g - 1]]
    idx = max(i for i, (_, s) in enumerate(sc) if t >= s)
    img = scene_img(sc[idx][0], t)
    if idx > 0 and t < sc[idx][1] + .5:
        prev = scene_img(sc[idx - 1][0], t); img = Image.blend(prev, img, ease(seg(t, sc[idx][1], sc[idx][1] + .5)))
    if t > DUR - 1.0:
        a = seg(t, DUR - 1.0, DUR - .2); img = Image.blend(img, PAPERS[0].convert('RGBA'), a * .85)
    if t < .25: img = Image.blend(PAPERS[0].convert('RGBA'), img, t / .25)
    subtitle(img, t)
    return img.convert('RGB')

def init():
    global PAPERS, FT, EV
    EV = olay()
    PAPERS = [paper(s) for s in (1, 2, 3)]
    FT = ImageFont.truetype(os.path.join(HERE, 'fonts/Nunito.ttf'), 62); FT.set_variation_by_axes([800])

def work(i): return frame(i / FPS).tobytes()

def duygu_listesi():          # [[zaman, duygu], ...]: etiketli parçanın başladığı an
    out, k, once = [], 0, None
    for g, (chunks, _) in enumerate(GROUPS):
        for i in range(len(chunks)):
            d = DUYGU_PARCA[k]; k += 1
            if d != once: out.append([C[g][i], d or 'notr']); once = d
    return out

if __name__ == '__main__':
    init()
    if len(sys.argv) > 1 and sys.argv[1] == 'still':
        for ts in sys.argv[2:]: frame(float(ts)).save(f'still_{ts}.png')
        sys.exit()
    n = int(DUR * FPS)
    if os.environ.get('SAHNE'):     # karakter katmanı için zamanlar (+ hikâyenin eklediği yollar)
        json.dump(dict(T=T, C=C, E=E, DUR=DUR, FPS=FPS, OY=OY, FLOOR=FLOOR, DUYGU=duygu_listesi(), SAHNELER=SAHNELER,
                       TEZ=TEZ, DELIK=DELIK, TAKOZ=TAKOZ, AYNA=AYNA, SAKSI=SAKSI, KUREK=KUREK, EV=EV, YOL=[list(p) for p in path_pts(1)]), open(os.environ['SAHNE'], 'w'))
    d = os.environ.get('KARELER', os.path.join(HERE, '..', 'arka')); os.makedirs(d, exist_ok=True)
    with Pool(4, initializer=init) as pool:
        for i, b in enumerate(pool.imap(work, range(n), chunksize=6)):
            Image.frombytes('RGB', (W, H), b).save(f'{d}/{i:05d}.jpg', quality=93)
    print('ok kareler', n, round(DUR, 2))
