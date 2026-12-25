# İkinci Sayfa arka planı (1080x1920, 24 fps): kağıt + yer çizgisi + altyazı. Ressam klasik render.py'nin genel hâli.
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
# ---------------- İkinci Sayfa: sahneler ----------------
# Bütün figürler burada çizilir. Giriş (g0-3) sert kesme; "bir ses geliyor" deyince müzik durur, motorun tıkırtısı kalır, sonra normal tempo.
# Eşlenen kareler: satıcı ↔ alay eden dost, torpido ↔ torpido, radyo ↔ radyo.
NIGHT = (30, 38, 66); DARK = (24, 27, 42); GOLD = (250, 214, 120); CREAM = (250, 246, 236); GREEN = (74, 160, 96); TEN = (246, 238, 224)
MONT = (222, 156, 46); MONTK = (176, 116, 30); SAC = (60, 42, 36); TAHTA = (150, 104, 74); TAS = (226, 214, 192); BEYAZ = (248, 248, 246)
ADAM = (74, 104, 142); KADIN = (178, 72, 74); TOGA = (246, 240, 226); MOR = (134, 62, 104); KIZIL = (120, 62, 44); ASFALT = (120, 118, 122)
A_ = dict(elbise=ADAM, kisa=True, sac='kisa'); K_ = dict(elbise=KADIN, sac='uzun'); S_ = dict(elbise=TOGA, uzun=True, serit=MOR, sac='defne'); CAL = dict(elbise=(214, 176, 120), uzun=True, sac='roma'); DOST = dict(elbise=TOGA, uzun=True, serit=(96, 112, 84), sac='kisa', sakal=True)
SC = [('pazar', 0), ('don', T[1] - .08), ('kaput', T[2] - .08), ('ses', T[3] - .08),
      ('rapor', T[4] - .5), ('durak', T[5] - .2), ('satici', T[6] - .2), ('gulen', T[7] - .2), ('torpido', T[8] - .2),
      ('roma', T[9] - .3), ('ruya', T[10] - .2), ('yalvar', T[11] - .2), ('dinle', T[12] - .2), ('dost', T[13] - .2), ('alay', T[14] - .2), ('gider', T[15] - .2),
      ('not', T[16] - .2), ('solel', T[17] - .2), ('hancer', T[18] - .2), ('on', T[19] - .3),
      ('yol', T[20] - .3), ('ic', T[21] - .2), ('radyo', T[22] - .2), ('cam', T[23] - .2), ('dur', T[24] - .3), ('bul', T[25] - .2), ('satir', T[26] - .2), ('sus', T[27] - .2),
      ('calan', T[28] - .2), ('kapat', T[29] - .2), ('sor', T[30] - .2)]
def olaylar():
    O = {'kapak': [T[0] - .22, T[0] - .10], 'kes': E[3] + .05, 'torpido': C[8][1] + .55, 'radyo1': C[22][0] + .3, 'radyo2': C[22][1] + .1, 'dur': C[24][1] + .3, 'kapat': C[29][1] + .1}
    O['sahne'] = {n: s for n, s in SC}; return O
OLAY = olaylar(); GIRIS = T[4] - .6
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
        elif sac in ('kisa', 'defne', 'kasket', 'uzun', 'roma'):
            d.pieslice([bas[0] - r - 2, bas[1] - r - 4 * s, bas[0] + r + 2, bas[1] + r * .7], 180, 360, fill=SB); d.ellipse([bas[0] - r * .88, bas[1] - r * (.62 if sac in ('kisa', 'defne') else .5), bas[0] + r * .88, bas[1] + r * .5], fill=TEN)
            if sac == 'roma': d.ellipse([bas[0] - yon * r * 1.1 - 26 * s, bas[1] - 34 * s, bas[0] - yon * r * 1.1 + 26 * s, bas[1] + 18 * s], fill=SB); d.arc([bas[0] - r * .98, bas[1] - r * .98, bas[0] + r * .98, bas[1] + r * .8], 200, 340, fill=GOLD, width=int(9 * s))
            if sac == 'defne':
                for k in range(8):
                    a0 = math.radians(192 + 156 * k / 7); X0, Y0 = bas[0] + r * .98 * math.cos(a0), bas[1] + r * .98 * math.sin(a0); d.ellipse([X0 - 13 * s, Y0 - 9 * s, X0 + 13 * s, Y0 + 9 * s], fill=(106, 146, 82), outline=INK, width=max(2, int(3 * s)))
            if sac == 'kasket': d.pieslice([bas[0] - r - 5 * s, bas[1] - r - 14 * s, bas[0] + r + 5 * s, bas[1] + r * .55], 180, 360, fill=(110, 100, 92), outline=INK, width=dw); d.rounded_rectangle([bas[0] - (r * .2 if yon > 0 else r * 1.5), bas[1] - r * .36, bas[0] + (r * 1.5 if yon > 0 else r * .2), bas[1] - r * .14], int(6 * s), fill=(90, 82, 76), outline=INK, width=dw)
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
def araba(d, x, y, s, yon=1, c=BEYAZ, kaput=False, isik=False, donus=0., cam=(150, 180, 196), kafalar=False):
    """yandan araba; (x,y) tekerlek dibi ortası"""
    q = lambda a, b: (x + yon * a * s, y + b * s); w = int(max(4, 8 * s)); P = lambda pts, f, w=w: d.polygon([q(*p) for p in pts], fill=f, outline=INK, width=w)
    def yuv(a, b, r, f, w=w): X, Y = q(a, b); d.ellipse([X - r * s, Y - r * s, X + r * s, Y + r * s], fill=f, outline=INK, width=w)
    P([(-430, -62), (-446, -190), (-400, -244), (-270, -262), (-170, -392), (130, -396), (232, -266), (404, -236), (448, -170), (446, -62)], c)
    P([(-236, -260), (-156, -368), (-22, -372), (-22, -260)], cam, max(3, w - 2)); P([(4, -260), (4, -372), (116, -374), (198, -260)], cam, max(3, w - 2))
    if kafalar:
        for a, sc in ((70, SAC), (-60, SAC)): X, Y = q(a, -292); r = 27 * s; d.ellipse([X - r, Y - r, X + r, Y + r], fill=TEN, outline=INK, width=max(3, w - 3)); d.pieslice([X - r, Y - r, X + r, Y + r], 180, 360, fill=sc)
    d.line([q(-9, -262), q(-9, -80)], fill=INK, width=max(2, w - 4)); d.line([q(-436, -150), q(446, -150)], fill=tint(c, .8), width=max(2, w - 4)); d.line([q(-70, -222), q(-34, -222)], fill=INK, width=w); d.line([q(130, -222), q(166, -222)], fill=INK, width=w)
    if kaput: P([(238, -262), (404, -234), (400, -190), (250, -200)], (62, 64, 72)); P([(232, -266), (250, -272), (352, -440), (330, -446)], c)
    P([(412, -226), (446, -176), (400, -186)], GOLD if isik else (236, 232, 210), max(3, w - 3)); P([(-440, -196), (-408, -204), (-410, -160), (-442, -158)], RED, max(3, w - 3))
    for a in (-272, 272):
        yuv(a, -62, 84, (52, 52, 58)); yuv(a, -62, 44, (206, 206, 210), max(3, w - 3)); X, Y = q(a, -62)
        for k in range(4): b = donus + k * math.pi / 4; d.line([(X - 40 * s * math.cos(b), Y - 40 * s * math.sin(b)), (X + 40 * s * math.cos(b), Y + 40 * s * math.sin(b))], fill=(120, 120, 126), width=max(2, w - 5))
