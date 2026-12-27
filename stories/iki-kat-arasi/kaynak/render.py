# İki Kat Arası arka planı (1080x1920, 24 fps): kağıt + yer çizgisi + altyazı. Ressam klasik render.py'nin genel hâli.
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
    if a <= 0: return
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
# ---------------- İki Kat Arası: sahneler ----------------
# Bütün figürler burada çizilir. Giriş normal tempo. Uçağın düşüşü ÇİZİLMEZ: radardaki nokta söner.
# Eşlenen kareler: "hallettim sayılır" ↔ "herhalde", telefon ↔ telsiz, iki kat arası ↔ havada tur.
NIGHT = (30, 38, 66); GOLD = (250, 214, 120); CREAM = (250, 246, 236); TEN = (246, 238, 224); GREEN = (74, 160, 96)
SAC = (60, 42, 36); TAHTA = (150, 104, 74); BEYAZ = (248, 248, 246); PAS = (200, 112, 58); ZEYTIN = (96, 128, 96); LACI = (44, 60, 98); DOLAP = (206, 226, 222)
MONTK = (176, 116, 30); EKRAN = (190, 214, 255)
A_ = dict(elbise=PAS, kisa=True, sac='kisa'); F_ = dict(elbise=ZEYTIN, kisa=True, sac='kisa', sakal=True); KP = dict(elbise=BEYAZ, kisa=True, sac='pilot', biyik=True); YP = dict(elbise=BEYAZ, kisa=True, sac='pilot')
SC = [('bina', 0), ('koli', T[1] - .2), ('sikis', T[2] - .2), ('omuz', T[3] - .2), ('calar', T[4] - .3), ('sorar', T[5] - .2), ('yokya', T[6] - .2), ('kapatti', T[7] - .15),
      ('kardes', T[8] - .2), ('komsu', C[8][1] - .2), ('ucune', T[9] - .2), ('ny', T[10] - .3), ('ucak', T[11] - .2), ('tur', T[12] - .2), ('kokpit', T[13] - .2), ('telsiz', T[14] - .2), ('acil', T[15] - .2),
      ('soyledin', T[16] - .2), ('soyledim', T[17] - .2), ('kule', T[18] - .3), ('herhalde', T[19] - .2), ('radar', T[20] - .2), ('isiklar', T[21] - .2), ('anket', T[22] - .3), ('on', T[23] - .2),
      ('soner', T[24] - .4), ('karanlik', T[25] - .2), ('kapi', T[26] - .2), ('inmiyor', T[27] - .2), ('bilmiyor', T[28] - .2), ('cikar', T[29] - .3), ('efendim', T[30] - .2), ('susar', T[31] - .2),
      ('nerede', T[32] - .2), ('arasinda', T[33] - .2), ('guler', T[34] - .3), ('gulmez', C[34][1] - .2), ('gelsene', T[35] - .2)]
def olaylar():
    O = {'kapak': [T[0] - .22, T[0] - .10], 'kay': C[3][1] + .25, 'kapat': C[7][0] + .1, 'sus': C[20][1] + .35, 'don': T[22] - .2, 'isik': C[24][1] + .1, 'kapi1': C[26][0] + .5, 'kapi2': T[27] + .1, 'bas': C[29][2] + .35, 'yanar': E[35] + 1.7}
    O['sahne'] = {n: s for n, s in SC}; return O
OLAY = olaylar(); GIRIS = 0
def bas_ad(n): return OLAY['sahne'][n]
def gec(t, a, s=.5): return ease(seg(t, a, a + s))
def kutu(d, c, y0=150, y1=FLOOR + 140): d.rectangle([0, y0, W, y1], fill=c)
def rr(d, b, r, fill=None, outline=INK, w=6): d.rounded_rectangle(b, r, fill=fill, outline=outline, width=w)
def tint(c, k): return tuple(int(clamp(v * k, 0, 255)) for v in c)
def halka_ses(pen, cx, cy, r, u):
    for k in range(3):
        v = (u + k / 3) % 1; R_ = r + 170 * v
        for s in (0, math.pi): pen.line([(cx + R_ * math.cos(s + a), cy + R_ * .9 * math.sin(s + a)) for a in np.linspace(-.5, .5, 9)], 10 * (1 - v) + 2, GOLD, jit=0)
_SABIT = {}
def sabit(ad, img, ciz):
    """değişmeyen arka plan: bir kez çizilir"""
    if ad not in _SABIT:
        lay = img.copy(); ciz(lay, ImageDraw.Draw(lay), Pen(ImageDraw.Draw(lay), 4)); _SABIT[ad] = lay
    img.paste(_SABIT[ad]); return ImageDraw.Draw(img), Pen(ImageDraw.Draw(img), 5)
def eklem(a, b, L, yon=1):
    """iki eşit parçalı kol: dirsek"""
    dx, dy = b[0] - a[0], b[1] - a[1]; D = max(1e-3, math.hypot(dx, dy)); k = min(D, 1.98 * L) / 2; h = math.sqrt(max(0, L * L - k * k)); ux, uy = dx / D, dy / D
    return (a[0] + ux * k - uy * h * yon, a[1] + uy * k + ux * h * yon), (a[0] + ux * 2 * k, a[1] + uy * 2 * k)
def cizgi(d, pts, w, c=INK):
    d.line(pts, fill=c, width=int(w), joint='curve')
    for p in (pts[0], pts[-1]): d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=c)
