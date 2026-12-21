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

# ---------------- Beş Yıl Önce Bugün: sahneler ----------------
# otobus (g0-1, g6-9, g22-32) · foto (g2-5) · atolye: Amsterdam 1669 (g10-15) · rontgen (g16-19) · paylasim (g20-21)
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
    O['ani'] = C[1][1] - .1; O['telAl'] = C[1][0] + .2
    O['sil'] = C[3][1] + .2; O['kol'] = C[4][0]; O['karin'] = C[4][1]; O['goz'] = C[4][2]; O['gormesin'] = T[5]
    O['ekran'] = T[6] + .2; O['guzel'] = C[7][0]; O['rakam'] = T[8]; O['deniz'] = C[9][1]; O['elbise'] = C[9][2]; O['fotoIkon'] = C[9][3]
    O['borc'] = C[11][1]; O['satildi'] = C[12][0]; O['mezar'] = C[12][1]; O['kareler'] = [C[13][1], E[13]]
    O['sarik'] = C[14][1]; O['tuy'] = C[14][2]; O['zincir'] = C[14][3]; O['tuval'] = C[15][1]; O['gozalti'] = C[15][2]; O['burun'] = C[15][3]
    O['tara'] = [C[16][1], E[16] + .4]; O['el'] = C[17][1]; O['firca'] = C[17][2]; O['sil2'] = [C[18][0] + .6, C[18][1] + .6]; O['bak'] = C[18][2]; O['yalniz'] = T[19]
    O['kartlar'] = [T[20], E[20]]; O['begenme'] = C[21][1]
    O['dur'] = T[22]; O['anne'] = T[23]; O['laf'] = T[24]; O['gelecek'] = T[25]; O['bukadin'] = T[26]; O['kadim'] = T[27]
    O['kamera'] = T[31]; O['cek'] = C[31][2] + .3; O['silme'] = C[32][1]
    O['sahne'] = {'otobus1': 0, 'foto': T[2], 'otobus2': T[6], 'atolye': T[10], 'rontgen': T[16], 'paylasim': T[20], 'otobus3': T[22]}
    return O
OLAY = olaylar()
YELLOW = (228, 178, 52); SKY = (214, 226, 236); SEA = (92, 150, 210); SAND = (234, 214, 170); RED = (196, 60, 48)
WALL = (226, 220, 204); SEAT = (70, 104, 150)

def katman(img, ciz, a, seed=11):
    """ayrı katmana çiz, a saydamlığıyla bindir"""
    if a <= 0: return
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay); p2 = Pen(ld, seed)
    ciz(ld, p2, lay)
    al = np.asarray(lay).copy(); al[..., 3] = (al[..., 3] * clamp(a)).astype(np.uint8); img.alpha_composite(Image.fromarray(al))

def cop(pen, d, x, y, s, col=INK, havlu=False, kisik=False, sac=True):
    """küçük çöp insan (küçük resimler için): x,y ayak, s ölçek"""
    hy = y - 170 * s
    pen.line([(x - 22 * s, y), (x, y - 70 * s), (x + 22 * s, y)], max(2, int(6 * s)), col)
    pen.line([(x, y - 70 * s), (x, hy + 30 * s)], max(2, int(6 * s)), col)
    pen.line([(x - 34 * s, y - 130 * s), (x, hy + 50 * s), (x + 34 * s, y - 150 * s)], max(2, int(6 * s)), col)
    if havlu: pen.poly([(x + 30 * s, y - 160 * s), (x + 48 * s, y - 158 * s), (x + 44 * s, y - 60 * s), (x + 26 * s, y - 62 * s)], fill=(236, 120, 96), w=max(2, int(4 * s)))
    pen.circle((x, hy), 26 * s, fill=(246, 238, 224), w=max(2, int(5 * s)))
    if sac: d.arc([x - 28 * s, hy - 30 * s, x + 28 * s, hy + 26 * s], 180, 360, fill=(60, 44, 36), width=max(3, int(9 * s)))
    for sd in (-1, 1):
        ex = x + sd * 10 * s
        if kisik: d.arc([ex - 6 * s, hy - 4 * s, ex + 6 * s, hy + 6 * s], 200, 340, fill=col, width=max(2, int(3 * s)))
        else: d.ellipse([ex - 3 * s, hy - 3 * s, ex + 3 * s, hy + 3 * s], fill=col)
    d.arc([x - 10 * s, hy + 2 * s, x + 10 * s, hy + 16 * s], 20, 160, fill=col, width=max(2, int(3 * s)))

