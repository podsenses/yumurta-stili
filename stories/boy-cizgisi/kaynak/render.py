# Şablon arka plan (1080x1920, 24 fps): kağıt + yer çizgisi + altyazı. Ressam klasik render.py'nin genel hâli.
# Gruplar ve duygular ../voice/metin.txt dosyasından okunur (hizala.py ile aynı ayrıştırma); *kelime* altyazıda mavi olur.
# Hikâyeye özel sahneler: scene_* fonksiyonu yaz, SAHNELER listesine (grup sırasıyla) adını koy. Ayrıntı: CIZGI_ANIMASYON.md §6
import numpy as np, math, subprocess, sys, json, os, re
from PIL import Image, ImageDraw, ImageFont
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 24
OY = 0                       # karakter katmanı bu kadar aşağı kayar (render.py ile aynı çizim düzlemi)
FLOOR = 1250                 # yer çizgisi; karakterler buna basar
PAPER = (239, 231, 215); INK = (43, 38, 34); BLUE = (47, 109, 181)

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

# ---------------- Boy Çizgisi: sahneler ----------------
# ofis (g1-2, g9-11) · foto (g3-5) · pervaz (g6-8, g20-24) · gol: Bollingen (g12-19, g25) · ev (g26-29)
def KAYNAMA(t): return 0          # çizgi titremesi kapalı: kalem kaynamaz, kâğıt dokusu sabit (Mehmet, 2026-12-19)
BLUEL = (120, 170, 225); WOOD = (120, 84, 58); MILK = (250, 248, 240); CLOTH = (226, 196, 160); ORANGE = (214, 120, 52); GOLDC = (205, 160, 55)
def lp(p, q, x): return (lerp(p[0], q[0], x), lerp(p[1], q[1], x))
def partial(pts, f):
    if f >= 1: return list(pts)
    if f <= 0 or len(pts) < 2: return []
    dd = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]; L = sum(dd) * f; out = [pts[0]]
    for i, s in enumerate(dd):
        if L <= s: out.append(lp(pts[i], pts[i + 1], L / s if s else 0)); return out
        L -= s; out.append(pts[i + 1])
    return out
class Pen:
    def __init__(s, d, seed): s.d = d; s.r = np.random.default_rng(seed)
    def j(s, p, a=1.0): return (p[0] + s.r.normal(0, a), p[1] + s.r.normal(0, a))
    def line(s, pts, w=8, c=INK, jit=1.0, frac=1.0):
        pts = partial(pts, frac)
        if len(pts) < 2: return
        pts = [s.j(p, jit) for p in pts]; s.d.line(pts, fill=c, width=int(w), joint='curve')
        for p in (pts[0], pts[-1]): s.d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=c)
    def poly(s, pts, fill=None, outline=INK, w=6, jit=1.2):
        pts = [s.j(p, jit) for p in pts]
        if fill: s.d.polygon(pts, fill=fill)
        if outline: s.d.line(pts + [pts[0]], fill=outline, width=int(w), joint='curve')
    def circle(s, c, r, fill=None, outline=INK, w=6, frac=1.0, ry=None):
        ry = ry or r; n = 40; k = s.r.normal(0, 1, 3)
        a = np.linspace(-math.pi / 2, -math.pi / 2 + 2 * math.pi * frac, max(2, int(n * frac) + 1))
        pts = [(c[0] + (r + k[0] * math.sin(2 * u + k[1])) * math.cos(u), c[1] + (ry + k[0] * math.sin(2 * u + k[2])) * math.sin(u)) for u in a]
        pts = [s.j(p, .5) for p in pts]
        if fill and frac >= 1: s.d.polygon(pts, fill=fill)
        if outline: s.d.line(pts, fill=outline, width=int(w), joint='curve')
def rect(pen, x0, y0, x1, y1, w=7, c=INK, frac=1.0, fill=None):
    if fill and frac >= 1: pen.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill=fill, outline=None)
    pen.line([(x0, y1), (x0, y0), (x1, y0), (x1, y1), (x0, y1)], w, c, frac=frac)
def yaz(d, xy, s, size, col=INK, a=1.0, anchor='mm'):
    f = ImageFont.truetype(os.path.join(HERE, 'fonts/Caveat.ttf'), size); f.set_variation_by_axes([700])
    d.text(xy, s, font=f, fill=mix(col, a), anchor=anchor)
_GLOW = {}
def glow(img, c, r, col, a):
    """yumuşak ışık lekesi (RGBA üstüne)"""
    if a <= 0: return
    k = (r,)
    if k not in _GLOW:
        yy, xx = np.mgrid[-r:r, -r:r]; g = np.clip(1 - np.hypot(xx, yy) / r, 0, 1) ** 2; _GLOW[k] = g
    g = _GLOW[k]; lay = np.zeros((2 * r, 2 * r, 4), np.uint8); lay[..., :3] = col; lay[..., 3] = (g * 255 * clamp(a)).astype(np.uint8)
    img.alpha_composite(Image.fromarray(lay), (int(c[0] - r), int(c[1] - r)))
