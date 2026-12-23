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
YELLOW = (228, 178, 52); RED = (196, 60, 48); FATURA = (250, 247, 238)
def bant(t, a, b, g=.5): return ease(seg(t, a, a + g)) * (1 - ease(seg(t, b - g, b)))

def katman(img, ciz, a, seed=11):
    """ayrı katmana çiz, a saydamlığıyla bindir"""
    if a <= 0: return
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay); p2 = Pen(ld, seed)
    ciz(ld, p2, lay)
    if a < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * clamp(a))))
    img.alpha_composite(lay)
def cop(pen, d, x, y, s, col=INK, sac=True):
    hy = y - 170 * s; w = max(2, int(6 * s))
    pen.line([(x - 22 * s, y), (x, y - 70 * s), (x + 22 * s, y)], w, col); pen.line([(x, y - 70 * s), (x, hy + 30 * s)], w, col)
    pen.line([(x - 34 * s, y - 85 * s), (x, hy + 50 * s), (x + 34 * s, y - 85 * s)], w, col)
    pen.circle((x, hy), 26 * s, fill=(246, 238, 224, 255), outline=col, w=w)
    if sac: d.arc([x - 28 * s, hy - 30 * s, x + 28 * s, hy + 26 * s], 180, 360, fill=col, width=max(3, int(9 * s)))
def dusunce(pen, cx=610, cy=420, rx=330, ry=200, ucx=450, ucy=720):
    for (x, y, r) in [(ucx, ucy, 12), (ucx + 30, ucy - 50, 20)]: pen.circle((x, y), r, fill=(250, 246, 236, 255), outline=INK + (255,), w=5)
    pts = [(cx + rx * math.cos(u) * (1 + .07 * math.sin(5 * u)), cy + ry * math.sin(u) * (1 + .07 * math.cos(5 * u))) for u in np.linspace(0, 2 * math.pi, 15)[:-1]]
    pen.poly(pts, fill=(250, 246, 236, 255), outline=INK + (255,), w=6)
def kalem(pen, x, y, s=1.):
    """ucu (x,y)'de duran kurşun kalem"""
    u = (.55, -.83); n = (.83, .55); q = lambda a, b: (x + (u[0] * a + n[0] * b) * s, y + (u[1] * a + n[1] * b) * s)
    pen.poly([q(0, 0), q(34, -13), q(34, 13)], fill=(236, 210, 170, 255), w=4, jit=0); pen.poly([q(34, -13), q(230, -13), q(230, 13), q(34, 13)], fill=YELLOW + (255,), w=5, jit=0)
    pen.poly([q(230, -13), q(258, -13), q(258, 13), q(230, 13)], fill=(214, 120, 120, 255), w=4, jit=0)

def yaz_acil(img, d, xy, s, size, f, col=INK, anchor='lm'):
    """soldan sağa yazılarak beliren el yazısı; kalem ucunun yerini döndürür"""
    fo = ImageFont.truetype(os.path.join(HERE, 'fonts/Caveat.ttf'), size); fo.set_variation_by_axes([700]); w = d.textlength(s, font=fo)
    x = xy[0] - (w / 2 if anchor == 'mm' else 0)
    if f > 0:
        box = d.textbbox((x, xy[1]), s, font=fo, anchor='lm'); lay = Image.new('L', (int(w) + 40, box[3] - box[1] + 20), 0)
        ImageDraw.Draw(lay).text((10, 10 - box[1] + xy[1]), s, font=fo, fill=255, anchor='lm')
        m = np.asarray(lay).copy(); m[:, int(10 + (w + 12) * f):] = 0
        img.paste(Image.new('RGBA', lay.size, tuple(col) + (255,)), (int(x) - 10, box[1] - 10), Image.fromarray(m))
    return x + w * f, xy[1] + 10
# ---------------- Üç Günlük Işık: sahneler ----------------
# Giriş (g0-4) tamamı PIL, sert kesme ve hafif yaklaşma; g5'ten sonra normal tempo. Karakterler: ates, gece, donus, oda, golge (cizgi.js)
NIGHT = (38, 48, 78); DARK = (24, 27, 42); GOLD = (250, 214, 120); CREAM = (250, 246, 236); GREEN = (74, 160, 96); TEN = (246, 238, 224)
def olaylar():
    O = {}
    O['kapak'] = [T[0] - .22, T[0] - .10]
    O['zil'] = T[3]; O['cevir'] = [C[4][1] - .12, C[4][1] + .22]; O['kes'] = C[4][1] + .22      # telefon ters döner, ses kesilir
    O['ates'] = T[6]; O['at'] = C[6][2]; O['ortak'] = C[7][0]; O['kari'] = C[7][1]; O['anne'] = C[8][0]; O['birak'] = C[8][1]; O['ayri'] = T[9]
    O['bak'] = C[11][1]; O['git'] = C[11][2]; O['buda'] = T[12]; O['karsi'] = T[13]; O['pencere'] = C[13][1]
    O['soz'] = T[14]; O['yuru'] = C[15][1]; O['agla'] = C[16][1]; O['sekiz'] = C[17][1]
    O['iki'] = C[18][1]; O['hakli'] = C[19][1]; O['onunki'] = T[20]; O['sessiz'] = C[20][1]
    O['don2'] = T[21]; O['dort'] = C[22][1]; O['kimse'] = T[23]; O['annesi'] = C[24][1]
    O['isik'] = C[25][1]; O['karanlik'] = C[25][2]; O['aydin'] = C[25][3]; O['kitap'] = C[26][1]; O['kalan'] = C[27][1]; O['donen'] = C[27][2]
    O['kontak'] = T[28]; O['ev'] = C[29][1]; O['sinyal'] = T[30]; O['sola'] = C[30][1]
    O['sahne'] = {n: s for n, s in SC}
    return O
SC = [('gun', 0), ('kisi', C[0][1] - .06), ('otel', C[0][2] - .06), ('nefes', T[1] - .08), ('aglar', C[1][1] - .04), ('affeder', C[1][2] - .04), ('otopark', T[2] - .08), ('dikiz', C[2][1] - .04),
      ('telefon', T[3] - .08), ('bilek', T[5] - .5), ('ates', T[6] - .2), ('saray', T[10] - .2), ('gece', T[11] - .2), ('donus', T[12] - .2), ('oda', T[14] - .2), ('koridor', T[15] - .2), ('oda2', T[16] - .2), ('kapilar', T[17] - .2),
      ('akis', T[18] - .2), ('kapi', T[19] - .2), ('telefon2', T[21] - .3), ('golge', T[25] - .2), ('kitap', T[26] - .2), ('dag', T[27] - .2), ('araba', T[28] - .3), ('kavsak', T[29] - .2)]
OLAY = olaylar(); GIRIS = T[5] - .6
def bas_ad(n): return OLAY['sahne'][n]
def kutu(d, c, y0=150, y1=FLOOR + 140): d.rectangle([0, y0, W, y1], fill=c)
def rr(d, b, r, fill=None, outline=INK, w=6): d.rounded_rectangle(b, r, fill=fill, outline=outline, width=w)
def tint(c, k): return tuple(int(clamp(v * k, 0, 255)) for v in c)

# ---------- giriş: tek bakışta okunan kareler ----------
def yuz(d, pen, cx, cy, r, goz='nokta', agiz=0., yas=0.):
    """yakın plan çöp adam yüzü"""
    w = max(8, int(r * .085)); pen.circle((cx, cy), r, fill=TEN, w=w)
    for x0, a in ((-.26, -.35), (0, 0), (.26, .35)): pen.line([(cx + x0 * r, cy - r * .97), (cx + (x0 + a * .45) * r, cy - r * 1.42)], w * .8)
    for s in (-1, 1):
        ex, ey = cx + s * .33 * r, cy - .16 * r
        if goz == 'nokta': d.ellipse([ex - .08 * r, ey - .12 * r, ex + .08 * r, ey + .12 * r], fill=INK)
        elif goz == 'kapali': d.arc([ex - .16 * r, ey - .14 * r, ex + .16 * r, ey + .1 * r], 15, 165, fill=INK, width=w)
        else: d.arc([ex - .16 * r, ey - .1 * r, ex + .16 * r, ey + .18 * r], 195, 345, fill=INK, width=w)
        if yas > 0:
            y1 = ey + .16 * r; L = .95 * r * yas; pen.line([(ex + s * .05 * r, y1), (ex + s * .12 * r, y1 + L)], .11 * r, (96, 160, 214), jit=0)
            d.ellipse([ex + s * .12 * r - .09 * r, y1 + L - .06 * r, ex + s * .12 * r + .09 * r, y1 + L + .13 * r], fill=(96, 160, 214))
    my = cy + .42 * r; h = .22 * r * agiz
    if abs(h) < 3: pen.line([(cx - .24 * r, my), (cx + .24 * r, my)], w * .9, jit=0)
    elif h > 0: d.arc([cx - .34 * r, my - 2 * h, cx + .34 * r, my + h], 15, 165, fill=INK, width=w)
    else: d.arc([cx - .26 * r, my, cx + .26 * r, my - 2.4 * h], 200, 340, fill=INK, width=w)