def plaj(pen, d, box, kisi=True):
    x0, y0, x1, y1 = box; h = y1 - y0
    pen.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill=SKY, outline=None, jit=0)
    pen.circle((x1 - (x1 - x0) * .2, y0 + h * .16), h * .07, fill=(246, 204, 96), w=3)
    pen.poly([(x0, y0 + h * .45), (x1, y0 + h * .45), (x1, y0 + h * .7), (x0, y0 + h * .7)], fill=SEA, outline=None, jit=0)
    for k in range(3):
        yy = y0 + h * (.5 + .06 * k); pen.line([(x0 + 20 + 30 * k, yy), (x0 + (x1 - x0) * .4, yy)], 3, (210, 230, 246))
    pen.poly([(x0, y0 + h * .7), (x1, y0 + h * .7), (x1, y1), (x0, y1)], fill=SAND, outline=None, jit=0)
    if kisi: cop(pen, d, (x0 + x1) / 2, y0 + h * .92, h / 420, havlu=True, kisik=True)

def telefon_cerceve(pen, box, fill=(40, 40, 46)):
    x0, y0, x1, y1 = box
    pen.poly([(x0 - 22, y0 - 60), (x1 + 22, y0 - 60), (x1 + 22, y1 + 60), (x0 - 22, y1 + 60)], fill=fill, w=7)
    pen.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill=(250, 248, 242), outline=None, jit=0)
    pen.line([((x0 + x1) / 2 - 40, y0 - 32), ((x0 + x1) / 2 + 40, y0 - 32)], 6, (90, 90, 96))

def balon_kuyruk(pen, pts): pen.poly(pts, fill=(250, 246, 236, 255), outline=INK + (255,), w=6)

def dusunce(pen, cx=610, cy=420, rx=340, ry=220, ucx=420, ucy=720):
    for (x, y, r) in [(ucx, ucy, 12), (ucx + 30, ucy - 50, 20)]: pen.circle((x, y), r, fill=(250, 246, 236, 255), outline=INK + (255,), w=5)
    pts = [(cx + rx * math.cos(u) * (1 + .07 * math.sin(5 * u)), cy + ry * math.sin(u) * (1 + .07 * math.cos(5 * u))) for u in np.linspace(0, 2 * math.pi, 15)[:-1]]
    pen.poly(pts, fill=(250, 246, 236, 255), outline=INK + (255,), w=6)

# ---------- otobüs ----------
def yol(t):                                    # pencereden geçen şehrin kayması (otobüs durunca durur)
    v = 70.; a, b = OLAY['dur'] - .4, OLAY['dur'] + .6; c, e = OLAY['kadim'], OLAY['kadim'] + 1.5
    def durgun(u):                             # [0,u] içinde duran süre
        s = 0
        for k in range(40):
            x = u * (k + .5) / 40
            hiz = 1 - ease(seg(x, a, b)) * (1 - ease(seg(x, c, e)))
            s += (1 - hiz) * u / 40
        return s
    return v * (t - durgun(t))
BINALAR = [(0, 150, 230, (196, 170, 150)), (170, 120, 300, (176, 186, 196)), (310, 200, 190, (214, 196, 168)), (530, 110, 270, (186, 166, 160)),
           (660, 180, 220, (200, 206, 196)), (860, 140, 320, (170, 160, 172)), (1020, 210, 200, (210, 190, 170)), (1250, 150, 260, (180, 190, 200))]
TILE_W = 1420
def pencere(pen, d, img, t, gunes=0.):
    X0, Y0, X1, Y1 = 60, 300, 1020, 640
    pen.poly([(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)], fill=mix((250, 222, 170), gunes, base=SKY), outline=None, jit=0)
    p = yol(t)
    for rep in range(-1, 2):
        for bx, bw, bh, col in BINALAR:
            x = bx + rep * TILE_W - (p % TILE_W)
            a, b = max(X0, x), min(X1, x + bw)
            if b <= a: continue
            top = Y1 - bh * .9
            d.rectangle([a, top, b, Y1], fill=col)
            for wy in range(int(top + 20), Y1 - 20, 46):
                for wx in range(int(x + 16), int(x + bw - 20), 38):
                    if a <= wx and wx + 14 <= b: d.rectangle([wx, wy, wx + 14, wy + 20], fill=mix((250, 236, 200), .8))
    glow(img, (820, 400), 300, (250, 220, 150), .55 * gunes)
    for xx in (X0, 380, 700, X1): pen.line([(xx, Y0), (xx, Y1)], 9)
    pen.line([(X0, Y0), (X1, Y0)], 9); pen.line([(X0, Y1), (X1, Y1)], 9)