def fig(d, x, y, s, yon=1, elA=None, elB=None, otur=False, mont=None, elbise=None, sac='topuz', kafa=(0, 0), goz='nokta', agiz=0., arka=False, egim=0., t=0., kasA=1, kasB=1, cizme=None, sakal=False, kisa=False, uzun=False, serit=None, biyik=False):
    """çöp adam: (x,y) ayak hizası; yon yüzün baktığı taraf; elA/elB el hedefi (sahne koordinatı); mont/elbise gövde rengi"""
    n = 1.6 * s * math.sin(t * 1.5); w = max(5, 12 * s); kol = 92 * s; hip = (x, y - (150 if not otur else 118) * s); om = (x + egim * s, hip[1] - 150 * s - n); bas = (om[0] + (egim * .35 + kafa[0]) * s, om[1] - (84 - kafa[1]) * s); r = 54 * s
    if otur:
        for k in (14, -10):
            diz = (hip[0] + yon * (104 + k) * s, hip[1] + 4 * s); cizgi(d, [hip, diz, (diz[0] + yon * 4 * s, y), (diz[0] + yon * 34 * s, y)], w)
    else:
        for k in (-1, 1):
            a = (x + 28 * k * s, y); cizgi(d, [hip, a, (a[0] + yon * 26 * s, y)], w)
            if cizme: d.polygon([(a[0] - 20 * s, y - 78 * s), (a[0] + 18 * s, y - 78 * s), (a[0] + 20 * s, y - 22 * s), (a[0] + yon * 50 * s, y - 14 * s), (a[0] + yon * 50 * s, y + 8 * s), (a[0] - 20 * s, y + 8 * s)], fill=cizme, outline=INK, width=int(max(3, 5 * s)))
    SB = SAC if sac != 'roma' else (88, 54, 40)
    if sac == 'uzun' and not arka: d.rounded_rectangle([bas[0] - r * 1.12, bas[1] - r * .9, bas[0] + r * 1.12, bas[1] + r * 1.7], int(r * .7), fill=SB)
    renk = mont or elbise; dw = int(max(4, 7 * s))
    def kolciz(el, bk, yan):
        e, h = eklem((om[0], om[1] + 10 * s), el or (x + yan * 48 * s, hip[1] + 14 * s), kol, bk)
        if mont: cizgi(d, [(om[0], om[1] + 12 * s), e, (lerp(e[0], h[0], .8), lerp(e[1], h[1], .8))], 38 * s); cizgi(d, [(om[0], om[1] + 12 * s), e, (lerp(e[0], h[0], .78), lerp(e[1], h[1], .78))], 26 * s, mont)
        cizgi(d, [lerp2(e, h, .8 if mont else 0), h] if mont else [(om[0], om[1] + 10 * s), e, h], w); return h
    hB = kolciz(elB, kasB, -yon) if elB or not arka else None
    cizgi(d, [(om[0], om[1] - 6 * s), (bas[0], bas[1] + r * .8)], w)
    if renk:
        alt = hip[1] + (62 if mont else 26 if kisa else 126 if uzun else 78) * s if not otur else hip[1] + 24 * s; g = 74 if mont else 46 if kisa else 60 if uzun else 62
        d.polygon([(om[0] - 36 * s, om[1] - 4 * s), (om[0] + 36 * s, om[1] - 4 * s), (x + g * s, alt), (x - g * s, alt)], fill=renk, outline=INK, width=dw)
        if otur: d.polygon([(x - 40 * s * yon, hip[1] - 22 * s), (x + yon * 104 * s, hip[1] - 22 * s), (x + yon * 112 * s, hip[1] + 26 * s), (x - 40 * s * yon, hip[1] + 26 * s)], fill=renk, outline=INK, width=dw)
        if serit: d.line([(om[0] - yon * 26 * s, om[1] + 2 * s), (x + yon * g * .55 * s, alt - 6 * s)], fill=serit, width=int(16 * s))
        if mont:
            if not arka:
                c = x + yon * 14 * s; d.line([(om[0] + yon * 6 * s, om[1]), (c, alt)], fill=INK, width=max(3, int(5 * s)))
                for k in (.28, .5, .72): py = lerp(om[1], alt, k); d.ellipse([c + yon * 13 * s - 6 * s, py - 6 * s, c + yon * 13 * s + 6 * s, py + 6 * s], fill=INK)
            d.polygon([(om[0] - 34 * s, om[1] - 8 * s), (om[0] + 34 * s, om[1] - 8 * s), (om[0] + 24 * s, om[1] - 32 * s), (om[0] - 24 * s, om[1] - 32 * s)], fill=MONTK, outline=INK, width=dw)
    else: cizgi(d, [om, hip], w)
    if sac == 'topuz': d.ellipse([bas[0] - yon * 40 * s - 25 * s, bas[1] - 66 * s - 10 * s, bas[0] - yon * 40 * s + 25 * s, bas[1] - 26 * s], fill=SAC)
    d.ellipse([bas[0] - r, bas[1] - r, bas[0] + r, bas[1] + r], fill=SAC if arka else TEN, outline=INK, width=int(max(5, 10 * s)))
    if arka and sac == 'topuz': d.ellipse([bas[0] - 26 * s, bas[1] - 44 * s, bas[0] + 26 * s, bas[1] + 8 * s], fill=(88, 64, 54), outline=INK, width=dw)
    if not arka:
        if sac == 'topuz': d.pieslice([bas[0] - r - 2, bas[1] - r - 4 * s, bas[0] + r + 2, bas[1] + r * .7], 180, 360, fill=SAC); d.ellipse([bas[0] - r * .86, bas[1] - r * .5, bas[0] + r * .86, bas[1] + r * .5], fill=TEN)
        elif sac in ('kisa', 'defne', 'kasket', 'pilot', 'uzun', 'roma'):
            d.pieslice([bas[0] - r - 2, bas[1] - r - 4 * s, bas[0] + r + 2, bas[1] + r * .7], 180, 360, fill=SB); d.ellipse([bas[0] - r * .88, bas[1] - r * (.62 if sac in ('kisa', 'defne') else .5), bas[0] + r * .88, bas[1] + r * .5], fill=TEN)
            if sac == 'roma': d.ellipse([bas[0] - yon * r * 1.1 - 26 * s, bas[1] - 34 * s, bas[0] - yon * r * 1.1 + 26 * s, bas[1] + 18 * s], fill=SB); d.arc([bas[0] - r * .98, bas[1] - r * .98, bas[0] + r * .98, bas[1] + r * .8], 200, 340, fill=GOLD, width=int(9 * s))
            if sac == 'defne':
                for k in range(8):
                    a0 = math.radians(192 + 156 * k / 7); X0, Y0 = bas[0] + r * .98 * math.cos(a0), bas[1] + r * .98 * math.sin(a0); d.ellipse([X0 - 13 * s, Y0 - 9 * s, X0 + 13 * s, Y0 + 9 * s], fill=(106, 146, 82), outline=INK, width=max(2, int(3 * s)))
            if sac in ('kasket', 'pilot'): d.pieslice([bas[0] - r - 5 * s, bas[1] - r - 14 * s, bas[0] + r + 5 * s, bas[1] + r * .55], 180, 360, fill=LACI if sac == 'pilot' else (110, 100, 92), outline=INK, width=dw); d.rounded_rectangle([bas[0] - (r * .2 if yon > 0 else r * 1.5), bas[1] - r * .36, bas[0] + (r * 1.5 if yon > 0 else r * .2), bas[1] - r * .14], int(6 * s), fill=(90, 82, 76), outline=INK, width=dw)
        elif sac == 'cocuk':
            for a0 in (-22, 0, 22): cizgi(d, [(bas[0] + a0 * s, bas[1] - r * .96), (bas[0] + a0 * 1.5 * s, bas[1] - r * 1.4)], w * .8)
        elif sac == 'usta': d.pieslice([bas[0] - r - 4 * s, bas[1] - r - 6 * s, bas[0] + r + 4 * s, bas[1] + r * .7], 180, 360, fill=(74, 60, 52)); d.ellipse([bas[0] - r * .86, bas[1] - r * .45, bas[0] + r * .86, bas[1] + r * .5], fill=TEN)
        if sakal: d.pieslice([bas[0] - r * .95, bas[1] - r * .75, bas[0] + r * .95, bas[1] + r * 1.35], 15, 165, fill=(74, 60, 52)); 
        fx = bas[0] + yon * 16 * s; ey = bas[1] + (-2 + kafa[1] * .35) * s
        for q in (-17, 17):
            ex = fx + q * s
            if goz == 'kapali' or (goz == 'nokta' and (t * .31) % 1 < .025): d.arc([ex - 10 * s, ey - 8 * s, ex + 10 * s, ey + 8 * s], 15, 165, fill=INK, width=max(3, int(5 * s)))
            else: dy = 7 * s if goz == 'asagi' else -8 * s if goz == 'yukari' else 0; d.ellipse([ex - 6 * s, ey - 8 * s + dy, ex + 6 * s, ey + 8 * s + dy], fill=INK)
        my = ey + 27 * s; ac = (246, 238, 224) if sakal else INK
        if biyik: d.pieslice([fx - 24 * s, my - 16 * s, fx + 24 * s, my + 12 * s], 180, 360, fill=SAC)
        if agiz > 1 and not sakal: d.pieslice([fx - 21 * s, my - 18 * s, fx + 21 * s, my + 24 * s], 0, 180, fill=(120, 40, 40), outline=INK, width=max(3, int(5 * s)))
        elif agiz > .1: d.arc([fx - 16 * s, my - 14 * s, fx + 16 * s, my + 8 * s * agiz + 4 * s], 20, 160, fill=ac, width=max(3, int(5 * s)))
        elif agiz < -.1: d.arc([fx - 14 * s, my - 2 * s, fx + 14 * s, my + 18 * s], 200, 340, fill=ac, width=max(3, int(5 * s)))
        else: d.line([(fx - 12 * s, my + 2 * s), (fx + 12 * s, my + 2 * s)], fill=ac, width=max(3, int(5 * s)))
    return kolciz(elA, kasA, yon), hB, bas