def scene_gun(t, d, img):
    kutu(d, (214, 226, 230)); pen = Pen(d, 3); q = seg(t, T[0] - .1, T[0] + .45)
    pen.poly([(250, 330), (830, 330), (830, 1130), (250, 1130)], fill=CREAM, w=9); d.rectangle([250, 330, 830, 470], fill=RED); rect(pen, 250, 330, 830, 1130, 9)
    for x in (380, 540, 700): pen.line([(x, 290), (x, 370)], 16, jit=0)
    n = 1 + int(min(2, q * 3)); yaz(d, (540, 780), str(n), 560); yaz(d, (540, 1060), 'gün', 110, col=(120, 108, 98)); yaz(d, (540, 402), 'CUMA · CUMARTESİ · PAZAR', 46, col=CREAM)
def scene_kisi(t, d, img):
    kutu(d, (226, 214, 196)); pen = Pen(d, 4); q = seg(t, C[0][1] - .06, C[0][1] + .4)
    for i in range(40):
        if i / 40 > q: break
        r, c = divmod(i, 5); x = 180 + 180 * c; y = 300 + 135 * r
        k = [(196, 90, 70), BLUE, YELLOW, (92, 150, 110)][(i * 3 + r) % 4]
        d.ellipse([x - 66, y + 28, x + 66, y + 58], fill=k); pen.line([(x - 40, y + 40), (x, y + 24), (x + 40, y + 40)], 8, jit=0); pen.line([(x, y + 26), (x, y - 14)], 8, jit=0)
        pen.line([(x - 34, y + 20), (x, y - 8), (x + 34, y + 20)], 6, jit=0); pen.circle((x, y - 36), 22, fill=TEN, w=6)
def otel(d, pen, x0, y0, x1, y1, isik=1.):
    pen.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill=(236, 206, 158), w=8); n = 5; g = (x1 - x0) / n; h = (y1 - y0) / 6.4
    for r in range(5):
        for c in range(n):
            a = x0 + g * (c + .24); b = y0 + h * (r + .5); d.rectangle([a, b, a + g * .52, b + h * .6], fill=GOLD if (r * 3 + c) % 4 else (120, 140, 170), outline=INK, width=4)
    m = (x0 + x1) / 2; d.rectangle([m - g * .5, y1 - h * .95, m + g * .5, y1], fill=(110, 70, 50), outline=INK, width=5)
def yildiz(pen, x, y, r, c=(240, 186, 50), w=5): pen.poly([(x + (r if k % 2 == 0 else r * .45) * math.sin(k * math.pi / 5), y - (r if k % 2 == 0 else r * .45) * math.cos(k * math.pi / 5)) for k in range(10)], fill=c, w=w, jit=0)
def scene_otel(t, d, img):
    kutu(d, (120, 170, 205)); pen = Pen(d, 5); otel(d, pen, 230, 560, 850, 1300); d.rectangle([0, 1300, W, FLOOR + 140], fill=(120, 150, 104)); pen.line([(0, 1300), (W, 1300)], 7)
    for k in range(5):
        q = ease(seg(t, C[0][2] - .02 + .11 * k, C[0][2] + .14 + .11 * k))
        if q > 0: yildiz(pen, 196 + 172 * k, 390 - (30 if k in (1, 3) else 50 if k == 2 else 0), 84 * (1.5 - .5 * q), w=7)
def scene_nefes(t, d, img):
    kutu(d, (190, 214, 206)); q = ease(seg(t, T[1] - .08, T[1] + .8)); glow(img, (540, 760), 480, (255, 250, 220), .8 * q); d = ImageDraw.Draw(img); pen = Pen(d, 6)
    yuz(d, pen, 540, 790, 270 + 34 * q, 'kapali', .5)
    for k in range(3): pen.line([(540 + u * (170 + 150 * q), 1150 + 52 * k + 14 * math.sin(u * 5 + k + t * 5)) for u in np.linspace(-1, 1, 24)], 10, (250, 252, 246), jit=0)
def scene_aglar(t, d, img):
    kutu(d, (120, 142, 172)); pen = Pen(d, 7); yuz(d, pen, 540, 760, 400, 'kapali', -.7, ease(seg(t, C[1][1] - .04, C[1][1] + .5)))
def scene_affeder(t, d, img):
    kutu(d, (250, 222, 150)); q = ease(seg(t, C[1][2] - .04, C[1][2] + .5)); a = q * .25; pen = Pen(d, 8)
    for k in range(16):
        u = 2 * math.pi * k / 16 + a; d.polygon([(540, 740), (540 + 1100 * math.cos(u), 740 + 1100 * math.sin(u)), (540 + 1100 * math.cos(u + .19), 740 + 1100 * math.sin(u + .19))], fill=(253, 236, 186))
    d.rectangle([0, 0, W, 150], fill=PAPER); d.rectangle([0, FLOOR + 140, W, H], fill=PAPER)
    x, y = 540, 640; pen.circle((x, y), 130, fill=TEN, w=15)
    for s in (-1, 1): d.arc([x + 44 * s - 24, y - 34, x + 44 * s + 24, y + 6], 195, 345, fill=INK, width=11); pen.line([(x, 860), (x + lerp(150, 330, q) * s, lerp(960, 690, q))], 16); pen.line([(x, 1090), (x + 90 * s, 1330)], 16)
    d.arc([x - 52, y - 10, x + 52, y + 74], 15, 165, fill=INK, width=11); pen.line([(x, 770), (x, 1090)], 16)
    for a0 in (-30, 0, 30): pen.line([(x + a0, y - 126), (x + a0 * 1.6, y - 180)], 11)
def araba(pen, d, x, y, s=1., far=0., renk=(196, 84, 66), icde=None):
    q = lambda a, b: (x + a * s, y + b * s)
    pen.poly([q(-330, -60), q(-320, -150), q(-190, -170), q(-110, -290), q(130, -290), q(220, -170), q(330, -140), q(340, -60)], fill=renk, w=8, jit=0)
    pen.poly([q(-160, -172), q(-96, -268), q(0, -268), q(0, -172)], fill=(206, 224, 232), w=6, jit=0); pen.poly([q(20, -172), q(20, -268), q(118, -268), q(188, -172)], fill=(206, 224, 232), w=6, jit=0)
    if icde: icde(q)
    pen.line([q(10, -170), q(10, -70)], 5, jit=0); pen.line([q(40, -140), q(80, -140)], 7, jit=0)
    for w in (-190, 200): pen.circle(q(w, -56), 62 * s, fill=(52, 48, 50), w=7); pen.circle(q(w, -56), 26 * s, fill=(200, 200, 204), w=5)
    d.ellipse([q(300, 0)[0], q(0, -140)[1], q(336, 0)[0], q(0, -96)[1]], fill=GOLD if far > 0 else (236, 230, 214), outline=INK, width=4)
def kafa_araba(pen, d, s, mutlu=True):
    def f(q):
        x, y = q(72, -204); pen.circle((x, y), 34 * s, fill=TEN, w=6)
        for e in (6, 24): d.ellipse([x + (e - 4) * s, y - 12 * s, x + (e + 4) * s, y], fill=INK)
        if mutlu: d.arc([x - 4 * s, y - 8 * s, x + 30 * s, y + 18 * s], 20, 150, fill=INK, width=4)
        else: pen.line([(x + 2 * s, y + 14 * s), (x + 26 * s, y + 14 * s)], 4, jit=0)
    return f