def scene_otobus(t, d, img):
    pen = Pen(d, 3)
    pen.poly([(0, 150), (1080, 150), (1080, FLOOR), (0, FLOOR)], fill=WALL, outline=None, jit=0)
    gunes = ease(seg(t, OLAY['kadim'], OLAY['kadim'] + 3)) if t > OLAY['sahne']['otobus3'] else 0
    pencere(pen, d, img, t, gunes); d = ImageDraw.Draw(img); pen = Pen(d, 4)
    pen.line([(40, 220), (1040, 220)], 8, (150, 150, 156))                 # tutunma borusu
    sal = math.sin(t * 1.7) * 6 * (1 - ease(seg(t, OLAY['dur'], OLAY['dur'] + .5)) * (1 - ease(seg(t, OLAY['kadim'], OLAY['kadim'] + 1)))) if t > OLAY['sahne']['otobus3'] else math.sin(t * 1.7) * 6
    for x in (520, 800, 1000):
        pen.line([(x, 220), (x + sal, 280)], 4, (120, 120, 126)); pen.circle((x + sal, 296), 16, outline=(120, 120, 126), w=5)
    pen.line([(600, 220), (600, FLOOR)], 12, YELLOW)                        # sarı direk
    # koltuk
    pen.poly([(200, 760), (250, 760), (270, 1080), (220, 1080)], fill=SEAT, w=6)
    pen.poly([(220, 1060), (470, 1060), (470, 1095), (220, 1095)], fill=SEAT, w=6)
    pen.line([(260, 1095), (260, FLOOR)], 7); pen.line([(440, 1095), (440, FLOOR)], 7)
    zemin(pen, 0)
    otobus_ekler(t, d, img)

def ekran_kutu(ld, p2, cont, box=(470, 190, 980, 760)):
    """telefona yakın plan: sağ üstte büyük telefon, kuyruğu eldeki telefona"""
    x0, y0, x1, y1 = box
    p2.poly([(x0 + 40, y1 + 40), (x0 + 110, y1 + 40), (430, 900)], fill=(40, 40, 46, 255), w=5)
    telefon_cerceve(p2, (x0 + 22, y0 + 60, x1 - 22, y1 - 60))
    cont(ld, p2, (x0 + 22, y0 + 60, x1 - 22, y1 - 60))
def ani_icerik(baslik, alt='', kisi=True, foto=plaj):
    def c(ld, p2, b):
        x0, y0, x1, y1 = b
        yaz(ld, (x0 + 24, y0 + 40), 'Anılar', 34, col=(110, 104, 98), anchor='lm')
        yaz(ld, (x0 + 24, y0 + 92), baslik, 50, anchor='lm')
        foto(p2, ld, (x0 + 24, y0 + 130, x1 - 24, y1 - 30 - (40 if alt else 0)))
        if alt: yaz(ld, ((x0 + x1) / 2, y1 - 40), alt, 38, col=BLUE)
    return c
def otobus_kucuk(p2, ld, box):                 # beş yıl sonra: bu sabahın fotoğrafı
    x0, y0, x1, y1 = box; h = y1 - y0
    p2.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill=WALL, outline=None, jit=0)
    p2.poly([(x0 + 10, y0 + 10), (x1 - 10, y0 + 10), (x1 - 10, y0 + h * .45), (x0 + 10, y0 + h * .45)], fill=(250, 226, 180), w=3)
    p2.line([(x0 + (x1 - x0) * .7, y0 + 10), (x0 + (x1 - x0) * .7, y1)], 6, YELLOW)
    cop(p2, ld, x0 + (x1 - x0) * .4, y1 - 10, h / 330, kisik=True)
def selfie(p2, ld, box):
    x0, y0, x1, y1 = box; h = y1 - y0
    p2.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill=(250, 232, 196), outline=None, jit=0)
    cx, cy, r = (x0 + x1) / 2, y0 + h * .48, h * .26
    p2.circle((cx, cy), r, fill=(246, 238, 224), w=5)
    ld.arc([cx - r * 1.05, cy - r * 1.1, cx + r * 1.05, cy + r * .9], 180, 360, fill=(60, 44, 36), width=int(r * .28))
    for sd in (-1, 1): ld.arc([cx + sd * r * .38 - 14, cy - 6, cx + sd * r * .38 + 14, cy + 10], 200, 340, fill=INK, width=4)
    ld.arc([cx - 26, cy + r * .2, cx + 26, cy + r * .5], 20, 160, fill=INK, width=4)