def lerp2(a, b, k): return (lerp(a[0], b[0], k), lerp(a[1], b[1], k))
def balon(img, x0, y0, x1, y1, c, yazi, a, sag=False, size=74):
    if a <= 0: return
    def ciz(d, p, l):
        d.rounded_rectangle([x0, y0, x1, y1], 40, fill=c + (255,), outline=INK, width=6)
        for i, s in enumerate(yazi): yaz(d, ((x0 + x1) / 2, (y0 + y1) / 2 + (i - (len(yazi) - 1) / 2) * size * .95), s, size)
    katman(img, ciz, a)
def lamba(img, x, y, r=420, a=.55): glow(img, (x, y), r, (255, 232, 170), a)
def ciz_el(d, uc, dirsek, w=46):
    cizgi(d, [dirsek, uc], w); cizgi(d, [dirsek, uc], w * .62, TEN); r = w * .72; d.ellipse([uc[0] - r, uc[1] - r, uc[0] + r, uc[1] + r], fill=TEN, outline=INK, width=9)
def yakin(img, cx, cy, z):
    """çizilmiş sahneye yaklaşma; balonlar bundan sonra çizilir"""
    w, h = W / z, 1240 / z; x0 = clamp(cx - w / 2, 0, W - w); y0 = clamp(cy - h / 2, 150, 1390 - h); k = img.crop((int(x0), int(y0), int(x0 + w), int(y0 + h))).resize((W, 1240), Image.BICUBIC); img.paste(k, (0, 150)); return ImageDraw.Draw(img)
def telefoncuk(d, x, y, s=1., aci=0., isik=True):
    ca, sa = math.cos(aci), math.sin(aci); q = lambda a, b: (x + s * (a * ca - b * sa), y + s * (a * sa + b * ca)); d.polygon([q(-17, -34), q(17, -34), q(17, 34), q(-17, 34)], fill=(40, 42, 54), outline=INK, width=int(max(3, 4 * s))); d.polygon([q(-11, -25), q(11, -25), q(11, 25), q(-11, 25)], fill=EKRAN if isik else (80, 84, 100))
# ---------- merdiven ----------
BW, BH = 135, 90
def bas_y(x): return 1330 - BH * int(x // BW)
def merdiven(img, k=1., ad=None):
    def ciz(l, d, p):
        duvar = tint((236, 214, 178), 1) if k > .9 else (72, 76, 108); bas = (190, 178, 166) if k > .9 else (52, 54, 78); kutu(d, duvar); d.rectangle([0, 150, W, 178], fill=tint(duvar, .8))
        d.polygon([(0, 1040)] + [(W, 1040 - W * BH / BW)] + [(W, 1390), (0, 1390)], fill=tint(duvar, .86))
        pts = [(0, 1390)]
        for i in range(8): pts += [(i * BW, 1330 - BH * i), ((i + 1) * BW, 1330 - BH * i)]
        d.polygon(pts + [(W, 1390)], fill=bas, outline=INK, width=7)
        for i in range(8): d.line([(i * BW, 1330 - BH * i), ((i + 1) * BW, 1330 - BH * i)], fill=tint(bas, 1.22), width=9); d.line([(i * BW, 1336 - BH * i), ((i + 1) * BW, 1336 - BH * i)], fill=INK, width=4)
        for x, y, n in ((34, 900, '2'), (926, 330, '3')): rr(d, [x, y, x + 122, y + 122], 16, fill=CREAM if k > .9 else (150, 154, 180), w=7); yaz(d, (x + 61, y + 46), n, 92); yaz(d, (x + 61, y + 98), 'KAT', 32)
        d.line([(480, 178), (480, 226)], fill=INK, width=6); d.pieslice([430, 190, 530, 290], 180, 360, fill=(120, 124, 130), outline=INK, width=6)
        if k > .9: glow(l, (480, 262), 420, (255, 240, 190), .85); d = ImageDraw.Draw(l); d.ellipse([458, 226, 502, 270], fill=(255, 246, 200), outline=INK, width=5)
        else: d.ellipse([458, 226, 502, 270], fill=(96, 100, 124), outline=INK, width=5)
    return sabit(ad or f'merdiven{k}', img, ciz)
def dolap(d, px, py, a=-.16, w=236, h=440, k=1.):
    """buzdolabı; (px,py) sol alt köşe, a eğim; yüzeydeki noktayı veren q döner"""
    ca, sa = math.cos(a), math.sin(a); q = lambda x, u: (px + x * ca + u * sa, py + x * sa - u * ca); c = tint(DOLAP, k)
    d.polygon([q(0, 0), q(w, 0), q(w, h), q(0, h)], fill=c, outline=INK, width=9); d.line([q(0, h * .66), q(w, h * .66)], fill=INK, width=7); d.line([q(28, h * .72), q(28, h * .88)], fill=INK, width=11); d.line([q(28, h * .36), q(28, h * .58)], fill=INK, width=11)
    d.line([q(0, h * .2), q(w, h * .2)], fill=tint((206, 150, 60), k), width=16); d.line([q(w * .62, 0), q(w * .62, h)], fill=tint((206, 150, 60), k), width=16)
    return q
def tutus(d, t, k=1., a=-.16, tel=False, yorgun=0., bak=None, agiz=-1, goz='nokta', tx=0):
    """adam alttan omzuyla buzdolabını tutuyor; tel: öbür eli kulağında"""
    tr = 2.4 * yorgun * math.sin(t * 31); q = dolap(d, 566 + tx, 970, a + .002 * tr, k=k); m = dict(yon=1, t=t, egim=66, kafa=(30 + (0 if bak is None else bak[0]), 4 + (0 if bak is None else bak[1])), agiz=agiz, goz=goz); X, Y, s = 326 + tr, 1150, 1.4
    kul = (X + 84, Y - 366 * s) if tel else None; h1 = q(-4, 190)
    r = fig(d, X, Y, s, elA=h1, elB=kul if tel else q(-4, 290), kasB=-1 if tel else 1, **m, **A_)
    if tel: telefoncuk(d, kul[0] + 2, kul[1] - 8, 1.25, .2)
    return r, q
def ter(d, x, y, t, n=3):
    for i in range(n): u = (t * .9 + i / n) % 1; X, Y = x - 60 - 30 * i, y - 60 + 90 * u; d.ellipse([X - 7, Y - 11, X + 7, Y + 9], fill=(120, 180, 230), outline=INK, width=3)
PENC = [(c, k) for k in range(5) for c in (0, 1, 3, 4)]
def apartman(img, d, t, karanlik=False, alacak=True):
    """dışarıdan apartman; ortadaki dar sütun merdiven boşluğu"""
    def ciz(l, d, p):
        kutu(d, (232, 168, 132) if alacak else NIGHT)
        if alacak: glow(l, (900, 760), 420, (255, 226, 170), .8); d = ImageDraw.Draw(l)
        else:
            r = np.random.default_rng(3); [d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(200, 206, 226)) for x, y in zip(r.uniform(0, W, 40), r.uniform(170, 520, 40))]
        for x, h in ((60, 420), (1010, 520)): d.rectangle([x - 110, 1290 - h, x + 110, 1290], fill=(150, 112, 112) if alacak else (24, 30, 52), outline=INK, width=6)
        d.rectangle([0, 1290, W, 1390], fill=(120, 108, 112) if alacak else (46, 48, 62)); d.line([(0, 1290), (W, 1290)], fill=INK, width=6)
        d.rectangle([180, 270, 900, 1290], fill=(222, 196, 162) if alacak else (92, 90, 116), outline=INK, width=9); d.rectangle([160, 240, 920, 280], fill=(176, 92, 70) if alacak else (70, 60, 84), outline=INK, width=8)
    d, p = sabit(f'apt{alacak}', img, ciz)
    for c, k in PENC:
        x, y = 214 + 136 * c - (8 if c > 2 else 0), 330 + 190 * k; d.rectangle([x, y, x + 100, y + 120], fill=GOLD if (c * 7 + k * 3) % 5 or karanlik else (140, 150, 170), outline=INK, width=7)
        if karanlik:
            ii = c + k * 5; X = x + 50 + 12 * math.sin(t * .8 + ii); d.pieslice([X - 26, y + 74, X + 26, y + 160], 180, 360, fill=[PAS, ZEYTIN, BLUE, RED][ii % 4]); d.ellipse([X - 17, y + 40, X + 17, y + 76], fill=TEN, outline=INK, width=4); d.rectangle([x - 2, y + 118, x + 102, y + 126], fill=INK)
        else: d.line([(x + 50, y), (x + 50, y + 120)], fill=INK, width=5)
    d.rectangle([492, 320, 588, 1130], fill=(34, 38, 62) if karanlik else (255, 236, 180), outline=INK, width=7)
    for i in range(10): y = 1120 - i * 82; x0, x1 = (500, 580) if i % 2 == 0 else (580, 500); d.line([(x0, y), (x1, y - 82)], fill=(70, 76, 108) if karanlik else (170, 140, 110), width=8) if y > 400 else None
    d.rectangle([486, 1160, 594, 1290], fill=(96, 62, 50), outline=INK, width=7); return d
