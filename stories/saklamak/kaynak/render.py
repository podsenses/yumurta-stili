# Saklamak arka planı (1080x1920, 24 fps): kağıt + yer çizgisi + altyazı. Ressam klasik render.py'nin genel hâli.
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
    for c in chunks: KEY |= {w.strip('*,.;:!?"').lower() for w in c.split() if w.strip('"').startswith('*')}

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
# Saklamak: sahneler ----------------
# Giriş hızlı ve sert kesmeli ("Kim gördü?" sorusuna kadar), sonra kademeli olarak normal tempo.
NIGHT = (30, 38, 66); GOLD = (250, 214, 120); CREAM = (250, 246, 236); TEN = (246, 238, 224); SAC = (60, 42, 36); BEYAZ = (248, 248, 246); MONTK = (176, 116, 30)
EKRAN = (190, 214, 255); GOMLEK = (78, 128, 178); KIZIL = (206, 88, 74); GRI = (176, 172, 166); LACI = (44, 60, 98); YESIL = (104, 146, 104); AL = (232, 112, 92); HARDAL = (206, 146, 62); KIR = (120, 112, 108); TOPRAK = (226, 184, 128)
_AD = ['asansor', 'ayna', 'leke', 'kapi', 'bastir', 'kimgordu', 'yanyan', 'gulen', 'bakamaz', 'ogle', 'acdegil', 'nermin', 'gozgoze', 'onune', 'ogordu', 'cornell', 'tisort', 'sarkici', 'oda', 'disari', 'kackisi', 'deneme', 'yarisi', 'odadakiler', 'dortte', 'goren', 'aksam', 'girer', 'sarilir', 'gordun', 'one', 'sabahtan', 'neyi', 'ayak', 'pabuc', 'indirir', 'bakar', 'nezaman', 'zemin', 'koltuk', 'yanyana', 'kimse']
_ONCE = {9: .5, 15: .6, 26: .6, 35: .35, 38: .4}          # bölüm başları sözden biraz önce gelir
SC = [(n, 0 if i == 0 else T[i] - _ONCE.get(i, .1 if i < 6 else .25)) for i, n in enumerate(_AD)]
def olaylar():
    return {'kapak': [T[0] - .24, T[0] - .10], 'dur': T[5], 'sus': T[32] - .1, 'don': T[34] - .2, 'kapanis': E[41] + 2.4, 'sahne': {n: s for n, s in SC}}
OLAY = olaylar(); GIRIS = T[5] + .1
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
def fig(d, x, y, s, yon=1, elA=None, elB=None, otur=False, mont=None, elbise=None, sac='topuz', kafa=(0, 0), goz='nokta', agiz=0., arka=False, egim=0., t=0., kasA=1, kasB=1, cizme=None, sakal=False, kisa=False, uzun=False, serit=None, biyik=False, kil=None):
    """çöp adam: (x,y) ayak hizası; yon yüzün baktığı taraf; elA/elB el hedefi (sahne koordinatı); mont/elbise gövde rengi"""
    n = 1.6 * s * math.sin(t * 1.5); w = max(5, 12 * s); kol = 92 * s; hip = (x, y - (150 if not otur else 118) * s); om = (x + egim * s, hip[1] - 150 * s - n); bas = (om[0] + (egim * .35 + kafa[0]) * s, om[1] - (84 - kafa[1]) * s); r = 54 * s
    if otur:
        for k in (14, -10):
            diz = (hip[0] + yon * (104 + k) * s, hip[1] + 4 * s); cizgi(d, [hip, diz, (diz[0] + yon * 4 * s, y), (diz[0] + yon * 34 * s, y)], w)
    else:
        for k in (-1, 1):
            a = (x + 28 * k * s, y); cizgi(d, [hip, a, (a[0] + yon * 26 * s, y)], w)
            if cizme: d.polygon([(a[0] - 20 * s, y - 78 * s), (a[0] + 18 * s, y - 78 * s), (a[0] + 20 * s, y - 22 * s), (a[0] + yon * 50 * s, y - 14 * s), (a[0] + yon * 50 * s, y + 8 * s), (a[0] - 20 * s, y + 8 * s)], fill=cizme, outline=INK, width=int(max(3, 5 * s)))
    SB = kil or (SAC if sac != 'roma' else (88, 54, 40))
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
        if sakal: d.pieslice([bas[0] - r * .95, bas[1] - r * .75, bas[0] + r * .95, bas[1] + r * 1.35], 15, 165, fill=kil or (74, 60, 52)); 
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
def kol(d, om, el, L, renk, yon, w=58):
    e, h = eklem(om, el, L, yon); cizgi(d, [om, e, h], w); cizgi(d, [om, e, h], w - 18, renk)
def yumruk(d, x, y, s=1.):
    d.ellipse([x - 44 * s, y - 38 * s, x + 44 * s, y + 38 * s], fill=TEN, outline=INK, width=int(9 * s)); [d.line([(x + q * s, y - 34 * s), (x + q * s, y - 6 * s)], fill=INK, width=int(6 * s)) for q in (-20, 0, 20)]
def konus(t, a, b): return 2.2 if a < t < b and (t * 6) % 2 < 1.1 else .0
# ---------- yarım gövde ----------
def bust(d, x, y, s, renk, bak=(0, 0), agiz=0., kas=0., sac='kisa', biyik=False, kafa=(0, 0), t=0., yumuk=False, kizar=0., kil=SAC, sakal=None, ortu=None):
    """önden yarım gövde; (x,y) omuz hizası; kizar: yüzün kızarması 0-1; ortu: başörtüsü rengi; sakal: sakal rengi"""
    n = 2.2 * s * math.sin(t * 1.9); w = int(9 * s); ten = mix(AL, .72 * kizar, base=TEN); kul = mix(AL, kizar, base=TEN); bx, by, r = x + kafa[0] * s, y - 142 * s + kafa[1] * s + n * .5, 100 * s
    if ortu: d.polygon([(bx - r * 1.12, by), (bx + r * 1.12, by), (x + 150 * s, y + 120 * s), (x - 150 * s, y + 120 * s)], fill=ortu, outline=INK, width=w)
    d.polygon([(x - 62 * s, y - 14 * s + n), (x + 62 * s, y - 14 * s + n), (x + 128 * s, y + 34 * s + n), (x + 140 * s, y + 420 * s), (x - 140 * s, y + 420 * s), (x - 128 * s, y + 34 * s + n)], fill=renk, outline=INK, width=w)
    d.rectangle([x - 26 * s, y - 60 * s, x + 26 * s, y + 6 * s + n], fill=ten, outline=INK, width=w); d.polygon([(x - 46 * s, y - 14 * s + n), (x, y + 44 * s + n), (x + 46 * s, y - 14 * s + n)], fill=tint(renk, .8), outline=INK, width=int(6 * s))
    if ortu:
        d.polygon([(bx - r * 1.05, by + r * .3), (bx + r * 1.05, by + r * .3), (x + 96 * s, y + 66 * s), (x, y + 110 * s), (x - 96 * s, y + 66 * s)], fill=ortu, outline=INK, width=w); d.ellipse([bx - r * 1.16, by - r * 1.18, bx + r * 1.16, by + r * 1.16], fill=ortu, outline=INK, width=int(11 * s)); d.ellipse([bx - r * .84, by - r * .74, bx + r * .84, by + r * .9], fill=ten, outline=INK, width=int(7 * s))
    else:
        for q in (-1, 1): d.ellipse([bx + q * r - 20 * s, by - 16 * s, bx + q * r + 20 * s, by + 30 * s], fill=kul, outline=INK, width=w)
        d.ellipse([bx - r, by - r, bx + r, by + r], fill=ten, outline=INK, width=int(11 * s))
        if sac == 'uzun': d.rounded_rectangle([bx - r * 1.16, by - r * .3, bx - r * .74, by + r * 1.5], int(24 * s), fill=kil); d.rounded_rectangle([bx + r * .74, by - r * .3, bx + r * 1.16, by + r * 1.5], int(24 * s), fill=kil)
        if sac != 'sarik': d.pieslice([bx - r - 3, by - r - 6 * s, bx + r + 3, by + r * .75], 184, 356, fill=kil); d.ellipse([bx - r * .87, by - r * .52, bx + r * .87, by + r * .6], fill=ten)
        if sakal: d.pieslice([bx - r * .98, by - r * .8, bx + r * .98, by + r * 1.62], 8, 172, fill=sakal, outline=INK, width=int(7 * s)); d.ellipse([bx - r * .74, by - r * .6, bx + r * .74, by + r * .56], fill=ten)
        if sac == 'sarik':
            d.ellipse([bx - r * 1.2, by - r * 1.42, bx + r * 1.2, by - r * .2], fill=CREAM, outline=INK, width=int(9 * s)); d.pieslice([bx - r * .5, by - r * 1.72, bx + r * .5, by - r * .9], 180, 360, fill=KIZIL, outline=INK, width=int(7 * s))
            for a in (-.55, -.1, .35): d.line([(bx + a * r - 34 * s, by - r * 1.32), (bx + a * r + 46 * s, by - r * .34)], fill=(196, 186, 168), width=int(7 * s))
    if kizar > .05:
        for q in (-1, 1): d.ellipse([bx + bak[0] * 14 * s + q * 58 * s - 24 * s, by + 32 * s, bx + bak[0] * 14 * s + q * 58 * s + 24 * s, by + 62 * s], fill=mix((214, 72, 62), kizar, base=ten))
    ex, ey = bx + bak[0] * 26 * s, by + 8 * s + bak[1] * 16 * s
    for q in (-1, 1):
        X = ex + q * 37 * s
        if yumuk or (t * .29 + s) % 1 < .022: d.arc([X - 16 * s, ey - 10 * s, X + 16 * s, ey + 14 * s], 190, 350, fill=INK, width=int(8 * s))
        else: d.ellipse([X - 10 * s, ey - 13 * s, X + 10 * s, ey + 13 * s], fill=INK)
        if kas: d.line([(X - q * 22 * s, ey - 36 * s - 12 * kas * s), (X + q * 24 * s, ey - 36 * s + 12 * kas * s)], fill=INK, width=int(9 * s))
    mx, my = bx + bak[0] * 20 * s, by + 56 * s + bak[1] * 8 * s; k = int(max(4, 8 * s))
    if biyik: d.pieslice([mx - 46 * s, my - 34 * s, mx + 2 * s, my + 14 * s], 180, 360, fill=kil); d.pieslice([mx - 2 * s, my - 34 * s, mx + 46 * s, my + 14 * s], 180, 360, fill=kil); my += 9 * s
    if agiz > 1.5: d.ellipse([mx - 24 * s, my - 10 * s, mx + 24 * s, my + (8 + 20 * (agiz - 1)) * s], fill=(120, 40, 40), outline=INK, width=k)
    elif agiz > .1: d.arc([mx - 34 * s, my - 30 * s, mx + 34 * s, my + 18 * s], 25, 155, fill=INK, width=k)
    elif agiz < -.1: d.arc([mx - 28 * s, my, mx + 28 * s, my + 36 * s], 205, 335, fill=INK, width=k)
    else: d.line([(mx - 22 * s, my + 6 * s), (mx + 22 * s, my + 6 * s)], fill=INK, width=k)
    return bx, by