def scene_otopark(t, d, img):
    kutu(d, (240, 170, 120)); pen = Pen(d, 9); glow(img, (820, 470), 330, (255, 226, 150), .9); d = ImageDraw.Draw(img); pen = Pen(d, 9)
    otel(d, pen, 90, 330, 560, 900)
    for k in range(5): yildiz(pen, 165 + 80 * k, 290, 32, w=4)
    d.rectangle([0, 900, W, FLOOR + 140], fill=(126, 120, 122)); pen.line([(0, 900), (W, 900)], 6)
    for k in range(5): pen.line([(60 + 260 * k, 960), (-10 + 260 * k, 1180)], 8, (226, 220, 208), jit=0)
    q = ease(seg(t, T[2] - .08, T[2] + .75)); ic = t > T[2] + .8
    araba(pen, d, 600, 1290, 1.25, icde=kafa_araba(pen, d, 1.25) if ic else None)
    if not ic: cop(pen, d, lerp(60, 520, q), 1330, 2.0, sac=False)
def scene_dikiz(t, d, img):
    kutu(d, (236, 176, 126)); glow(img, (540, 700), 520, (255, 244, 190), 1.); d = ImageDraw.Draw(img); pen = Pen(d, 10)
    pen.line([(540, 150), (540, 480)], 26, (70, 66, 70)); rr(d, [90, 470, 990, 960], 110, fill=(62, 58, 62), w=9); rr(d, [130, 510, 950, 920], 84, fill=(224, 234, 234), w=5)
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay); yuz(ld, Pen(ld, 3), 540, 760, 230, 'mutlu', .9)
    m = Image.new('L', img.size, 0); ImageDraw.Draw(m).rounded_rectangle([134, 514, 946, 916], 82, fill=255); lay.putalpha(Image.composite(lay.getchannel('A'), Image.new('L', img.size, 0), m)); img.alpha_composite(lay)
    d = ImageDraw.Draw(img); q = ease(seg(t, C[2][1] + .1, C[2][1] + .5)); d.ellipse([400, 1010, 680, 1080], outline=mix((222, 160, 30), q, base=(236, 200, 140)), width=16); yaz(d, (540, 1180), 'yeni ben', 110, col=INK, a=q)

# ---------- telefon ----------
def telefon(w, h, ekran=1., ad='Annem', gun=False):
    """ön yüz, ayrı RGBA"""
    lay = Image.new('RGBA', (w + 20, h + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); k = w / 420
    d.rounded_rectangle([10, 10, w + 10, h + 10], 54 * k, fill=(28, 28, 34, 255), outline=INK, width=int(8 * k)); d.rounded_rectangle([28 * k + 10, 28 * k + 10, w + 10 - 28 * k, h + 10 - 28 * k], 36 * k, fill=(232, 240, 246, 255) if ekran > .5 else (40, 42, 52, 255))
    if ekran > .5 and not gun:
        c = (10 + w / 2, 10 + h * .27); r = 78 * k; d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=(226, 160, 150), outline=INK, width=int(6 * k)); d.ellipse([c[0] - 30 * k, c[1] - 40 * k, c[0] + 30 * k, c[1] + 20 * k], fill=TEN, outline=INK, width=int(4 * k))
        d.pieslice([c[0] - 36 * k, c[1] - 50 * k, c[0] + 36 * k, c[1] + 14 * k], 180, 360, fill=(190, 186, 180), outline=INK, width=int(4 * k)); d.arc([c[0] - 14 * k, c[1] - 14 * k, c[0] + 14 * k, c[1] + 10 * k], 20, 160, fill=INK, width=int(4 * k))
        yaz(d, (10 + w / 2, 10 + h * .50), ad, int(120 * k)); yaz(d, (10 + w / 2, 10 + h * .61), 'arıyor...', int(48 * k), col=(110, 104, 100))
        for x, c2 in ((.28, RED), (.72, GREEN)):
            r = 52 * k; X, Y = 10 + w * x, 10 + h * .81; d.ellipse([X - r, Y - r, X + r, Y + r], fill=c2, outline=INK, width=int(5 * k)); d.arc([X - 28 * k, Y - 12 * k, X + 28 * k, Y + 34 * k], 200, 340, fill=CREAM, width=int(13 * k))
    return lay
def arka_yuz(w, h):
    lay = Image.new('RGBA', (w + 20, h + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); k = w / 420
    d.rounded_rectangle([10, 10, w + 10, h + 10], 54 * k, fill=(70, 78, 98, 255), outline=INK, width=int(8 * k)); d.rounded_rectangle([44 * k, 44 * k, 170 * k, 190 * k], 30 * k, fill=(48, 54, 70, 255), outline=INK, width=int(5 * k))
    for y in (82, 146): d.ellipse([82 * k, (y - 24) * k, 130 * k, (y + 24) * k], fill=(24, 26, 34, 255), outline=(150, 160, 180, 255), width=int(4 * k))
    return lay
def koy(img, lay, cx, cy, aci=0., sx=1.):
    if sx < .999: lay = lay.resize((max(2, int(lay.width * sx)), lay.height))
    if aci: lay = lay.rotate(aci, expand=True, resample=Image.BICUBIC)
    x, y = int(cx - lay.width / 2), int(cy - lay.height / 2); tam = Image.new('RGBA', img.size, (0, 0, 0, 0)); tam.paste(lay, (x, y)); img.alpha_composite(tam)
def halka_ses(pen, cx, cy, r, u):
    for k in range(3):
        v = (u + k / 3) % 1; R_ = r + 170 * v
        for s in (0, math.pi): pen.line([(cx + R_ * math.cos(s + a), cy + R_ * .9 * math.sin(s + a)) for a in np.linspace(-.5, .5, 9)], 10 * (1 - v) + 2, GOLD, jit=0)
def el(img, x, y, ip=True, aci=0., s=1.):
    """sağdan uzanan çizgi kol + el; (x,y) avuç; bilekte beyaz ip"""
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay); pen = Pen(d, 5); ca, sa = math.cos(aci), math.sin(aci); q = lambda a, b: (x + (a * ca - b * sa) * s, y + (a * sa + b * ca) * s)
    sil = [q(620, 84), q(150, 56), q(60, 74), q(-30, 66), q(-86, 38), q(-60, 6), q(-140, -20), q(-150, -58), q(-40, -58), q(60, -74), q(150, -50), q(620, -76)]
    d.polygon(sil, fill=TEN); d.line(sil, fill=INK, width=int(11 * s), joint='curve')
    for b in (-24, 10): d.line([q(-120 + abs(b), b), q(-20, b + 4)], fill=INK, width=int(7 * s))
    if ip:
        for k, dx in enumerate((186, 204, 222)): d.line([q(dx, -54), q(dx + 6, 0), q(dx, 60)], fill=INK, width=int(20 * s), joint='curve')
        for k, dx in enumerate((186, 204, 222)): d.line([q(dx, -52), q(dx + 6, 0), q(dx, 58)], fill=(255, 255, 250), width=int(13 * s), joint='curve')
        d.line([q(204, 56), q(190, 120)], fill=INK, width=int(15 * s)); d.line([q(204, 56), q(190, 118)], fill=(255, 255, 250), width=int(9 * s)); d.line([q(204, 56), q(232, 112)], fill=INK, width=int(15 * s)); d.line([q(204, 56), q(232, 110)], fill=(255, 255, 250), width=int(9 * s))
    img.alpha_composite(lay)
def scene_telefon(t, d, img):
    O = OLAY; a, b = O['cevir']; f = seg(t, a, b); kar = f > .5
    kutu(d, (20, 22, 32) if kar else (52, 46, 60)); calar = t < a; tit = math.sin(t * 75) * (1 if calar else 0)
    if not kar: glow(img, (540, 700), 640, (170, 200, 240), .75)
    pen = Pen(ImageDraw.Draw(img), 3)
    if calar: halka_ses(pen, 540, 700, 330, t * 1.6)
    sx = abs(math.cos(math.pi * f)); lay = telefon(480, 860) if not kar else arka_yuz(480, 860); koy(img, lay, 540 + 7 * tit, 740, 2.2 * tit, max(.05, sx))
    h = ease(seg(t, T[4] - .15, T[4] + .3)) * (1 - ease(seg(t, b + .3, b + .8)))
    if h > 0: el(img, lerp(1500, 800, h), 830, aci=-.05, s=1.15)