def scene_bina(t, d, img):
    d = apartman(img, d, t); q = lambda x, y, w, h, c=(204, 160, 110): (d.rectangle([x, y - h, x + w, y], fill=c, outline=INK, width=6), d.line([(x + w / 2, y - h), (x + w / 2, y)], fill=tint(c, .8), width=8))
    q(640, 1350, 120, 90); q(664, 1260, 90, 70); q(780, 1360, 110, 80, (190, 146, 98)); dolap(d, 250, 1352, 0, 120, 220)
    q2 = gec(t, C[0][1] - .1, .4)
    if q2 > 0: d.rounded_rectangle([474, 302, 606, 1148], 20, outline=mix(RED, q2, base=(222, 196, 162)), width=int(12 * q2) + 1)
def koli(d, x, y, w=190, h=130, c=(204, 160, 110)): d.rectangle([x - w / 2, y - h, x + w / 2, y], fill=c, outline=INK, width=7); d.rectangle([x - 14, y - h, x + 14, y - h * .55], fill=tint(c, .82))
def scene_koli(t, d, img):
    d, p = merdiven(img); u = seg(t, bas_ad('koli'), E[1] + .6); X = lerp(90, 560, u); i = X / BW; Y = 1330 - BH * (int(i) + ease((i % 1 - .55) / .45)); h = 6 * abs(math.sin(t * 7)); fig(d, X, Y - h, 1.3, yon=1, t=t, elA=(X + 150, Y - 280 - h), elB=(X + 120, Y - 262 - h), agiz=0, **A_); koli(d, X + 150, Y - 262 - h); koli(d, X + 146, Y - 392 - h, 150, 100, (190, 146, 98))
def scene_sikis(t, d, img):
    d, p = merdiven(img); q = ease(seg(t, T[2] - .1, C[2][1] + .4)); s = 1 if t > C[2][2] else 0; tutus(d, t, a=-.16 - .03 * (1 - q), yorgun=s); 
    if t > C[2][1] - .1:
        a = gec(t, C[2][1] - .1, .3)
        for x, y in ((95, 961), (987, 391)): d.ellipse([x - 90, y - 90, x + 90, y + 90], outline=mix(RED, a, base=(236, 214, 178)), width=12)
def scene_omuz(t, d, img):
    k = OLAY['kay']; a = -.16 - .05 * ease(seg(t, k, k + .16)) * (1 - ease(seg(t, k + .5, k + .9))); d, p = merdiven(img); (_, _, b), q = tutus(d, t, a=a, yorgun=1); ter(d, *b, t); u = seg(t, bas_ad('omuz'), E[3] + 1.5); d = yakin(img, 440, 740, 1.45 + .12 * u)
def ekran(img, d, t, zil=False, mod='arar', gece=False):
    """yakın plan telefon"""
    kutu(d, (28, 30, 48) if gece else (222, 200, 168)); glow(img, (540, 770), 620, EKRAN, .5 if gece else .25); d = ImageDraw.Draw(img); v = 9 * math.sin(t * 70) * (1 if zil and (t * .8) % 1 < .55 else 0)
    ciz_el(d, (740 + v, 1180), (1010, 1560), 96); rr(d, [320 + v, 260, 760 + v, 1240], 60, fill=(36, 38, 50), w=12); rr(d, [348 + v, 300, 732 + v, 1200], 36, fill=(246, 246, 250) if mod == 'liste' else (58, 74, 110), w=5)
    if mod == 'liste':
        yaz(d, (540, 370), 'Son aramalar', 62)
        for i, (n, c, s) in enumerate((('Murat', ZEYTIN, '18.12'), ('Alt komşu', RED, '16.40'), ('Kardeşim', BLUE, '12.05'))):
            y = 500 + 190 * i; b = i == 0 and t > OLAY['bas']; d.rectangle([353, y - 84, 727, y + 84], fill=(206, 226, 206) if b else (246, 246, 250)); d.ellipse([372, y - 44, 460, y + 44], fill=c, outline=INK, width=5); yaz(d, (416, y - 2), n[0], 60, col=CREAM); yaz(d, (478, y - 22), n, 58, anchor='lm'); yaz(d, (478, y + 32), s, 40, col=(130, 130, 140), anchor='lm')
    else:
        d.ellipse([440 + v, 420, 640 + v, 620], fill=ZEYTIN, outline=INK, width=8); yaz(d, (540 + v, 518), 'M', 130, col=CREAM); yaz(d, (540 + v, 700), 'Murat', 96, col=CREAM); yaz(d, (540 + v, 790), 'arıyor...' if mod == 'arar' else 'arama bitti', 56, col=(200, 212, 236))
        for x, c in ((440, RED), (640, GREEN)) if mod == 'arar' else (): d.ellipse([x - 56 + v, 984, x + 56 + v, 1096], fill=c, outline=INK, width=7)
        if zil: halka_ses(Pen(d, 5), 540, 760, 330, (t * 1.2) % 1)
    return d
def scene_calar(t, d, img): ekran(img, d, t, zil=True)
def scene_kapatti(t, d, img): ekran(img, d, t, mod='bitti')
def ev(img, gece=True):
    def ciz(l, d, p):
        kutu(d, (206, 190, 170)); d.rectangle([0, 1215, W, 1390], fill=(150, 112, 86)); d.line([(0, 1215), (W, 1215)], fill=INK, width=6); rr(d, [90, 300, 380, 620], 10, fill=NIGHT, w=10); d.line([(235, 300), (235, 620)], fill=INK, width=7); d.ellipse([280, 350, 330, 400], fill=(246, 236, 196))
        d.line([(960, 620), (960, 1290)], fill=INK, width=9); d.polygon([(890, 640), (1030, 640), (1000, 520), (920, 520)], fill=GOLD, outline=INK, width=7); glow(l, (960, 640), 430, (255, 232, 170), .8)
    return sabit('ev', img, ciz)