def telefoncuk(d, x, y, s=1., aci=0., isik=True):
    ca, sa = math.cos(aci), math.sin(aci); q = lambda a, b: (x + s * (a * ca - b * sa), y + s * (a * sa + b * ca)); d.polygon([q(-17, -34), q(17, -34), q(17, 34), q(-17, 34)], fill=(40, 42, 54), outline=INK, width=int(max(3, 4 * s))); d.polygon([q(-11, -25), q(11, -25), q(11, 25), q(-11, 25)], fill=EKRAN if isik else (80, 84, 100))
def bardak(d, x, y, s=1., dolu=1., t=0.):
    """ince belli çay bardağı; (x,y) tabağın altı"""
    q = lambda a, b: (x + a * s, y + b * s); d.ellipse([*q(-58, -16), *q(58, 12)], fill=BEYAZ, outline=INK, width=int(6 * s)); P = [q(-36, -118), q(36, -118), q(24, -66), q(32, -10), q(-32, -10), q(-24, -66)]; d.polygon(P, fill=(228, 236, 238)); h = lerp(-16, -100, dolu); l = 34 if h < -80 else 26
    d.polygon([q(-l, h), q(l, h), q(24, -66), q(30, -12), q(-30, -12), q(-24, -66)] if h < -66 else [q(-25, h), q(25, h), q(30, -12), q(-30, -12)], fill=(176, 72, 40)); d.line(P + [P[0]], fill=INK, width=int(7 * s), joint='curve')
    for k in (-14, 14): d.line([q(k + 7 * math.sin(v * 1.5 + t * 2.4), -132 - 14 * v) for v in range(5)], fill=GRI, width=int(5 * s), joint='curve')
def kahkaha(t): return dict(yumuk=True, agiz=2.0 + .5 * abs(math.sin(t * 9)), kafa=(0, 7 * math.sin(t * 18)))
# ---------- Saklamak: kişiler ----------
LEKE = (150, 84, 44); DOSYA = (222, 168, 62); MUR = (150, 86, 120); TEAL = (96, 150, 146); NSAC = (128, 62, 40); CELIK = (172, 180, 188)
TIS = (236, 120, 150)
def leke(d, x, y, s):
    """gömlekteki çay lekesi; (x,y) omuz hizası"""
    q = lambda a, b: (x + a * s, y + b * s); P = [q(36 + (62 + 9 * math.sin(3 * u) + 7 * math.cos(5 * u)) * math.cos(u), 190 + (54 + 8 * math.sin(4 * u)) * math.sin(u)) for u in np.linspace(0, 2 * math.pi, 40)[:-1]]
    d.polygon(P, fill=LEKE); d.line(P + [P[0]], fill=tint(LEKE, .75), width=int(6 * s), joint='curve'); d.polygon([q(20, 236), q(46, 236), q(40, 306), q(28, 306)], fill=LEKE); d.ellipse([*q(25, 292), *q(43, 318)], fill=LEKE); [d.ellipse([*q(a - r, b - r), *q(a + r, b + r)], fill=LEKE) for a, b, r in ((-52, 150, 9), (-40, 236, 7), (112, 250, 8))]
def adam(d, x, y, s, t, lk=True, **k): b = bust(d, x, y, s, **{**dict(renk=BEYAZ, t=t), **k}); lk and leke(d, x, y, s); return b
def nermin(d, x, y, s, t, **k): return bust(d, x, y, s, **{**dict(renk=TEAL, sac='uzun', kil=NSAC, t=t + 1.3), **k})
ARK = [dict(renk=YESIL, kil=(112, 72, 44), sakal=(112, 72, 44)), dict(renk=MUR, sac='uzun'), dict(renk=HARDAL, kil=KIR, biyik=True), dict(renk=(112, 130, 176), kil=(92, 58, 40)), dict(renk=AL, sac='uzun', kil=(214, 160, 70))]
def ark(d, i, x, y, s, t, **k): return bust(d, x, y, s, **{**ARK[i % 5], 't': t + 1.7 * i, **k})
def dosya(d, x, y, s, u=1., g=0):
    """iki kolla göğse bastırılan dosya; u 0-1: aşağıdan yukarı"""
    cx, cy = x + 14 * s, y + lerp(430, 205, u) * s
    d.polygon([(cx - 126 * s, cy - 132 * s), (cx - 40 * s, cy - 132 * s), (cx - 22 * s, cy - 108 * s), (cx + 126 * s, cy - 108 * s), (cx + 126 * s, cy + 140 * s), (cx - 126 * s, cy + 140 * s)], fill=DOSYA, outline=INK, width=int(9 * s)); [d.line([(cx - 84 * s, cy + (-60 + 34 * j) * s), (cx + (60 - 30 * j) * s, cy + (-60 + 34 * j) * s)], fill=tint(DOSYA, .72), width=int(7 * s)) for j in range(2)]
    for q in (-1, 1): h = (cx + q * 84 * s, cy + (50 - 30 * q + 6 * g) * s); kol(d, (x + q * 122 * s, y + 66 * s), h, 128 * s, BEYAZ, -q, int(56 * s)); yumruk(d, h[0], h[1], .84 * s)