def cop_yuz(p2, ld, box): selfie(p2, ld, box)
def otobus_ekler(t, d, img):
    O = OLAY; S = O['sahne']
    if t < S['foto']:                         # g1: anı bildirimi
        a = ease(seg(t, O['ani'], O['ani'] + .4))
        katman(img, lambda ld, p2, l: ekran_kutu(ld, p2, ani_icerik('Beş yıl önce bugün')), a)
    elif t < S['atolye']:
        a = ease(seg(t, O['ekran'], O['ekran'] + .4)) * (1 - ease(seg(t, O['rakam'] - .3, O['rakam'])))
        katman(img, lambda ld, p2, l: ekran_kutu(ld, p2, ani_icerik('Beş yıl önce bugün')), a)
        if t >= O['guzel']:
            k = ease(seg(t, O['guzel'], O['guzel'] + .5)) * a
            for i in range(3): glow(img, (600 + 140 * i, 300 + 40 * (i % 2)), 70, (240, 200, 120), .5 * k)
        b = ease(seg(t, O['rakam'] + .1, O['rakam'] + .7))
        def bal(ld, p2, l):
            dusunce(p2)
            p2.poly([(470, 260), (730, 260), (750, 420), (450, 420)], fill=(236, 236, 240, 255), outline=INK + (255,), w=6)   # tartı
            p2.poly([(530, 290), (670, 290), (670, 350), (530, 350)], fill=(60, 70, 64, 255), outline=INK + (255,), w=4)
            yaz(ld, (600, 320), ' -- ' if int(t * 2) % 2 else ' ?? ', 48, col=(150, 230, 150))
            for k, (an, ad) in enumerate([(O['deniz'], 'deniz'), (O['elbise'], 'elbise'), (O['fotoIkon'], 'foto')]):
                q = ease(seg(t, an, an + .4))
                if q <= 0: continue
                cx, cy = 480 + 150 * k, 520; col = mix(INK, .45 * q, base=(250, 246, 236))
                if ad == 'deniz':
                    for j in range(3): p2.line([(cx - 50 + 6 * j, cy - 20 + 18 * j), (cx - 20, cy - 30 + 18 * j), (cx + 10, cy - 20 + 18 * j), (cx + 50, cy - 30 + 18 * j)], 5, mix(SEA, .7 * q, base=(250, 246, 236)))
                elif ad == 'elbise': p2.poly([(cx - 18, cy - 50), (cx + 18, cy - 50), (cx + 50, cy + 40), (cx - 50, cy + 40)], fill=mix((214, 120, 140), .6 * q, base=(250, 246, 236)) + (255,), outline=col + (255,), w=5)
                else:
                    p2.poly([(cx - 50, cy - 30), (cx + 50, cy - 30), (cx + 50, cy + 40), (cx - 50, cy + 40)], fill=None, outline=col + (255,), w=5); p2.circle((cx, cy + 5), 22, outline=col + (255,), w=5)
        katman(img, bal, b, 21)
    else:                                       # otobus3 (g22-32)
        a = ease(seg(t, O['anne'], O['anne'] + .6)) * (1 - ease(seg(t, O['bukadin'] + .6, O['bukadin'] + 1.3)))
        def bal(ld, p2, l):
            dusunce(p2)
            q = ease(seg(t, O['laf'], O['laf'] + .5)) * (1 - ease(seg(t, O['gelecek'] - .2, O['gelecek'] + .3)))
            if q > 0:
                for i, s in enumerate(['"Allah', 'bugünümüzü', 'aratmasın."']): yaz(ld, (760, 330 + 62 * i), s, 56, a=q)
            g = ease(seg(t, O['gelecek'], O['gelecek'] + .6))
            if g > 0:
                gl = Image.new('RGBA', l.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(gl); gp = Pen(gd, 31)
                telefon_cerceve(gp, (520, 260, 700, 560))
                yaz(gd, (610, 290), '2031', 30, col=(110, 104, 98)); yaz(gd, (610, 330), 'Beş yıl önce bugün', 26)
                otobus_kucuk(gp, gd, (530, 360, 690, 550))
                al = np.asarray(gl).copy(); al[..., 3] = (al[..., 3] * g).astype(np.uint8); l.alpha_composite(Image.fromarray(al))
        katman(img, bal, a, 41)
        # selfie: flaş ve ekran
        f = seg(t, O['cek'], O['cek'] + .5)
        if 0 < f < 1: glow(img, (520, 820), 420, (255, 255, 250), (1 - f) * .9)
        s = ease(seg(t, O['cek'] + .5, O['cek'] + 1.0))
        def ekr(ld, p2, l):
            def c(ld, p2, b):
                x0, y0, x1, y1 = b
                selfie(p2, ld, (x0 + 20, y0 + 20, x1 - 20, y1 - 110))
                z = ease(seg(t, O['silme'] - .3, O['silme'] + .5))
                cx, cy = (x0 + x1) / 2, y1 - 55; col = mix(INK, 1 - .8 * z, base=(250, 248, 242))
                p2.poly([(cx - 22, cy - 18), (cx + 22, cy - 18), (cx + 16, cy + 28), (cx - 16, cy + 28)], fill=None, outline=col + (255,), w=5)
                p2.line([(cx - 30, cy - 24), (cx + 30, cy - 24)], 5, col + (255,))
                if z > 0: p2.poly([(x0 + 20, y0 + 20), (x1 - 20, y0 + 20), (x1 - 20, y1 - 110), (x0 + 20, y1 - 110)], fill=None, outline=BLUE + (255,), w=int(3 + 6 * z))
            ekran_kutu(ld, p2, c)
        katman(img, ekr, s, 51)

# ---------- foto (telefonda büyük: tatil fotoğrafı) ----------
PH = (190, 230, 890, 1340)
def scene_foto(t, d, img):
    pen = Pen(d, 7)
    x0, y0, x1, y1 = PH
    pen.poly([(x0 - 30, y0 - 80), (x1 + 30, y0 - 80), (x1 + 30, y1 + 80), (x0 - 30, y1 + 80)], fill=(40, 40, 46), w=8)
    plaj(pen, d, PH, kisi=False)
    yaz(d, ((x0 + x1) / 2, y0 - 40), 'Beş yıl önce bugün', 40, col=(236, 232, 224))
    a = ease(seg(t, OLAY['sil'], OLAY['sil'] + .4)) * (1 - ease(seg(t, OLAY['kol'] - .3, OLAY['kol'])) + ease(seg(t, OLAY['gormesin'], OLAY['gormesin'] + .4)) * 1.0)
    def dlg(ld, p2, l):
        p2.poly([(250, 1110), (830, 1110), (830, 1310), (250, 1310)], fill=(250, 248, 242, 255), w=5)
        yaz(ld, (540, 1160), 'Fotoğraf silinsin mi?', 44)
        p2.poly([(290, 1210), (520, 1210), (520, 1280), (290, 1280)], fill=(236, 232, 224, 255), w=4); yaz(ld, (405, 1245), 'Vazgeç', 40)
        p2.poly([(560, 1210), (790, 1210), (790, 1280), (560, 1280)], fill=RED + (255,), w=4); yaz(ld, (675, 1245), 'Sil', 44, col=(250, 246, 236))
    katman(img, dlg, min(1, a), 61)

# ---------- atölye (Amsterdam, 1669) ----------
TUVAL = (690, 500, 970, 880)
def kanal_evleri(pen, d, x0, y0, x1, y1):
    pen.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill=(206, 214, 222), outline=None, jit=0)
    for i, (bx, bw, bh, col) in enumerate([(x0 + 10, 80, 220, (150, 92, 70)), (x0 + 95, 70, 260, (120, 84, 64)), (x0 + 170, 90, 200, (166, 120, 90)), (x0 + 265, 60, 240, (110, 76, 60))]):
        if bx + bw > x1: bw = x1 - bx
        top = y1 - 60 - bh; st = bw / 4
        pen.poly([(bx, y1 - 60), (bx, top + 40), (bx + st, top + 40), (bx + st, top + 20), (bx + 2 * st - 6, top + 20), (bx + 2 * st - 6, top), (bx + 2 * st + 6, top), (bx + 2 * st + 6, top + 20), (bx + 3 * st, top + 20), (bx + 3 * st, top + 40), (bx + bw, top + 40), (bx + bw, y1 - 60)], fill=col, w=4)
        for wy in range(int(top + 60), int(y1 - 80), 50): d.rectangle([bx + bw / 2 - 9, wy, bx + bw / 2 + 9, wy + 26], fill=(236, 226, 196))
    pen.poly([(x0, y1 - 60), (x1, y1 - 60), (x1, y1), (x0, y1)], fill=(110, 140, 150), outline=None, jit=0)