def scene_bilek(t, d, img):
    kutu(d, (58, 62, 84)); q = seg(t, bas_ad('bilek'), T[6]); pen = Pen(d, 3)
    d.rectangle([0, 150, W, 640], fill=(214, 146, 112)); 
    for k in range(6): x = (k * 260 - (t * 210) % 260); d.rectangle([x, 470 + 30 * (k % 2), x + 120, 640], fill=(172, 112, 96))
    pen.poly([(0, 620), (1080, 620), (1080, 700), (0, 700)], fill=(44, 46, 60), w=6); 
    d.ellipse([110, 640, 970, 1500], outline=INK, width=74); d.ellipse([122, 652, 958, 1488], outline=(92, 80, 78), width=50); pen.circle((540, 1090), 120, fill=(74, 68, 72), w=8)
    for s in (-1, 1): pen.line([(540 + 118 * s, 1080), (540 + 372 * s, 1060)], 40, (92, 80, 78), jit=0)
    d.rectangle([0, FLOOR + 140, W, H], fill=PAPER); glow(img, (880, 760), 240, (255, 246, 210), .5 * ease(q * 2)); el(img, 745, 745, aci=.13 + .015 * math.sin(t * 1.4), s=1.25)

# ---------- ateş ----------
FIRE = (690, 1190)
def alev(d, x, y, s, t):
    for c, k in (((214, 84, 44), 1.), ((240, 150, 52), .68), ((252, 222, 120), .38)):
        pts = [(x - 80 * s * k, y)] + [(x + (-60 + 30 * i) * s * k + 9 * math.sin(t * 7 + i * 2) * s, y - (90 + 105 * (i % 2) + 26 * math.sin(t * 6 + i * 1.7)) * s * k) for i in range(5)] + [(x + 80 * s * k, y)]
        d.polygon(pts, fill=c)
def kagit(ld, p2, satir, x0=230, y0=250):
    p2.poly([(x0, y0), (x0 + 620, y0 - 12), (x0 + 628, y0 + 380), (x0 + 6, y0 + 390)], fill=FATURA + (255,), w=7)
def scene_ates(t, d, img):
    O = OLAY; kutu(d, NIGHT); pen = Pen(d, 3); r = np.random.default_rng(8)
    for _ in range(46): x, y = r.uniform(0, W), r.uniform(160, 800); d.ellipse([x, y, x + 5, y + 5], fill=(236, 232, 206))
    for k in range(9): x = 60 + 125 * k; pen.poly([(x - 70, 900), (x, 640 + 40 * (k % 3)), (x + 70, 900)], fill=(28, 38, 58), outline=None)
    d.rectangle([0, 890, W, FLOOR + 140], fill=(58, 62, 72)); glow(img, FIRE, 560, (255, 176, 90), .8); d = ImageDraw.Draw(img); pen = Pen(d, 4)
    for i, x in enumerate((420, 540, 820, 960)):
        cop(pen, d, x, 1075 + 14 * (i % 2), 1.0, col=(40, 34, 40), sac=False)
        u = seg(t, O['at'] + .12 * i, O['at'] + .7 + .12 * i)
        if 0 < u < 1: px, py = lerp(x, FIRE[0], u), lerp(950, 1120, u) - 130 * math.sin(math.pi * u); pen.poly([(px - 18, py - 12), (px + 18, py - 16), (px + 20, py + 12), (px - 16, py + 14)], fill=FATURA, w=4, jit=0)
    for s in (-1, 1): pen.line([(FIRE[0] - 95 * s, FIRE[1] + 26), (FIRE[0] + 95 * s, FIRE[1] - 8)], 24, (96, 62, 44), jit=0)
    alev(d, FIRE[0], FIRE[1] + 6, 1.15 + .35 * bant(t, O['at'] + .5, O['at'] + 1.6), t)
    # yakın plan kâğıt
    def kg(ld, p2, l):
        kagit(ld, p2, 0)
        uc = yaz_acil(l, ld, (280, 340), 'eski ortağım', 84, seg(t, O['ortak'], O['ortak'] + .8))
        if t > O['kari']: uc = yaz_acil(l, ld, (280, 445), 'eski karım', 84, seg(t, O['kari'], O['kari'] + .8))
        if t > O['anne']: uc = yaz_acil(l, ld, (280, 550), 'an', 84, seg(t, O['anne'] + .1, O['anne'] + .7))
        b = ease(seg(t, O['birak'], O['birak'] + .5)); p3 = Pen(ImageDraw.Draw(l), 9)
        if b < .02: kalem(p3, *uc)
        else: p3.line([(lerp(uc[0], 560, b), lerp(uc[1], 612, b)), (lerp(uc[0] + 142, 810, b), lerp(uc[1] - 214, 590, b))], 28, INK + (255,), jit=0); p3.line([(lerp(uc[0], 566, b), lerp(uc[1], 612, b)), (lerp(uc[0] + 138, 804, b), lerp(uc[1] - 210, 590, b))], 18, YELLOW + (255,), jit=0)
    katman(img, kg, ease(seg(t, O['ortak'] - .5, O['ortak'] - .1)) * (1 - ease(seg(t, O['ayri'] - .4, O['ayri'] + .1))), 21)
# ---------- Kapilavastu ----------
def cati(pen, d, x, y, w, c):
    """kademeli ahşap çatı (eski Hint sarayı)"""
    for k in range(3):
        a = w * (1.16 - .3 * k) / 2; yy = y - 62 * k; pen.poly([(x - a, yy), (x - a * .74, yy - 50), (x + a * .74, yy - 50), (x + a, yy)], fill=tint(c, 1 - .07 * k), w=7, jit=0)
        if k < 2: pen.poly([(x - a * .56, yy - 50), (x + a * .56, yy - 50), (x + a * .56, yy - 62), (x - a * .56, yy - 62)], fill=(150, 104, 74), w=4, jit=0)
    pen.line([(x, y - 174), (x, y - 216)], 8, jit=0); d.ellipse([x - 11, y - 236, x + 11, y - 214], fill=YELLOW, outline=INK, width=4)
def saray(img, d, pen, gece, pen_isik=0., y=1130):
    c = (232, 188, 132) if not gece else (132, 116, 128)
    for x, w, h in ((150, 200, 330), (930, 200, 330), (540, 470, 470)):
        pen.poly([(x - w / 2, y - h), (x + w / 2, y - h), (x + w / 2, y), (x - w / 2, y)], fill=c, w=8); cati(pen, d, x, y - h, w, (206, 104, 74) if not gece else (104, 70, 84))
    pen.poly([(230, y - 190), (850, y - 190), (850, y), (230, y)], fill=tint(c, .94), w=8)
    d.pieslice([440, y - 250, 640, y - 50], 180, 360, fill=(70, 48, 48), outline=INK, width=7); d.rectangle([440, y - 150, 640, y], fill=(70, 48, 48)); pen.line([(440, y), (440, y - 150)], 7); pen.line([(640, y), (640, y - 150)], 7)
    X, Y = 540, y - 370
    if pen_isik > 0: glow(img, (X, Y), 190, GOLD, .9 * pen_isik); d = ImageDraw.Draw(img); pen = Pen(d, 5)
    for x in (400, 540, 680): g = GOLD if (gece and x != 540) else (112, 84, 76); d.rounded_rectangle([x - 38, Y - 60, x + 38, Y + 60], 34, fill=GOLD if x == 540 and pen_isik > 0 else g, outline=INK, width=6)
    if pen_isik > 0: d.ellipse([X - 17, Y - 26, X + 17, Y + 8], fill=(60, 44, 46)); d.pieslice([X - 32, Y + 4, X + 32, Y + 90], 180, 360, fill=(60, 44, 46))
def scene_saray(t, d, img):
    kutu(d, (52, 58, 96)); pen = Pen(d, 3); r = np.random.default_rng(3)
    for _ in range(50): x, y = r.uniform(0, W), r.uniform(230, 620); d.ellipse([x, y, x + 5, y + 5], fill=(240, 236, 210))
    glow(img, (850, 330), 150, (250, 244, 214), .7); d = ImageDraw.Draw(img); pen = Pen(d, 4); pen.circle((850, 330), 52, fill=(250, 244, 220), w=4)
    d.rectangle([0, 1120, W, FLOOR + 140], fill=(96, 88, 96)); saray(img, d, pen, True); yaz(ImageDraw.Draw(img), (440, 235), '2.500 yıl önce · Kapilavastu', 62, col=CREAM, a=1)