def zemin(pen, b, x0=60, x1=1020):
    pen.line([(x0 + (x1 - x0) * i / 12, FLOOR + 3 * math.sin(i * 1.7)) for i in range(13)], 5, mix(INK, .55))

# zaman noktaları (karakter katmanı da bunları sahne.json → OLAY ile alır)
def olaylar():
    O = {}
    O['kapak'] = [T[0] - .15, T[0] + .35]
    O['titre'] = [C[0][1], E[0] + .3]; O['telAl'] = T[1] - .2; O['mesaj'] = C[1][1] - .1
    O['kepce'] = T[2]; O['fayans'] = C[3][1]; O['zoom'] = [C[4][0], T[5]]
    O['cizgi'] = C[5][2]; O['oniki'] = C[6][1]; O['olcmemis'] = C[7][1]
    O['otuz'] = T[8]; O['balon'] = T[9] + .2; O['cocuk'] = T[10]
    O['gol'] = T[11]; O['kule1'] = C[12][2]; O['lamba'] = C[13][0]; O['kuyu'] = C[13][1]; O['odun'] = C[13][2]
    O['kule2'] = C[14][1]; O['kanat'] = C[14][2]; O['avlu'] = C[14][3]
    O['emma'] = C[15][1]; O['seksen'] = C[15][2]; O['orta'] = C[16][2]; O['anla'] = C[17][1]; O['kat'] = [C[18][2], E[18] + .4]
    O['gunes'] = T[20]; O['bos'] = C[21][1]; O['hayal'] = [C[22][1], E[22]]
    O['aksam'] = T[24]; O['ev'] = T[25]; O['yur'] = [T[25] + .4, C[27][1]]; O['yasla'] = C[27][2]
    O['kalem'] = C[28][0] + .3; O['ciz'] = [C[28][2], C[28][2] + 1.1]
    O['sahne'] = {'ofis1': 0, 'ofis2': T[8], 'gol1': T[11], 'gol2': T[24], 'ev': T[25]}
    return O
OLAY = olaylar()
YELLOW = (228, 178, 52); TILE = (92, 150, 210); STONE = (196, 186, 168); SKY = (214, 226, 236)

# ---------- ofis ----------
def pencere_gun(pen, d, x0, y0, x1, y1, t, aksam=0.):
    sky = mix((246, 200, 150), aksam, base=SKY)
    rect(pen, x0, y0, x1, y1, 7, fill=sky)
    for i, (bx, bw, bh) in enumerate([(x0 + 20, 60, 150), (x0 + 90, 50, 210), (x0 + 150, 70, 120), (x0 + 230, 50, 180)]):
        if bx + bw > x1 - 8: continue
        pen.poly([(bx, y1), (bx, y1 - bh), (bx + bw, y1 - bh), (bx + bw, y1)], fill=mix((150, 150, 160), .7), w=4)
        for k in range(3):
            d.rectangle([bx + 12, y1 - bh + 20 + k * 40, bx + 22, y1 - bh + 34 + k * 40], fill=mix((250, 220, 140) if aksam > .5 else (230, 230, 236), .9))
    pen.line([((x0 + x1) / 2, y0), ((x0 + x1) / 2, y1)], 6)
def masa(pen, d, t):
    pen.line([(430, 1010), (1030, 1010)], 9); pen.line([(470, 1010), (470, FLOOR)], 8); pen.line([(990, 1010), (990, FLOOR)], 8)
    # dizüstü
    pen.poly([(720, 1005), (940, 1005), (960, 1012), (700, 1012)], fill=(200, 200, 206), w=5)
    pen.poly([(735, 1003), (755, 860), (925, 860), (935, 1003)], fill=(70, 72, 80), w=5)
    pen.poly([(762, 990), (778, 876), (908, 876), (918, 990)], fill=(180, 200, 220), outline=None)
    for k in range(4): pen.line([(790, 900 + k * 22), (880 - k * 12, 900 + k * 22)], 4, mix(INK, .4))
    # kupa
    pen.poly([(990 - 30, 1008), (990 - 30, 950), (990 + 8, 950), (990 + 8, 1008)], fill=(236, 230, 218), w=5)
    d.arc([990, 962, 1022, 994], 270, 90, fill=INK, width=5)
def sandalye(pen):
    pen.line([(280, 1070), (420, 1070)], 8); pen.line([(290, 1070), (290, FLOOR)], 7); pen.line([(410, 1070), (410, FLOOR)], 7)
    pen.line([(282, 1070), (262, 820)], 8)