def koltuk(d, on=False):
    if not on: rr(d, [240, 850, 850, 1230], 60, fill=(130, 84, 92), w=9)
    else: rr(d, [250, 1130, 840, 1250], 30, fill=(150, 98, 106), w=8)
    for x in (200, 800): rr(d, [x, 1010, x + 100, 1290], 40, fill=(130, 84, 92), w=9)
def murat(d, t, otur=True, **k):
    if otur: koltuk(d); koltuk(d, True); X, Y, s = 470, 1300, 1.6; kul = (X + 92, Y - 340 * s)
    else: koltuk(d); X, Y, s = 520, 1360, 1.6; kul = (X + 96, Y - 372 * s)
    r = fig(d, X, Y, s, yon=1, otur=otur, t=t, elA=kul, **{**F_, **k}); telefoncuk(d, kul[0] - 2, kul[1] - 10, 1.4, -.2); return r
def scene_sorar(t, d, img):
    d, p = ev(img); murat(d, t, agiz=.5); balon(img, 110, 190, 720, 540, CREAM, ['Taşınma ne oldu?', 'Lazım bir şey', 'var mı?'], gec(t, T[5] - .05, .3), size=92)
def scene_yokya(t, d, img):
    d, p = merdiven(img); (_, _, b), q = tutus(d, t, tel=True, yorgun=.7, agiz=.5); ter(d, *b, t); d = yakin(img, 440, 700, 1.42); balon(img, 470, 180, 1050, 400, CREAM, ['Hallettim', 'sayılır.'], gec(t, C[6][1] - .1, .3), size=106)
def scene_kardes(t, d, img):
    kutu(d, (190, 220, 232)); d.ellipse([110, 230, 270, 390], fill=GOLD, outline=INK, width=7); d.rectangle([0, 1160, W, 1390], fill=(150, 186, 130)); d.line([(0, 1160), (W, 1160)], fill=INK, width=6); [d.rectangle([x, 1160 - h, x + 150, 1160], fill=(214, 200, 184), outline=INK, width=6) for x, h in ((40, 260), (850, 340))]
    X, Y, s = 520, 1360, 1.7; kul = (X + 100, Y - 372 * s); fig(d, X, Y, s, yon=1, t=t, elA=kul, agiz=.5, elbise=BLUE, kisa=True, sac='kisa'); telefoncuk(d, *kul, 1.4, -.2); yaz(d, (640, 300), 'öğlen', 130, a=gec(t, T[8], .3))
def scene_komsu(t, d, img):
    kutu(d, (228, 204, 170)); d.rectangle([0, 1290, W, 1390], fill=(176, 160, 148)); d.line([(0, 1290), (W, 1290)], fill=INK, width=6); q = ease(seg(t, C[8][1], C[8][1] + .8)); d.rectangle([300, 420, 800, 1290], fill=(255, 232, 176), outline=INK, width=12)
    fig(d, 540, 1290, 1.5, yon=-1, t=t, egim=-30 * q, kafa=(-34 * q, 0), agiz=.5 if t > C[8][2] else 0, elbise=RED, sac='topuz'); w = lerp(488, 250, q); d.polygon([(792, 432), (792 - w, 432 + 50 * q), (792 - w, 1284 + 40 * q), (792, 1284)], fill=TAHTA, outline=INK, width=10); X = 792 - w + 34; d.ellipse([X - 14, 850, X + 14, 878], fill=GOLD, outline=INK, width=5); yaz(d, (540, 290), 'ikindi', 130, a=gec(t, C[8][1], .3))
    balon(img, 60, 480, 400, 640, CREAM, ['Lazım mı?'], gec(t, C[8][2] - .1, .3), size=84)
def scene_ucune(t, d, img):
    kutu(d, (240, 228, 204))
    for i, (n, k) in enumerate((('kardeşi', dict(elbise=BLUE, sac='kisa')), ('komşu', dict(elbise=RED, sac='topuz')), ('arkadaşı', F_))):
        x = 190 + 350 * i; a = gec(t, T[9] - .1 + .12 * i, .3); fig(d, x, 1330, 1.35, yon=1, t=t + i, **{**k, 'kisa': True}); yaz(d, (x, 1360), n, 52)
        b = gec(t, C[9][1] - .05 + .28 * i, .2); balon(img, x - 158, 470 - 30 * (i % 2), x + 158, 620 - 30 * (i % 2), CREAM, ['hallettim'], b, size=84); d = ImageDraw.Draw(img)
# ---------- 1990 ----------
def ucak(d, x, y, s, yon=1, aci=0., c=BEYAZ, isik=0.):
    ca, sa = math.cos(aci), math.sin(aci); q = lambda a, b: (x + yon * s * (a * ca - b * sa), y + s * (a * sa + b * ca)); w = int(max(3, 8 * s)); P = lambda pts, f: d.polygon([q(*p) for p in pts], fill=f, outline=INK, width=w)
    P([(-60, 6), (40, 6), (-90, -70), (-130, -70)], (190, 192, 200)); P([(-330, -30), (-400, -170), (-340, -170), (-240, -44)], RED); P([(-350, -34), (-250, -48), (230, -48), (300, -28), (336, 0), (300, 24), (220, 36), (-220, 36), (-330, 0)], c); P([(248, -46), (300, -28), (312, -14), (256, -14)], (130, 170, 196))
    for k in range(9): a = -200 + 46 * k; e = q(a, -14); d.rounded_rectangle([e[0] - 9 * s, e[1] - 11 * s, e[0] + 9 * s, e[1] + 11 * s], max(1, int(5 * s)), fill=GOLD if isik else (130, 170, 196), outline=INK, width=max(1, w - 5))
    P([(-40, 16), (90, 16), (-120, 130), (-170, 130)], (214, 216, 222)); P([(-60, 60), (20, 60), (26, 84), (-56, 88)], (176, 178, 188)); d.line([q(-330, 6), q(320, 6)], fill=RED, width=w)
def gok(img, ad, yagmur=False):
    def ciz(l, d, p): kutu(d, (52, 60, 92)); [glow(l, (x, y), r, (150, 158, 190), .5) for x, y, r in ((160, 420, 300), (820, 330, 340), (520, 1060, 420), (1000, 980, 300), (60, 1080, 300))]
    return sabit(ad, img, ciz)
def scene_ny(t, d, img):
    def ciz(l, d, p):
        kutu(d, (52, 60, 92)); [glow(l, (x, y), r, (150, 158, 190), .4) for x, y, r in ((160, 420, 300), (820, 380, 340))]; d = ImageDraw.Draw(l); r = np.random.default_rng(4)
        for i, (x, w, h) in enumerate(((0, 130, 330), (120, 110, 470), (225, 140, 380), (360, 100, 560), (455, 150, 430), (600, 120, 650), (715, 130, 420), (840, 110, 540), (945, 140, 360))):
            d.rectangle([x, 1290 - h, x + w, 1290], fill=(30, 36, 60), outline=INK, width=6); [d.rectangle([X, Y, X + 14, Y + 20], fill=GOLD) for X in range(x + 18, x + w - 22, 30) for Y in range(1320 - h, 1260, 44) if r.random() < .42]
            if h > 540: d.line([(x + w / 2, 1290 - h), (x + w / 2, 1210 - h)], fill=INK, width=9)
        d.rectangle([0, 1290, W, 1390], fill=(24, 28, 46))
    d, p = sabit('ny', img, ciz); yaz(d, (540, 300), '1990 · New York', 130, col=CREAM, a=1) if t > T[10] - .1 else None; X = -200 + 90 * (t - T[10]) + 200; d.ellipse([X, 520, X + 14, 534], fill=(255, 120, 100) if (t * 1.4) % 1 < .5 else CREAM)