def scene_gece(t, d, img):
    O = OLAY; kutu(d, (74, 70, 104)); pen = Pen(d, 5); glow(img, (170, 560), 300, (250, 196, 110), .55); d = ImageDraw.Draw(img); pen = Pen(d, 5)
    pen.line([(170, 150), (170, 480)], 5); pen.poly([(130, 480), (210, 480), (196, 560), (144, 560)], fill=GOLD, w=6)
    d.rectangle([0, 1200, W, FLOOR + 140], fill=(92, 70, 78)); pen.line([(0, 1200), (W, 1200)], 6)
    pen.poly([(730, 560), (1000, 560), (1000, 1250), (730, 1250)], fill=(38, 46, 84), w=9); d.pieslice([730, 430, 1000, 700], 180, 360, fill=(38, 46, 84), outline=INK, width=9); d.rectangle([739, 562, 991, 700], fill=(38, 46, 84)); d.ellipse([890, 540, 940, 590], fill=(250, 244, 220))
    # yatak: anne ve bebek
    pen.poly([(60, 1090), (640, 1090), (640, 1240), (60, 1240)], fill=(150, 88, 70), w=8); pen.poly([(70, 1040), (630, 1040), (630, 1100), (70, 1100)], fill=CREAM, w=6); d.rounded_rectangle([80, 985, 230, 1050], 28, fill=(240, 226, 210), outline=INK, width=6)
    nf = 4 * math.sin(t * 1.5); pen.poly([(230, 1046), (260, 970 - nf), (430, 950 - nf), (610, 1010), (616, 1046)], fill=(196, 92, 104), w=7)
    pen.circle((190, 975), 50, fill=TEN, w=8); d.pieslice([136, 918, 244, 1030], 130, 330, fill=(48, 36, 34)); d.arc([196, 972, 220, 990], 10, 170, fill=INK, width=5); d.arc([160, 972, 184, 990], 10, 170, fill=INK, width=5)
    pen.circle((330, 958), 30, fill=TEN, w=6); pen.poly([(352, 945), (450, 940), (456, 990), (350, 990)], fill=(244, 222, 150), w=6)
def scene_donus(t, d, img):
    O = OLAY; kutu(d, (246, 218, 166)); q = ease(seg(t, O['pencere'], O['pencere'] + .8)); glow(img, (170, 380), 260, (255, 246, 200), .9); d = ImageDraw.Draw(img); pen = Pen(d, 6)
    d.rectangle([0, 1000, W, FLOOR + 140], fill=(222, 190, 140)); saray(img, d, pen, False, q, y=1040); d = ImageDraw.Draw(img); pen = Pen(d, 7)
    k = ease(seg(t, O['karsi'] - .3, O['karsi'] + .7))
    for i, x in enumerate((640, 730, 820, 905, 985)):
        if k <= 0: break
        y = 1230 + 16 * (i % 2) + 60 * (1 - k); c = [(176, 70, 90), (70, 110, 150), (110, 140, 80), (196, 130, 50), (120, 84, 140)][i]; e = -.5 * k * abs(math.sin(t * 2.6 + i))
        pen.poly([(x - 24, y - 150), (x + 24, y - 150), (x + 42, y), (x - 42, y)], fill=c, w=6); pen.circle((x, y - 184), 30, fill=TEN, w=6); pen.line([(x, y - 130), (x - 50, y - 160 + 60 * e)], 7); pen.line([(x, y - 130), (x - 20, y - 230 + 40 * e)], 7)
def oda(img, d, acik=0.):
    kutu(d, (206, 170, 150)); pen = Pen(d, 5); d.rectangle([0, 1180, W, FLOOR + 140], fill=(150, 104, 90)); pen.line([(0, 1180), (W, 1180)], 6)
    for k in range(7): d.arc([60 + 90 * k, 200, 150 + 90 * k, 280], 0, 180, fill=(170, 120, 104), width=6)
    pen.poly([(740, 520), (1010, 520), (1010, 1215), (740, 1215)], fill=(96, 62, 52), w=9)
    if acik > 0:
        pen.poly([(752, 532), (998, 532), (998, 1213), (752, 1213)], fill=(252, 226, 158), w=4); glow(img, (875, 870), 420, (255, 236, 170), .8 * acik); d = ImageDraw.Draw(img); pen = Pen(d, 6)
        w = lerp(246, 60, acik); pen.poly([(998 - w, 532 + 20 * acik), (998, 532), (998, 1213), (998 - w, 1213 + 20 * acik)], fill=(132, 84, 64), w=7)
    else:
        pen.poly([(752, 532), (998, 532), (998, 1213), (752, 1213)], fill=(132, 84, 64), w=6); rect(pen, 790, 590, 960, 850, 5); rect(pen, 790, 900, 960, 1160, 5); pen.circle((776, 880), 13, fill=YELLOW, w=4)
    pen.poly([(90, 1080), (520, 1080), (520, 1150), (90, 1150)], fill=(176, 80, 76), w=7); pen.line([(120, 1150), (120, 1240)], 14); pen.line([(490, 1150), (490, 1240)], 14)
def scene_oda(t, d, img): oda(img, d)
def scene_oda2(t, d, img): oda(img, d, 1.)
def kapi(pen, d, x, y, w, h, c, ac=0., isik=None):
    if ac > 0: d.rectangle([x, y - h, x + w, y], fill=isik or GOLD); 
    k = w * (1 - .8 * ac); pen.poly([(x, y - h), (x + k, y - h + 26 * ac), (x + k, y + 22 * ac), (x, y)], fill=c, w=6, jit=0); rect(pen, x, y - h, x + w, y, 7)
    if ac < .5: d.ellipse([x + k - 26, y - h * .5, x + k - 10, y - h * .5 + 16], fill=YELLOW, outline=INK, width=3)
def scene_koridor(t, d, img):
    # tek kaçışlı koridor; uçtaki kapıya yürüyor
    O = OLAY; kutu(d, (176, 132, 112)); y0, y1 = 150, FLOOR + 140; vx, vy = 540, 660; q = seg(t, O['yuru'] - .4, T[16])
    d.polygon([(0, y1), (W, y1), (640, 850), (440, 850)], fill=(128, 84, 74)); d.polygon([(0, y0), (W, y0), (640, 480), (440, 480)], fill=(150, 108, 94)); pen = Pen(d, 5)
    for a, b in (((0, y1), (440, 850)), ((W, y1), (640, 850)), ((0, y0), (440, 480)), ((W, y0), (640, 480))): pen.line([a, b], 7)
    for s in (0, 1):
        for u in (.12, .5, .78):
            f = lambda v, yy: ((W - lerp(0, 440, v)) if s else lerp(0, 440, v), yy); a, b = u, u + .16
            top = lambda v: lerp(y0, 480, v); bot = lambda v: lerp(y1, 850, v); h = lambda v: lerp(bot(v), top(v), .68)
            pen.poly([f(a, bot(a)), f(a, h(a)), f(b, h(b)), f(b, bot(b))], fill=(112, 70, 58), w=6, jit=0)
    d.rectangle([440, 480, 640, 850], fill=(196, 152, 128), outline=INK, width=7); glow(img, (540, 720), 300, GOLD, .55 + .4 * q); d = ImageDraw.Draw(img); pen = Pen(d, 6); d.rectangle([484, 580, 596, 850], fill=(252, 224, 150), outline=INK, width=7); d.rectangle([490, 586, 590, 850], fill=(140, 88, 66)); d.line([(488, 846), (592, 846)], fill=GOLD, width=9)
    s = lerp(2.5, 1.05, ease(q)); y = lerp(1370, 880, ease(q)); x = 540 + 8 * s * math.sin(t * 5)
    # sırttan: sade cübbe, topuz
    b = abs(math.sin(t * 5)) * 5 * s if 0 < q < 1 else 0; y -= b
    pen.poly([(x - 34 * s, y - 118 * s), (x + 34 * s, y - 118 * s), (x + 54 * s, y - 8 * s), (x - 54 * s, y - 8 * s)], fill=(222, 140, 50), w=max(5, 6 * s)); pen.line([(x - 30 * s, y - 116 * s), (x + 44 * s, y - 40 * s)], max(4, 4 * s), (176, 98, 32)); d.ellipse([x - 13 * s, y - 206 * s, x + 13 * s, y - 180 * s], fill=(48, 36, 34), outline=INK, width=4); d.ellipse([x - 28 * s, y - 188 * s, x + 28 * s, y - 128 * s], fill=(48, 36, 34), outline=INK, width=5)