def telefon_masada(pen, d, t):
    a0, a1 = OLAY['titre']; tel = OLAY['telAl']
    if t > tel: return
    s = math.sin(t * 60) * 5 * (seg(t, a0 - .2, a0) * (1 - seg(t, a1 - .2, a1)))
    x = 560 + s
    pen.poly([(x, 1004), (x + 90, 1004), (x + 92, 990), (x + 2, 990)], fill=(60, 60, 66), w=4)
    if s != 0:
        for k in (1, 2): d.arc([x + 45 - 30 * k, 950 - 18 * k, x + 45 + 30 * k, 1000], 220, 320, fill=mix(BLUE, .7), width=4)
def mesaj_balonu(pen, d, img, t):
    a = ease(seg(t, OLAY['mesaj'], OLAY['mesaj'] + .4)) * (1 - ease(seg(t, T[2] - .3, T[2])))
    if a <= 0: return
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay); p2 = Pen(ld, 11)
    p2.poly([(300, 220), (960, 220), (960, 760), (440, 760), (380, 830), (390, 760), (300, 760)], fill=(250, 246, 236, 255), outline=INK + (255,), w=6)
    yaz(ld, (330, 270), 'Selma Teyze (eski komşu)', 40, anchor='lm')
    rect(p2, 340, 310, 920, 640, 5, fill=SKY)
    bina(p2, ld, (340, 310, 920, 640), 1.0, t, ufak=True)
    yaz(ld, (340, 700), '"Bizim bina da gitti."', 52, anchor='lm')
    al = np.asarray(lay).copy(); al[..., 3] = (al[..., 3] * a).astype(np.uint8); img.alpha_composite(Image.fromarray(al))
def dusunce_balonu(pen, d, img, t):
    a = ease(seg(t, OLAY['balon'], OLAY['balon'] + .7))
    if a <= 0: return
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay); p2 = Pen(ld, 41)
    for (cx, cy, r) in [(380, 700, 12), (420, 650, 20)]: p2.circle((cx, cy), r, fill=(250, 246, 236, 255), outline=INK + (255,), w=5)
    pts = []
    for i in range(14):
        u = i / 14 * 2 * math.pi; pts.append((600 + 330 * math.cos(u) * (1 + .07 * math.sin(5 * u)), 400 + 210 * math.sin(u) * (1 + .07 * math.cos(5 * u))))
    p2.poly(pts, fill=(250, 246, 236, 255), outline=INK + (255,), w=6)
    p2.line([(380, 560), (820, 560)], 4, INK + (150,))
    al = np.asarray(lay).copy(); al[..., 3] = (al[..., 3] * a).astype(np.uint8); img.alpha_composite(Image.fromarray(al))
def scene_ofis(t, d, img):
    b = KAYNAMA(t); pen = Pen(d, b)
    ak = ease(seg(t, OLAY['otuz'] - .5, OLAY['otuz'] + 1.5)) if t > OLAY['sahne']['ofis2'] else 0
    pencere_gun(pen, d, 90, 330, 400, 640, t, aksam=ak)
    zemin(pen, b); masa(pen, d, t); sandalye(pen); telefon_masada(pen, d, t)
    if t < OLAY['sahne']['ofis2']: mesaj_balonu(pen, d, img, t)
    else: dusunce_balonu(pen, d, img, t)