def bayrak(d, y, t):
    d.line([(W * k / 12, y + 46 * math.sin(math.pi * ((k / 4) % 1))) for k in range(13)], fill=INK, width=5)
    for k in range(18): x = 30 + k * 60; Y = y + 46 * math.sin(math.pi * ((x / 360) % 1)); sw = 6 * math.sin(t * 3 + k); d.polygon([(x - 20, Y), (x + 20, Y), (x + sw, Y + 50)], fill=[RED, YELLOW, BLUE][k % 3], outline=INK, width=4)
def meydan(img, ad='meydan', arka=True):
    def ciz(l, d, p):
        kutu(d, (190, 214, 224)); d.rectangle([0, 760, W, 1390], fill=(196, 190, 182)); d.line([(0, 760), (W, 760)], fill=INK, width=6)
        for x, h in ((90, 180), (250, 260), (430, 150), (760, 230), (960, 170)): d.rectangle([x - 80, 760 - h, x + 80, 760], fill=(214, 200, 184), outline=INK, width=5); [d.rectangle([x - 50 + 60 * i, 790 - h + 60 * j, x - 20 + 60 * i, 825 - h + 60 * j], fill=(160, 178, 190)) for i in range(2) for j in range(int(h / 60) - 1)]
        if arka:
            for x, c in ((120, RED), (470, (90, 130, 110)), (830, BLUE)): araba(d, x, 860, .42, 1, c)
    return sabit(ad, img, ciz)
def kagit(d, x, y, s, no='2', aci=0., cizili=0.):
    ca, sa = math.cos(aci), math.sin(aci); q = lambda a, b: (x + s * (a * ca - b * sa), y + s * (a * sa + b * ca)); d.polygon([q(-80, -110), q(80, -110), q(80, 110), q(-80, 110)], fill=CREAM, outline=INK, width=int(max(4, 6 * s)))
    d.line([q(-50, -78), q(20, -78)], fill=BLUE, width=int(max(4, 10 * s)))
    for k in range(6): d.line([q(-56, -44 + 24 * k), q(56 - 22 * (k % 3), -44 + 24 * k)], fill=(150, 150, 160), width=int(max(3, 5 * s)))
def katli(d, x, y, s, aci=0.):
    ca, sa = math.cos(aci), math.sin(aci); q = lambda a, b: (x + s * (a * ca - b * sa), y + s * (a * sa + b * ca))
    d.polygon([q(-150, -46), q(150, -46), q(150, 52), q(-150, 52)], fill=(226, 220, 204), outline=INK, width=int(max(4, 8 * s))); d.polygon([q(-150, -60), q(150, -60), q(144, 34), q(-144, 34)], fill=CREAM, outline=INK, width=int(max(4, 8 * s)))
    for k in range(3): d.line([q(-110, -34 + 22 * k), q(90 - 40 * k, -34 + 22 * k)], fill=(160, 160, 168), width=int(max(3, 6 * s)))
def ciz_el(d, uc, dirsek, w=46):
    cizgi(d, [dirsek, uc], w); cizgi(d, [dirsek, uc], w * .62, TEN); r = w * .72; d.ellipse([uc[0] - r, uc[1] - r, uc[0] + r, uc[1] + r], fill=TEN, outline=INK, width=9)
def tikirti(d, x, y, t, r=60, c=INK, n=2):
    u = (t * 2.4) % 1
    for k in range(n):
        for s0 in (0, math.pi): R_ = r + 46 * k + 26 * u; pts = [(x + R_ * math.cos(s0 + a), y + R_ * math.sin(s0 + a)) for a in np.linspace(-.6, .6, 8)]; d.line(pts, fill=c, width=max(3, int(11 * (1 - u * .6))), joint='curve')
# ---------- oto pazarı ----------
def scene_pazar(t, d, img):
    d, p = meydan(img, 'pazar', True); bayrak(d, 230, t)
    a = gec(t, C[0][1] - .1, .2); rr(d, [250, 330, 830, 500], 20, fill=RED, w=8); yaz(d, (540, 412), 'OTO PAZARI', 108, col=CREAM)
    for x, y, c, s in ((170, 1080, (90, 130, 110), .62), (840, 1100, YELLOW, .62), (520, 1350, BEYAZ, .98)): araba(d, x, y, s, 1, c)
    d.polygon([(420, 1010), (560, 1000), (566, 1070), (424, 1078)], fill=CREAM, outline=INK, width=6); yaz(d, (493, 1038), 'SATILIK', 38, col=RED)
def scene_don(t, d, img):
    d, p = meydan(img); u = seg(t, T[1] - .1, E[1] + .3); a = math.pi * .5 + 2 * math.pi * (.85 * u - .3); X, Y = 540 + 470 * math.cos(a), 1190 + 150 * math.sin(a)
    for k in range(36): b = 2 * math.pi * k / 36; d.ellipse([540 + 470 * math.cos(b) - 7, 1190 + 150 * math.sin(b) - 5, 540 + 470 * math.cos(b) + 7, 1190 + 150 * math.sin(b) + 5], fill=(140, 132, 124))
    on = math.sin(a) > 0; f = lambda: fig(d, X, Y + (0 if on else 10) - 9 * abs(math.sin(t * 9)), 1.12 if on else .95, yon=1 if math.sin(a) < 0 else -1, t=t, goz='asagi', **A_)
    if not on: f()
    araba(d, 540, 1270, .86)
    if on: f()
    n = 3 if t > C[1][1] - .05 else 2; yaz(d, (540, 300), f'{n}. tur', 150, a=gec(t, T[1], .2))