def scene_ucak(t, d, img):
    d, p = gok(img, 'gok'); u = t - bas_ad('ucak')
    for i in range(3): a = gec(t, C[11][1] - .1 + .15 * i, .3); ucak(d, 900 - 210 * i + 14 * u, 330 + 84 * i, .20 * max(.01, a), 1, .06, (190, 194, 210), 1) if a > .05 else None
    ucak(d, lerp(180, 520, ease(u / 3)), 860 + 8 * math.sin(t * 1.4), 1.18, 1, isik=1)
def pist(a, cx=540, cy=800, L=230, R_=210):
    """bekleme turu: yarış pisti biçimi; a 0-1"""
    P_ = 4 * L + 2 * math.pi * R_; s = (a % 1) * P_
    if s < 2 * L: return cx - L + s, cy - R_, 0.
    s -= 2 * L
    if s < math.pi * R_: b = s / R_ - math.pi / 2; return cx + L + R_ * math.cos(b), cy + R_ * math.sin(b), b + math.pi / 2
    s -= math.pi * R_
    if s < 2 * L: return cx + L - s, cy + R_, math.pi
    s -= 2 * L; b = s / R_ + math.pi / 2; return cx - L + R_ * math.cos(b), cy + R_ * math.sin(b), b + math.pi / 2
def ustten(d, x, y, a, s=1., c=CREAM):
    ca, sa = math.cos(a), math.sin(a); q = lambda u, v: (x + s * (u * ca - v * sa), y + s * (u * sa + v * ca)); d.polygon([q(*p) for p in ((70, 0), (52, -11), (16, -12), (-20, -74), (-38, -74), (-18, -12), (-52, -10), (-68, -32), (-78, -32), (-68, 0), (-78, 32), (-68, 32), (-52, 10), (-18, 12), (-38, 74), (-20, 74), (16, 12), (52, 11))], fill=c, outline=INK, width=int(max(3, 5 * s)))
def scene_tur(t, d, img):
    d, p = gok(img, 'gok'); [d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=(170, 180, 214)) for x, y, _ in (pist(k / 46) for k in range(46))]; u = seg(t, bas_ad('tur'), E[12] + 1); ustten(d, *pist(.1 + 1.25 * u), 1.35)
    d.ellipse([440, 700, 640, 900], fill=CREAM, outline=INK, width=9); a = -math.pi / 2 + 2 * math.pi * 1.28 * u; b = -math.pi / 2 + (2 * math.pi * 1.28 * u) / 12; d.line([(540, 800), (540 + 74 * math.cos(a), 800 + 74 * math.sin(a))], fill=INK, width=9); d.line([(540, 800), (540 + 48 * math.cos(b), 800 + 48 * math.sin(b))], fill=RED, width=11); yaz(d, (540, 300), '1 saatten fazla', 120, col=CREAM, a=1) if t > T[12] else None
def kokpit(img, t):
    def ciz(l, d, p):
        kutu(d, (62, 66, 84)); d.polygon([(70, 300), (510, 260), (510, 620), (40, 640)], fill=(38, 46, 78), outline=INK, width=10); d.polygon([(570, 260), (1010, 300), (1040, 640), (570, 620)], fill=(38, 46, 78), outline=INK, width=10); glow(l, (300, 460), 200, (150, 158, 190), .4); glow(l, (820, 440), 220, (150, 158, 190), .4)
    return sabit('kokpit', img, ciz)
def panel(d, t, uyari=True):
    d.polygon([(0, 1200), (W, 1200), (W, 1390), (0, 1390)], fill=(44, 46, 58), outline=INK, width=9)
    for k in range(7): x = 100 + 146 * k; d.ellipse([x - 46, 1236, x + 46, 1328], fill=(24, 26, 34), outline=INK, width=6); a = -2.4 + .5 * k + .1 * math.sin(t * 2 + k); d.line([(x, 1282), (x + 34 * math.cos(a), 1282 + 34 * math.sin(a))], fill=CREAM, width=6)
    if uyari and (t * 1.6) % 1 < .55: rr(d, [470, 1340, 610, 1380], 8, fill=RED, w=4)
def ikili(t, d, img, kap={}, yar={}):
    d, p = kokpit(img, t); fig(d, 270, 1430, 1.85, **{**dict(yon=1, t=t, elA=(400, 1190)), **KP, **kap}); fig(d, 810, 1430, 1.85, **{**dict(yon=-1, t=t + 1, elA=(680, 1190), kasA=-1), **YP, **yar}); [kulaklik(d, x, y) for x, y in ()]; panel(d, t); return d
def kulaklik(d, x, y): pass
def scene_kokpit(t, d, img): ikili(t, d, img, kap=dict(kafa=(14 * gec(t, T[13], .4), 0), agiz=-1 if t > C[13][1] else 0)); balon(img, 120, 185, 800, 350, CREAM, ['"Acil durumdayız" de.'], gec(t, C[13][1] - .1, .3), size=88)
def yar_yakin(t, d, img, **k):
    kutu(d, (62, 66, 84)); lamba(img, 420, 800, 560, .3); d = ImageDraw.Draw(img); mk = (640, 960); fig(d, 400, 1840, 2.75, yon=1, t=t, elA=(mk[0] - 20, mk[1] + 90), **{**YP, **k}); rr(d, [mk[0] - 62, mk[1] - 74, mk[0] + 52, mk[1] + 78], 26, fill=(40, 42, 54), w=9); [d.line([(mk[0] - 40, mk[1] - 44 + 22 * j), (mk[0] + 30, mk[1] - 44 + 22 * j)], fill=(130, 134, 150), width=6) for j in range(4)]
    d.line([(mk[0] - 5, mk[1] + 78), (mk[0] + 60, mk[1] + 200), (mk[0] + 10, mk[1] + 300), (mk[0] + 90, 1390)], fill=INK, width=12, joint='curve'); return d
def scene_telsiz(t, d, img): yar_yakin(t, d, img, agiz=0); balon(img, 430, 190, 1040, 470, CREAM, ['Yakıtımız', 'bitiyor.'], gec(t, C[14][1] - .1, .3), size=112)
def scene_acil(t, d, img):
    yar_yakin(t, d, img, agiz=-.0, goz='asagi'); balon(img, 430, 190, 1040, 470, CREAM, ['Yakıtımız', 'bitiyor.'], 1, size=112); d = ImageDraw.Draw(img); x0, y0, x1, y1 = 560, 510, 1000, 670; a = gec(t, T[15] - .1, .2)
    if a > 0:
        n = 44
        for k in range(n):
            if k % 2: continue
            L = 2 * (x1 - x0) + 2 * (y1 - y0); f = lambda s: (x0 + s, y0) if s < x1 - x0 else (x1, y0 + s - (x1 - x0)) if s < x1 - x0 + y1 - y0 else (x1 - (s - (x1 - x0) - (y1 - y0)), y1) if s < 2 * (x1 - x0) + y1 - y0 else (x0, y1 - (s - 2 * (x1 - x0) - (y1 - y0))); d.line([f(L * k / n), f(L * (k + 1) / n - .01)], fill=RED, width=9)
        yaz(d, (780, 592), 'acil', 130, col=(214, 90, 78), a=1 - ease(seg(t, C[15][0] + .5, E[15] + .5))) if t < E[15] + .45 else None