def yuz_resim(pen, d, cx, cy, r, gen=0., kostum=None, gozalti=1., burun=1., goz=1.):
    """otoportre yüzü: koyu zemin üstünde"""
    pen.circle((cx, cy), r, ry=r * 1.18, fill=(222, 190, 150), w=max(3, int(r / 14)))
    if kostum == 'sarik':
        pen.circle((cx, cy - r * .95), r * 1.05, ry=r * .5, fill=(244, 240, 228), w=4); pen.circle((cx + r * .3, cy - r * 1.2), r * .2, fill=(214, 120, 52), w=3)
    elif kostum == 'tuy':
        pen.poly([(cx - r * 1.2, cy - r * .9), (cx + r * 1.2, cy - r * .9), (cx + r * .8, cy - r * 1.3), (cx - r * .8, cy - r * 1.3)], fill=(40, 34, 30), w=3)
        pen.line([(cx + r * .4, cy - r * 1.2), (cx + r * 1.0, cy - r * 2.0), (cx + r * 1.4, cy - r * 2.1)], max(3, int(r / 6)), (236, 232, 220))
    else:
        pen.circle((cx - r * .1, cy - r * 1.0), r * 1.0, ry=r * .38, fill=(36, 30, 28), w=3)        # bere
    if kostum == 'zincir':
        for k in range(3): d.arc([cx - r * (1.1 + .12 * k), cy + r * .6, cx + r * (1.1 + .12 * k), cy + r * (1.9 + .2 * k)], 20, 160, fill=(205, 160, 55), width=max(2, int(r / 12)))
    for sd in (-1, 1):
        ex, ey = cx + sd * r * .38, cy - r * .1
        d.ellipse([ex - r * .07, ey - r * .07 * goz, ex + r * .07, ey + r * .07 * goz], fill=INK)
        if gozalti > 0: d.arc([ex - r * .22, ey + r * .02, ex + r * .22, ey + r * .32], 20, 160, fill=mix((120, 80, 70), gozalti, base=(222, 190, 150)), width=max(2, int(r / 16)))
    rn = r * .16
    d.ellipse([cx - rn, cy + r * .2 - rn, cx + rn, cy + r * .2 + rn], fill=mix((206, 92, 80), burun, base=(222, 190, 150)))
    d.arc([cx - r * .3, cy + r * .45, cx + r * .3, cy + r * .7], 20, 160, fill=INK, width=max(2, int(r / 14)))