def scene_kaput(t, d, img):
    d, p = meydan(img); araba(d, 190, 1330, 1.18, 1, kaput=True); k = gec(t, T[2], .5); fig(d, 925, 1360, 1.55, yon=-1, t=t, goz='kapali' if t > C[2][1] else 'asagi', egim=-60 * k, kafa=(-26 * k, 26 * k), elA=(690, 1070), elB=(730, 1110), kasA=-1, kasB=-1, **K_)
    if t > C[2][1] - .1: tikirti(d, 585, 1040, t, 40, RED)
def scene_ses(t, d, img):
    kutu(d, (44, 44, 54)); v = 6 * (1 if (t * 4.8) % 2 < 1 else -1) if (t * 2.4) % 1 < .3 else 0; glow(img, (540, 800), 560, (255, 200, 120), .45); d = ImageDraw.Draw(img)
    rr(d, [270 + v, 560, 810 + v, 1080], 34, fill=(126, 130, 138), w=12); rr(d, [310 + v, 460, 770 + v, 580], 24, fill=(176, 70, 58), w=11)
    for k in range(4): X = 370 + 113 * k + v; d.rectangle([X - 26, 400, X + 26, 470], fill=(206, 206, 210), outline=INK, width=8); d.line([(X, 400), (X + 40, 300), (X + 130, 260)], fill=INK, width=12, joint='curve')
    for X, Y, r in ((400, 860, 92), (650, 800, 66), (640, 970, 58)): d.ellipse([X - r + v, Y - r, X + r + v, Y + r], fill=(88, 92, 100), outline=INK, width=10); a = t * 5; d.line([(X + v, Y), (X + v + r * .8 * math.cos(a), Y + r * .8 * math.sin(a))], fill=(206, 206, 210), width=9)
    tikirti(d, 540, 790, t, 350, GOLD); q = gec(t, C[3][1] - .05, .15)
    if q > 0:
        for x, y, z in ((150, 420, 0), (900, 520, .5), (170, 1180, .25)): yaz(d, (x, y), 'tık', int(110 + 24 * abs(math.sin((t + z) * 7.5))), col=GOLD, a=1)
def scene_rapor(t, d, img):
    d, p = meydan(img); araba(d, 540, 1180, .8); q = ease(seg(t, C[4][1] - .2, C[4][1] + .7)); e = (lerp(400, 560, q), lerp(1010, 930, q))
    fig(d, 270, 1360, 1.55, yon=1, t=t, elA=e, **K_); fig(d, 830, 1360, 1.6, yon=-1, t=t, goz='asagi' if q > .6 else 'nokta', elA=(620, 960) if q > .7 else None, kasA=-1, **A_); kagit(d, e[0] + 36, e[1] - 60, .95, aci=.08)
    balon(img, 110, 200, 700, 400, CREAM, ['"İkinci sayfaya bak."'], gec(t, C[4][2] - .1, .3), size=78)
def scene_durak(t, d, img):
    kutu(d, (190, 206, 210)); lamba(img, 400, 760, 560, .35); d = ImageDraw.Draw(img); fig(d, 400, 1840, 2.75, yon=1, t=t, goz='asagi', kafa=(4, 8), elA=(640, 1240), elB=(560, 1270), kasB=-1, **A_); kagit(d, 640, 1200, 1.7, aci=.06)
    q = gec(t, C[5][1] - .2, .5)
    def b(ld, p2, l): dusunce(p2, 800, 400, 240, 160, 610, 690); araba(ld, 790, 465, .40); cizgi(ld, [(650, 300), (950, 500)], 18, RED)
    katman(img, b, q)
def yakin_gulen(img, d, t, bg, kw, yazi, kon, x=360):
    """satıcı ile Decimus'un ortak karesi: aynı yer, aynı gülüş, aynı balon"""
    kutu(d, bg); lamba(img, x, 820, 520, .35); d = ImageDraw.Draw(img); h = 12 * abs(math.sin(t * 8)); fig(d, x, 1760 - h, 2.5, yon=1, t=.5, agiz=1.6, goz='kapali', kafa=(0, -4), elA=(x + 330, 1120 - h), **kw)
    return d
def scene_satici(t, d, img):
    d = yakin_gulen(img, d, t, (222, 200, 168), dict(elbise=(96, 128, 96), kisa=True, sac='kasket', biyik=True), None, 0); q = gec(t, C[6][1] - .1, .3); balon(img, 470, 210, 1040, 560, CREAM, ['Abi, kararı', 'yenge mi', 'veriyor?'], q, size=100)
def scene_gulen(t, d, img):
    d, p = meydan(img); araba(d, 760, 1130, .62, 1, (90, 130, 110))
    for i, (x, c, sc) in enumerate(((330, (150, 110, 70), 'kisa'), (740, (110, 104, 130), 'kasket'))): h = 14 * abs(math.sin(t * 8 + i)); g = t > C[7][1] - .25 or i == 0; fig(d, x, 1370 - h, 1.75, yon=1 if i == 0 else -1, t=.5, agiz=1.6 if g else 0, goz='kapali' if g else 'nokta', elA=(x + (120 if i == 0 else -120), 1000 - h), elbise=c, kisa=True, sac=sc, biyik=i == 0, kasA=1 if i == 0 else -1)
    for k, (x, y) in enumerate(((160, 420), (540, 330), (910, 440))): yaz(d, (x, y - 10 * math.sin(t * 6 + k)), 'ha ha', 110, a=gec(t, C[7][1] - .2 + .12 * k, .25), col=RED)
def torpido(img, d, acik, gece=False, rapor=None):
    """ön konsol; acik 0-1: kapak"""
    k = .55 if gece else 1.; kutu(d, tint((112, 104, 102), k)); d.rectangle([0, 150, W, 470], fill=tint((190, 214, 224), .3 if gece else 1)); d.polygon([(0, 440), (W, 400), (W, 560), (0, 600)], fill=tint((78, 74, 78), k), outline=INK, width=9)
    rr(d, [180, 640, 900, 1010], 30, fill=(34, 32, 38), w=10)
    if gece and acik > .3: glow(img, (540, 820), 400, (255, 226, 160), .7 * acik); d = ImageDraw.Draw(img); rr(d, [180, 640, 900, 1010], 30, w=10)
    if rapor: katli(d, *rapor)
    if acik < .04: rr(d, [180, 640, 900, 1010], 30, fill=tint((136, 126, 122), k), w=10); rr(d, [480, 690, 600, 730], 14, fill=(60, 58, 62), w=6)
    else: h = 300 * acik; d.polygon([(180, 1000), (900, 1000), (900 + 50 * acik, 1000 + h), (180 - 50 * acik, 1000 + h)], fill=tint((136, 126, 122), k), outline=INK, width=10); rr(d, [480, 1000 + h * .72, 600, 1000 + h * .86], 10, fill=(60, 58, 62), w=5)
    return d