# ---------- bina (telefondaki fotoğraf) ----------
def bina(pen, d, box, z, t, ufak=False):
    """kentsel dönüşümde yıkılan apartman; box: ekranın iç alanı. z>1: odaya yakınlaş"""
    x0, y0, x1, y1 = box; W_, H_ = x1 - x0, y1 - y0
    k = min(W_ / 700, H_ / 1000); ox = x0 + (W_ - 700 * k) / 2; oy = y0 + (H_ - 1000 * k) / 2
    fx, fy = 300, 640                                         # bina koordinatında pervazın yeri (yakınlaşma odağı)
    sz = clamp((z - 1) / 2.6); fxs = lerp(ox + fx * k, x0 + W_ / 2, sz); fys = lerp(oy + fy * k, y0 + H_ / 2, sz)
    def P(x, y): return (fxs + (x - fx) * k * z, fys + (y - fy) * k * z)
    def L(pts, w, c=INK): pen.line([P(*p) for p in pts], max(2, w * k * (z if z > 1 else 1) ** .5), c, jit=.6)
    def F(pts, fill, w=5): pen.poly([P(*p) for p in pts], fill=fill, w=max(2, w * k), jit=.6)
    if not ufak: pen.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill=SKY, outline=None, jit=0)
    # sağlam sol yarı: 4 kat (y 180..980), kat yüksekliği 200
    F([(60, 980), (60, 180), (360, 180), (360, 980)], (226, 214, 196))
    for kat in range(4):
        yy = 180 + kat * 200
        L([(60, yy), (360, yy)], 4)
        for wx in (100, 240):
            if kat == 2 and wx == 240: continue
            F([(wx, yy + 50), (wx + 80, yy + 50), (wx + 80, yy + 150), (wx, yy + 150)], (150, 170, 190), 4)
    # yıkık sağ yarı: ikinci kat (y 580..780) açıkta; tırtıklı kenar
    jag = [(360, 180), (420, 260), (390, 330), (470, 420), (440, 500), (520, 580)]
    F([(360, 980)] + [(360, 580)] + [(520, 580), (640, 580), (640, 980)], (226, 214, 196))
    F([(360, 780), (640, 780), (640, 800), (360, 800)], (180, 170, 156), 4)          # döşeme
    L(jag, 5)
    # açıkta kalan mutfak (ikinci kat): mavi fayanslar
    fa = 1.0 if ufak else .55 + .45 * ease(seg(t, OLAY['fayans'] - .2, OLAY['fayans'] + .5))
    for i in range(6):
        for j in range(3):
            xa, ya = 460 + i * 30, 620 + j * 30
            F([(xa, ya), (xa + 28, ya), (xa + 28, ya + 28), (xa, ya + 28)], mix(TILE, fa), 2)
    # oda: pervaz (kapı kasası) ve boy çizgileri
    F([(286, 600), (314, 600), (314, 780), (286, 780)], (214, 190, 150), 3)
    for i, hy in enumerate((740, 720, 700, 680, 665)):
        L([(288, hy), (312, hy)], 2, mix(INK, .8))
    # kepçe: sağdan uzanan sarı kol
    kp = ease(seg(t, OLAY['kepce'] - .3, OLAY['kepce'] + 1.0)) if not ufak else 1
    sw = 6 * math.sin(t * 1.3) if not ufak else 0
    j0 = (700, 980); j1 = (lerp(760, 660, kp), lerp(700, 430, kp) + sw); j2 = (lerp(720, 560, kp), lerp(640, 520, kp) + sw)
    L([j0, j1], 26, YELLOW); L([j1, j2], 20, YELLOW)
    F([(j2[0] - 40, j2[1]), (j2[0] + 30, j2[1] - 10), (j2[0] + 20, j2[1] + 60), (j2[0] - 30, j2[1] + 50)], YELLOW, 5)
    for i in range(4): L([(j2[0] - 32 + i * 16, j2[1] + 52), (j2[0] - 36 + i * 16, j2[1] + 72)], 6)
    # moloz ve toz
    rr = np.random.default_rng(5)
    for i in range(14):
        mx, my = rr.uniform(380, 680), rr.uniform(930, 985); s = rr.uniform(10, 26)
        F([(mx, my), (mx + s, my - s * .6), (mx + s * 1.5, my)], STONE, 3)
    if not ufak:
        for i in range(8):
            u = ((t * .25 + i / 8) % 1); dx, dy = 520 + 120 * math.sin(i * 2.1) + 40 * u, 900 - 280 * u
            c = P(dx, dy); r_ = (14 + 30 * u) * k * max(1, z) ** .5
            d.ellipse([c[0] - r_, c[1] - r_, c[0] + r_, c[1] + r_], outline=mix(INK, .25 * (1 - u)), width=3)
    L([(0, 980), (700, 980)], 5)

PH = (190, 230, 890, 1340)
def scene_foto(t, d, img):
    b = KAYNAMA(t); pen = Pen(d, b)
    x0, y0, x1, y1 = PH
    pen.poly([(x0, y0 + 40), (x0 + 40, y0), (x1 - 40, y0), (x1, y0 + 40), (x1, y1 - 40), (x1 - 40, y1), (x0 + 40, y1), (x0, y1 - 40)], fill=(60, 58, 64), w=8)
    box = (x0 + 24, y0 + 70, x1 - 24, y1 - 70)
    z = 1 + 2.6 * ease(seg(t, *OLAY['zoom']))
    scr = Image.new('RGBA', (box[2] - box[0], box[3] - box[1]), SKY + (255,)); sd = ImageDraw.Draw(scr)
    bina(Pen(sd, 21), sd, (0, 0, scr.width, scr.height), z, t)
    img.alpha_composite(scr, (box[0], box[1])); d = ImageDraw.Draw(img); pen = Pen(d, b + 1)
    if z > 1.05:                                                      # iki parmakla büyütme
        a = seg(z, 1.05, 1.4) * (1 - seg(z, 3.2, 3.6))
        for s_ in (-1, 1):
            cx = 540 + s_ * lerp(60, 200, seg(z, 1, 3.6)); cy = 1000 + s_ * lerp(40, 140, seg(z, 1, 3.6))
            d.ellipse([cx - 34, cy - 34, cx + 34, cy + 34], outline=mix(INK, .5 * a), width=5)