def scene_kapilar(t, d, img):
    O = OLAY; kutu(d, (60, 58, 86)); pen = Pen(d, 4); q = ease(seg(t, O['sekiz'], O['sekiz'] + .9)); yaz(d, (540, 250), 'yedi yıl', 80, col=CREAM, a=1)
    for k in range(7):
        a = seg(t, T[17] - .1 + .13 * k, T[17] + .15 + .13 * k); x = 60 + 252 * (k % 4) + (126 if k > 3 else 0); y = 660 if k < 4 else 1010
        kapi(pen, d, x, y, 180, 290, (112, 104, 124), a, (188, 176, 160))
    d = ImageDraw.Draw(img)
    if q > 0: glow(img, (540, 1230), 430, GOLD, .9 * q); d = ImageDraw.Draw(img); pen = Pen(d, 6); w = 150; kapi(pen, d, 540 - w / 2, 1360, w, 290, (206, 112, 66), .55 * q)
# ---------- bugün ----------
def scene_akis(t, d, img):
    O = OLAY; kutu(d, (206, 214, 222)); pen = Pen(d, 5); lay = Image.new('RGBA', (560, 1040), (28, 28, 34, 255)); ld = ImageDraw.Draw(lay); hiz = (t - T[18] + .2) * 520; RENK = [(196, 104, 92), (92, 128, 164), (222, 176, 92), (120, 150, 118), (150, 116, 150)]
    for k in range(-1, 12):
        y = 30 + 490 * k - hiz % 2450
        if y > 1040 or y < -500: continue
        c = RENK[k % 5]; ld.rounded_rectangle([30, y, 530, y + 460], 26, fill=c); cop(Pen(ld, 3), ld, 190, y + 420, 1.6, sac=False); cop(Pen(ld, 4), ld, 400, y + 420, 1.3, sac=False)
        ld.line([(300, y + 90), (282, y + 170), (318, y + 230), (290, y + 330), (306, y + 420)], fill=CREAM, width=12, joint='curve'); ld.polygon([(480, y + 40), (480, y + 80), (512, y + 60)], fill=CREAM)
    m = Image.new('L', lay.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, 559, 1039], 64, fill=255); img.paste(lay, (260, 200), m); d = ImageDraw.Draw(img); rr(d, [256, 196, 824, 1244], 68, w=16)
    q = ease(seg(t, O['iki'] - 1.2, O['iki'] + 1.0)); b = ease(seg(t, O['iki'] - 1.4, O['iki'] - 1.0))
    if b > 0: rr(d, [120, 1090, 960, 1330], 40, fill=CREAM, w=8); yaz(d, (540, 1180), f'{1.9 * q:.1f}'.replace('.', ',') + ' milyar', 130, col=RED); yaz(d, (540, 1282), 'izlenme', 56, col=(110, 100, 92))
def zil_kapali(pen, d, x, y, s=1.):
    d.pieslice([x - 60 * s, y - 80 * s, x + 60 * s, y + 40 * s], 180, 360, fill=CREAM, outline=INK, width=int(7 * s)); d.polygon([(x - 60 * s, y - 22 * s), (x + 60 * s, y - 22 * s), (x + 82 * s, y + 52 * s), (x - 82 * s, y + 52 * s)], fill=CREAM); pen.line([(x - 60 * s, y - 22 * s), (x - 82 * s, y + 52 * s), (x + 82 * s, y + 52 * s), (x + 60 * s, y - 22 * s)], 7 * s, jit=0); pen.circle((x, y + 68 * s), 15 * s, fill=INK, w=3); pen.line([(x - 95 * s, y + 90 * s), (x + 95 * s, y - 90 * s)], 15 * s, RED, jit=0)
def scene_kapi(t, d, img):
    O = OLAY; kutu(d, (224, 214, 200)); pen = Pen(d, 5); g = ease(seg(t, O['onunki'] - .5, O['onunki'] + .3)); zemin(pen, 0)
    if g < 1:
        def cok(ld, p2, l):
            for k in range(3):
                a = 1 - ease(seg(t, O['hakli'] - .2 + .25 * k, O['hakli'] + .4 + .25 * k)); x = 90 + 320 * k; kapi(p2, ld, x, FLOOR, 260, 640, [(110, 132, 150), (150, 96, 84), (112, 138, 110)][k] + (255,), .8 * a)
                if a < .05: ld.rounded_rectangle([x + 186, FLOOR - 330, x + 244, FLOOR - 280], 8, fill=YELLOW, outline=INK, width=5); ld.arc([x + 198, FLOOR - 362, x + 232, FLOOR - 310], 180, 360, fill=INK, width=8)
        katman(img, cok, 1 - g, 7)
    if g > 0:
        def tek(ld, p2, l):
            glow(l, (540, 850), 420, GOLD, .7); l2 = ImageDraw.Draw(l); p3 = Pen(l2, 5); kapi(p3, l2, 370, FLOOR, 340, 780, (196, 112, 76, 255), .45)
            z = ease(seg(t, O['sessiz'] - .1, O['sessiz'] + .4))
            if z > 0: zil_kapali(p3, l2, 540, 300 - 30 * (1 - z), 1.15)
        katman(img, tek, g, 9)
def scene_telefon2(t, d, img):
    O = OLAY; kutu(d, (52, 46, 60)); f = ease(seg(t, O['don2'] + .3, O['don2'] + 1.0)); on = f > .5
    if on: glow(img, (540, 720), 640, (170, 200, 240), .6)
    if not on: lay = arka_yuz(600, 1050)
    else:
        lay = telefon(600, 1050, gun=True); ld = ImageDraw.Draw(lay); p2 = Pen(ld, 3); ky = ease(seg(t, O['kimse'] - .1, O['kimse'] + .4)) * (1 - ease(seg(t, T[24] - .2, T[24] + .2))); an = ease(seg(t, O['annesi'] - .1, O['annesi'] + .4))
        yaz(ld, (310, 110), 'Cevapsız aramalar', 62, col=(90, 84, 90))
        for k in range(4):
            q = ease(seg(t, O['dort'] + .22 * k, O['dort'] + .22 * k + .25)); y = 180 + 124 * k
            if q <= 0: continue
            ld.rounded_rectangle([66, y, 554, y + 106], 22, fill=mix((255, 226, 220) if an > 0 else (250, 250, 250), q, base=(232, 240, 246)), outline=mix(RED, q, base=(232, 240, 246)), width=5)
            ld.arc([90, y + 34, 142, y + 84], 200, 340, fill=RED, width=14); yaz(ld, (168, y + 54), 'Annem' if t > O['annesi'] - .1 else '. . .', 66, a=max(an, .5 if t < O['annesi'] - .1 else 0), anchor='lm'); yaz(ld, (530, y + 54), ['Cu 21:10', 'Ct 10:02', 'Ct 20:45', 'Pz 18:30'][k], 38, col=(120, 110, 110), anchor='rm')
        for k, s in enumerate(('eski ortağım', 'eski karım')):
            if ky > 0: yaz(ld, (90, 760 + 92 * k), s, 60, col=mix((90, 84, 90), ky, base=(232, 240, 246)), anchor='lm'); yaz(ld, (530, 760 + 92 * k), 'aramadı', 52, col=mix(RED, ky, base=(232, 240, 246)), anchor='rm')
    koy(img, lay, 540, 740, 0, max(.05, abs(math.cos(math.pi * f))))
    h = 1 - ease(seg(t, O['don2'] + 1.0, O['don2'] + 1.6)); 
    if h > 0: el(img, lerp(1550, 850, h), 860, aci=-.05, s=1.15)