def scene_torpido(t, d, img):
    kat = C[8][1] - .25; q = ease(seg(t, kat + .1, kat + .8)); kap = OLAY['torpido']; ac = 1 - ease(seg(t, kap + .1, kap + .35))
    if t < kat:
        kutu(d, (190, 206, 210)); u = ease(seg(t, C[8][0] + .3, kat)); y = 780; h = lerp(330, 0, u)
        d.polygon([(280, y - 330 + 0), (800, y - 330), (800, y), (280, y)], fill=CREAM, outline=INK, width=10) if u < .5 else None
        for k in range(5): d.line([(340, y - 270 + 50 * k), (740 - 60 * (k % 3), y - 270 + 50 * k)], fill=(150, 150, 160), width=8) if u < .5 else None
        d.polygon([(280, y), (800, y), (800, y + 330), (280, y + 330)], fill=CREAM, outline=INK, width=10); [d.line([(340, y + 60 + 50 * k), (740 - 60 * (k % 2), y + 60 + 50 * k)], fill=(150, 150, 160), width=8) for k in range(5)]
        if u >= .02: yy = y - 330 * math.cos(u * math.pi); d.polygon([(280, y), (800, y), (800 + 40 * math.sin(u * math.pi), yy), (280 - 40 * math.sin(u * math.pi), yy)], fill=(232, 226, 210), outline=INK, width=10)
        for s in (-1, 1): ciz_el(d, (540 + 280 * s, y + 200 - 130 * u), (540 + 560 * s, y + 560))
    else:
        x, y = lerp(860, 540, q), lerp(1240, 850, q); d = torpido(img, d, ac, rapor=(x, y, 1.35, -.08) if ac > .04 else None)
        if t < kap + .1: ciz_el(d, (x + 190, y + 40), (x + 460, y + 420))
# ---------- Roma ----------
def sutun(d, x, y0, y1, w=70, c=TAS):
    d.rectangle([x - w / 2, y0 + 40, x + w / 2, y1 - 30], fill=c, outline=INK, width=6); [d.line([(x + k * w / 4, y0 + 46), (x + k * w / 4, y1 - 36)], fill=tint(c, .84), width=5) for k in (-1, 0, 1)]
    d.rectangle([x - w * .75, y0, x + w * .75, y0 + 42], fill=c, outline=INK, width=6); d.rectangle([x - w * .75, y1 - 32, x + w * .75, y1], fill=c, outline=INK, width=6)
def scene_roma(t, d, img):
    def ciz(l, d, p):
        kutu(d, (244, 206, 150)); glow(l, (820, 520), 330, (255, 240, 190), 1.); d = ImageDraw.Draw(l); d.rectangle([0, 1130, W, 1390], fill=(196, 166, 122)); d.line([(0, 1130), (W, 1130)], fill=INK, width=6)
        for x, h in ((60, 230), (1020, 260)): d.rectangle([x - 110, 1130 - h, x + 110, 1130], fill=(206, 150, 110), outline=INK, width=6); d.polygon([(x - 130, 1130 - h), (x, 1050 - h), (x + 130, 1130 - h)], fill=(176, 92, 66), outline=INK, width=6)
        d.rectangle([210, 740, 870, 1130], fill=(150, 126, 112)); [sutun(d, x, 730, 1130) for x in (260, 400, 540, 680, 820)]; d.rectangle([190, 670, 890, 735], fill=TAS, outline=INK, width=8); d.polygon([(170, 670), (540, 480), (910, 670)], fill=TAS, outline=INK, width=9); [d.rectangle([180 - 30 * k, 1130 + 34 * k, 900 + 30 * k, 1164 + 34 * k], fill=TAS, outline=INK, width=5) for k in range(3)]
    d, p = sabit('roma', img, ciz); yaz(d, (540, 300), 'MÖ 44 · Roma', 130, a=gec(t, T[9] - .1))
    for k, (x0, v, c) in enumerate(((100, 34, (206, 196, 176)), (980, -28, TOGA), (520, 18, (214, 190, 150)))): fig(d, x0 + v * (t - T[9]), 1350 - 5 * abs(math.sin(t * 6 + k)), .8, yon=1 if v > 0 else -1, t=t + k, elbise=c, uzun=True, sac='kisa', serit=[KIZIL, MOR, None][k])
def oda(img, ad, sabah):
    def ciz(l, d, p):
        kutu(d, (226, 176, 132) if sabah else (54, 52, 80)); d.rectangle([0, 1215, W, 1390], fill=(176, 130, 100) if sabah else (74, 62, 74)); d.line([(0, 1215), (W, 1215)], fill=INK, width=6); c = TAS if sabah else (120, 114, 126); [sutun(d, x, 170, 1215, 84, c) for x in (70, 1010)]
        d.rectangle([0, 520, W, 548], fill=(166, 70, 56) if sabah else (90, 50, 62))
        d.rounded_rectangle([420, 230, 660, 500], 110, fill=(250, 226, 170) if sabah else NIGHT, outline=INK, width=9)
        if not sabah: d.ellipse([550, 290, 610, 350], fill=(246, 236, 196))
    return sabit(ad, img, ciz)
def tac(d, x, y, s, aci=0.):
    for k in range(9): a = math.radians(200 + 140 * k / 8) + aci; X, Y = x + 70 * s * math.cos(a), y + 70 * s * math.sin(a); d.ellipse([X - 17 * s, Y - 11 * s, X + 17 * s, Y + 11 * s], fill=(106, 146, 82), outline=INK, width=int(max(2, 4 * s)))
def scene_ruya(t, d, img):
    d, p = oda(img, 'gece', False); d.rectangle([80, 1100, 1000, 1190], fill=(120, 78, 54), outline=INK, width=8); [d.rectangle([x, 1180, x + 36, 1310], fill=(120, 78, 54), outline=INK, width=6) for x in (110, 934)]; rr(d, [90, 1030, 990, 1116], 30, fill=(206, 196, 180), w=8); rr(d, [110, 960, 330, 1050], 36, fill=CREAM, w=7)
    n = 6 * math.sin(t * 1.6); d.ellipse([150, 890, 300, 1040], fill=(88, 54, 40)); d.ellipse([190, 900, 310, 1020], fill=TEN, outline=INK, width=11); d.pieslice([184, 890, 316, 1030], 120, 290, fill=(88, 54, 40)); d.arc([256, 938, 290, 962], 15, 165, fill=INK, width=6); d.arc([250, 976, 284, 1000], 200, 340, fill=INK, width=5); d.polygon([(320, 980), (430, 930 - n), (760, 946 - n), (940, 1000), (940, 1040), (330, 1040)], fill=(150, 80, 86), outline=INK, width=9)
    q = gec(t, C[10][1] - .2, .6)
    def r(ld, p2, l):
        dusunce(p2, 640, 560, 380, 210, 380, 850); cizgi(ld, [(470, 640), (620, 640), (760, 640), (860, 640)], 22, INK); ld.polygon([(480, 600), (740, 600), (840, 660), (470, 664)], fill=TOGA, outline=INK, width=7); ld.line([(500, 604), (720, 660)], fill=MOR, width=16); ld.ellipse([370, 584, 460, 674], fill=TEN, outline=INK, width=8); [cizgi(ld, [(x - 9, 622), (x + 9, 640)], 5) or cizgi(ld, [(x + 9, 622), (x - 9, 640)], 5) for x in (400, 430)]
        tac(ld, 330, 700, .55, 1.2); ld.ellipse([560, 660, 800, 694], fill=(176, 50, 44))
    katman(img, r, q)