# ---------- pervaz (yakın plan) ----------
PV = (430, 560)                       # pervaz kasasının x aralığı
def boy_y(m): return FLOOR - 470 * m  # metre → y
IZLER = [(.92, '3'), (1.08, '5'), (1.22, '7'), (1.34, '9'), (1.50, '12 yaş')]
def scene_pervaz(t, d, img):
    b = KAYNAMA(t); pen = Pen(d, b)
    ikinci = t >= T[19] - .1
    gun = ease(seg(t, OLAY['gunes'] - .3, OLAY['gunes'] + 1.5)) if ikinci else 0
    # gökyüzü (duvarın gittiği yer) ve kırık duvar
    pen.poly([(600, 160), (1080, 160), (1080, FLOOR), (600, FLOOR)], fill=mix((250, 226, 170), gun, base=SKY), outline=None, jit=0)
    jag = [(600, 160), (700, 260), (650, 380), (760, 470), (690, 600), (800, 720), (720, 860), (830, 980), (760, 1100), (860, FLOOR)]
    pen.poly([(0, 160)] + jag + [(0, FLOOR)], fill=(222, 210, 190), outline=None, jit=0)
    pen.line(jag, 7)
    # mavi fayans kenarı (mutfaktan bir parça)
    for j in range(3):
        for i in range(2): rect(pen, 610 + i * 50, 1040 + j * 50, 656 + i * 50, 1086 + j * 50, 3, fill=TILE)
    # pervaz
    rect(pen, PV[0], 160, PV[1], FLOOR, 7, fill=(214, 190, 150))
    pen.line([(PV[0] + 20, 160), (PV[0] + 20, FLOOR)], 3, mix(INK, .35))
    rect(pen, 150, 160, PV[0] - 6, FLOOR, 5, fill=(150, 116, 84))                   # kapı kanadı (aralık)
    pen.line([(0, FLOOR), (1080, FLOOR)], 6)
    if gun > 0: glow(img, (900, 500), 520, (252, 220, 150), .55 * gun); d = ImageDraw.Draw(img); pen = Pen(d, b + 2)
    # boy çizgileri: kurşun kalem, sırayla belirir
    c0 = OLAY['cizgi']
    for i, (m, lab) in enumerate(IZLER):
        a = 1 if ikinci else ease(seg(t, c0 + i * .22, c0 + i * .22 + .3))
        if a <= 0: continue
        y = boy_y(m); son = i == len(IZLER) - 1
        col = mix(BLUE if (son and t > OLAY['oniki'] - .2) else (90, 86, 82), a)
        pen.line([(PV[0] + 6, y), (PV[1] - 6, y)], 5, col, jit=.4)
        yaz(d, (PV[1] + 20, y), lab, 52 if son else 44, col=(90, 86, 82) if not (son and t > OLAY['oniki'] - .2) else BLUE, a=a, anchor='lm')
    # üstü boş: kesikli çerçeve
    yb = boy_y(IZLER[-1][0])
    bo = ease(seg(t, OLAY['olcmemis'] - .2, OLAY['olcmemis'] + .5)) * (1 - ease(seg(t, T[8] - .5, T[8]))) if not ikinci else ease(seg(t, OLAY['bos'] - .2, OLAY['bos'] + .5))
    if bo > 0:
        for k in range(10):
            yy = yb - 30 - k * 34
            if yy < 200: break
            pen.line([(PV[0] - 30, yy), (PV[0] - 12, yy)], 4, mix(INK, .4 * bo)); pen.line([(PV[1] + 12, yy), (PV[1] + 30, yy)], 4, mix(INK, .4 * bo))
    # yirmi iki yıl: kimsenin çizmediği izler (silik, adsız), yukarı doğru
    if ikinci:
        h0, h1 = OLAY['hayal']
        for i in range(6):
            m = 1.55 + i * .045; a = ease(seg(t, h0 + i * .3, h0 + i * .3 + .4))
            if a <= 0: continue
            y = boy_y(m)
            for k in range(6):
                xa = PV[0] + 8 + k * 21; pen.line([(xa, y), (xa + 12, y)], 4, mix(BLUE, .45 * a), jit=.2)
    # toz zerrecikleri güneşte
    if gun > 0:
        rr = np.random.default_rng(9)
        for i in range(24):
            px = rr.uniform(450, 1050); py = (rr.uniform(200, 1200) - t * 18 * rr.uniform(.4, 1)) % 1050 + 180
            d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=mix((250, 240, 210), .8 * gun, base=(222, 210, 190)))

# ---------- göl (Bollingen) ----------
TOWER1 = (470, 640); MID = (640, 800); TOWER2 = (800, 930)
def kule(pen, d, x0, x1, ytop, frac, roof=True, pencere=True, lamba=0.):
    if frac <= 0: return
    pts = [(x0, FLOOR), (x0, ytop), (x1, ytop), (x1, FLOOR)]
    if frac < 1: pen.line(pts, 7, frac=frac); return
    pen.poly(pts, fill=STONE, w=7)
    rr = np.random.default_rng(int(x0))
    for k in range(int((FLOOR - ytop) / 46)):                     # taş sıraları
        yy = FLOOR - 30 - k * 46; off = (k % 2) * 30
        for xx in np.arange(x0 + 20 + off, x1 - 20, 60): pen.line([(xx, yy), (xx + 30, yy + rr.uniform(-3, 3))], 3, mix(INK, .3))
    if roof: pen.poly([(x0 - 14, ytop), ((x0 + x1) / 2, ytop - 120), (x1 + 14, ytop)], fill=(150, 96, 70), w=6)
    if pencere:
        wx = (x0 + x1) / 2; rect(pen, wx - 22, ytop + 80, wx + 22, ytop + 150, 5, fill=mix((250, 214, 130), lamba, base=(90, 96, 110)))