def scene_atolye(t, d, img):
    O = OLAY; pen = Pen(d, 9)
    pen.poly([(0, 150), (1080, 150), (1080, FLOOR), (0, FLOOR)], fill=(222, 208, 182), outline=None, jit=0)
    zemin(pen, 0)
    rect(pen, 80, 300, 380, 660, 8); kanal_evleri(pen, d, 88, 308, 372, 652); pen.line([(230, 300), (230, 660)], 7); pen.line([(80, 480), (380, 480)], 7)
    yaz(d, (230, 260), '1669 · Amsterdam', 46, a=ease(seg(t, T[10], T[10] + .6)))
    # masa ve borç kâğıtları
    pen.line([(70, 1030), (330, 1030)], 9); pen.line([(100, 1030), (100, FLOOR)], 7); pen.line([(300, 1030), (300, FLOOR)], 7)
    b = ease(seg(t, O['borc'], O['borc'] + .5))
    if b > 0:
        for k in range(5): pen.poly([(110 + 6 * k, 1026 - 10 * k), (260 + 4 * k, 1022 - 10 * k), (262 + 4 * k, 1030 - 10 * k), (112 + 6 * k, 1034 - 10 * k)], fill=mix((246, 240, 224), b), w=3)
        yaz(d, (190, 960), 'borç senetleri', 34, col=RED, a=b)
    # şövale ve tuval
    x0, y0, x1, y1 = TUVAL
    pen.line([(x0 + 20, FLOOR), ((x0 + x1) / 2, 430)], 8, (120, 84, 58)); pen.line([(x1 - 20, FLOOR), ((x0 + x1) / 2, 430)], 8, (120, 84, 58)); pen.line([((x0 + x1) / 2, 430), ((x0 + x1) / 2 + 40, FLOOR)], 7, (120, 84, 58))
    pen.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill=(84, 62, 46), w=7)
    pen.line([(x0 - 10, y1 + 10), (x1 + 10, y1 + 10)], 8, (120, 84, 58))
    tv = ease(seg(t, O['tuval'] - .6, O['tuval'] + .4))
    if tv > 0: yuz_resim(Pen(d, 13), d, (x0 + x1) / 2, (y0 + y1) / 2 - 20, 80 * tv + 1, gozalti=ease(seg(t, O['gozalti'], O['gozalti'] + .5)), burun=ease(seg(t, O['burun'], O['burun'] + .5)))
    else:
        for k in range(4): pen.line([(x0 + 60, y0 + 90 + 50 * k), (x1 - 60 - 20 * k, y0 + 100 + 50 * k)], 3, (140, 110, 86))
    # duvarda otoportreler (g13-14)
    k0, k1 = O['kareler']
    n = int(18 * clamp((t - k0) / max(.1, k1 - k0)))
    son = 1 - ease(seg(t, O['tuval'] - .8, O['tuval']))
    if son > 0:
        for i in range(n):
            cx, cy = 470 + (i % 6) * 95, 200 + (i // 6) * 100
            q = son
            pen.poly([(cx - 36, cy - 42), (cx + 36, cy - 42), (cx + 36, cy + 42), (cx - 36, cy + 42)], fill=mix((84, 62, 46), q, base=(222, 208, 182)), outline=mix((205, 160, 55), q, base=(222, 208, 182)), w=4)
            yuz_resim(Pen(d, 100 + i), d, cx, cy + 4, 20 * q + .5, gozalti=0, burun=0, goz=1)
        if n > 0: yaz(d, (1010, 470), '~100', 40, col=BLUE, a=son * ease(seg(t, k0 + 1, k0 + 1.5)), anchor='rm')
    # g14: kostümlü üç büyük otoportre
    for j, (an, ko) in enumerate([(O['sarik'], 'sarik'), (O['tuy'], 'tuy'), (O['zincir'], 'zincir')]):
        q = ease(seg(t, an, an + .4)) * (1 - ease(seg(t, T[15] - .4, T[15])))
        if q <= 0: continue
        def kk(ld, p2, l, j=j, ko=ko):
            cx, cy = 540 + 190 * j, 330
            p2.poly([(cx - 85, cy - 120), (cx + 85, cy - 120), (cx + 85, cy + 120), (cx - 85, cy + 120)], fill=(84, 62, 46, 255), outline=(205, 160, 55, 255), w=8)
            yuz_resim(p2, ld, cx, cy + 20, 48, kostum=ko, gozalti=0, burun=0)
        katman(img, kk, q, 70 + j)
    # g12: düşünce bulutu: satılan ev, iki mezar taşı
    a = ease(seg(t, O['satildi'], O['satildi'] + .5)) * (1 - ease(seg(t, T[13] - .3, T[13] + .2)))
    def bul(ld, p2, l):
        dusunce(p2, cx=560, cy=340, rx=260, ry=170, ucx=470, ucy=600)
        m = ease(seg(t, O['mezar'], O['mezar'] + .5))
        if m < 1:
            q = 1 - m; c = lambda col: mix(col, q, base=(250, 246, 236)) + (255,)
            p2.poly([(420, 420), (420, 300), (480, 240), (540, 300), (540, 420)], fill=c((190, 120, 90)), outline=c(INK), w=5)
            p2.poly([(560, 300), (720, 300), (720, 360), (560, 360)], fill=c((250, 246, 236)), outline=c(RED), w=4); yaz(ld, (640, 330), 'SATILDI', 38, col=RED, a=q)
        if m > 0:
            for j, x in enumerate((480, 640)):
                cc = mix((170, 166, 160), m, base=(250, 246, 236)) + (255,)
                p2.poly([(x - 50, 440), (x - 50, 320), (x, 280), (x + 50, 320), (x + 50, 440)], fill=cc, outline=mix(INK, m, base=(250, 246, 236)) + (255,), w=5)
            p2.line([(400, 442), (720, 442)], 5, mix(INK, m, base=(250, 246, 236)) + (255,))
    katman(img, bul, a, 81)

# ---------- röntgen (müze, yüzyıllar sonra) ----------
RX = (260, 200, 820, 1060)
def portre(lay, x_ray=False, firca=0., eller=1., goz=1.):
    d = ImageDraw.Draw(lay); pen = Pen(d, 17)
    x0, y0, x1, y1 = RX; cx = (x0 + x1) / 2
    pen.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill=(70, 52, 40), outline=None, jit=0)
    pen.poly([(cx - 200, y1), (cx - 170, 720), (cx, 660), (cx + 170, 720), (cx + 200, y1)], fill=(46, 36, 30), w=4)
    yuz_resim(pen, d, cx, 520, 120, goz=goz)
    if eller > 0:
        for sd in (-1, 1): pen.circle((cx + sd * 34, 930), 46, ry=34, fill=mix((222, 190, 150), eller, base=(46, 36, 30)), w=4)
    if firca > 0:
        col = mix((232, 236, 240), firca, base=(46, 36, 30))
        pen.circle((cx + 170, 880), 44, ry=34, fill=None, outline=col, w=6)
        pen.line([(cx + 190, 860), (cx + 250, 660)], 7, col); pen.line([(cx + 120, 960), (cx + 245, 610)], 5, col)