# ---------- kadim ----------
def scene_golge(t, d, img):
    O = OLAY; k = ease(seg(t, O['karanlik'] - .2, O['karanlik'] + .8)); a = ease(seg(t, O['aydin'], O['aydin'] + 1)); kutu(d, tuple(int(lerp(p, q, k)) for p, q in zip((236, 220, 180), (70, 68, 88)))); pen = Pen(d, 4); zemin(pen, 0)
    i = ease(seg(t, O['isik'] - .1, O['isik'] + .5)) * (1 - k)
    if i > 0:
        glow(img, (640, 420), 330, (255, 240, 160), i); d = ImageDraw.Draw(img); pen = Pen(d, 5); c = mix((222, 160, 40), i, base=(236, 220, 180)); pen.circle((640, 420), 76, fill=(255, 238, 160), outline=c, w=8)
        for u in range(12): v = u * math.pi / 6 + t * .3; pen.line([(640 + 100 * math.cos(v), 420 + 100 * math.sin(v)), (640 + 140 * math.cos(v), 420 + 140 * math.sin(v))], 9, c, jit=0)
    if k > 0:                                  # duvardaki koca gölge; içinde küçük bir ışık yanar
        def g(ld, p2, l):
            c = (30, 30, 44, 255); ld.ellipse([650, 330, 930, 610], fill=c); ld.polygon([(790, 560), (960, 800), (900, FLOOR), (680, FLOOR), (620, 800)], fill=c); p2.line([(660, 700), (560, 960)], 54, c, jit=0); p2.line([(920, 700), (1010, 960)], 54, c, jit=0)
            if a > 0: glow(l, (790, 770), 210, GOLD, a); l2 = ImageDraw.Draw(l); l2.ellipse([772, 745, 808, 800], fill=(255, 240, 180)); 
        katman(img, g, k, 13)
def scene_kitap(t, d, img):
    O = OLAY; kutu(d, (216, 196, 168)); q = ease(seg(t, O['kitap'] - .2, O['kitap'] + .8)); glow(img, (540, 760), 500, (255, 240, 190), .8 * q); d = ImageDraw.Draw(img); pen = Pen(d, 5)
    y0, y1 = 460, 1130; pen.poly([(100, y0 + 30), (540, y0 + 70), (980, y0 + 30), (980, y1 + 30), (540, y1 + 70), (100, y1 + 30)], fill=(96, 62, 48), w=8)
    pen.poly([(124, y0), (540, y0 + 44), (540, y1 + 44), (124, y1)], fill=(250, 240, 214), w=6); pen.poly([(956, y0), (540, y0 + 44), (540, y1 + 44), (956, y1)], fill=(250, 240, 214), w=6)
    for k in range(9): y = y0 + 90 + 62 * k; pen.line([(600, y + 34), (900 - 50 * (k % 3), y + 6)], 6, (150, 126, 100), frac=ease(seg(t, T[26] + .12 * k, T[26] + .5 + .12 * k)))
    # sol sayfa: hücre ve mum
    pen.line([(200, 1010), (200, 740)], 9); d.arc([200, 600, 460, 880], 180, 360, fill=INK, width=9); pen.line([(460, 740), (460, 1026)], 9); pen.line([(176, 1012), (490, 1030)], 9); x, y = 320, 1010
    pen.line([(x - 60, y), (x, y - 26), (x + 60, y)], 11); pen.line([(x, y - 26), (x, y - 120)], 11); pen.line([(x - 42, y - 30), (x, y - 100), (x + 42, y - 30)], 9); pen.circle((x, y - 156), 36, fill=TEN, w=9); d.arc([x - 40, y - 200, x + 40, y - 124], 180, 360, fill=CREAM, width=16)
    yaz(d, (540, 330), 'inziva', 110, col=INK, a=q)
def scene_dag(t, d, img):
    O = OLAY; kutu(d, (62, 72, 112)); q = ease(seg(t, O['donen'], T[28] - .9)); glow(img, (640, 330), 380, (255, 240, 190), .8); d = ImageDraw.Draw(img); pen = Pen(d, 4)
    pen.poly([(-20, 1400), (330, 800), (640, 470), (800, 640), (1100, 1200), (1100, 1400)], fill=(108, 116, 140), w=8); d.rectangle([0, FLOOR + 140, W, H], fill=PAPER)
    yol = [(625, 480), (560, 610), (640, 720), (470, 840), (560, 960), (330, 1080), (250, 1180)]; pen.line(yol, 14, (222, 212, 190), jit=0)
    for i, (x, y) in enumerate(((80, 1220), (200, 1260), (330, 1230))):
        glow(img, (x + 45, y + 20), 130, GOLD, .35 + .5 * q); d = ImageDraw.Draw(img); p = Pen(d, 6); p.poly([(x, y), (x + 90, y), (x + 90, y + 80), (x, y + 80)], fill=(196, 140, 100), w=6); p.poly([(x - 14, y), (x + 45, y - 56), (x + 104, y)], fill=(150, 74, 62), w=6); d.rectangle([x + 30, y + 24, x + 60, y + 54], fill=GOLD, outline=INK, width=4)
    pen = Pen(d, 7); cop(pen, d, 690, 545, .72, col=(214, 212, 214), sac=False); u = partial(yol, max(.001, q)) if q > 0 else [yol[0]]; x, y = u[-1]; cop(pen, d, x, y + 6 - 5 * abs(math.sin(t * 6)) * (0 < q < 1), .92, sac=False)
    if q > 0: pen.line(u, 14, GOLD, jit=0); cop(pen, d, x, y + 6 - 5 * abs(math.sin(t * 6)) * (q < 1), .92, sac=False)
# ---------- son ----------
def scene_araba(t, d, img):
    O = OLAY; q = ease(seg(t, O['kontak'] + .5, O['kontak'] + .8)); kutu(d, (44, 50, 82)); pen = Pen(d, 4)
    d.rectangle([0, 1130, W, FLOOR + 140], fill=(66, 66, 78)); pen.line([(0, 1130), (W, 1130)], 6)
    for k in range(5): pen.poly([(-20 + 240 * k, 1130), (-20 + 240 * k, 860 - 70 * (k % 2)), (170 + 240 * k, 860 - 70 * (k % 2)), (170 + 240 * k, 1130)], fill=(58, 60, 92), outline=None); d.rectangle([40 + 240 * k, 910, 80 + 240 * k, 960], fill=(236, 200, 120))
    tt = 3 * math.sin(t * 60) * q * (1 - seg(t, O['kontak'] + 1.0, O['kontak'] + 1.6))
    if q > 0:
        def far(ld, p2, l): ld.polygon([(838, 1180), (1400, 1090), (1400, 1400), (838, 1220)], fill=(255, 236, 160, 130))
        katman(img, far, q, 3)
    d = ImageDraw.Draw(img); pen = Pen(d, 5); araba(pen, d, 430, 1320 + tt, 1.25, far=q, icde=kafa_araba(pen, d, 1.25, False)); d.rectangle([0, FLOOR + 140, W, H], fill=PAPER)
def ev(img, d, x, y, s, isik, c):
    if isik > 0: glow(img, (x, y - 60 * s), int(230 * s), GOLD, isik); d = ImageDraw.Draw(img)
    pen = Pen(d, 5); pen.poly([(x - 90 * s, y), (x - 90 * s, y - 120 * s), (x + 90 * s, y - 120 * s), (x + 90 * s, y)], fill=c, w=7); pen.poly([(x - 114 * s, y - 118 * s), (x, y - 210 * s), (x + 114 * s, y - 118 * s)], fill=(150, 74, 62), w=7)
    d.rectangle([x - 36 * s, y - 92 * s, x + 36 * s, y - 28 * s], fill=GOLD if isik > 0 else (84, 88, 110), outline=INK, width=6)
    if isik > 0: d.ellipse([x - 13 * s, y - 80 * s, x + 13 * s, y - 54 * s], fill=(70, 54, 54)); d.pieslice([x - 24 * s, y - 52 * s, x + 24 * s, y - 4 * s], 180, 360, fill=(70, 54, 54))