def scene_gol(t, d, img):
    b = KAYNAMA(t); pen = Pen(d, b)
    aksam = ease(seg(t, OLAY['aksam'] - .3, OLAY['aksam'] + 1.5)) if t >= OLAY['sahne']['gol2'] - .1 else 0
    pen.poly([(0, 160), (1080, 160), (1080, 1000), (0, 1000)], fill=mix((240, 196, 150), aksam, base=SKY), outline=None, jit=0)
    if aksam > 0: pen.circle((200, 760), 60, fill=mix((236, 150, 84), aksam, base=SKY), outline=None)
    # dağlar, göl
    pen.poly([(0, 1000), (0, 860), (180, 780), (360, 870), (560, 760), (780, 860), (1080, 800), (1080, 1000)], fill=(176, 186, 196), w=5)
    pen.poly([(0, 1000), (1080, 1000), (1080, 1120), (0, 1120)], fill=(140, 176, 206), w=5)
    for i in range(7):
        y = 1020 + (i % 3) * 30; x = (80 + i * 150 + t * 14) % 1080
        pen.line([(x, y), (x + 30, y - 6), (x + 60, y)], 3, mix(INK, .5))
    pen.poly([(0, 1120), (1080, 1120), (1080, FLOOR), (0, FLOOR)], fill=(206, 196, 160), outline=None, jit=0)
    zemin(pen, b)
    # not kâğıdı
    an = ease(seg(t, OLAY['gol'], OLAY['gol'] + .8))
    if an > 0 and t < OLAY['sahne']['gol2']:
        pen.poly([(70, 210), (440, 196), (448, 330), (78, 342)], fill=mix((250, 244, 220), an), outline=mix(INK, an), w=5)
        e = ease(seg(t, OLAY['emma'] - .4, OLAY['emma'] + .2))
        yaz(d, (260, 248), 'Bollingen', 58, a=an); yaz(d, (260, 302), 'Zürih Gölü · 1923' if e < .5 else 'Emma Jung · 1955', 40, a=an * abs(1 - 2 * e) if e < 1 else an)
    # ev parçaları
    kule(pen, d, *TOWER1, 640, seg(t, OLAY['kule1'], OLAY['kule1'] + 1.4), lamba=ease(seg(t, OLAY['lamba'], OLAY['lamba'] + .5)))
    kule(pen, d, *TOWER2, 700, seg(t, OLAY['kule2'] - .1, OLAY['kule2'] + .6), lamba=ease(seg(t, OLAY['lamba'], OLAY['lamba'] + .5)))
    fm = seg(t, OLAY['kanat'] - .1, OLAY['kanat'] + .5)
    if fm > 0:                                                       # alçak orta bölüm
        mx0, mx1 = MID; ytop = 960
        if fm < 1: pen.line([(mx0, FLOOR), (mx0, ytop), (mx1, ytop), (mx1, FLOOR)], 7, frac=fm)
        else:
            pen.poly([(mx0, FLOOR), (mx0, ytop), (mx1, ytop), (mx1, FLOOR)], fill=STONE, w=7)
            pen.poly([(mx0 - 8, ytop), ((mx0 + mx1) / 2, ytop - 50), (mx1 + 8, ytop)], fill=(150, 96, 70), w=6) if t < OLAY['kat'][0] else None
            an_ = ease(seg(t, OLAY['anla'] - .2, OLAY['anla'] + .6))
            rect(pen, (mx0 + mx1) / 2 - 26, 1060, (mx0 + mx1) / 2 + 26, 1140, 5, fill=mix(BLUEL, an_, base=(90, 96, 110)))
            if an_ > 0: glow(img, ((mx0 + mx1) / 2, 1100), 200, BLUE, .35 * an_); d = ImageDraw.Draw(img); pen = Pen(d, b + 5)
            oa = ease(seg(t, OLAY['orta'] - .2, OLAY['orta'] + .4)) * (1 - ease(seg(t, OLAY['anla'] + .5, OLAY['anla'] + 1.2)))
            if oa > 0:                                               # alçak kalan bölüm: kesikli işaret
                for k in range(8):
                    xa = mx0 - 20 + k * 26; pen.line([(xa, ytop - 40), (xa + 14, ytop - 40)], 5, mix(BLUE, oa))
    fk = seg(t, *OLAY['kat'])
    if fk > 0:                                                       # yeni kat
        mx0, mx1 = MID; yk = 800
        if fk < 1: pen.line([(mx0, 960), (mx0, yk), (mx1, yk), (mx1, 960)], 7, BLUE, frac=fk)
        else:
            pen.poly([(mx0, 960), (mx0, yk), (mx1, yk), (mx1, 960)], fill=mix(STONE, 1, base=(230, 224, 210)), w=7)
            pen.poly([(mx0 - 10, yk), ((mx0 + mx1) / 2, yk - 70), (mx1 + 10, yk)], fill=(150, 96, 70), w=6)
            ly = ease(seg(t, OLAY['aksam'], OLAY['aksam'] + 1.2)) if t >= OLAY['sahne']['gol2'] else 0
            rect(pen, (mx0 + mx1) / 2 - 24, 850, (mx0 + mx1) / 2 + 24, 920, 5, fill=mix((250, 214, 130), ly, base=(90, 96, 110)))
            if ly > 0: glow(img, ((mx0 + mx1) / 2, 885), 220, (250, 214, 130), .5 * ly); d = ImageDraw.Draw(img); pen = Pen(d, b + 6)
    fa = seg(t, OLAY['avlu'] - .1, OLAY['avlu'] + .5)
    if fa > 0: pen.line([(930, FLOOR - 120), (1040, FLOOR - 120), (1040, FLOOR)], 7, frac=fa)
    # kuyu ve odun
    fq = ease(seg(t, OLAY['kuyu'] - .2, OLAY['kuyu'] + .3))
    if fq > 0:
        pen.circle((150, 1200), 70, ry=22, fill=mix(STONE, fq), outline=mix(INK, fq), w=6)
        pen.poly([(80, 1200), (80, 1250), (220, 1250), (220, 1200)], fill=mix(STONE, fq), outline=mix(INK, fq), w=6)
        pen.line([(95, 1200), (95, 1060), (205, 1060), (205, 1200)], 6, mix(INK, fq))
    fo = ease(seg(t, OLAY['odun'] - .2, OLAY['odun'] + .3))
    if fo > 0:
        for i in range(5):
            cx = 330 + (i % 3) * 34 + (i // 3) * 17; cy = 1230 - (i // 3) * 30
            pen.circle((cx, cy), 17, fill=mix((176, 130, 90), fo), outline=mix(INK, fo), w=4)

# ---------- ev (kiralık daire, akşam) ----------
KAPI = (560, 760); CIZGI_Y = 680
def scene_ev(t, d, img):
    b = KAYNAMA(t); pen = Pen(d, b)
    pen.poly([(0, 160), (1080, 160), (1080, FLOOR), (0, FLOOR)], fill=(232, 222, 204), outline=None, jit=0)
    zemin(pen, b)
    pencere_gun(pen, d, 90, 380, 330, 640, t, aksam=1.0)
    x0, x1 = KAPI
    rect(pen, x0 - 22, 520, x1 + 22, FLOOR, 8, fill=(214, 190, 150))
    rect(pen, x0, 540, x1, FLOOR, 6, fill=(176, 140, 104))
    pen.circle((x1 - 30, 940), 11, fill=GOLDC, w=4)
    rect(pen, (x0 + x1) / 2 - 30, 600, (x0 + x1) / 2 + 30, 640, 4, fill=(246, 240, 226)); yaz(d, ((x0 + x1) / 2, 620), '7', 36)
    # tavan lambası
    pen.line([(860, 160), (860, 300)], 4); pen.poly([(820, 300), (900, 300), (880, 340), (840, 340)], fill=(250, 226, 160), w=5)
    glow(img, (860, 360), 260, (250, 226, 160), .35); d = ImageDraw.Draw(img); pen = Pen(d, b + 2)
    # askılık
    pen.line([(930, 700), (1010, 700)], 6); pen.line([(950, 700), (950, 730)], 4)
    # çizgi: başının üstüne
    c0, c1 = OLAY['ciz']; f = seg(t, c0, c1)
    if f > 0:
        pen.line([(x0 + 40, CIZGI_Y), (x1 - 40, CIZGI_Y)], 7, BLUE, frac=f, jit=.3)
        if f >= 1: yaz(d, (x1 + 50, CIZGI_Y), '34', 50, col=BLUE, a=ease(seg(t, c1, c1 + .5)), anchor='lm')

# ---------- kapak + kanca ----------
KAPAK_YAZI, KAPAK_ALT = 'BÜYÜMEK', 'Kafka Çay Evi Notları · Boy Çizgisi'
KANCA = ['Kimse ölçmedi,', 'yine de büyüdün.']
KAPAK_SON = T[0] - .15
_KAPAK = None
def kapak_img():
    global _KAPAK
    if _KAPAK is not None: return _KAPAK
    img = PAPERS[0].copy().convert('RGBA'); d = ImageDraw.Draw(img); pen = Pen(d, 5)
    x0, y0, x1, y1 = 170, 250, 910, 1150
    pen.poly([(x0 + 14, y0 + 14), (x1 + 14, y0 + 14), (x1 + 14, y1 + 14), (x0 + 14, y1 + 14)], fill=(214, 204, 186), outline=None)
    pen.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill=(52, 70, 104), w=8)
    pen.line([(x0 + 46, y0), (x0 + 46, y1)], 5, (36, 50, 78))
    pen.line([(x1 - 70, y0), (x1 - 70, y1)], 14, (181, 72, 60))
    pen.poly([(270, 520), (800, 520), (800, 800), (270, 800)], fill=(246, 240, 226), w=6)
    yaz(d, (535, 640), KAPAK_YAZI, 100)
    pen.line([(340, 715), (740, 715)], 4, mix(INK, .5))
    yaz(d, (540, 760), KAPAK_ALT, 40, col=(90, 80, 70))
    pervaz_foto(d, Pen(d, 9), 540, 985)
    for i, satir in enumerate(KANCA):
        f = FT; w = d.textlength(satir, font=f)
        d.text((540 - w / 2, 1330 + i * 92), satir, font=f, fill=INK)
    _KAPAK = img; return img