def ter(d, bx, by, s, t, n=3):
    for i in range(n): v = (t * .55 + i * .37) % 1; X = bx + (-1, 1, -1)[i] * (84 - 10 * i) * s; Y = by + (-60 + 110 * v) * s; d.polygon([(X, Y - 18 * s), (X - 10 * s, Y + 6 * s), (X + 10 * s, Y + 6 * s)], fill=(150, 200, 230), outline=INK, width=int(4 * s)); d.ellipse([X - 10 * s, Y - 3 * s, X + 10 * s, Y + 15 * s], fill=(150, 200, 230))
def saat_(d, s, x0=60, x1=330, gece=False): rr(d, [x0, 190, x1, 320], 24, fill=NIGHT if gece else CREAM); yaz(d, ((x0 + x1) / 2, 252), s, 104, col=GOLD if gece else INK)
# ---------- asansör ----------
def kabin(l, d, ayna=True):
    kutu(d, CELIK); [d.line([(x, 150), (x, 1390)], fill=tint(CELIK, .86), width=5) for x in range(90, W, 180)]; d.rectangle([0, 150, W, 196], fill=(250, 240, 206), outline=INK, width=6); glow(l, (540, 220), 520, (255, 246, 214), .6); d = ImageDraw.Draw(l); d.rounded_rectangle([-20, 1090, W + 20, 1124], 16, fill=tint(CELIK, .66), outline=INK, width=6)
    d.rounded_rectangle([930, 560, 1030, 900], 16, fill=tint(CELIK, .8), outline=INK, width=6); [d.ellipse([948 + 40 * (i % 2), 590 + 60 * (i // 2), 976 + 40 * (i % 2), 618 + 60 * (i // 2)], fill=CREAM, outline=INK, width=4) for i in range(10)]; return d
def ayna(img, t, z, **k):
    """aynadaki yüzü görürüz; önde kendi ensesi"""
    def ciz(l, d, p): d = kabin(l, d); d.rounded_rectangle([170, 230, 910, 1060], 24, fill=(214, 226, 232), outline=INK, width=14); [d.line([(x, 1030), (x + 150, 260)], fill=(230, 238, 242), width=26) for x in (210, 700)]
    d = sabit('ayna', img, ciz)[0]; lay = img.copy(); ld = ImageDraw.Draw(lay); adam(ld, 540, 690, 1.25, t, **k); img.paste(lay.crop((178, 238, 902, 1052)), (178, 238)); d = ImageDraw.Draw(img); d.rounded_rectangle([170, 230, 910, 1060], 24, outline=INK, width=14)
    if z: d.polygon([(150, 1400), (190, 1240), (330, 1180), (470, 1240), (510, 1400)], fill=BEYAZ, outline=INK, width=12); d.ellipse([230, 960, 430, 1180], fill=SAC, outline=INK, width=12)
    return d
def kabinde(img): return sabit('kabin', img, lambda l, d, p: kabin(l, d))[0]
def disari(img, ic, acik, kat, renk=(214, 204, 184)):
    """koridordan asansör: kapılar acik 0-1; ic(lay) içeriyi çizer"""
    lay = img.copy(); kabin(lay, ImageDraw.Draw(lay)); ic(ImageDraw.Draw(lay)); d = ImageDraw.Draw(img); kutu(d, renk); d.rectangle([0, 1290, W, 1390], fill=tint(renk, .72)); d.line([(0, 1290), (W, 1290)], fill=INK, width=7)
    img.paste(lay.crop((210, 400, 870, 1290)), (210, 400)); d = ImageDraw.Draw(img); g = 330 * acik
    for a, b in ((210, 540 - g), (540 + g, 870)):
        if b - a > 6: d.rectangle([a, 400, b, 1290], fill=tint(CELIK, 1.06), outline=INK, width=8); m = b - 34 if a == 210 else a + 34; 20 < m - 200 and d.line([(m, 440), (m, 1250)], fill=tint(CELIK, .86), width=6)
    d.rectangle([186, 376, 894, 1296], outline=INK, width=10); d.rectangle([196, 386, 884, 1292], outline=tint(CELIK, .7), width=12); rr(d, [450, 250, 630, 350], 16, fill=(36, 38, 50)); yaz(d, (540, 300), kat, 92, col=(250, 120, 90)); d.ellipse([950, 790, 1000, 840], fill=GOLD, outline=INK, width=6); return d
def icerden(img, arka, acik, kat):
    """asansörün içinden: kapı açılınca karşısı görünür"""
    lay = img.copy(); arka(lay); d = kabin(img, ImageDraw.Draw(img)); img.paste(lay.crop((120, 330, 960, 1390)), (120, 330)); d = ImageDraw.Draw(img); g = 420 * acik
    for a, b in ((120, 540 - g), (540 + g, 960)):
        if b - a > 6: d.rectangle([a, 330, b, 1400], fill=tint(CELIK, 1.06), outline=INK, width=8)
    d.rectangle([108, 318, 972, 1410], outline=INK, width=12); rr(d, [440, 206, 640, 306], 16, fill=(36, 38, 50)); yaz(d, (540, 256), kat, 92, col=(250, 120, 90)); return d
def ofisbg(img):
    def ciz(l, d, p):
        kutu(d, (226, 220, 204)); d.rectangle([90, 220, 990, 600], fill=(196, 222, 234), outline=INK, width=9); r = np.random.default_rng(8)
        for k in range(8): h = r.uniform(90, 260); d.rectangle([110 + 108 * k, 596 - h, 200 + 108 * k, 596], fill=[(214, 178, 146), (180, 178, 170), (222, 200, 160)][k % 3], outline=INK, width=4)
        glow(l, (860, 330), 230, (255, 236, 170), .9); d = ImageDraw.Draw(l); [d.line([(x, 220), (x, 600)], fill=INK, width=8) for x in (390, 690)]; d.rectangle([84, 600, 996, 624], fill=CREAM, outline=INK, width=6)
    return sabit('ofis', img, ciz)[0]
def masa(d, y=1130): d.rectangle([-10, y, W + 10, 1420], fill=(170, 120, 82), outline=INK, width=9); d.rectangle([-10, y, W + 10, y + 30], fill=(190, 138, 96), outline=INK, width=6)
def ekran_(d, x, y, s=1.): d.rectangle([x - 16 * s, y - 40 * s, x + 16 * s, y], fill=(70, 74, 92), outline=INK, width=int(5 * s)); d.rounded_rectangle([x - 130 * s, y - 210 * s, x + 130 * s, y - 36 * s], int(12 * s), fill=(70, 74, 92), outline=INK, width=int(8 * s))
def kalabalik(lay, t):
    d = ofisbg(lay); [ark(d, i, x, y, .92, t, bak=b, agiz=a) for i, x, y, b, a in ((3, 250, 800, (.7, 0), .6), (1, 480, 790, (-.7, .2), 1.), (2, 820, 800, (-.5, .6), 0), (0, 650, 900, (.2, .8), .3), (4, 330, 930, (.6, .5), .4))]
def scene_asansor(t, d, img):
    d = disari(img, lambda l: adam(l, 540, 860, 1.05, t, lk=False, bak=(.2, 0), agiz=.2), 1 - ease(seg(t, C[0][1] - .25, E[0] + .1)), '0'); yakin(img, 540, 800, 1.0 + .1 * ease(seg(t, T[0], E[0]))); saat_(ImageDraw.Draw(img), '08:55')
def scene_ayna(t, d, img): u = gec(t, C[1][1] + .1, .3); ayna(img, t, 1, bak=(0, .8 * u), agiz=.3 - .7 * u, kas=.9 * u); yakin(img, 540, 490, lerp(1.85, 2.05, ease(seg(t, T[1], E[1]))))
def scene_leke(t, d, img): u = ease(seg(t, T[2] - .1, C[2][1] + .25)); ayna(img, t, 0, bak=(0, 1), agiz=-.7, kas=1.6); yakin(img, 570, lerp(740, 890, u), lerp(1.15, 2.1, u))
def scene_kapi(t, d, img): icerden(img, lambda l: kalabalik(l, t), ease(seg(t, T[3] - .05, T[3] + .6)), '7'); yakin(img, 540, 800, 1.0 + .12 * ease(seg(t, T[3], E[3])))
def scene_bastir(t, d, img):
    u = ease(seg(t, T[4] - .05, C[4][1] + .3)); d = kabinde(img); adam(d, 540, 860, 1.5, t, bak=(.6 * hs(t, .9), 0), kas=1.6, agiz=-.7); dosya(d, 540, 860, 1.5, u)
def hs(t, f=1.7): return math.sin(2 * math.pi * f * t)
GOZ = [(170, 330, 1.), (420, 250, .8), (700, 270, .9), (930, 380, 1.), (120, 640, .8), (960, 690, .85), (190, 930, .9), (900, 990, 1.)]
def gozler(d, t, u, hx=540, hy=700, ol=1.):
    """karanlıkta adama bakan gözler"""
    for i, (x, y, s) in enumerate(GOZ):
        v = clamp(u * len(GOZ) - i) * ol
        if v < .05: continue
        k = 1 if (t * .5 + i * .37) % 1 > .05 else .1; a = math.atan2(hy - y, hx - x)
        for q in (-1, 1): X = x + q * 46 * s; r, e = 38 * s, 30 * s * v * k; d.ellipse([X - r, y - e, X + r, y + e], fill=CREAM, outline=INK, width=6); e > 12 and d.ellipse([X + 14 * s * math.cos(a) - 12 * s, y + 9 * s * math.sin(a) - 12 * s, X + 14 * s * math.cos(a) + 12 * s, y + 9 * s * math.sin(a) + 12 * s], fill=INK)
def scene_kimgordu(t, d, img):
    kutu(d, NIGHT); glow(img, (540, 820), 480, (120, 140, 200), .45); d = ImageDraw.Draw(img); gozler(d, t, seg(t, T[5] - .1, T[5] + .9)); b = adam(d, 540, 900, 1.45, t, bak=(1.1 * hs(t, .55), 0), kas=1.6, agiz=-.6); dosya(d, 540, 900, 1.45); ter(d, *b, 1.45, t); yakin(img, 540, 800, 1.0 + .07 * seg(t, T[5], T[6]))
def scene_yanyan(t, d, img):          # kimse bakmıyor: herkes ekranında
    d = ofisbg(img); u = seg(t, T[6] - .3, E[6] + .8); st = abs(math.sin(u * 15)); [ark(d, i, x, 800, .74, t, bak=(0, 1), agiz=0) for i, x in ((3, 170), (1, 540), (2, 910))]; d.rectangle([-10, 950, W + 10, 1000], fill=(190, 138, 96), outline=INK, width=6); [ekran_(d, x, 956, .72) for x in (170, 540, 910)]; d.rectangle([-10, 1000, W + 10, 1420], fill=(206, 198, 180), outline=INK, width=6)
    x = lerp(120, 960, u); adam(d, x, 980 - 16 * st, 1.15, t, bak=(-.9, 0), kas=1.5, agiz=-.5); dosya(d, x, 980 - 16 * st, 1.15)
def scene_gulen(t, d, img):          # arkadaki telefonuna gülüyor
    d = ofisbg(img); ark(d, 3, 800, 800, .95, t, **{**kahkaha(t), 'bak': (-.1, 1)}) if t > C[7][0] + .2 else ark(d, 3, 800, 800, .95, t, bak=(-.1, 1), agiz=.5); d.rectangle([560, 1050, W + 10, 1420], fill=(170, 120, 82), outline=INK, width=8); telefoncuk(d, 765, 1010, 2., .1); yumruk(d, 800, 1050, .8)
    b = adam(d, 330, 930, 1.45, t, bak=(.2, 0), kas=1.6, agiz=-.6, kizar=.35); dosya(d, 330, 930, 1.45); ter(d, *b, 1.45, t, 2); [yaz(d, (900 - 70 * i, 560 - 90 * i), 'hah', 90 + 18 * i, col=KIZIL, a=gec(t, T[7] + .5 + .28 * i, .15)) for i in range(3)]
def scene_bakamaz(t, d, img):
    d = ofisbg(img); u = math.sin(math.pi * seg(t, T[8], E[8] + .5)); b = adam(d, 540, 930, 1.75, t, bak=(1.1 * u, .1), kafa=(14 * u, 0), kas=1.7, agiz=-.7, kizar=.55); dosya(d, 540, 930, 1.75); ter(d, *b, 1.75, t); yakin(img, 540, 800, 1.0 + .08 * seg(t, T[8], T[9]))
def scene_ogle(t, d, img):
    d = ofisbg(img); u = ease(seg(t, C[9][1] - .3, E[9] + .9)); [ark(d, i, x + 1000 * u * v, 830 - 14 * abs(math.sin(t * 7 + i)) * (0 < u < 1), .9, t, bak=(.9, 0), agiz=1.) for i, x, v in ((0, 420, 1.), (1, 640, 1.15), (2, 860, 1.3))]; masa(d); adam(d, 170, 900, 1.05, t, bak=(.8, 0), kas=1., agiz=-.3); dosya(d, 170, 900, 1.05); d.rectangle([-10, 1230, W + 10, 1420], fill=(170, 120, 82), outline=INK, width=9); yakin(img, 540, 800, 1.02); saat_(ImageDraw.Draw(img), '12:30')
def adammasa(img, t, x=540, s=1.45, y=880, **k): d = ofisbg(img); b = adam(d, x, y, s, t, **k); dosya(d, x, y, s); d.rectangle([-10, 1250, W + 10, 1420], fill=(170, 120, 82), outline=INK, width=9); return d, b
def scene_acdegil(t, d, img):
    g = t > C[10][2] - .1; w = 5 * math.sin(t * 40) if g and t < E[10] else 0; d, b = adammasa(img, t, x=540 + w, bak=(.5, 0) if not g else (0, 1), kas=1.2, agiz=konus(t, T[10], C[10][1]) or (-.5 if g else .5)); yakin(img, 540, 850, 1.04); balon(img, 560, 176, 1020, 350, CREAM, ['Aç değilim.'], gec(t, T[10] - .05, .2) * (1 - gec(t, C[10][2] - .2, .2)), size=112)
    d = ImageDraw.Draw(img); g and [yaz(d, (200 + 620 * i, 1010 - 40 * i), 'gurr', 130, col=KIZIL, a=gec(t, C[10][2] + .2 * i, .15)) for i in range(2)]
def ikimasa(img, t, a={}, n={}):
    d = ofisbg(img); nermin(d, **{**dict(x=790, y=850, s=1.02, t=t), **n}); adam(d, **{**dict(x=290, y=870, s=1.1, t=t), **a}); dosya(d, 290, 870, 1.1); d.rectangle([-10, 1170, W + 10, 1420], fill=(170, 120, 82), outline=INK, width=9); d.rectangle([-10, 1170, W + 10, 1198], fill=(190, 138, 96), outline=INK, width=6); d.rectangle([530, 1080, 548, 1180], fill=INK); d.rounded_rectangle([524, 760, 554, 1176], 8, fill=tint(CELIK, .9), outline=INK, width=6); return d
def scene_nermin(t, d, img): u = gec(t, C[11][1] - .1, .35); ikimasa(img, t, a=dict(bak=(0, .9), kas=1., agiz=-.3), n=dict(bak=(-.95 * u, 1 - u), kas=.9 * u, agiz=-.1)); yakin(img, lerp(540, 680, u), 820, lerp(1.0, 1.22, u)); u < .5 and rr(d := ImageDraw.Draw(img), [640, 190, 940, 330], 24, fill=CREAM) is None and yaz(d, (790, 256), 'Nermin', 110)
def scene_gozgoze(t, d, img):
    u = gec(t, T[12], .3); ikimasa(img, t, a=dict(bak=(1. * u, .9 * (1 - u)), kas=1.7, agiz=-.4), n=dict(bak=(-1, 0), kas=1.5, agiz=-.3)); yakin(img, 540, 790, lerp(1.12, 1.24, ease(seg(t, T[12], E[12]))))
def scene_onune(t, d, img): u = gec(t, C[13][1] - .05, .2); ikimasa(img, t, a=dict(bak=(1, 0), kas=1.7, agiz=-.4), n=dict(bak=(-1 + u, .95 * u), kas=1.5, agiz=-.4, kafa=(0, 12 * u), kizar=.4 * u)); yakin(img, 720, 800, 1.45)
def scene_ogordu(t, d, img):
    d, b = adammasa(img, t, bak=(.8, 0), kas=1.8, agiz=-.8, kizar=.8 * gec(t, T[14], .6)); ter(d, *b, 1.45, t); yakin(img, 540, 760, lerp(1.1, 1.5, ease(seg(t, T[14] - .2, E[14] + 1.))))
# ---------- Cornell ----------
def rozet(d, s, x0=60, x1=520, c=CREAM, k=(92, 54, 40)): rr(d, [x0, 190, x1, 340], 24, fill=c); yaz(d, ((x0 + x1) / 2, 262), s, 112, col=k)
def scene_cornell(t, d, img):
    def ciz(l, d, p):
        kutu(d, (176, 212, 232)); [d.ellipse([x, y, x + w, y + 70], fill=CREAM) for x, y, w in ((120, 430, 220), (190, 400, 150), (760, 520, 240))]; d.ellipse([-300, 900, 800, 1900], fill=(136, 172, 108), outline=INK, width=7); d.ellipse([300, 960, 1500, 2000], fill=(120, 158, 98), outline=INK, width=7)
        d.rectangle([250, 860, 560, 1120], fill=(190, 120, 92), outline=INK, width=8); d.polygon([(230, 866), (580, 866), (520, 780), (290, 780)], fill=(110, 84, 80), outline=INK, width=8); [d.rectangle([x, 920, x + 44, 1000], fill=(250, 232, 170), outline=INK, width=5) for x in (285, 355, 425, 495)]
        d.rectangle([640, 560, 800, 1180], fill=(206, 176, 146), outline=INK, width=9); d.polygon([(620, 566), (820, 566), (720, 390)], fill=(92, 120, 110), outline=INK, width=9); d.ellipse([668, 600, 772, 704], fill=CREAM, outline=INK, width=8); d.line([(720, 652), (720, 618)], fill=INK, width=7); d.line([(720, 652), (744, 664)], fill=INK, width=7); [d.rectangle([700, y, 740, y + 70], fill=(70, 66, 80), outline=INK, width=5) for y in (760, 900, 1040)]
        for x, y, s in ((120, 1130, 1.), (930, 1150, 1.2), (480, 1240, .8)): d.rectangle([x - 12 * s, y, x + 12 * s, y + 90 * s], fill=(120, 84, 58), outline=INK, width=5); d.ellipse([x - 80 * s, y - 140 * s, x + 80 * s, y + 20 * s], fill=(96, 140, 88), outline=INK, width=7)
    sabit('cornell', img, ciz); yakin(img, 620, 800, 1.02 + .12 * ease(seg(t, T[15], T[16]))); d = ImageDraw.Draw(img); rozet(d, 'Amerika', 60, 420); t > C[15][1] - .1 and rozet(d, 'Cornell', 450, 830, KIZIL, CREAM)
def ogr(d, x, y, s, t, **k): return bust(d, x, y, s, **{**dict(renk=(112, 130, 176), kil=(150, 92, 50), t=t + .4), **k})
def sarkici(d, x, y, s):
    """tişörtteki hayalî şarkıcı: kabarık sarı saç, kocaman gülüş"""
    q = lambda a, b: (x + a * s, y + b * s); d.ellipse([*q(-88, -92), *q(88, 76)], fill=(244, 206, 96), outline=INK, width=int(6 * s)); d.ellipse([*q(-54, -54), *q(54, 70)], fill=TEN, outline=INK, width=int(5 * s)); d.pieslice([*q(-58, -66), *q(58, 30)], 180, 360, fill=(244, 206, 96)); [d.ellipse([*q(g - 7, -14), *q(g + 7, 4)], fill=INK) for g in (-22, 22)]; d.pieslice([*q(-34, -4), *q(34, 54)], 0, 180, fill=BEYAZ, outline=INK, width=int(5 * s))
def tisort(d, x, y, s, a=1.):
    """kocaman tişört; (x,y) omuz hizası"""
    q = lambda a, b: (x + a * s, y + b * s); d.polygon([q(-60, -22), q(-190, 40), q(-236, 190), q(-160, 216), q(-166, 440), q(166, 440), q(160, 216), q(236, 190), q(190, 40), q(60, -22), q(0, 34)], fill=TIS, outline=INK, width=int(10 * s)); sarkici(d, x, y + 220 * s, 1.18 * s); [d.polygon([q(X + 16 * math.cos(u) * (1 if i % 2 else .45), Y + 16 * math.sin(u) * (1 if i % 2 else .45)) for i, u in enumerate(np.linspace(0, 2 * math.pi, 11)[:-1])], fill=GOLD) for X, Y in ((-124, 110), (126, 120), (-122, 350), (124, 360))]
def giyen(d, x, y, s, t, **k): b = ogr(d, x, y, s, t, **k); tisort(d, x, y, s); d.rectangle([x - 25 * s, y - 40 * s, x + 25 * s, y - 4 * s], fill=mix(AL, .72 * k.get('kizar', 0), base=TEN)); return b
def lab(img): return sabit('lab', img, lambda l, d, p: (kutu(d, (224, 212, 190)), d.rectangle([700, 260, 960, 620], fill=(150, 104, 74), outline=INK, width=9), d.ellipse([724, 430, 756, 462], fill=GOLD, outline=INK, width=5), d.rectangle([90, 280, 420, 520], fill=(92, 120, 104), outline=INK, width=9), [d.line([(130, 340 + 50 * j), (370 - 60 * j, 340 + 50 * j)], fill=CREAM, width=8) for j in range(3)]))[0]
def scene_tisort(t, d, img):
    u = ease(seg(t, C[16][1] - .2, E[16] - .1)); d = lab(img); ogr(d, 540, 880, 1.35, t, bak=(0, -.8 + 1.7 * u), kas=1.2 * u, agiz=.1 - .6 * u) if u < .97 else giyen(d, 540, 880, 1.35, t, bak=(0, 1), kas=1.3, agiz=-.5)
    if u < .97: tisort(d, 540, lerp(60, 880, u), 1.35); u > .45 and bust(img_d := ImageDraw.Draw(img), 540, 880, 1.35, (112, 130, 176), kil=(150, 92, 50), t=t + .4, bak=(0, .7), kas=1.) and tisort(img_d, 540, lerp(60, 880, u), 1.35)
def scene_sarkici(t, d, img): u = gec(t, C[17][1] - .15, .6); d = lab(img); giyen(d, 540, 880, 1.35, t, bak=(.7 * hs(t, .5) * u, 1 - u), kas=1.5, agiz=-.6, kizar=.85 * u); yakin(img, 540, lerp(1060, 860, u), lerp(1.7, 1.05, u))
def oda(img, t, g=None, a=None, bakan=None):
    def ciz(l, d, p): kutu(d, (206, 216, 206)); d.rectangle([40, 250, 300, 1390], fill=(250, 232, 190), outline=INK, width=10); d.rectangle([520, 250, 980, 500], fill=BEYAZ, outline=INK, width=9); [d.line([(570, 310 + 50 * j), (920 - 80 * j, 310 + 50 * j)], fill=GRI, width=9) for j in range(3)]
    d = sabit('oda', img, ciz)[0]; g and giyen(d, **{**dict(x=170, y=800, s=.95, t=t), **g}); [ark(d, i, x, 790, .72, t, bak=(-1, 0) if bakan == i else (0, 1), agiz=0) for i, x in ((0, 470), (1, 690), (2, 910))]; d.rectangle([360, 930, W + 10, 976], fill=(190, 138, 96), outline=INK, width=6); [d.polygon([(x - 44, 936), (x + 44, 936), (x + 56, 966), (x - 56, 966)], fill=BEYAZ, outline=INK, width=4) for x in (470, 690, 910)]
    [ark(d, i + 3, x, 1080, .84, t, bak=(0, 1), agiz=0) for i, x in ((0, 400), (1, 650), (5, 910))]; d.rectangle([260, 1250, W + 10, 1420], fill=(170, 120, 82), outline=INK, width=8); a and arastirmaci(d, **{**dict(x=170, y=880, s=1.05, t=t), **a}); return d
def arastirmaci(d, x, y, s, t, pano=True, **k):
    b = bust(d, x, y, s, **{**dict(renk=BEYAZ, kil=(120, 112, 108), sac='uzun', t=t + 2), **k}); [d.ellipse([b[0] + k.get('bak', (0, 0))[0] * 26 * s + q * 37 * s - 27 * s, b[1] - 18 * s, b[0] + k.get('bak', (0, 0))[0] * 26 * s + q * 37 * s + 27 * s, b[1] + 36 * s], outline=INK, width=int(6 * s)) for q in (-1, 1)]
    if pano: q = lambda a, c: (x + a * s, y + c * s); d.polygon([q(-76, 150), q(76, 150), q(84, 350), q(-84, 350)], fill=(150, 104, 74), outline=INK, width=int(8 * s)); d.polygon([q(-60, 168), q(60, 168), q(66, 334), q(-66, 334)], fill=BEYAZ); [d.line([q(-44, 200 + 32 * j), q(44 - 14 * j, 200 + 32 * j)], fill=GRI, width=int(6 * s)) for j in range(4)]; h = q(84, 290); kol(d, q(122, 66), h, 128 * s, BEYAZ, -1, int(56 * s)); yumruk(d, h[0], h[1], .8 * s)
    return b
def scene_oda(t, d, img): u = ease(seg(t, T[18] - .1, C[18][1] + .6)); oda(img, t, g=dict(x=lerp(-160, 170, u), bak=(.9, 0), kas=1.6, agiz=-.6, kizar=.8)); yakin(img, 540, 800, 1.0 + .05 * seg(t, T[18], T[19]))
def koridor(img): return sabit('koridor', img, lambda l, d, p: (kutu(d, (214, 200, 176)), d.rectangle([60, 300, 330, 1390], fill=(150, 104, 74), outline=INK, width=9), d.ellipse([284, 800, 314, 830], fill=GOLD, outline=INK, width=5), d.rectangle([0, 1250, W, 1390], fill=(168, 150, 124)), d.line([(0, 1250), (W, 1250)], fill=INK, width=6)))[0]
def ikikor(img, t, g={}, a={}): d = koridor(img); giyen(d, **{**dict(x=320, y=890, s=1.15, t=t, kizar=.5), **g}); arastirmaci(d, **{**dict(x=800, y=870, s=1.12, t=t), **a}); return d
def scene_disari(t, d, img): u = ease(seg(t, T[19] - .2, T[19] + .7)); ikikor(img, t, g=dict(x=lerp(60, 320, u), bak=(.8, 0), kas=1.2, agiz=-.3), a=dict(bak=(-.8, 0), agiz=konus(t, C[19][1], E[19]) or .4))
def scene_kackisi(t, d, img): u = gec(t, E[20] - .2, .5); ikikor(img, t, g=dict(bak=(.8 * (1 - u), -.9 * u), kas=1.2, agiz=-.2), a=dict(bak=(-.8, 0), agiz=konus(t, T[20], E[20]) or .3)); yakin(img, 560, 840, 1.08); balon(img, 330, 172, 1030, 400, CREAM, ['Tişörtünü kaç kişi', 'fark etti?'], gec(t, T[20] - .05, .2), size=108)
def scene_deneme(t, d, img):
    d = lab(img); u = ease(seg(t, T[21] - .2, E[21] + .5)); K = [dict(), dict(kil=SAC), dict(sac='uzun', kil=(214, 160, 70)), dict(kil=KIR), dict(sac='uzun'), dict(kil=(112, 72, 44))]
    for i, k in enumerate(K): x = 250 + 480 * i - 1650 * u; -300 < x < W + 300 and giyen(d, x, 890 - 10 * abs(math.sin(t * 6 + i)), 1., t + i, bak=(-.5, .5), kas=1.4, agiz=-.5, kizar=.7, **k)
def kafalar(d, yan, t, a=1., vur=None):
    """20 kişilik oda: yan = 'fark etti' diye yanan başlar"""
    for i in range(20):
        x, y = 190 + 175 * (i % 5), 560 + 205 * (i // 5); f = yan(i); r = 62 + 8 * f; d.ellipse([x - r, y - r, x + r, y + r], fill=mix(GOLD, f, base=(222, 216, 204)), outline=INK, width=8); d.pieslice([x - r, y - r - 2, x + r, y + r * .7], 184, 356, fill=mix(SAC, .35 + .65 * f, base=(222, 216, 204))); d.ellipse([x - r * .86, y - r * .5, x + r * .86, y + r * .62], fill=mix(GOLD, f, base=(222, 216, 204)))
        for q in (-20, 20):
            if f > .5: d.ellipse([x + q - 8, y - 6, x + q + 8, y + 14], fill=INK)
            else: d.arc([x + q - 11, y - 8, x + q + 11, y + 12], 15, 165, fill=INK, width=6)
SIRA = [7, 12, 3, 16, 10, 1, 18, 5, 14, 9]
def pano_(img, t, bas, yan): d = ImageDraw.Draw(img); kutu(d, (236, 228, 210)); kafalar(d, yan, t); rr(d, [110, 200, 970, 420], 30, fill=NIGHT); yaz(d, (540, 262), bas[0], 84, col=CREAM); yaz(d, (540, 354), bas[1], 128, col=GOLD); return d
def scene_yarisi(t, d, img): s = lambda i: gec(t, C[22][1] - .6 + .09 * SIRA.index(i), .2) if i in SIRA else 0; pano_(img, t, ('Giyenlerin tahmini', 'odanın yarısı' if t > C[22][1] - .15 else '...'), s)
def scene_odadakiler(t, d, img): oda(img, t, a=dict(bak=(.9, 0), agiz=konus(t, T[23], E[23]) or .4)); yakin(img, 540, 800, 1.04 + .04 * seg(t, T[23], T[24]))
def scene_dortte(t, d, img): s = lambda i: 0 if i not in SIRA else 1 if SIRA.index(i) < 4 else 1 - gec(t, T[24] + .12 * (SIRA.index(i) - 4), .25); pano_(img, t, ('Gerçekten gören', 'dörtte birden az' if t > C[24][0] + .35 else '...'), s)
def scene_goren(t, d, img): pano_(img, t, ('Gerçekten gören', 'dörtte birden az'), lambda i: float(i in SIRA[:4])); u = ease(seg(t, T[25] - .1, E[25] + .4)); yakin(img, lerp(540, 540, u), lerp(770, 765, u), lerp(1.0, 2.7, u))
# ---------- akşam ----------
def scene_aksam(t, d, img): d = disari(img, lambda l: (adam(l, 540, 860, 1.05, t, bak=(0, .6), kas=1., agiz=-.4), dosya(l, 540, 860, 1.05)), 1., '7', (150, 146, 160)); yakin(img, 540, 800, 1.0 + .06 * seg(t, T[26], T[27])); saat_(ImageDraw.Draw(img), '18:10', gece=True)
def scene_girer(t, d, img):
    g = C[27][1] - .1; u = ease(seg(t, g, g + .9)); ac = 1 - .62 * ease(seg(t, T[27] - .1, g)) + .62 * ease(seg(t, g - .05, g + .3)) - .9 * ease(seg(t, E[27] + .35, E[27] + .95))
    def ic(l): adam(l, lerp(540, 380, u), 860, 1., t, bak=(.9 * u, .6 * (1 - u)), kas=1.5, agiz=-.5); dosya(l, lerp(540, 380, u), 860, 1.); u > 0 and nermin(l, lerp(1050, 710, u), 860, .98, t, bak=(-.3, .6), kas=.8, agiz=-.3)
    disari(img, ic, clamp(ac), '7', (150, 146, 160))
def ikili(img, t, a={}, n={}, dos=1., g=0, lk=True):
    d = kabinde(img); nermin(d, **{**dict(x=790, y=870, s=1.15, t=t), **n}); A = {**dict(x=290, y=880, s=1.18, t=t), **a}; b = adam(d, **A); dos > .02 and dosya(d, A['x'], A['y'], A['s'], dos, g); return d, b
def scene_sarilir(t, d, img): u = gec(t, C[28][1] - .1, .3); d, b = ikili(img, t, a=dict(bak=(.9 * u, -.3 * (1 - u)), kas=1.7, agiz=-.6, kizar=.4), n=dict(bak=(.3, .7), kas=1., agiz=-.3), g=3 * math.sin(t * 20)); ter(d, *b, 1.18, t); yakin(img, 420, 820, 1.08 + .1 * u)
def scene_gordun(t, d, img): ikili(img, t, a=dict(bak=(.95, 0), kas=1.7, agiz=konus(t, T[29], E[29]) or -.5, kizar=.5), n=dict(bak=(-.9 * gec(t, E[29] - .2, .25), .4), kas=1.3, agiz=-.3)); yakin(img, 540, 820, 1.06); balon(img, 60, 176, 620, 400, CREAM, ['Gördün,', 'değil mi?'], gec(t, T[29] - .05, .2), size=118)
def scene_one(t, d, img): u = gec(t, C[30][1] - .1, .5); ikili(img, t, a=dict(bak=(.95, 0), kas=1.7, agiz=-.5, kizar=.5), n=dict(bak=(-.5 * (1 - u), u), kafa=(0, 20 * u), kas=1.6, agiz=-.6)); yakin(img, 720, 830, 1.1 + .25 * u)
def scene_sabahtan(t, d, img): o = t > C[31][2] - .12; ikili(img, t, a=dict(bak=(.95, 0), kas=1.4, agiz=-.2, kizar=.4), n=dict(bak=(-.8, .2) if not o else (.2, .9), kas=1.5, agiz=konus(t, T[31], C[31][1]) or konus(t, C[31][2], E[31]) or -.4)); yakin(img, 580, 830, 1.08); balon(img, 330, 172, 1030, 350 if o else 400, CREAM, ['Anladım zaten.'] if o else ['Sabahtan beri', 'bana bakıyorsun.'], gec(t, C[31][2] - .12 if o else T[31] - .05, .2), size=112)
def scene_neyi(t, d, img): d = kabinde(img); adam(d, 540, 900, 1.6, t, bak=(.8, 0), kas=.4, kafa=(10 * gec(t, T[32], .3), 0), agiz=2. if t < E[32] else .0); dosya(d, 540, 900, 1.6, .96); balon(img, 620, 178, 1000, 370, CREAM, ['Neyi?'], gec(t, T[32] - .05, .15), size=150)
def scene_ayak(t, d, img): u = gec(t, C[33][1] - .2, .45); d = kabinde(img); nermin(d, 540, 820, 1.4, t, bak=(-.2, lerp(.2, 1, u)), kafa=(0, 14 * u), kas=1.5, agiz=-.5); h = (lerp(760, 850, u), lerp(1130, 1230, u)); kol(d, (712, 912), h, 190, TEAL, -1, 80); yumruk(d, *h, 1.2); cizgi(d, [(h[0], h[1] + 30), (h[0] + 4, h[1] + 104)], 34); cizgi(d, [(h[0], h[1] + 30), (h[0] + 4, h[1] + 104)], 18, TEN); d.line([(960, 1180), (960, 1330), (925, 1295), (960, 1330), (995, 1295)], fill=KIZIL, width=16, joint='curve') if u > .6 and t % .6 < .4 else None; yakin(img, 540, lerp(780, 900, u), lerp(1.0, 1.12, u))
def pabuc(d, x, y, s, c, toka):
    """yandan ayakkabı, burnu sağda"""
    q = lambda a, b: (x + a * s, y + b * s); d.polygon([q(-96, -560), q(-10, -560), q(-16, -120), q(-104, -120)], fill=TEN, outline=INK, width=int(10 * s)); d.polygon([q(-150, 0), q(-156, -130), q(-110, -170), q(-60, -100), q(20, -108), q(120, -64), q(190, -30), q(196, 0)], fill=c, outline=INK, width=int(10 * s)); d.rectangle([*q(-156, -4), *q(-92, 44)], fill=tint(c, .6), outline=INK, width=int(7 * s)); d.rounded_rectangle([*q(-100, -6), *q(200, 18)], int(8 * s), fill=tint(c, .6), outline=INK, width=int(7 * s)); d.line([q(-90, -70), q(60, -52)], fill=tint(c, 1.9), width=int(7 * s)); toka and d.rectangle([*q(36, -96), *q(84, -56)], fill=GOLD, outline=INK, width=int(6 * s))
def scene_pabuc(t, d, img):
    def ciz(l, d, p): kutu(d, CELIK); [d.line([(x, 150), (x, 1000)], fill=tint(CELIK, .86), width=6) for x in range(90, W, 180)]; d.rectangle([0, 960, W, 1390], fill=(96, 92, 100)); d.line([(0, 960), (W, 960)], fill=INK, width=8)
    d = sabit('zemin_', img, ciz)[0]; pabuc(d, 330, 1290, 1.45, (46, 44, 50), True); pabuc(d, 760, 1150, 1.35, (52, 82, 170), False); yakin(img, 540, 1000, 1.0 + .06 * seg(t, T[34], T[35])); a, b = gec(t, C[34][0] + .5, .2), gec(t, C[34][1] - .05, .2)
    balon(img, 60, 190, 400, 340, (46, 44, 50), [''], a); balon(img, 560, 190, 1010, 340, (52, 82, 170), [''], b); katman(img, lambda l, p, q: yaz(l, (230, 262), 'siyah', 116, col=CREAM), a); katman(img, lambda l, p, q: yaz(l, (785, 262), 'lacivert', 116, col=CREAM), b)
def scene_indirir(t, d, img): u = 1 - ease(seg(t, C[35][1] - .2, E[35] + .3)); ikili(img, t, a=dict(bak=(.3, 1 - u), kas=.9, agiz=-.1), n=dict(bak=(-.6, .1), kas=.8, agiz=-.1), dos=u); yakin(img, 400, 860, 1.15)
def scene_bakar(t, d, img): u = gec(t, T[36], .4); ikili(img, t, a=dict(bak=(.9, 0), kas=1., agiz=.1), n=dict(bak=(-1, lerp(-.1, .9, u)), kas=.8 * u, agiz=.0), dos=0); yakin(img, 540, 850, 1.05 + .08 * u)
def scene_nezaman(t, d, img): s = t > E[37] + .35; ikili(img, t, a=dict(kas=.3, **kahkaha(t)) if s else dict(bak=(.9, 0), kas=.6, agiz=.3), n=dict(kas=.3, **kahkaha(t + .1)) if s else dict(bak=(-1, .6), kas=-.2, agiz=konus(t, T[37], E[37]) or .3), dos=0); yakin(img, 540, 830, 1.05); balon(img, 400, 172, 1030, 400, CREAM, ['O ne zaman', 'oldu?'], gec(t, T[37] - .05, .2), size=118)
def lobi(img):
    def ciz(l, d, p): kutu(d, (236, 216, 180)); d.rectangle([150, 230, 930, 900], fill=(238, 166, 120), outline=INK, width=10); glow(l, (540, 700), 330, (255, 220, 150), .9); d = ImageDraw.Draw(l); r = np.random.default_rng(5); [d.rectangle([160 + 96 * k, 890 - (h := r.uniform(120, 330)), 250 + 96 * k, 890], fill=(150, 110, 120), outline=INK, width=4) for k in range(8)]; [d.line([(x, 230), (x, 900)], fill=INK, width=9) for x in (410, 670)]; d.rectangle([0, 1180, W, 1390], fill=(206, 184, 150)); d.line([(0, 1180), (W, 1180)], fill=INK, width=6)
    return sabit('lobi', img, ciz)[0]
def telli(d, i, x, y, s, t, **k): ark(d, i, x, y, s, t, **{**dict(bak=(0, 1), kafa=(0, 10), agiz=0), **k}); telefoncuk(d, x + 10 * s, y + 170 * s, 2.1 * s); yumruk(d, x + 40 * s, y + 220 * s, .8 * s); glow
def lobide(d, t, k=0.): [telli(d, i, x - 60 * k, y, s, t) for i, x, y, s in ((3, 190, 760, .74), (1, 420, 740, .72), (2, 660, 750, .72), (0, 900, 760, .76))]
def scene_zemin(t, d, img): icerden(img, lambda l: lobide(lobi(l), t), ease(seg(t, C[38][1] - .1, C[38][1] + .7)), '0'); yakin(img, 540, 800, 1.0 + .08 * ease(seg(t, T[38], T[39])))
def koltuk(d, x, y, s, u):
    """dosya göğüsten sol koltuk altına iner"""
    cx, cy, a = lerp(x + 14 * s, x - 150 * s, u), y + lerp(330, 250, u) * s, lerp(0, .16, u); q = lambda p, r: (cx + (p * math.cos(a) - r * math.sin(a)) * s, cy + (p * math.sin(a) + r * math.cos(a)) * s); w = lerp(126, 92, u); d.polygon([q(-w, -120), q(w, -120), q(w, 130), q(-w, 130)], fill=DOSYA, outline=INK, width=int(9 * s)); h = (cx - 6 * s, cy + 84 * s); kol(d, (x - 122 * s, y + 66 * s), h, 132 * s, BEYAZ, 1, int(56 * s)); yumruk(d, *h, .84 * s)
def scene_koltuk(t, d, img): u = ease(seg(t, T[39], C[39][1] + .5)); d = lobi(img); lobide(d, t); adam(d, 540, 900, 1.4, t, bak=(.2, lerp(.7, 0, u)), agiz=.2 + .6 * u, kas=.5 * (1 - u)); koltuk(d, 540, 900, 1.4, u)
def scene_yanyana(t, d, img): d = lobi(img); k = t - T[40]; lobide(d, t, .6 * k); b = 12 * abs(math.sin(t * 5)); nermin(d, 770, 890 - b, 1.2, t, bak=(-.5, 0), agiz=1.); adam(d, 340, 900 - 12 + b, 1.22, t, bak=(.5, 0), agiz=1.); koltuk(d, 340, 888 + b, 1.22, 1); yakin(img, 540, 820, 1.03)
def scene_kimse(t, d, img):          # kalabalık önde: herkes telefonunda, ikisi arkadan geçiyor
    d = lobi(img); u = seg(t, T[41] - .5, OLAY['kapanis'] + .6); x = lerp(60, 800, u); b = 9 * abs(math.sin(t * 5)); nermin(d, x + 260, 690 - b, .9, t, bak=(.5, 0), agiz=1.); adam(d, x, 696 - 9 + b, .92, t, bak=(.5, 0), agiz=1.); koltuk(d, x, 687 + b, .92, 1); [telli(d, i, X, Y, s, t) for i, X, Y, s in ((4, 130, 1180, .95), (3, 410, 1205, 1.), (1, 700, 1185, .95), (2, 970, 1205, 1.))]
# ---------- kapanış: takip daveti + yorum sorusu ----------
DAVET, SORU = ["Her akşam 20:00'de", 'yeni bir hikâye'], ['Bütün gün sakladığın', 'şey neydi?']
_KAPANIS = []
def kapanis(img, t):
    a = OLAY['kapanis']; u = ease(seg(t, a, a + .5))
    if u <= 0: return img
    if not _KAPANIS:
        k = Image.new('RGBA', (W, H), (26, 32, 54, 255)); d = ImageDraw.Draw(k); d.rounded_rectangle([90, 300, 990, 1560], 40, fill=CREAM, outline=INK, width=11); [d.line([(130, y), (950, y)], fill=(214, 222, 230), width=4) for y in range(430, 1540, 110)]; [d.ellipse([x - 17, 330, x + 17, 364], fill=(26, 32, 54)) for x in range(170, 940, 92)]
        d.polygon([(470, 470), (610, 470), (586, 552), (604, 640), (476, 640), (494, 552)], fill=(176, 72, 40), outline=INK, width=9); d.ellipse([430, 626, 650, 668], fill=BEYAZ, outline=INK, width=8); [d.arc([x - 14, 390, x + 14, 430], 90, 270, fill=GRI, width=6) or d.arc([x - 14, 426, x + 14, 466], 270, 90, fill=GRI, width=6) for x in (510, 560)]
        [yaz(d, (540, 780 + 122 * i), s, 112) for i, s in enumerate(DAVET)]; d.line([(300, 1010), (780, 1010)], fill=mix(INK, .4), width=5); _KAPANIS.append(k)
    k = _KAPANIS[0].copy(); d = ImageDraw.Draw(k); v = gec(t, a + 1.2, .5)
    if v > 0: katman(k, lambda ld, p, l: (ld.rounded_rectangle([140, 1070, 940, 1370], 44, fill=GOLD + (255,), outline=INK, width=8), ld.polygon([(300, 1364), (380, 1364), (300, 1446)], fill=GOLD + (255,)), ld.line([(300, 1366), (300, 1446), (380, 1368)], fill=INK, width=8), [yaz(ld, (540, 1166 + 106 * i), s, 96) for i, s in enumerate(SORU)]), v)
    return Image.blend(img, k, u)
# ---------- kapak + kanca ----------
KAPAK_YAZI, KAPAK_ALT = 'SAKLAMAK', 'Kafka Çay Evi Notları'
KANCA = ['Elalem', 'ne der?']
_KAPAK = []
def kapak_img():
    """durağan kapak (Utanmak düzeni); ilk ve son kare aynı"""
    if _KAPAK: return _KAPAK[0]
    KZ = (26, 32, 54); img = Image.new('RGBA', (W, H), KZ + (255,)); glow(img, (532, 1080), 470, (255, 214, 140), .5); d = ImageDraw.Draw(img)
    for (x, y, s) in ((170, 700, .95), (890, 690, .95), (160, 950, .8), (905, 940, .8), (170, 1190, .9), (895, 1180, .9)):
        for q in (-1, 1): X = x + q * 42 * s; r = 36 * s; d.ellipse([X - r, y - r * .8, X + r, y + r * .8], fill=CREAM, outline=INK, width=6); g = 12 * (1 if x < 532 else -1); d.ellipse([X + g - 12 * s, y - 12 * s, X + g + 12 * s, y + 12 * s], fill=INK)
    b = adam(d, 532, 1040, 1.42, .5, bak=(.9, 0), kas=1.7, agiz=-.7, kizar=.45); dosya(d, 500, 1110, 1.32); ter(d, *b, 1.42, .9, 2)
    d.rectangle([0, 1420, W, H], fill=KZ); d.rectangle([0, 0, 52, H], fill=(18, 22, 40)); d.line([(54, 0), (54, H)], fill=(60, 74, 108), width=4)
    for i, s in enumerate(KANCA): w = d.textlength(s, font=FKK); d.text((532 - w / 2, 196 + i * 180), s, font=FKK, fill=GOLD if i == 0 else CREAM)
    d.rectangle([1010, 0, 1028, H], fill=(181, 72, 60)); d.rectangle([1028, 0, W, H], fill=KZ)
    pen = Pen(d, 6); pen.poly([(170, 1400), (900, 1392), (904, 1640), (166, 1646)], fill=(246, 240, 226), w=7); yaz(d, (535, 1488), KAPAK_YAZI, 150); pen.line([(300, 1568), (770, 1566)], 4, mix(INK, .5)); yaz(d, (535, 1604), KAPAK_ALT, 48, col=(90, 80, 70))
    _KAPAK.append(img); return img
def kapak_ust(img, t):
    if t >= T[0] - .10: return img
    return Image.blend(img, kapak_img(), 1 - ease(seg(t, *OLAY['kapak'])))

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
        endfade = 1 - seg(t, OLAY['kapanis'] - .3, OLAY['kapanis']) if last else 1 - seg(t, nxt - .3, nxt)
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
                    key = w.strip(',.;:!?"').lower() in KEY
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
    if t < T[0] - .24: img = kapak_img()
    else:
        img = scene_z(ad, b, t)
        if b >= GIRIS and t < b + .5: img = Image.blend(scene_z(*SC[idx - 1], t), img, ease(seg(t, b, b + .5)))
        img = img.convert('RGBA'); img = kapanis(img, t)
        if t > DUR - 1.4: img = Image.blend(img, kapak_img(), ease(seg(t, DUR - 1.4, DUR - .3)))      # döngü: son kare = ilk kare
        img = kapak_ust(img, t)
    subtitle(img, t)
    return img.convert('RGB')

def init():
    global PAPERS, FT, FK, FKB, FKK
    PAPERS = [paper(s) for s in (1, 2, 3)]
    FT = ImageFont.truetype(os.path.join(HERE, 'fonts/Nunito.ttf'), 62); FT.set_variation_by_axes([800])
    FKB = ImageFont.truetype(os.path.join(HERE, 'fonts/Nunito.ttf'), 118); FKB.set_variation_by_axes([900])
    FKK = ImageFont.truetype(os.path.join(HERE, 'fonts/Nunito.ttf'), 150); FKK.set_variation_by_axes([900])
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