def scene_yalvar(t, d, img):
    d, p = oda(img, 'sabah', True); q = gec(t, T[11], .6); b = 5 * math.sin(t * 3); fig(d, 680, 1350, 1.65, yon=-1, t=t, **S_, elA=(560, 950), kasA=-1); fig(d, lerp(260, 350, q), 1370, 1.55, yon=1, t=t, agiz=-1, goz='yukari', egim=16, elA=(566, 956 + b), elB=(548, 996 + b), **CAL)
    balon(img, 90, 220, 500, 390, CREAM, ['Bugün gitme.'], gec(t, C[11][1] - .1, .3), size=92)
def scene_dinle(t, d, img):
    d, p = oda(img, 'sabah', True); d.rectangle([250, 1130, 520, 1350], fill=TAHTA, outline=INK, width=8); fig(d, 380, 1350, 1.7, yon=1, otur=True, t=t, goz='asagi', kafa=(4, 6), **S_); fig(d, 120, 1370, 1.35, yon=1, t=t + 1, agiz=.3, elA=(300, 960), **CAL); q = gec(t, C[12][1] - .2, .5); u = seg(t, C[12][1] + .1, C[12][1] + 1.2)
    def r(ld, p2, l):
        dusunce(p2, 760, 420, 270, 200, 540, 700)
        for j in range(3): ld.arc([560 - 0 + 30 * j, 400 - 40 * j + 60, 960 - 30 * j, 620 - 30 * j + 60], 190, 350, fill=(150, 140, 126), width=8)
        for k in range(7):
            x = 600 + 54 * k; y = 430 + 34 * abs(k - 3) - 40
            if u < (k + 1) / 7: ld.ellipse([x - 17, y - 17, x + 17, y + 17], fill=TEN, outline=INK, width=5); ld.polygon([(x - 20, y + 18), (x + 20, y + 18), (x + 26, y + 70), (x - 26, y + 70)], fill=TOGA, outline=INK, width=5)
    katman(img, r, q)
def scene_dost(t, d, img):
    d, p = oda(img, 'sabah', True); X = lerp(1200, 790, ease(seg(t, bas_ad('dost'), T[13] + 1.0))); g = t > C[13][1] - .2; h = 8 * abs(math.sin(t * 8)) if g or X > 792 else 0; fig(d, 200, 1370, 1.35, yon=1, t=t, agiz=-1 if g else 0, **CAL); fig(d, 440, 1350, 1.6, yon=1, t=t, **S_)
    fig(d, X, 1350 - h, 1.6, yon=-1, t=t, agiz=1.4 if g else .3, goz='kapali' if g else 'nokta', elA=(X - 170, 960 - h) if g else None, kasA=-1, **DOST)
def scene_alay(t, d, img):
    d = yakin_gulen(img, d, t, (226, 176, 132), DOST, None, 0); q = gec(t, C[14][1] - .1, .3); balon(img, 470, 200, 1040, 580, CREAM, ['Karın daha', 'güzel bir rüya', 'görünce mi?'], q, size=98)
def scene_gider(t, d, img):
    d, p = oda(img, 'sabah', True); d.rectangle([690, 600, 940, 1215], fill=(250, 232, 180), outline=INK, width=10); q = ease(seg(t, T[15], E[15] + .8)); X = lerp(480, 830, q); s = lerp(1.6, 1.25, q); _, _, b = fig(d, X, lerp(1350, 1235, q) - 8 * abs(math.sin(t * 7)) * (q < .99), s, yon=1, arka=q > .15, t=t, **S_); tac(d, b[0], b[1] + 8 * s, .76 * s); fig(d, 220, 1370, 1.5, yon=1, t=t, agiz=-1, elA=(lerp(420, 390, q), lerp(960, 1010, q)), **CAL)
def cadde(img):
    def ciz(l, d, p): kutu(d, (246, 218, 170)); d.rectangle([0, 1160, W, 1390], fill=(206, 180, 138)); [sutun(d, x, 330, 1160, 90) for x in (90, 390, 690, 990)]; d.rectangle([0, 250, W, 336], fill=TAS, outline=INK, width=8); d.line([(0, 1160), (W, 1160)], fill=INK, width=6)
    return sabit('cadde', img, ciz)
def tomar(d, x, y, s, aci=0.):
    ca, sa = math.cos(aci), math.sin(aci); q = lambda a, b: (x + s * (a * ca - b * sa), y + s * (a * sa + b * ca)); d.polygon([q(-90, -24), q(90, -24), q(90, 24), q(-90, 24)], fill=(240, 220, 176), outline=INK, width=int(max(4, 7 * s))); d.polygon([q(-12, -26), q(12, -26), q(12, 26), q(-12, 26)], fill=RED, outline=INK, width=int(max(3, 5 * s)))
def hancer(d, x, y, s, aci=0., c=INK):
    ca, sa = math.cos(aci), math.sin(aci); q = lambda a, b: (x + s * (a * ca - b * sa), y + s * (a * sa + b * ca)); d.polygon([q(-16, 0), q(16, 0), q(12, 90), q(0, 130), q(-12, 90)], fill=(206, 210, 216), outline=INK, width=int(max(3, 5 * s))); d.polygon([q(-34, -14), q(34, -14), q(34, 4), q(-34, 4)], fill=GOLD, outline=INK, width=int(max(3, 4 * s))); d.polygon([q(-11, -70), q(11, -70), q(11, -12), q(-11, -12)], fill=KIZIL, outline=INK, width=int(max(3, 4 * s)))