def pervaz_foto(d, pen, cx, cy):
    x0, y0, x1, y1 = cx - 200, cy - 135, cx + 200, cy + 135
    pen.poly([(x0, y0 + 6), (x1, y0 - 4), (x1 + 4, y1), (x0 + 2, y1 + 6)], fill=(246, 240, 226), w=5)
    pen.poly([(x0 + 20, y0 + 20), (x1 - 20, y0 + 16), (x1 - 18, y1 - 20), (x0 + 22, y1 - 16)], fill=SKY, outline=None)
    pen.poly([(x0 + 20, y0 + 20), (cx + 40, y0 + 20), (cx + 10, cy - 40), (cx + 60, cy + 20), (cx + 20, y1 - 16), (x0 + 22, y1 - 16)], fill=(222, 210, 190), outline=None)
    pen.poly([(cx - 70, y0 + 20), (cx - 20, y0 + 20), (cx - 20, y1 - 16), (cx - 70, y1 - 16)], fill=(214, 190, 150), w=4)
    for i, yy in enumerate((y1 - 50, y1 - 75, y1 - 98, y1 - 118)):
        pen.line([(cx - 66, yy), (cx - 24, yy)], 3, BLUE if i == 3 else (90, 86, 82))
    yaz(d, (cx + 10, y1 - 118), '12', 30, col=BLUE, anchor='lm')