def scene_soyledin(t, d, img): ikili(t, d, img, kap=dict(kafa=(14, 0), agiz=-1)); balon(img, 120, 185, 620, 350, CREAM, ['Söyledin mi?'], gec(t, T[16] - .05, .25), size=104)
def scene_soyledim(t, d, img): ikili(t, d, img, kap=dict(kafa=(14, 0)), yar=dict(kafa=(8 * math.sin(t * 5) * 0, 6))); balon(img, 560, 185, 980, 350, CREAM, ['Söyledim.'], gec(t, T[17] - .05, .25), size=108)
def ekran_radar(img, d, t, nokta=1., a0=None):
    kutu(d, (22, 28, 38)); glow(img, (540, 770), 640, (70, 190, 130), .4); d = ImageDraw.Draw(img); d.ellipse([110, 340, 970, 1200], fill=(18, 52, 44), outline=INK, width=16); [d.ellipse([540 - r, 770 - r, 540 + r, 770 + r], outline=(50, 120, 92), width=5) for r in (140, 280, 415)]; d.line([(120, 770), (960, 770)], fill=(50, 120, 92), width=4); d.line([(540, 350), (540, 1190)], fill=(50, 120, 92), width=4)
    b = t * 1.7
    for k in range(14): c = b - .035 * k; d.line([(540, 770), (540 + 415 * math.cos(c), 770 + 415 * math.sin(c))], fill=mix((96, 230, 160), .8 * (1 - k / 14), base=(18, 52, 44)), width=9)
    for x, y in ((330, 560), (420, 980), (790, 900)): d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(110, 210, 160))
    if nokta > .02: x, y = 700, 600; c = mix((255, 226, 140), nokta, base=(18, 52, 44)); d.ellipse([x - 17, y - 17, x + 17, y + 17], fill=c); d.ellipse([x - 40, y - 40, x + 40, y + 40], outline=c, width=6); yaz(d, (x + 60, y - 6), '052', 62, col=c, anchor='lm')
    return d
def scene_kule(t, d, img):
    d = ekran_radar(img, d, t); fig(d, 250, 1720, 1.9, yon=1, t=t, elbise=(150, 160, 176), kisa=True, sac='kisa', arka=False, agiz=0); X, Y = 250 + 12, 1720 - 384 * 1.9; d.arc([X - 118, Y - 122, X + 118, Y + 114], 185, 355, fill=INK, width=18); rr(d, [X - 128, Y - 34, X - 84, Y + 40], 16, fill=(60, 64, 80), w=6); d.line([(X - 100, Y + 40), (X - 40, Y + 82), (X + 20, Y + 80)], fill=INK, width=8, joint='curve')
    balon(img, 330, 185, 1040, 380, CREAM, ['Yakıtınız yeter mi?'], gec(t, C[18][1] - .1, .3), size=100)
def scene_herhalde(t, d, img): yar_yakin(t, d, img, agiz=.4); balon(img, 400, 185, 1050, 540, CREAM, ['Herhalde.', 'Çok teşekkür', 'ederim.'], gec(t, T[19] - .05, .3), size=108)
def scene_radar(t, d, img):
    k = OLAY['sus']; n = 1 - ease(seg(t, k, k + .7)); n *= 1 if t < C[20][1] or (t * 5) % 1 < .6 else .5; ekran_radar(img, d, t, n)
def scene_isiklar(t, d, img):
    kutu(d, (18, 20, 34)); r = np.random.default_rng(12); k = 0
    for j in range(8):
        for i in range(10):
            if k >= 73: break
            x, y = 135 + 90 * i + r.normal(0, 9), 330 + 120 * j + r.normal(0, 9); a = gec(t, T[21] - .1 + .010 * k, .5) * (.86 + .14 * math.sin(t * 2.4 + k * 1.7)); glow(img, (x, y), 52, (255, 206, 120), .75 * a); k += 1
            dd = ImageDraw.Draw(img); c = mix((255, 236, 180), a, base=(18, 20, 34)); dd.ellipse([x - 7, y - 11, x + 7, y + 9], fill=c)
# ---------- bugün ----------
def scene_anket(t, d, img):
    kutu(d, (240, 228, 204)); yaz(d, (540, 250), "Türkiye'de 800 kişi", 120, a=gec(t, C[22][1] - .1, .3)); n = int(800 * ease(seg(t, T[22], C[22][1] + 1.4)))
    for k in range(n): j, i = divmod(k, 32); x, y = 90 + 29 * i, 380 + 36 * j; d.ellipse([x - 5, y - 9, x + 5, y + 1], fill=(120, 108, 96)); d.pieslice([x - 9, y + 1, x + 9, y + 25], 180, 360, fill=(120, 108, 96))
    yaz(d, (540, 1345), 'Üsküdar Üniversitesi ve Method Research · Aralık 2026', 42, col=(120, 108, 96))
def scene_on(t, d, img):
    kutu(d, (240, 228, 204)); q = [gec(t, C[23][0] + .1 + .16 * k, .3) for k in range(4)]; e = gec(t, C[23][2] - .2, .5); sec = {1: 0, 3: 1, 5: 2, 9: 3}
    for k in range(10):
        j, i = divmod(k, 5); x, y = 150 + 195 * i, 790 + 480 * j; v = q[sec[k]] if k in sec else 0; el = (x + 74, y - 215) if v > .3 else None
        if v and e: glow(img, (x + 74, y - 280), 130, (110, 160, 240), .7 * e); d = ImageDraw.Draw(img)
        fig(d, x, y - 14 * math.sin(math.pi * v), 1.0, yon=1, t=t + k, elbise=mix(BLUE, v, base=(196, 190, 178)), kisa=True, sac='kisa' if k % 3 else 'topuz', elA=el, goz='asagi' if v > .3 else 'nokta', kafa=(6 * v, 6 * v))
        if v > .3: telefoncuk(d, x + 78, y - 236, .95, .1)
    yaz(d, (540, 235), "10 kişiden 4'ü", 130, a=gec(t, T[23], .4)); yaz(d, (540, 1345), 'çevrim içi anket · bazı sorunlarını yapay zekâya daha kolay anlatanlar', 40, col=(120, 108, 96))
def scene_soner(t, d, img):
    k = OLAY['isik']
    if t < k: d, p = merdiven(img); tutus(d, t, yorgun=.5)
    else: d, p = merdiven(img, .3); tutus(d, t, k=.5, yorgun=.5, bak=(-6, -8), goz='yukari')
def scene_karanlik(t, d, img):
    d, p = merdiven(img, .3); y = 1 if t < C[25][1] else 2.1; (_, _, b), q = tutus(d, t, k=.5, yorgun=y, bak=(10, 6) if t > C[25][2] - .2 else None, goz='kapali' if t > C[25][2] - .1 else 'asagi'); u = seg(t, bas_ad('karanlik'), E[25]); yakin(img, 450, 680, 1.35 + .35 * u)
def scene_kapi(t, d, img):
    d, p = merdiven(img, .3); q = ease(seg(t, OLAY['kapi1'], OLAY['kapi1'] + .5)) * (1 - ease(seg(t, OLAY['kapi2'], OLAY['kapi2'] + .35))); b = t > OLAY['kapi1'] + .3
    if q > 0:
        lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); ImageDraw.Draw(lay).polygon([(1080, 470), (1080, 700), (1080 - 560 * q, 1000), (1080 - 700 * q, 560)], fill=(255, 226, 150, int(88 * q))); img.alpha_composite(lay); glow(img, (1040, 560), 300, (255, 230, 160), .8 * q); d = ImageDraw.Draw(img); d.rectangle([1080 - 60 * q, 440, 1080, 700], fill=(255, 238, 190), outline=INK, width=7)
    tutus(d, t, k=.5 + .12 * q, yorgun=1, bak=(-8, -12) if b else None, goz='yukari' if b else 'asagi', agiz=0 if q > .3 else -1)