def scene_kavsak(t, d, img):
    O = OLAY; kutu(d, (54, 70, 74)); d.rectangle([410, 150, 670, FLOOR + 140], fill=(78, 78, 90)); d.rectangle([0, 640, W, 900], fill=(78, 78, 90)); pen = Pen(d, 5)
    for y in list(range(170, 620, 90)) + list(range(930, 1390, 90)): d.rectangle([534, y, 546, y + 46], fill=(226, 222, 206))
    for x in list(range(10, 400, 90)) + list(range(690, 1080, 90)): d.rectangle([x, 764, x + 46, 776], fill=(226, 222, 206))
    e = ease(seg(t, O['ev'] - .3, O['ev'] + .4)); ev(img, d, 870, 590, 1.15, 0, (176, 160, 140)); d = ImageDraw.Draw(img); yaz(d, (870, 290), 'evi', 76, col=CREAM, a=1)
    ev(img, d, 190, 590, 1.15, .45 + .5 * ease(seg(t, O['sola'], O['sola'] + .8)), (214, 160, 118)); d = ImageDraw.Draw(img); pen = Pen(d, 6)
    # araba tepeden: gelir, durur, sinyal, sola döner
    g = ease(seg(t, T[29] - .2, T[29] + 1.4)); s = ease(seg(t, O['sola'] + .7, O['sola'] + 3.0)); x, y, a = 605, lerp(1560, 1010, g), 0.
    if s > 0:
        P = [(605, 1010), (605, 710), (-140, 700)]; x = (1 - s) ** 2 * P[0][0] + 2 * s * (1 - s) * P[1][0] + s * s * P[2][0]; y = (1 - s) ** 2 * P[0][1] + 2 * s * (1 - s) * P[1][1] + s * s * P[2][1]; dx = 2 * (1 - s) * (P[1][0] - P[0][0]) + 2 * s * (P[2][0] - P[1][0]); dy = 2 * (1 - s) * (P[1][1] - P[0][1]) + 2 * s * (P[2][1] - P[1][1]); a = math.atan2(dx, -dy)
    ca, sa = math.cos(a), math.sin(a); q = lambda u, v: (x + u * ca - v * sa, y + u * sa + v * ca)
    def far(ld, p2, l):
        for k in (-34, 34): ld.polygon([q(k, -110), q(k - 60, -330), q(k + 60, -330)], fill=(255, 236, 160, 90))
    katman(img, far, 1, 3); d = ImageDraw.Draw(img); pen = Pen(d, 6)
    pen.poly([q(-58, -112), q(58, -112), q(64, 0), q(58, 120), q(-58, 120), q(-64, 0)], fill=(196, 84, 66), w=7, jit=0); pen.poly([q(-46, -56), q(46, -56), q(40, -16), q(-40, -16)], fill=(200, 220, 230), w=5, jit=0); pen.poly([q(-40, 60), q(40, 60), q(46, 92), q(-46, 92)], fill=(200, 220, 230), w=5, jit=0)
    if t > O['sinyal'] and (t - O['sinyal']) % .72 < .38:
        for v in (-100, 108): c = q(-60, v); glow(img, c, 110, (255, 160, 40), 1.); d = ImageDraw.Draw(img); d.ellipse([c[0] - 17, c[1] - 17, c[0] + 17, c[1] + 17], fill=(255, 176, 50), outline=INK, width=4)
    d.rectangle([0, FLOOR + 140, W, H], fill=PAPER); d.rectangle([0, 0, W, 149], fill=PAPER)

# ---------- kapak + kanca ----------
# karanlık defter: ortada çalan telefon, ters çevirmeye uzanan beyaz ipli el, kanca en üstte
KAPAK_YAZI, KAPAK_ALT = 'DÖNMEK', 'Kafka Çay Evi Notları · Üç Günlük Işık'
KANCA = ['Annen en son', 'aradığında', 'açtın mı?']
KAPAK_SON = T[0] - .22
_KAPAK = {}
def kapak_img(tit=0):
    if tit in _KAPAK: return _KAPAK[tit]
    img = Image.new('RGBA', (W, H), (26, 32, 54, 255)); d = ImageDraw.Draw(img); glow(img, (540, 1000), 760, (130, 170, 225), .85); d = ImageDraw.Draw(img); pen = Pen(d, 5)
    d.rectangle([0, 0, 52, H], fill=(18, 22, 40)); d.line([(54, 0), (54, H)], fill=(60, 74, 108), width=4); d.rectangle([1010, 0, 1028, H], fill=(181, 72, 60))
    for i, s in enumerate(KANCA): w = d.textlength(s, font=FKB); d.text((532 - w / 2, 262 + i * 122), s, font=FKB, fill=GOLD if i == 2 else CREAM)
    halka_ses(Pen(d, 4), 520, 1010, 250, .15 + .1 * tit); koy(img, telefon(400, 700), 500 + 7 * tit, 1010, 5 + 2 * tit); el(img, 800, 1130, aci=-.1, s=.95)
    d = ImageDraw.Draw(img); pen = Pen(d, 6); pen.poly([(170, 1400), (900, 1392), (904, 1640), (166, 1646)], fill=(246, 240, 226), w=7); yaz(d, (535, 1488), KAPAK_YAZI, 150); pen.line([(300, 1568), (770, 1566)], 4, mix(INK, .5)); yaz(d, (535, 1604), KAPAK_ALT, 42, col=(90, 80, 70))
    _KAPAK[tit] = img; return img
def kapak_t(t): return kapak_img(0 if t < .12 or t > KAPAK_SON + 1 else (-1, 1)[int(t * FPS) % 2])
def kapak_ust(img, t):
    if t >= T[0] - .10: return img
    return Image.blend(img, kapak_t(t), 1 - ease(seg(t, *OLAY['kapak'])))

def scene_img(name, t):
    img = PAPERS[KAYNAMA(t) % 3].copy().convert('RGBA'); d = ImageDraw.Draw(img)
    kag = img.copy(); globals()['scene_' + name](t, d, img)
    if name != 'kitap_': img.paste(kag.crop((0, 0, W, 150)), (0, 0)); img.paste(kag.crop((0, FLOOR + 140, W, H)), (0, FLOOR + 140))
    return img

# ---------------- altyazı ----------------
def subtitle(img, t):
    d = ImageDraw.Draw(img)
    for g, (chunks, _) in enumerate(GROUPS):
        last = g == NG - 1; nxt = DUR if last else T[g + 1]
        if not (T[g] <= t < nxt): continue
        endfade = 1 - seg(t, DUR - 1.8, DUR - 1.3) if last else 1 - seg(t, nxt - (.08 if g < 4 else .3), nxt)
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
                a = ease(seg(t, C[g][i], C[g][i] + (.12 if g < 5 else .35))) * endfade
                if a > 0:
                    key = w.strip(",.;:!?").lower() in KEY
                    d.text((x, y0 + li * 86), w, font=FT, fill=mix(BLUE if key else INK, a, base=(236, 228, 211)))
                x += wl + sp

# ---------------- kare ----------------
def scene_z(name, bas_t, t):
    img = scene_img(name, t)
    if bas_t < GIRIS:                       # giriş: her kesmede hafif yaklaşma (hız duygusu)
        z = 1 + .07 * (1 - ease(seg(t, max(bas_t, T[0] - .2), max(bas_t, T[0] - .2) + .28))) + .02 * seg(t, bas_t, bas_t + 2)
        w, h = W / z, 1240 / z; k = img.crop((0, 150, W, 1390)); k = k.transform((W, 1240), Image.AFFINE, (1 / z, 0, (W - w) / 2, 0, 1 / z, (1240 - h) / 2), Image.BILINEAR); img.paste(k, (0, 150))
    return img
def frame(t):
    idx = max(i for i, (_, s) in enumerate(SC) if t >= s); ad, b = SC[idx]
    if t < T[0] - .24: img = kapak_t(t)
    else:
        img = scene_z(ad, b, t)
        if b >= GIRIS and t < b + .5: img = Image.blend(scene_z(*SC[idx - 1], t), img, ease(seg(t, b, b + .5)))
        if t > DUR - 1.4: img = Image.blend(img, kapak_img(), ease(seg(t, DUR - 1.4, DUR - .3)))      # döngü: son kare = ilk kare
        img = kapak_ust(img, t)
    subtitle(img, t)
    return img.convert('RGB')

def init():
    global PAPERS, FT, FK, FKB
    PAPERS = [paper(s) for s in (1, 2, 3)]
    FT = ImageFont.truetype(os.path.join(HERE, 'fonts/Nunito.ttf'), 62); FT.set_variation_by_axes([800])
    FKB = ImageFont.truetype(os.path.join(HERE, 'fonts/Nunito.ttf'), 118); FKB.set_variation_by_axes([900])
    FK = ImageFont.truetype(os.path.join(HERE, 'fonts/Nunito.ttf'), 92); FK.set_variation_by_axes([900])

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
        json.dump(dict(T=T, C=C, E=E, DUR=DUR, FPS=FPS, OY=OY, FLOOR=FLOOR, DUYGU=duygu_listesi(), OLAY=OLAY), open(os.environ['SAHNE'], 'w'))
    d = os.environ.get('KARELER', os.path.join(HERE, '..', 'arka')); os.makedirs(d, exist_ok=True)
    with Pool(4, initializer=init) as pool:
        for i, b in enumerate(pool.imap(work, range(n), chunksize=6)):
            Image.frombytes('RGB', (W, H), b).save(f'{d}/{i:05d}.jpg', quality=93)
    print('ok kareler', n, round(DUR, 2))