def scene_rontgen(t, d, img):
    O = OLAY; pen = Pen(d, 15)
    pen.poly([(0, 150), (1080, 150), (1080, FLOOR), (0, FLOOR)], fill=(230, 224, 210), outline=None, jit=0)
    zemin(pen, 0)
    x0, y0, x1, y1 = RX
    pen.poly([(x0 - 36, y0 - 36), (x1 + 36, y0 - 36), (x1 + 36, y1 + 36), (x0 - 36, y1 + 36)], fill=(205, 160, 55), w=8)
    sil0, sil1 = O['sil2']
    normal = Image.new('RGBA', img.size, (0, 0, 0, 0)); portre(normal, goz=1.)
    xr = Image.new('RGBA', img.size, (0, 0, 0, 0))
    portre(xr, firca=ease(seg(t, O['el'], O['firca'] + .4)) * (1 - ease(seg(t, sil0, sil1))), eller=ease(seg(t, sil0, sil1)))
    a = np.asarray(xr).copy(); g = a[..., :3].mean(2); inv = 255 - g
    a[..., 0] = np.clip(inv * .75, 0, 255); a[..., 1] = np.clip(inv * .85, 0, 255); a[..., 2] = np.clip(inv * 1.0 + 20, 0, 255)
    xr = Image.fromarray(a)
    ta, tb = O['tara']; bar = lerp(y0, y1, ease(seg(t, ta, tb)))
    geri = ease(seg(t, sil1 - .2, sil1 + .8))
    m = np.zeros((H, W), np.uint8); m[:int(bar)] = int(255 * (1 - geri))
    img.alpha_composite(normal)
    xr.putalpha(Image.fromarray(np.minimum(np.asarray(xr)[..., 3], m))); img.alpha_composite(xr)
    d = ImageDraw.Draw(img); pen = Pen(d, 16)
    if ta < t < tb + .3: pen.line([(x0 - 50, bar), (x1 + 50, bar)], 6, (120, 200, 250))
    p = ease(seg(t, O['yalniz'], O['yalniz'] + .8))
    if p > 0:
        glow(img, ((x0 + x1) / 2, (y0 + y1) / 2), 520, (250, 236, 200), .3 * p); d = ImageDraw.Draw(img); pen = Pen(d, 18)
    pen.poly([(440, 1130), (640, 1130), (640, 1190), (440, 1190)], fill=(246, 240, 226), w=4); yaz(d, (540, 1160), 'Rembrandt · 1669', 34)