scene_inmiyor = scene_kapi
def scene_bilmiyor(t, d, img):
    d = apartman(img, d, t, karanlik=True, alacak=False); x, y = 526, 838; d.rectangle([x + 16, y - 46, x + 44, y + 6], fill=tint(DOLAP, .8), outline=INK, width=4); d.ellipse([x - 10, y - 24, x + 8, y - 6], fill=TEN, outline=INK, width=3); d.line([(x, y - 6), (x + 2, y + 18)], fill=CREAM, width=6); d.line([(x, y + 2), (x + 16, y - 8)], fill=CREAM, width=5); a = gec(t, C[28][1] - .1, .4)
    if a: d.ellipse([x - 62, y - 84, x + 88, y + 66], outline=mix(GOLD, a, base=(92, 90, 116)), width=9)
def scene_cikar(t, d, img):
    if t < C[29][2] - .15:
        d, p = merdiven(img, .3); q = ease(seg(t, C[29][1] - .3, C[29][1] + .6)); tr = 2.4 * math.sin(t * 31); qq = dolap(d, 566, 970, -.16 + .001 * tr, k=.5); el = (lerp(290, 250, q), lerp(1010, 800, q)); glow(img, (el[0], el[1] - 20), 240, EKRAN, .75 * q); d = ImageDraw.Draw(img); fig(d, 326 + tr, 1150, 1.4, yon=1, t=t, egim=66, kafa=(30 - 34 * q, 4 + 8 * q), goz='asagi', agiz=-1, elA=qq(-4, 190), elB=el, kasB=-1, **A_); telefoncuk(d, el[0], el[1] - 24, 1.25, -.15, q > .3) if q > .1 else None; yakin(img, 400, 760, 1.4)
    else:
        d = ekran(img, d, t, mod='liste', gece=True); k = OLAY['bas']; u = ease(seg(t, k - .4, k)); ciz_el(d, (lerp(330, 500, u), lerp(900, 560, u)), (lerp(20, 190, u), 1420), 84)
def scene_efendim(t, d, img): d, p = ev(img); murat(d, t, agiz=0); balon(img, 160, 190, 640, 380, CREAM, ['Efendim?'], gec(t, T[30] - .05, .25), size=124)
def tel_gece(t, d, img, z=1.5, **k):
    d, p = merdiven(img, .3); glow(img, (400, 630), 260, EKRAN, .8); d = ImageDraw.Draw(img); r = tutus(d, t, k=.55, tel=True, yorgun=.8, **k); return yakin(img, 430, 700, z)
def scene_susar(t, d, img):
    tel_gece(t, d, img, 1.5, agiz=0, goz='asagi'); a = gec(t, C[31][0], .3); balon(img, 560, 200, 900, 360, CREAM, [''], a); d = ImageDraw.Draw(img)
    if a > .9: [d.ellipse([650 + 80 * i - 14, 266, 650 + 80 * i + 14, 294], fill=INK) for i in range(3) if (t * 1.4) % 1.3 > .3 * i]
def scene_nerede(t, d, img): d, p = ev(img); murat(d, t, otur=False, agiz=-1); balon(img, 90, 190, 760, 390, CREAM, ['Neredesin sen?'], gec(t, T[32] - .05, .25), size=116)
def scene_arasinda(t, d, img):
    d, p = merdiven(img, .3); glow(img, (400, 630), 260, EKRAN, .8); d = ImageDraw.Draw(img); tutus(d, t, k=.55, tel=True, yorgun=.8, goz='asagi')
    for (x, y), c in (((95, 961), C[33][0]), ((987, 391), C[33][1])): a = gec(t, c - .05, .3); d.ellipse([x - 90, y - 90, x + 90, y + 90], outline=GOLD, width=max(1, int(13 * a))) if a > 0 else None
def scene_guler(t, d, img): d, p = ev(img); h = 7 * abs(math.sin(t * 8)); murat(d, .5, otur=False, agiz=1.6, goz='kapali', kafa=(0, -h)); [yaz(d, (x, y - 10 * math.sin(t * 6 + x)), 'ha ha', 110, col=RED) for x, y in ((180, 440), (800, 330))]
def scene_gulmez(t, d, img): tel_gece(t, d, img, 1.6, agiz=0, goz='nokta')
def scene_gelsene(t, d, img):
    k = OLAY['yanar']
    if t < k: tel_gece(t, d, img, 1.6 - .1 * seg(t, T[35], k), agiz=0, goz='asagi' if t < T[35] + .1 else 'nokta'); balon(img, 560, 200, 1010, 400, CREAM, ['Gelsene.'], gec(t, T[35] - .05, .3) * (1 - ease(seg(t, k - .6, k - .2))), size=128)
    else: d, p = merdiven(img); tutus(d, t, yorgun=.4, bak=(-34, 6), goz='asagi', agiz=.4)        # aşağıda biri ışığa bastı
# ---------- kapak + kanca ----------
# karanlık merdivende buzdolabını tutan adam, tek ışık telefon; kanca en üstte
KAPAK_YAZI, KAPAK_ALT = 'İSTEMEK', 'Kafka Çay Evi Notları · İki Kat Arası'
KANCA = ['En son kimden', 'yardım', 'istedin?']
KAPAK_SON = T[0] - .22
_KAPAK = {}
def kapak_img(tit=0):
    if tit in _KAPAK: return _KAPAK[tit]
    tuval = Image.new('RGBA', (W, H), (26, 32, 54, 255)); d, p = merdiven(tuval, .3, 'kapak'); glow(tuval, (400, 630), 300, EKRAN, .95 + .05 * tit); d = ImageDraw.Draw(tuval); tutus(d, .5 + .02 * tit, k=.6, tel=True, agiz=0, goz='asagi')
    img = Image.new('RGBA', (W, H), (26, 32, 54, 255)); k = tuval.crop((0, 440, 960, 1390)); img.paste(k, (54, 600)); d = ImageDraw.Draw(img)
    sis = Image.new('L', (1, 170)); sis.putdata([255 - int(255 * i / 170) for i in range(170)]); img.paste((26, 32, 54, 255), (0, 600), sis.resize((W, 170)))
    d = ImageDraw.Draw(img); d.rectangle([0, 1420, W, H], fill=(26, 32, 54)); d.rectangle([0, 0, 52, H], fill=(18, 22, 40)); d.line([(54, 0), (54, H)], fill=(60, 74, 108), width=4)
    for i, s in enumerate(KANCA): w = d.textlength(s, font=FKK); d.text((532 - w / 2, 216 + i * 122), s, font=FKK, fill=GOLD if i == 2 else CREAM)
    d.rectangle([1010, 0, 1028, H], fill=(181, 72, 60)); d.rectangle([1028, 0, W, H], fill=(26, 32, 54))
    pen = Pen(d, 6); pen.poly([(170, 1400), (900, 1392), (904, 1640), (166, 1646)], fill=(246, 240, 226), w=7); yaz(d, (535, 1488), KAPAK_YAZI, 150); pen.line([(300, 1568), (770, 1566)], 4, mix(INK, .5)); yaz(d, (535, 1604), KAPAK_ALT, 42, col=(90, 80, 70))
    _KAPAK[tit] = img; return img
def kapak_t(t): return kapak_img(0 if t < .12 or t > KAPAK_SON + 1 else (-1, 1)[int(t * FPS / 4) % 2])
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
    global PAPERS, FT, FK, FKB, FKK
    PAPERS = [paper(s) for s in (1, 2, 3)]
    FT = ImageFont.truetype(os.path.join(HERE, 'fonts/Nunito.ttf'), 62); FT.set_variation_by_axes([800])
    FKB = ImageFont.truetype(os.path.join(HERE, 'fonts/Nunito.ttf'), 118); FKB.set_variation_by_axes([900])
    FKK = ImageFont.truetype(os.path.join(HERE, 'fonts/Nunito.ttf'), 106); FKK.set_variation_by_axes([900])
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