def scene_not(t, d, img):
    k = gec(t, C[16][1] - .2, .4)
    if k < 1:
        d, p = cadde(img); q = ease(seg(t, T[16] + .2, T[16] + 1.2)); [fig(d, x, 1230, 1.0, yon=1 if x < 500 else -1, t=t + x, elbise=c, uzun=True, sac='kisa') for x, c in ((60, KIZIL), (200, (206, 196, 176)), (1010, (150, 140, 110)))]; fig(d, 640, 1360, 1.6, yon=-1, t=t, elA=(500, 990) if q > .8 else None, kasA=-1, **S_); e = (lerp(330, 460, q), 990); fig(d, 270, 1370, 1.4, yon=1, t=t, elbise=(140, 120, 96), uzun=True, sac='kisa', sakal=True, elA=e); tomar(d, e[0] + 26, e[1] - 10, .8, -.5)
    if k > 0:
        def r(ld, p2, l):
            kutu(ld, (120, 84, 62, 255)); ld.polygon([(170, 330), (910, 310), (920, 1240), (160, 1250)], fill=(240, 220, 176, 255), outline=INK, width=10); [ld.rounded_rectangle([130, y, 950, y + 74], 34, fill=(222, 196, 146, 255), outline=INK, width=9) for y in (280, 1210)]
            for j in range(4): ld.line([(250, 470 + 62 * j), (830 - 90 * (j % 2), 470 + 62 * j)], fill=(150, 116, 84, 255), width=8)
            for j in range(5): b = gec(t, C[16][1] + .1 + .12 * j, .2); hancer(ld, 270 + 135 * j, 880, 1.25 * b, .12 * (j - 2)) if b > .02 else None
        katman(img, r, k)
def scene_solel(t, d, img):
    d, p = cadde(img); kay = (t - bas_ad('solel')) * 60; y = 7 * abs(math.sin(t * 6)); [fig(d, (x - kay) % 1300 - 100, 1220, .95, yon=1 if x % 2 else -1, t=t + x, elbise=c, uzun=True, sac='kisa') for x, c in ((60, KIZIL), (345, (206, 196, 176)), (780, (150, 140, 110)), (1101, (180, 150, 120)))]
    fig(d, 520, 1530 - y, 2.3, yon=1, t=t, elA=(740, 1130 - y), **S_); tomar(d, 760, 1120 - y, 1.25, -.35); q = gec(t, C[17][1] - .1, .4)
    if q > 0: d.arc([600, 960, 920, 1280], -90, -90 + 360 * q, fill=RED, width=13)
def scene_hancer(t, d, img):
    kutu(d, (112, 74, 74)); [sutun(d, x, 170, 1215, 84, (150, 126, 122)) for x in (90, 540, 990)]; d.rectangle([0, 1200, W, 1390], fill=(84, 58, 60)); d.line([(0, 1200), (W, 1200)], fill=INK, width=6); q = gec(t, C[18][1] - .1, .5)
    for i, x in enumerate((130, 330, 750, 950)): fig(d, x, 1280, 1.25, yon=1 if x < 500 else -1, t=t + i, elbise=(196, 182, 168), uzun=True, sac='kisa', elA=(x + (70 if x < 500 else -70), 1010) if q > .3 else None, kasA=1 if x < 500 else -1); hancer(d, x + (74 if x < 500 else -74), 1020, .7 * q, 3.14) if q > .05 else None
    fig(d, 540, 1370, 1.75, yon=1, t=t, agiz=lerp(1.4, 0, q), elA=(700, 960) if q > .3 else None, **DOST)
    if q > .05: hancer(d, 706, 970, 1.05 * q, 3.14)
# ---------- bugün ----------
def scene_on(t, d, img):
    kutu(d, (240, 228, 204)); q = [gec(t, C[19][2] - .2 + .22 * k, .3) for k in range(3)]
    for k in range(10):
        a = gec(t, C[19][1] - .3 + .06 * k, .3)
        if a <= 0: continue
        j, i = divmod(k, 5); x, y = 150 + 195 * i, 800 + 480 * j; sec = k in (1, 3, 7); n = {1: 0, 3: 1, 7: 2}.get(k, 0); v = q[n] if sec else 0; fig(d, x, y - 14 * math.sin(math.pi * v), 1.0 * (.7 + .3 * a), yon=1, t=t + k, elbise=mix(RED, v, base=(196, 190, 178)), kisa=True, sac='kisa', elA=(x + 74, y - 470) if v > .5 else None, kasA=1)
    yaz(d, (540, 235), '10 genç erkekten 3\'ü', 118, a=gec(t, C[19][2] - .1, .4)); yaz(d, (640, 1350), "King's College London, 2026 · İngiltere", 42, col=(120, 108, 96))
def gece_yol(img, d, hiz_t, t, dur=False):
    kutu(d, NIGHT); r = np.random.default_rng(8); [d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(200, 206, 226)) for x, y in zip(r.uniform(0, W, 40), r.uniform(170, 640, 40))]; d.ellipse([800, 230, 900, 330], fill=(246, 236, 196))
    d.polygon([(0, 900)] + [(k * 90, 800 + 70 * math.sin(k * 1.1 + hiz_t * .12)) for k in range(13)] + [(W, 1000), (0, 1000)], fill=(22, 28, 48)); d.rectangle([0, 960, W, 1390], fill=(48, 50, 64)); d.line([(0, 960), (W, 960)], fill=INK, width=6)
    for k in range(5): x = (k * 300 - hiz_t * 420) % 1500 - 200; d.rectangle([x, 1310, x + 150, 1330], fill=(220, 214, 196))
    for k in range(3): x = (k * 520 - hiz_t * 420) % 1560 - 200; d.rectangle([x, 760, x + 14, 960], fill=(14, 16, 28)); d.line([(x + 7, 760), (x + 80, 740)], fill=(14, 16, 28), width=9)
    return d
def farlar(img, x, y, s, a=.5):
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); ImageDraw.Draw(lay).polygon([(x + 440 * s, y - 200 * s), (x + 1200 * s, y - 330 * s), (x + 1200 * s, y + 10 * s), (x + 440 * s, y - 165 * s)], fill=(255, 236, 170, int(255 * a * .5))); img.alpha_composite(lay)
def scene_yol(t, d, img):
    X = lerp(-300, 430, ease(seg(t, bas_ad('yol'), T[20] + 1.8))); d = gece_yol(img, d, t, t); farlar(img, X, 1240, .72); d = ImageDraw.Draw(img); araba(d, X, 1240 + 3 * math.sin(t * 20), .72, 1, isik=True, donus=t * 12, cam=(90, 104, 130), kafalar=True)
    yaz(d, (400, 300), 'üç hafta sonra', 120, col=CREAM, a=gec(t, T[20], .4)) if t > T[20] else None