# ---------- paylaşım (on yıl önceki fotoğraflar) ----------
def scene_paylasim(t, d, img):
    O = OLAY; pen = Pen(d, 19)
    k0, k1 = O['kartlar']; bg = O['begenme']
    for i in range(9):
        q = ease(seg(t, k0 + (k1 - k0) * i / 9, k0 + (k1 - k0) * i / 9 + .4))
        if q <= 0: continue
        def kart(ld, p2, l, i=i):
            cx, cy = 210 + (i % 3) * 330, 330 + (i // 3) * 360; r = np.random.default_rng(i)
            p2.poly([(cx - 140, cy - 160), (cx + 140, cy - 160), (cx + 140, cy + 170), (cx - 140, cy + 170)], fill=(250, 248, 242, 255), w=5)
            box = (cx - 120, cy - 140, cx + 120, cy + 100)
            [plaj, otobus_kucuk, selfie][i % 3](p2, ld, box) if i % 3 != 0 else plaj(p2, ld, box)
            yaz(ld, (cx - 110, cy + 136), '2016', 40, anchor='lm')
            h = ease(seg(t, k0 + i * .25 + .5, k0 + i * .25 + .9))
            if h > 0:
                hx, hy, hr = cx + 95, cy + 136, 11 * h
                ld.ellipse([hx - 2 * hr, hy - hr, hx, hy + hr * .6], fill=RED); ld.ellipse([hx, hy - hr, hx + 2 * hr, hy + hr * .6], fill=RED)
                ld.polygon([(hx - 2 * hr + 1, hy), (hx + 2 * hr - 1, hy), (hx, hy + 2.2 * hr)], fill=RED)
            if i in (0, 2, 3, 5, 7, 8):
                z = ease(seg(t, bg - .4 + .08 * i, bg + .1 + .08 * i))
                if z > 0:
                    col = mix((120, 116, 112), z, base=(250, 248, 242)) + (255,); x, y = cx + 95, cy - 120
                    p2.poly([(x - 16, y - 12), (x + 16, y - 12), (x + 12, y + 22), (x - 12, y + 22)], fill=None, outline=col, w=4); p2.line([(x - 22, y - 16), (x + 22, y - 16)], 4, col)
        katman(img, kart, q, 90 + i)

# ---------- kapak + kanca ----------
KAPAK_YAZI, KAPAK_ALT = 'ÖZLEMEK', 'Kafka Çay Evi Notları · Beş Yıl Önce Bugün'
KANCA = ['Beğenmediğin hâlini', 'bir gün özleyeceksin.']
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
    pen.poly([(250, 500), (820, 500), (820, 800), (250, 800)], fill=(246, 240, 226), w=6)
    yaz(d, (535, 620), KAPAK_YAZI, 100)
    pen.line([(320, 700), (750, 700)], 4, mix(INK, .5))
    yaz(d, (535, 748), KAPAK_ALT, 33, col=(90, 80, 70))
    # polaroid: tatil fotoğrafı
    cx, cy = 540, 985
    pen.poly([(cx - 190, cy - 150), (cx + 190, cy - 160), (cx + 196, cy + 150), (cx - 184, cy + 158)], fill=(250, 248, 242), w=5)
    plaj(Pen(d, 9), d, (cx - 165, cy - 130, cx + 165, cy + 90))
    yaz(d, (cx, cy + 124), '5 yıl önce bugün', 36, col=BLUE)
    for i, satir in enumerate(KANCA):
        f = FT; w = d.textlength(satir, font=f)
        d.text((540 - w / 2, 1330 + i * 92), satir, font=f, fill=INK)
    _KAPAK = img; return img

def kapak_ust(img, t):
    if t >= KAPAK_SON + .5: return img
    return Image.blend(img, kapak_img(), 1 - ease(seg(t, KAPAK_SON, KAPAK_SON + .5)))

SAHNELER = ['otobus'] * 2 + ['foto'] * 4 + ['otobus'] * 4 + ['atolye'] * 6 + ['rontgen'] * 4 + ['paylasim'] * 2 + ['otobus'] * 11
assert len(SAHNELER) == NG, (len(SAHNELER), NG)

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