def kapak_ust(img, t):
    if t >= KAPAK_SON + .5: return img
    return Image.blend(img, kapak_img(), 1 - ease(seg(t, KAPAK_SON, KAPAK_SON + .5)))

SAHNELER = ['ofis'] * 2 + ['foto'] * 3 + ['pervaz'] * 3 + ['ofis'] * 3 + ['gol'] * 8 + ['pervaz'] * 5 + ['gol'] + ['ev'] * 4
assert len(SAHNELER) == NG

def scene_img(name, t):
    img = PAPERS[KAYNAMA(t) % 3].copy().convert('RGBA'); d = ImageDraw.Draw(img)
    globals()['scene_' + name](t, d, img)
    return img

# ---------------- altyazı ----------------
def subtitle(img, t):
    d = ImageDraw.Draw(img)
    for g, (chunks, _) in enumerate(GROUPS):
        last = g == NG - 1; nxt = DUR if last else T[g + 1]
        if not (T[g] <= t < nxt): continue
        endfade = 1 - seg(t, DUR - 1.8, DUR - 1.3) if last else 1 - seg(t, nxt - .3, nxt)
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
    if t > DUR - 1.4:                       # döngü: son kare ilk kareyle (kapak + kanca) aynı
        img = Image.blend(img, kapak_img(), ease(seg(t, DUR - 1.4, DUR - .3)))
    img = kapak_ust(img, t)
    subtitle(img, t)
    return img.convert('RGB')

def init():
    global PAPERS, FT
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
        json.dump(dict(T=T, C=C, E=E, DUR=DUR, FPS=FPS, OY=OY, FLOOR=FLOOR, DUYGU=duygu_listesi(), SAHNELER=SAHNELER, OLAY=OLAY), open(os.environ['SAHNE'], 'w'))
    d = os.environ.get('KARELER', os.path.join(HERE, '..', 'arka')); os.makedirs(d, exist_ok=True)
    with Pool(4, initializer=init) as pool:
        for i, b in enumerate(pool.imap(work, range(n), chunksize=6)):
            Image.frombytes('RGB', (W, H), b).save(f'{d}/{i:05d}.jpg', quality=93)
    print('ok kareler', n, round(DUR, 2))