def icerisi(img, d, t, hiz=1., adam={}, kadin={}, isik=0., radyo=1.):
    """ön camdan içeri: adam direksiyonda (sağda), kadın solda"""
    kutu(d, (34, 36, 52)); d.rectangle([90, 230, 990, 560], fill=(20, 24, 40), outline=INK, width=8)
    if hiz:
        for k in range(3): u = (t * .5 * hiz + k / 3) % 1; x = 540 + (k - 1) * 120 * (1 - u); r = 10 * (1 - u) + 3; d.ellipse([x - r, 420 - r, x + r, 420 + r], fill=(220, 90, 70))
    for x in (290, 790): rr(d, [x - 170, 620, x + 170, 1400], 70, fill=(74, 66, 72), w=9); rr(d, [x - 80, 500, x + 80, 650], 40, fill=(74, 66, 72), w=9)
    glow(img, (540, 1050), 620, (120, 200, 190), .30 * radyo); glow(img, (540, 640), 620, (255, 226, 160), .5 * isik); d = ImageDraw.Draw(img); z = 3 * math.sin(t * 19) * hiz
    fig(d, 290, 1500 + z, 1.95, **{**dict(yon=1, t=t), **K_, **kadin}); fig(d, 790, 1510 + z, 2.0, **{**dict(yon=-1, t=t, elA=(700, 1080), elB=(880, 1080), kasA=-1), **A_, **adam})
    d.ellipse([650, 1010, 930, 1260], outline=INK, width=34); d.ellipse([654, 1014, 926, 1256], outline=(66, 62, 70), width=22); d.polygon([(0, 1190), (300, 1140), (780, 1140), (W, 1190), (W, 1400), (0, 1400)], fill=(56, 52, 62), outline=INK, width=9); rr(d, [430, 1190, 640, 1290], 14, fill=mix((120, 220, 200), radyo, base=(40, 42, 50)), w=7)
    rr(d, [440, 170, 640, 240], 24, fill=(120, 130, 150), w=8); d.line([(0, 200), (120, 1390)], fill=INK, width=26); d.line([(W, 200), (960, 1390)], fill=INK, width=26); return d
def scene_ic(t, d, img):
    q = t > C[21][1] - .2; d = icerisi(img, d, t, kadin=dict(goz='asagi' if q else 'nokta'), adam=dict(goz='asagi' if q and t < E[21] + .2 else 'nokta'), radyo=.0)
    if q: tikirti(d, 540, 1330, t, 90, GOLD, 3); [yaz(d, (x, y), 'tık', int(84 + 18 * abs(math.sin((t + z) * 7.5))), col=GOLD) for x, y, z in ((330, 1330, 0), (770, 1330, .4))]
def nota(d, x, y, s):
    d.ellipse([x - 24 * s, y - 16 * s, x + 14 * s, y + 14 * s], fill=GOLD); d.line([(x + 11 * s, y), (x + 11 * s, y - 80 * s), (x + 44 * s, y - 56 * s)], fill=GOLD, width=int(8 * s), joint='curve')
def radyo(img, d, t, ses, acik=1., dugme=0.):
    kutu(d, (52, 48, 58)); rr(d, [90, 420, 990, 1060], 40, fill=(78, 74, 84), w=12); ek = mix((130, 226, 204), acik, base=(34, 38, 44)); rr(d, [150, 480, 930, 740], 20, fill=ek, w=9)
    if acik > .1:
        glow(img, (540, 610), 560, (130, 226, 204), .35 * acik); d = ImageDraw.Draw(img); yaz(d, (300, 560), 'FM 98.4', 96, a=1, col=(28, 60, 60))
        for k in range(14): h = (18 + 150 * ses * abs(math.sin(t * (5 + k % 4) + k * 1.3))) * acik; d.rectangle([450 + 33 * k, 716 - h, 474 + 33 * k, 716], fill=(28, 60, 60))
    for X, a in ((270, dugme), (810, .6)): d.ellipse([X - 105, 800, X + 105, 1010], fill=(40, 38, 46), outline=INK, width=11); d.line([(X, 905), (X + 84 * math.sin(a), 905 - 84 * math.cos(a))], fill=GOLD, width=13)
    for k in range(4): rr(d, [410 + 68 * k, 860, 462 + 68 * k, 950], 10, fill=(110, 106, 118), w=6)
    return d
def scene_radyo(t, d, img):
    a1, a2 = gec(t, OLAY['radyo1'], .4), gec(t, OLAY['radyo2'], .7); g = -2.2 + 1.7 * a1 + 1.9 * a2; d = radyo(img, d, t, .3 * a1 + .7 * a2, a1, g); ciz_el(d, (270 + 90 * math.sin(g - .5), 905 - 90 * math.cos(g - .5) + 60), (120, 1500), 60)
    for k in range(int(1 + 4 * a2)): u = (t * .5 + k / 5) % 1; nota(d, 260 + 140 * k + 20 * math.sin(t * 3 + k), 380 - 150 * u, 1 - .4 * u) if a1 > .5 else None
def scene_cam(t, d, img):
    kutu(d, (40, 40, 56)); rr(d, [430, 230, 1040, 1130], 60, fill=NIGHT, w=14); r = np.random.default_rng(3); lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    for k in range(5): x = 430 + ((k * 170 + t * 260) % 760) - 70; ld.line([(x, 640), (x, 1000)], fill=(14, 16, 28), width=12); ld.ellipse([x - 22, 600, x + 22, 644], fill=(255, 214, 130))
    ld.rectangle([430, 1000, 1040, 1130], fill=(20, 24, 40)); m = Image.new('L', img.size, 0); ImageDraw.Draw(m).rounded_rectangle([440, 240, 1030, 1120], 52, fill=255); img.paste(lay, (0, 0), Image.composite(lay.getchannel('A'), Image.new('L', img.size, 0), m)); d = ImageDraw.Draw(img)
    fig(d, 370, 1880, 2.7, yon=1, t=t, kafa=(8, 4), agiz=-.6, elA=(600, 1330), **K_); glow(img, (840, 660), 300, (255, 214, 130), .22 + .14 * math.sin(t * 9)); d = ImageDraw.Draw(img); d.rectangle([0, 1250, W, 1400], fill=(56, 52, 62), outline=INK, width=9)
def scene_dur(t, d, img):
    z = OLAY['dur']; b = bas_ad('dur'); f = lambda q: q if q < 0 else z * 0 + q; L = z - b; u = clamp((t - b) / L); yol = b + L * (u - u * u / 2); d = gece_yol(img, d, yol, t); dn = u >= 1; fl = dn and (t * 1.6) % 1 < .5
    farlar(img, 430, 1240, .72, .5 if not dn else .28); d = ImageDraw.Draw(img); araba(d, 430, 1240 + (3 * math.sin(t * 20) if not dn else 0), .72, 1, isik=True, donus=yol * 12, cam=(90, 104, 130), kafalar=True)
    if fl: glow(img, (120, 1115), 130, (255, 150, 60), .9); glow(img, (745, 1100), 130, (255, 150, 60), .9)
    for k in range(4):
        w = (t * .45 + k / 4) % 1; a = gec(t, C[24][0], 1.0) * (1 - w)
        if a > .02: glow(img, (690 + 60 * w + 20 * math.sin(t * 2 + k), 1030 - 330 * w), int(70 + 110 * w), (206, 208, 216), .8 * a)
def scene_bul(t, d, img):
    ac = ease(seg(t, T[25] + .1, T[25] + .5)); q = ease(seg(t, C[25][1] - .1, C[25][1] + 1.0)); d = torpido(img, d, ac, True, rapor=(540, lerp(870, 760, q), lerp(1.3, 1.75, q), lerp(-.08, .03, q)) if ac > .1 else None); y = lerp(870, 760, q); r = lerp(1.3, 1.75, q)
    v = ease(seg(t, T[25] + .5, C[25][1] - .1)); cizgi_x = 540 + 150 * r + 20; ciz_el(d, (lerp(900, cizgi_x, v) - 60 * math.sin(math.pi * v) * (q < .01), lerp(1330, y + 20, v)), (1050, 1500), 56)
def scene_satir(t, d, img):
    kutu(d, (30, 28, 38)); a = gec(t, T[26] - .1, .5); glow(img, (520, 780), 700, (255, 232, 176), .75); d = ImageDraw.Draw(img); d.polygon([(150, 220), (900, 200), (930, 1330), (170, 1340)], fill=(250, 246, 234), outline=INK, width=10); d.line([(160, 770), (915, 762)], fill=(222, 214, 196), width=8)
    yaz(d, (330, 300), 'Ekspertiz', 92, col=BLUE); yaz(d, (820, 300), '2', 110, col=(110, 104, 100)); [d.line([(230, y), (820 - 110 * (k % 3), y - 4)], fill=(176, 174, 180), width=9) for k, y in enumerate((420, 490, 560, 630, 700, 1080, 1150, 1220))]
    yaz(d, (530, 900), 'Motor: vuruntu sesi var.', 84); u = ease(seg(t, C[26][1] - .1, C[26][1] + .7)); n = 20; pts = [(200 + 660 * k / n, 966 + 7 * math.sin(k * 1.9)) for k in range(n + 1)]; Pen(d, 5).line(pts, 13, RED, jit=0, frac=u) if u > 0 else None
    k = gec(t, C[26][2] - .1, .4)
    if k > 0: katman(img, lambda ld, p2, l: kalem(p2, 866, 975 + 60 * (1 - k), 1.15), k)
def scene_sus(t, d, img): d = icerisi(img, d, t, 0, kadin=dict(agiz=-.0), adam=dict(goz='asagi', elA=(690, 1090), kafa=(-4, 8)), isik=.8); kagit(d, 690, 1100, .9, aci=-.1)
def scene_calan(t, d, img): d = radyo(img, d, t, 1., 1., 1.4)
def scene_kapat(t, d, img):
    k = OLAY['kapat']; q = ease(seg(t, T[29], k)); a = 1 - ease(seg(t, k, k + .25)); d = radyo(img, d, t, a, a, 1.4 - 3.6 * (1 - a)); g = 1.4 - 3.6 * (1 - a) - .5; e = (270 + 90 * math.sin(g), 965 - 90 * math.cos(g)); ciz_el(d, (lerp(60, e[0], q), lerp(1500, e[1], q)), (120, 1560), 60)
def scene_sor(t, d, img):
    q = gec(t, T[30] - .1, .5); b = t > E[30] + .5; d = icerisi(img, d, t, 0, adam=dict(kafa=(-14 * q, 2), egim=-16 * q, elA=(640, 1150), agiz=.2), kadin=dict(yon=1 if b or t < 0 else -1, kafa=(6 if b else 0, 0), agiz=.5 if b else 0), isik=.8 + .2 * q, radyo=0)

# ---------- kapak + kanca ----------
# gece yolunda duran beyaz araba, kaputtan duman, torpidodan çıkan katlı rapor; kanca en üstte
KAPAK_YAZI, KAPAK_ALT = 'DUYMAK', 'Kafka Çay Evi Notları · İkinci Sayfa'
KANCA = ['Karın haklı', 'çıkınca', 'ne yaparsın?']
KAPAK_SON = T[0] - .22
_KAPAK = {}
def kapak_img(tit=0):
    if tit in _KAPAK: return _KAPAK[tit]
    img = Image.new('RGBA', (W, H), (26, 32, 54, 255)); d = ImageDraw.Draw(img); r = np.random.default_rng(8)
    for x, y in zip(r.uniform(80, 990, 40), r.uniform(560, 860, 40)): d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(150, 160, 190))
    d.polygon([(54, 1010), (300, 930), (560, 990), (800, 910), (1010, 980), (1010, 1390), (54, 1390)], fill=(20, 25, 44)); d.rectangle([54, 1180, 1010, 1420], fill=(50, 52, 68)); glow(img, (840, 1150), 330, (255, 226, 150), .7)
    for k in range(4): glow(img, (770 + 22 * k + 8 * tit, 960 - 74 * k), 80 + 26 * k, (206, 208, 216), .6 - .11 * k)
    d = ImageDraw.Draw(img); d.rectangle([0, 0, 52, H], fill=(18, 22, 40)); d.line([(54, 0), (54, H)], fill=(60, 74, 108), width=4)
    for i, s in enumerate(KANCA): w = d.textlength(s, font=FKK); d.text((532 - w / 2, 216 + i * 122), s, font=FKK, fill=GOLD if i == 2 else CREAM)
    araba(d, 480, 1330, .88, 1, isik=True, cam=(250, 222, 150), kafalar=True)
    if tit >= 0: glow(img, (100, 1180), 110, (255, 150, 60), .9)
    d = ImageDraw.Draw(img); d.rectangle([1010, 0, 1028, H], fill=(181, 72, 60)); d.rectangle([1028, 0, W, H], fill=(26, 32, 54))
    d.polygon([(640, 1420), (668, 1262), (884, 1300), (856, 1440)], fill=(250, 246, 234), outline=INK, width=8); [d.line([(692 + 3 * k, 1306 + 26 * k), (840 - 26 * (k % 2), 1331 + 26 * k)], fill=(170, 168, 176), width=6) for k in (0, 2, 3)]; d.line([(690, 1338), (842, 1364)], fill=RED, width=11)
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
        endfade = 1 - seg(t, DUR - 1.8, DUR - 1.3) if last else 1 - seg(t, nxt - (.08 if g < 3 else .3), nxt)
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
                a = ease(seg(t, C[g][i], C[g][i] + (.12 if g < 4 else .35))) * endfade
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
