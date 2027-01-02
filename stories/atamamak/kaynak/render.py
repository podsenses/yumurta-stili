# Atamamak arka planı (1080x1920, 24 fps): kağıt + yer çizgisi + altyazı. Ressam klasik render.py'nin genel hâli.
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
# Atamamak: sahneler ----------------
NIGHT = (30, 38, 66); GOLD = (250, 214, 120); CREAM = (250, 246, 236); TEN = (246, 238, 224); SAC = (60, 42, 36); BEYAZ = (248, 248, 246); MONTK = (176, 116, 30)
EKRAN = (190, 214, 255); GOMLEK = (78, 128, 178); KIZIL = (206, 88, 74); GRI = (176, 172, 166); LACI = (44, 60, 98); YESIL = (104, 146, 104); AL = (232, 112, 92); HARDAL = (206, 146, 62); KIR = (120, 112, 108); TOPRAK = (226, 184, 128)

def olaylar():
    return {'kapak': [T[0] - .24, T[0] - .10], 'atla': E[5] - .05, 'al': E[24] + .55, 'akor': [T[25] - 1.15, T[27] - 1.5], 'kapanis': E[28] + 1.2}
OLAY = olaylar(); GIRIS = T[0]
_S = lambda ad, i, f=.1: [(n, T[i + k] - f) for k, n in enumerate(ad.split())]
SC = [('isyan', 0)] + _S('neyapti kutuyu eski herseyi atarim', 1, .05) + [('atlar', OLAY['atla'])] + _S('gitar', 6, .05) + _S('baska neyim duvar cay enson gecenyaz kizin onbir tel vakit onbirsene atayim atamazsin calanhal benim ugramadi karina telal', 7) + [('al', OLAY['al'])] + _S('devam karisi oldu', 26, .15)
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

# ---------- Atamamak: oda, kutu, gitar ----------
from gitar import gitar as _gitar
KUTU = (206, 166, 116); BANT = (236, 218, 176); DUVAR = (92, 98, 130); KAZAK = (88, 124, 150); MASA = (176, 124, 84)
KIM = 'AGAAGAGAGGGGAGAGAGAGGAGGGAGKA'
_a = os.path.join(HERE, 'agiz.npy'); AGIZ = np.load(_a) if os.path.exists(_a) else np.zeros(1)
def dudak(t, kim, rest=0.):
    """ağız açıklığı sesin yüksekliğinden; sırası değilse rest"""
    g = max([i for i in range(NG) if t >= T[i] - .05] or [0]); i = int(t * FPS)
    if KIM[g] != kim or t > E[g] + .1 or i >= len(AGIZ): return rest
    v = float(AGIZ[max(0, i - 1):i + 2].mean()); return 1.55 + 1.15 * v if v > .14 else rest
def G(d, x, y, s, t, **k): return _gitar(globals(), d, x, y, s, t, **k)
def adam(d, x, y, s, t, rest=0., **k): return bust(d, x, y, s, **{**dict(renk=KAZAK, t=t, agiz=dudak(t, 'A', rest)), **k})
def koli(d, x0, y0, x1, y1, yazi=None, bant_=1., size=70):
    d.rectangle([x0, y0, x1, y1], fill=KUTU, outline=INK, width=9); m = (x0 + x1) / 2; w = (x1 - x0) * .075
    d.rectangle([m - w, y0, m + w, y0 + (y1 - y0) * .55 * bant_], fill=BANT, outline=INK, width=5)
    if yazi: d.rounded_rectangle([m - size * 2.3, y1 - size * 1.75, m + size * 2.3, y1 - size * .45], 12, fill=CREAM, outline=INK, width=5); yaz(d, (m, y1 - size * 1.1), yazi, size)
def salon(img):
    def ciz(l, d, p):
        kutu(d, DUVAR); d.rectangle([60, 230, 400, 640], fill=(34, 42, 74), outline=INK, width=10); r = np.random.default_rng(4)
        for k in range(5): h = r.uniform(80, 220); d.rectangle([68 + 65 * k, 634 - h, 128 + 65 * k, 634], fill=(52, 60, 92)); [d.rectangle([80 + 65 * k + 22 * q, 650 - h + 34 * v, 90 + 65 * k + 22 * q, 664 - h + 34 * v], fill=GOLD) for q in range(2) for v in range(int(h // 40)) if r.random() > .45]
        d.ellipse([300, 270, 350, 320], fill=CREAM); d.line([(230, 230), (230, 640)], fill=INK, width=8); d.rectangle([48, 640, 412, 664], fill=CREAM, outline=INK, width=6)
        glow(l, (790, 560), 560, (255, 222, 150), .62); d = ImageDraw.Draw(l)
        d.rectangle([0, 1240, W, 1390], fill=(120, 92, 78)); d.line([(0, 1240), (W, 1240)], fill=INK, width=7); koli(d, -60, 820, 130, 1030); koli(d, -40, 1030, 190, 1250)
        d.ellipse([782, 226, 798, 242], fill=INK)
    return sabit('salon', img, ciz)[0]
def sehpa(d, y=1180, x0=500): d.rectangle([x0 + 50, y + 40, x0 + 90, 1420], fill=MASA, outline=INK, width=8); d.rectangle([x0, y, W + 20, y + 44], fill=tint(MASA, 1.1), outline=INK, width=9)
def demlik(d, x, y, s, a=0.):
    """çaydanlık; a: eğim (radyan, sola döker)"""
    c, n = math.cos(-a), math.sin(-a); q = lambda p, r: (x + (p * c - r * n) * s, y + (p * n + r * c) * s); w = int(8 * s)
    d.line([q(60, -70), q(118, -78), q(112, -14), q(58, -18)], fill=INK, width=int(20 * s), joint='curve'); d.polygon([q(-50, -50), q(-122, -96), q(-108, -108), q(-46, -84)], fill=CELIK, outline=INK, width=w); d.polygon([q(-52, 0), q(-66, -50), q(-44, -98), q(44, -98), q(66, -50), q(52, 0)], fill=CELIK, outline=INK, width=w); d.polygon([q(-36, -98), q(-20, -118), q(20, -118), q(36, -98)], fill=CELIK, outline=INK, width=w); d.ellipse([q(0, -126)[0] - 11 * s, q(0, -126)[1] - 11 * s, q(0, -126)[0] + 11 * s, q(0, -126)[1] + 11 * s], fill=INK); return q(-116, -104)
CELIK = (190, 198, 206)
GX, GY, GS = 800, 1180, .9                      # gitarın sehpadaki yeri
def iki(img, t, a={}, g={}, b1=True, b2=True):
    """ana plan: solda kutunun başında adam, sağda sehpada gitar, iki bardak çay"""
    d = salon(img); A = {**dict(x=270, y=800, s=1.12, t=t), **a}; b = adam(d, **A); koli(d, 60, 1080, 480, 1420, 'Lazım olur', size=74); sehpa(d)
    G(d, **{**dict(x=GX, y=GY, s=GS, t=t, agiz=dudak(t, 'G', .5), bacak=False, elB=(650, 1110), elA=(955, 1110)), **g})
    b1 and bardak(d, 585, 1182, .95, 1., t); b2 and bardak(d, 1010, 1182, .95, .7, t + 1); return d, b
def adamyakin(img, t, x=500, **k): d = salon(img); b = adam(d, x, 900, 1.6, t, **k); koli(d, 120, 1250, 880, 1460); return d, b
def gitaryakin(img, t, x=560, **k): d = salon(img); G(d, x, 1290, 1.3, t, **{**dict(agiz=dudak(t, 'G', .4), bacak=False, elB=(330, 1190), elA=(800, 1190)), **k}); d.rectangle([-10, 1290, W + 10, 1420], fill=MASA, outline=INK, width=9); return d
# açılış: dert yanıyor, karşıdaki ses kim belli değil; gitar duvarda cansız
def titre(t, kim): return 9 * math.sin(t * 47) * (dudak(t, kim, 0) > 1)
def ofke(img, t, x, y, a=1.):
    d = ImageDraw.Draw(img); k = 1 + .12 * math.sin(t * 16)
    for q_ in range(4): u = q_ * math.pi / 2 + .78; X, Y = x + 44 * k * math.cos(u), y + 44 * k * math.sin(u); d.line([(X + 42 * math.cos(u + .9), Y + 42 * math.sin(u + .9)), (X - 6 * math.cos(u), Y - 6 * math.sin(u)), (X + 42 * math.cos(u - .9), Y + 42 * math.sin(u - .9))], fill=KIZIL, width=15, joint='curve')
def duvarda(d, t, **k): G(d, 790, 1005, .78, t, **{**dict(yuz=0, kollar=False, bacak=False), **k})
def dagin(d):          # "çöp ev": üst üste koliler
    for x0, y0, x1, y1 in ((560, 1040, 760, 1250), (770, 1090, 990, 1260), (600, 900, 740, 1040), (930, 960, 1100, 1090)): koli(d, x0, y0, x1, y1)
def scene_isyan(t, d, img):
    d = salon(img); duvarda(d, 0); dagin(d); el = 60 * math.sin(t * 13); b = adam(d, 330, 830, 1.25, t, bak=(.2, 0), kas=-1.3, rest=-.6, kafa=(5 * math.sin(t * 17), 0)); kol(d, (482, 912), (600, 730 + el), 150, KAZAK, 1, 72); yumruk(d, 600, 730 + el, .95); kol(d, (178, 912), (70, 740 - el), 150, KAZAK, -1, 72); yumruk(d, 70, 740 - el, .95); koli(d, 60, 1130, 600, 1440); ofke(img, t, 520, 470); yakin(img, 430, 800, 1.05 + .1 * seg(t, T[0], E[0]))
def scene_neyapti(t, d, img): d = salon(img); duvarda(d, 0, tit=dudak(t, 'G') > 1); dagin(d); adam(d, 290, 830, 1.2, t, bak=(.1, 0), kas=-1., rest=-.5); koli(d, 40, 1130, 540, 1440); yakin(img, 560, 800, 1.04)
def scene_kutuyu(t, d, img):
    kutu(d, DUVAR); glow(img, (540, 700), 520, (255, 222, 150), .6); d = ImageDraw.Draw(img); d.rectangle([0, 1180, W, 1400], fill=(120, 92, 78)); d.line([(0, 1180), (W, 1180)], fill=INK, width=7); w = 9 * math.sin(t * 30) * (1 - seg(t, T[2], T[2] + .5)); koli(d, 190 + w, 560, 890 + w, 1250, 'Lazım olur', size=140); [d.line([(190 + w, 640 + 60 * k), (890 + w, 600 + 60 * k)], fill=BANT, width=30) for k in range(3)]
    for i in range(3):
        v = gec(t, T[2] + .12 + .22 * i, .12)
        if v > 0: katman(img, lambda l, p, z: (l.rounded_rectangle([170 + 260 * i, 300 - 40 * (1 - v), 390 + 260 * i, 420 - 40 * (1 - v)], 18, fill=(KIZIL if i == 2 else CREAM) + (255,), outline=INK, width=7), yaz(l, (280 + 260 * i, 358 - 40 * (1 - v)), f'{i + 1}. ev', 84, col=CREAM if i == 2 else INK)), v)
    yakin(img, 540, 780, 1.0 + .07 * seg(t, T[2], E[2]))
def scene_eski(t, d, img):
    o = t > C[3][1] - .08; d, b = adamyakin(img, t, **(dict(bak=(.9 * math.sin(t * 11), -.9), kas=.9, kafa=(20 * math.sin(t * 15), 6 * math.cos(t * 15)), rest=.6) if o else dict(bak=(.1, .9), kas=-1.4, rest=-.7))); o or ofke(img, t, 760, 520); yakin(img, 510, 780, 1.16 if o else 1.05)
    o and balon(img, 590, 176, 1040, 350, CREAM, ['Lazım oluuur...'], gec(t, C[3][1] - .05, .12), size=92)
def scene_herseyi(t, d, img): u = ease(seg(t, T[4] - .05, E[4])); g = t > E[4] - .3; d = salon(img); duvarda(d, 0, yuz=1 if g else 0, bak=(-.9, 0), kas=-.6, agiz=0, tit=1); adam(d, 290, 830, 1.2, t, bak=(-.3, .2), kas=-.6, rest=-.3); koli(d, 40, 1130, 540, 1440); yakin(img, lerp(600, 760, u), 760, lerp(1.05, 1.45, u))
def scene_atarim(t, d, img): d = salon(img); duvarda(d, 0, yuz=1, bak=(-.9, 0), kas=-1.1, agiz=-.3); adam(d, 330, 830, 1.3, t, bak=(-.5, -.5), kas=-.3, kafa=(0, -8), rest=.8); koli(d, 40, 1130, 640, 1440); yakin(img, 480, 790, 1.06)
BEL = dict(elB=(672, 1052), elA=(928, 1052))          # eller belde
def scene_atlar(t, d, img):
    a = OLAY['atla']; u = seg(t, a, a + .42); v = ease(seg(t, a + .42, a + .62)); d = salon(img); sok = gec(t, a + .3, .1); sar = 16 * math.sin(t * 60) * (1 - seg(t, a + .42, a + .7)) * (u >= 1)
    adam(d, 270 - 20 * sok, 800 + sar, 1.12, t, bak=(.95 * sok, 0), kas=1.5 * sok, rest=2. if sok > .5 else .8, kafa=(-18 * sok, 0)); koli(d, 60, 1080 + sar, 480, 1420, 'Lazım olur', size=74); sehpa(d, 1180 + sar)
    G(d, lerp(790, GX, u), lerp(1005, GY, u) - 200 * math.sin(math.pi * u) + sar, lerp(.78, GS, u) * (1 - .07 * math.sin(math.pi * v)), t, bak=(-.95, 0), agiz=-.6, kas=-1.4, aci=.12 * math.sin(2 * math.pi * u), bacak=u < 1, tit=1 - v, **(BEL if u >= 1 else {}))
def scene_gitar(t, d, img): gitaryakin(img, t, x=560 + titre(t, 'G'), bak=(-.9, 0), kas=-1.5, agiz=dudak(t, 'G', -.6), elB=(385, 1110), elA=(735, 1110)); ofke(img, t, 850, 420); yakin(img, 560, lerp(900, 1040, gec(t, T[6] - .05, .15)), lerp(1.1, 1.5, gec(t, T[6] - .05, .15)))
def scene_neyim(t, d, img):
    o = t > C[8][1] - .1
    if o: iki(img, t, a=dict(bak=(.95, 0), kas=1.6, rest=-.5, x=250, kafa=(-14, 0)), g=dict(x=GX - 30 + titre(t, 'G'), bak=(-.95, 0), kas=-1.5, agiz=dudak(t, 'G', -.6), elB=(560, lerp(1000, 900, abs(math.sin(t * 9)))), elA=(905, 1052)), b1=False, b2=False); ofke(img, t, 960, 560); yakin(img, 560, 840, 1.06 + .06 * seg(t, C[8][1], E[8]))
    else: gitaryakin(img, t, x=560 + titre(t, 'G'), bak=(-.8, 0), kas=-1.5, agiz=dudak(t, 'G', -.6), elB=(385, 1110), elA=(735, 1110)); ofke(img, t, 850, 420); yakin(img, 560, 1000, 1.3)
def scene_duvar(t, d, img):          # üç ev, üç duvar: aynı gitar, üç çivi
    n = min(3, 1 + int(clamp((t - T[9]) / max(.1, (E[9] - T[9]) * .33), 0, 2.99)))
    for i, c in enumerate(((150, 120, 110), (104, 132, 120), DUVAR)):
        if i < n: d.rectangle([360 * i, 150, 360 * i + 360, 1400], fill=c, outline=INK, width=8); d.rectangle([360 * i, 1240, 360 * i + 360, 1400], fill=(120, 92, 78), outline=INK, width=8); d.ellipse([360 * i + 172, 372, 360 * i + 188, 388], fill=INK); G(d, 360 * i + 180, 1080, .72, t + i, yuz=1, kollar=False, bacak=False, kas=-1.5, agiz=-.7, bak=(0, .3), kopuk=i > 0); yaz(d, (360 * i + 180, 260), f'{i + 1}. ev', 104, col=CREAM)
        else: d.rectangle([360 * i, 150, 360 * i + 360, 1400], fill=(40, 42, 60))
def scene_cay(t, d, img):          # sinirli sinirli çay koyar
    dok = t - T[10] - .05; p = ease(seg(dok, 0, .3)) * (1 - ease(seg(dok, 1.55, 1.8))); d = salon(img); adam(d, 270, 800 + 40 * gec(t, T[10] + .3, .3), 1.12, t, bak=(.9, .5), kas=1.4, rest=-.3); koli(d, 60, 1080, 480, 1420, 'Lazım olur', size=74); sehpa(d); G(d, GX, GY, GS, t, bak=(-.9, .4 * p), kas=-1., agiz=dudak(t, 'G', -.4), bacak=False, elB=(lerp(640, 690, p), lerp(1100, 1010, p)), elA=(955, 1110)); bardak(d, 585, 1182, .95, clamp(seg(dok, .35, 1.45), .02), t); uc = demlik(d, 712, lerp(1180, 1062, p), .8, .5 * p)
    if .35 < dok < 1.5: d.line([(uc[0], uc[1]), (uc[0] - 8, uc[1] + 10), (588, 1150)], fill=(176, 72, 40), width=11, joint='curve')
    yakin(img, 600, 850, 1.08)
def scene_baska(t, d, img): u = gec(t, T[7], .3); adamyakin(img, t, bak=(.9 - 1.5 * u, .1), kas=-.4, rest=-.3); yakin(img, 520, 760, 1.05)
def scene_enson(t, d, img): iki(img, t, a=dict(bak=(.9, 0), kas=.6, rest=-.1), g=dict(bak=(-.95, 0), kas=-1.1, x=GX + titre(t, 'G'))); yakin(img, lerp(560, 720, ease(seg(t, T[11], E[11]))), 840, lerp(1.05, 1.25, ease(seg(t, T[11], E[11]))))
def scene_gecenyaz(t, d, img): d, b = adamyakin(img, t, bak=(1.1 * hs(t, .8), -.5), kas=1., rest=.5); ter(d, *b, 1.6, t); yakin(img, 510, 740, 1.12)
def hs(t, f=1.7): return math.sin(2 * math.pi * f * t)
def ter(d, bx, by, s, t, n=1):
    for i in range(n): u = (t * .8 + i * .5) % 1; x, y = bx + (78 - 160 * i) * s, by + (-50 + 70 * u) * s; d.polygon([(x, y - 22 * s), (x + 11 * s, y + 4 * s), (x - 11 * s, y + 4 * s)], fill=(140, 196, 236)); d.ellipse([x - 11 * s, y - 6 * s, x + 11 * s, y + 15 * s], fill=(140, 196, 236))
# 7: anı: emekleyen bebek, kopan tel
def bebek(d, x, y, s, t):
    q = lambda a, b: (x + a * s, y + b * s); k = 16 * math.sin(t * 7); B = (236, 150, 150)
    for a, v in ((-95, k), (62, -k)): cizgi(d, [q(a, -60), q(a + v, 0)], 44 * s); cizgi(d, [q(a, -60), q(a + v, 0)], 28 * s, B if a < 0 else TEN)
    d.ellipse([*q(-140, -150), *q(90, -30)], fill=B, outline=INK, width=int(9 * s)); d.ellipse([*q(50, -250), *q(210, -95)], fill=TEN, outline=INK, width=int(10 * s)); d.arc([*q(108, -284), *q(150, -236)], 90, 330, fill=SAC, width=int(9 * s))
    for X in (118, 166): d.ellipse([*q(X - 7, -186), *q(X + 7, -166)], fill=INK)
    d.arc([*q(122, -168), *q(164, -130)], 20, 160, fill=INK, width=int(7 * s)); d.ellipse([*q(92, -160), *q(114, -144)], fill=(240, 170, 160)); d.ellipse([*q(170, -160), *q(192, -144)], fill=(240, 170, 160))
def scene_kizin(t, d, img):
    if t < C[13][1] - .12: gitaryakin(img, t, x=560 + titre(t, 'G'), bak=(-.8, 0), kas=-1.4); ofke(img, t, 850, 420); yakin(img, 560, 960, 1.25); return
    if t > C[13][2] - .1: gitaryakin(img, t, x=560 + titre(t, 'G'), bak=(-.9, 0), kas=-1.1); yakin(img, 560, 900, 1.15 + .1 * seg(t, C[13][2], E[13])); return
    kp = C[13][1] + .32; kutu(d, (244, 222, 186)); glow(img, (760, 420), 420, (255, 246, 210), .8); d = ImageDraw.Draw(img); d.rectangle([0, 1120, W, 1400], fill=(214, 168, 128)); d.line([(0, 1120), (W, 1120)], fill=INK, width=7); d.ellipse([60, 1170, 900, 1370], fill=(232, 196, 120), outline=INK, width=7)
    z = .03 * math.sin(t * 50) * (1 - seg(t, kp, kp + .5)) * (t > kp); G(d, 860, 1230, .88, t, yuz=0, kollar=False, bacak=False, kopuk=t > kp, aci=.1 + z); t > kp and yaz(d, (680, 420), 'tınk!', 130, col=KIZIL, a=1 - seg(t, kp + .9, kp + 1.2)); bebek(d, lerp(180, 430, seg(t, C[13][1] - .2, C[13][2])), 1290, 1.35, t); rozet(d, '11 yıl önce')
def rozet(d, s, x0=60, x1=520, c=CREAM, k=(92, 54, 40)): rr(d, [x0, 190, x1, 340], 24, fill=c); yaz(d, ((x0 + x1) / 2, 262), s, 104, col=k)
def scene_onbir(t, d, img):
    d, b = adamyakin(img, t, x=390, bak=(.5, -.6), kas=1.3, rest=-.5); u = gec(t, T[14] - .15, .25); x = lerp(1250, 830, u); d.rectangle([x - 190, 260, x + 190, 760], fill=(150, 104, 74), outline=INK, width=10); lay = Image.new('RGBA', img.size, (214, 226, 210, 255)); bust(ImageDraw.Draw(lay), int(x), 600, .95, AL, sac='uzun', t=1., agiz=1., bak=(0, 0)); X0 = int(x - 160); X1 = min(W, int(x + 160)); X0 < W and img.paste(lay.crop((X0, 290, X1, 730)), (X0, 290)); d = ImageDraw.Draw(img); d.rectangle([x - 160, 290, x + 160, 730], outline=INK, width=7)
def scene_tel(t, d, img): u = gec(t, T[15] + .1, .35); gitaryakin(img, t, bak=(-.6, -.4 * u), kas=-.5, elA=(lerp(800, 770, u), lerp(1190, 690, u))); yakin(img, 600, lerp(900, 800, u), 1.08)
def scene_vakit(t, d, img): d, b = adamyakin(img, t, bak=(-.8, .7), kas=1.4, rest=-.6, kizar=.5); ter(d, *b, 1.6, t); yakin(img, 510, 770, 1.05)
def scene_onbirsene(t, d, img): gitaryakin(img, t, bak=(-.5, 0), kas=.0, yumuk=t > E[17] - .1, agiz=dudak(t, 'G', -.3)); yakin(img, 560, 1060, lerp(1.35, 1.6, ease(seg(t, T[17] - .1, E[17] + .3))))
def scene_atayim(t, d, img): u = gec(t, T[18] - .1, .2); iki(img, t, a=dict(bak=(1, 0), kas=-1.2, x=270 + 40 * u, rest=-.5), g=dict(bak=(-.95, 0), kas=.2 * u, agiz=0)); yakin(img, 540, 840, 1.06)
def scene_atamazsin(t, d, img): u = ease(seg(t, T[19], E[19])); gitaryakin(img, t, bak=(-.7, 0), kas=.5, elB=(lerp(330, 300, u), lerp(1190, 1040, gec(t, C[19][1], .3)))); yakin(img, 560, lerp(900, 980, u), lerp(1.05, 1.3, u))
def sahne_isik(img, t, k=1.):
    kutu(ImageDraw.Draw(img), (24, 26, 48)); katman(img, lambda l, p, q: l.polygon([(470, 150), (610, 150), (900, 1230), (180, 1230)], fill=(255, 226, 150, int(92 * k)))  , 1.); d = ImageDraw.Draw(img); d.rectangle([0, 1180, W, 1400], fill=(70, 50, 54)); d.line([(0, 1180), (W, 1180)], fill=INK, width=8); d.ellipse([200, 1185, 880, 1330], fill=mix((196, 156, 104), k, base=(70, 50, 54))); return d
def tabure(d, x=540, y=1290): [cizgi(d, [(x + q * 60, y - 190), (x + q * 92, y)], 16) for q in (-1, 1)]; d.rounded_rectangle([x - 110, y - 222, x + 110, y - 186], 16, fill=MASA, outline=INK, width=8)
def calan(d, x, y, s, t, yuzlu=False, kopuk=False, el=0., kazak=KAZAK, sag=True, **k):
    """kucağında gitar çalan adam; (x,y) omuz hizası; el: sağ elin vuruşu -1..1"""
    b = adam(d, x, y, s, t, renk=kazak, **k); g0 = (x - 150 * s, y + 318 * s); G(d, *g0, .74 * s, t, aci=1.18, yuz=1 if yuzlu else 0, kollar=False, bacak=False, kopuk=kopuk, tit=abs(el), **(dict(agiz=dudak(t, 'G', .5), bak=(.3, -.5), kas=.2) if yuzlu else {}))
    kol(d, (x + 122 * s, y + 66 * s), (x + 300 * s, y + 112 * s), 140 * s, kazak, 1, int(56 * s)); yumruk(d, x + 300 * s, y + 116 * s, .8 * s); h = (x + 62 * s, y + (236 + 46 * el) * s)
    if sag: kol(d, (x - 122 * s, y + 66 * s), h, 150 * s, kazak, -1, int(56 * s)); yumruk(d, *h, .8 * s)
    return b
def scene_calanhal(t, d, img):
    d = sahne_isik(img, t); tabure(d, 520, 1330); calan(d, 520, 720, 1.25, t, el=hs(t, 2.2), yumuk=True, agiz=1., kafa=(8 * hs(t, 1.1), 0), kazak=KIZIL);
    for i in range(4):
        v = ((t - T[20]) * .55 + i * .25) % 1; x, y = (150 if i % 2 else 900) + 30 * hs(t + i, .5), 820 - 520 * v; r = 24; c = mix(GOLD, math.sin(math.pi * v), base=(24, 26, 48)); d.ellipse([x - r, y - r * .8, x + r, y + r * .8], fill=c); d.line([(x + r - 4, y), (x + r - 4, y - 92), (x + r + 30, y - 70)], fill=c, width=9, joint='curve')
    yakin(img, 540, 800, 1.0 + .07 * seg(t, T[20], E[20]))
def scene_benim(t, d, img): adamyakin(img, t, bak=(.9, .1), kas=.9 , rest=-.5); yakin(img, 510, 740, lerp(1.1, 1.25, seg(t, T[21], E[21])))
def scene_ugramadi(t, d, img):
    u = ease(seg(t, T[22] + .7, E[22] + .2)); d = sahne_isik(img, t, 1 - .55 * u); tabure(d); r = np.random.default_rng(3)
    for i in range(26): x, y = 330 + 420 * r.random(), 260 + 880 * ((r.random() + t * .03) % 1); d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(150, 136, 110))
    a = .5; [d.line([(540, 1068), (540 + 110 * math.cos(q), 1068 - 90 * abs(math.sin(q)))], fill=(150, 150, 166), width=3) for q in (.3, .7, 1.1)]; yakin(img, 540, lerp(800, 960, u), lerp(1.0, 1.25, u))
def scene_karina(t, d, img):          # nasihat: elini adamın omzuna koyar
    u = gec(t, T[23] - .05, .4); v = gec(t, C[23][1] - .1, .6); pat = 8 * abs(math.sin(t * 5)) * u; d = salon(img); adam(d, 370, 800, 1.12, t, bak=(.9 * (1 - v), .9 * v + .1), kas=1.1, rest=-.3); koli(d, 130, 1080, 560, 1420, 'Lazım olur', size=80); sehpa(d, x0=600); G(d, GX + 20, GY, GS, t, agiz=dudak(t, 'G', .7), bak=(-.8, .5 * v), kas=.45, bacak=False, elB=(lerp(650, 520, u), lerp(1110, 850, u) - pat), elA=(985, 1110)); bardak(d, 1020, 1182, .95, .7, t + 1); yakin(img, 540, lerp(780, 900, v), lerp(1.1, 1.18, v))
def scene_telal(t, d, img): u = gec(t, C[24][1] - .15, .3); gitaryakin(img, t, bak=(-.7, -.3 * u), kas=.3, agiz=dudak(t, 'G', 1.1), elA=(lerp(800, 770, u), lerp(1190, 690, u))); yakin(img, 600, 850, 1.05)
def strum(t):
    for a in OLAY['akor']:
        if a - .18 < t < a + .5: return lerp(-1, 1, ease(seg(t, a - .02, a + .16))) if t > a - .02 else lerp(0, -1, seg(t, a - .18, a - .02))
    return 0.
def scene_al(t, d, img):          # kucağına alır, tozunu koluyla siler, akor
    a = OLAY['al']; sil = seg(t, a + .35, a + 1.5); d = salon(img); s = 1.32; v = t < a + 1.6; w = math.sin(sil * 4 * math.pi)
    son = t > E[25] - .05
    b = calan(d, 480, 770, s, t, yuzlu=True, kopuk=True, el=strum(t), sag=not v, bak=(-.1, .9), kas=.5 if not son else .9, rest=-.1 if v else -.3); sehpa(d, 1285, -20)
    if v:
        for i in range(7): k = (sil * 2 + i / 7) % 1; sil > 0 and d.ellipse([390 + 90 * i - 60 * k - 20 * (1 - k), 1060 - 190 * k + 20 * (i % 3) - 20 * (1 - k), 390 + 90 * i - 60 * k + 20 * (1 - k), 1060 - 190 * k + 20 * (i % 3) + 20 * (1 - k)], fill=(206, 200, 186))
        h = (400 + 120 * w, 1090 - 20 * w); kol(d, (480 - 122 * s, 770 + 66 * s), h, 210, KAZAK, 1, 76); yumruk(d, *h, 1.05)
    for a_ in OLAY['akor']: a_ < t < a_ + .9 and yaz(d, (800, 480 - 60 * seg(t, a_, a_ + .9)), 'dızınn' if a_ == OLAY['akor'][0] else 'tınn', 130, col=KIZIL if a_ == OLAY['akor'][0] else GOLD, a=1)
    yakin(img, 540, 860, 1.0 + .05 * seg(t, a, T[25]))
def scene_devam(t, d, img):
    d = salon(img); calan(d, 480, 770, 1.32, t, yuzlu=True, kopuk=True, el=strum(t), bak=(-.1, .9), kas=.3, rest=.5); sehpa(d, 1285, -20); t > OLAY['akor'][1] and t < OLAY['akor'][1] + 1 and yaz(d, (800, 480 - 60 * seg(t, OLAY['akor'][1], OLAY['akor'][1] + .9)), 'tınn', 130, col=GOLD)
    u = ease(seg(t, T[26] - .1, E[26])) * (1 - ease(seg(t, OLAY['akor'][1] - .7, OLAY['akor'][1] - .2))); yakin(img, lerp(540, 430, u), lerp(860, 1040, u), lerp(1.05, 1.5, u))
def scene_karisi(t, d, img):      # kapı aralığı, sehpada iki bardak çay
    d = salon(img); d.rectangle([60, 210, 420, 1240], fill=(252, 226, 160), outline=INK, width=12); bust(d, 300, 700, .95, MUR, sac='uzun', kil=NSAC, t=t, bak=(.8, 0), kas=.5, agiz=dudak(t, 'K', .1)); d.polygon([(60, 210), (200, 250), (200, 1200), (60, 1240)], fill=(150, 104, 74), outline=INK, width=9); d.ellipse([160, 720, 186, 746], fill=GOLD, outline=INK, width=5); glow(img, (300, 700), 380, (255, 232, 170), .25); d = ImageDraw.Draw(img)
    sehpa(d, 1180, 470); bardak(d, 620, 1184, 1.35, 1., t); bardak(d, 880, 1184, 1.35, .6, t + 1); yakin(img, 540, 830, 1.02 + .05 * seg(t, T[27], E[27]))
MUR = (150, 86, 120); NSAC = (128, 62, 40)
def scene_oldu(t, d, img):
    u = gec(t, C[28][1] - .1, .4); d = salon(img); calan(d, 480, 770, 1.32, t, yuzlu=True, kopuk=True, el=.9 * hs(t, 1.6) * gec(t, E[28] + .2, .2), bak=(-.8 * (1 - u) + .1, .8 * u), kas=.3 * (1 - u), rest=1.); sehpa(d, 1285, -20); bardak(d, 90, 1289, 1.1, 1., t); bardak(d, 1000, 1289, 1.1, .6, t + 1); yakin(img, 540, 840, lerp(1.1, 1.0, ease(seg(t, T[28], OLAY['kapanis']))))
# ---------- kapanış: 1 yorum = 1 çay ----------
def kapanis(img, t):
    a = OLAY['kapanis']; u = ease(seg(t, a, a + .4))
    if u <= 0: return img
    k = Image.new('RGBA', (W, H), (26, 32, 54, 255)); glow(k, (540, 1250), 620, (255, 214, 140), .4); d = ImageDraw.Draw(k)
    for i, s in enumerate(SORU): yaz(d, (540, 215 + 102 * i), s, 104, col=CREAM)
    v = gec(t, a + 1.9, .35)
    if v > 0: katman(k, lambda l, p, z: [yaz(l, (540, 550 + 102 * i), s, 104, col=GOLD) for i, s in enumerate(CAGRI)], v)
    m = seg(t, a + 3.3, a + 3.5)
    if m > 0:          # damga gibi iner
        b = lerp(1.7, 1., ease(m)); L = Image.new('RGBA', (900, 260), (0, 0, 0, 0)); l = ImageDraw.Draw(L); l.rounded_rectangle([12, 12, 888, 248], 40, fill=KIZIL + (255,), outline=CREAM, width=10); yaz(l, (450, 124), '1 yorum = 1 çay', 140, col=CREAM); L = L.resize((int(900 * b), int(260 * b)), Image.BICUBIC).rotate(4, expand=True, resample=Image.BICUBIC); k.alpha_composite(L, (max(0, 540 - L.width // 2), 835 - L.height // 2)) if L.width <= W else k.alpha_composite(L.crop(((L.width - W) // 2, 0, (L.width - W) // 2 + W, L.height)), (0, 835 - L.height // 2)); d = ImageDraw.Draw(k)
    gy = ease(seg(t, a + 3.9, a + 4.4)); G(d, 540, lerp(2500, 1490, gy), .52, t, bak=(.5 * math.sin(t * 2), -.3), kas=.2, agiz=1.1, bacak=False, elA=(672, lerp(2400, 1420, gy)), elB=(408, lerp(2400, 1420, gy)))
    for i in range(6):          # gelen her yoruma bir çay
        z = seg(t, a + 4.2 + .3 * i, a + 4.4 + .3 * i); x = (130, 950, 290, 790, 130, 950)[i]; y = (1490, 1490, 1490, 1490, 1357, 1357)[i]
        if z > 0: bardak(d, x, y + 40 * (1 - z) - 26 * math.sin(math.pi * z), 1.05, 1., t + i)
    d.rectangle([0, 1502, W, H], fill=MASA); d.line([(0, 1502), (W, 1502)], fill=INK, width=9); yaz(d, (540, 1585), DAVET, 76, col=CREAM)
    return Image.blend(img, k, u)
SORU, CAGRI, DAVET = ['Senin de kullanmadığın', 've atamadığın', 'bir şeyin var mı?'], ['Varsa ona bizden', 'bir çay söyle.'], "Her akşam 21:00'de yeni bir hikâye"
# ---------- kapak + kanca ----------
KAPAK_YAZI, KAPAK_ALT = 'ATAMAMAK', 'Kafka Çay Evi Notları'
KANCA = ['Bi gün', 'lazım olur', 'deyip...']          # kanca buradan değişir
_KAPAK = []
def kapak_img():
    """durağan kapak (Utanmak düzeni); ilk ve son kare aynı"""
    if _KAPAK: return _KAPAK[0]
    KZ = (26, 32, 54); img = Image.new('RGBA', (W, H), KZ + (255,)); glow(img, (532, 1080), 470, (255, 214, 140), .5); d = ImageDraw.Draw(img)
    b = bust(d, 532, 930, 1.3, KAZAK, t=.5, bak=(.9, .1), kas=1.1, agiz=-.5, kafa=(26, 20)); koli(d, 250, 1030, 814, 1440); [d.line([(250, 1090 + 50 * i), (814, 1070 + 50 * i)], fill=BANT, width=26) for i in (0, 1)]; d.rounded_rectangle([330, 1250, 734, 1372], 14, fill=CREAM, outline=INK, width=6); yaz(d, (532, 1310), 'Lazım olur', 100)
    for q_, hx in ((-1, 500), (1, 570)): kol(d, (532 + q_ * 160, 1010), (hx + q_ * 60, 1200), 190, KAZAK, -q_, 84); yumruk(d, hx + q_ * 60, 1200, 1.1)
    d.rectangle([0, 1420, W, H], fill=KZ); d.rectangle([0, 0, 52, H], fill=(18, 22, 40)); d.line([(54, 0), (54, H)], fill=(60, 74, 108), width=4)
    for i, s in enumerate(KANCA): w = d.textlength(s, font=FKK); d.text((532 - w / 2, 110 + i * 158), s, font=FKK, fill=GOLD if i == 0 else CREAM)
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
        endfade = 1 - seg(t, OLAY['kapanis'] - .3, OLAY['kapanis']) if last else 1 - max(seg(t, nxt - .3, nxt), seg(t, E[g] + .7, E[g] + 1.))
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
                    d.text((x, y0 + li * 86), w, font=FT, fill=mix(BLUE if key else INK if g in (1, 4) else {'G': (176, 92, 30), 'K': (150, 86, 120)}.get(KIM[g], INK), a, base=(236, 228, 211)))
                x += wl + sp

# ---------------- kare ----------------
YUMUSAK = {'calanhal', 'ugramadi', 'karina', 'al'}          # ötekiler sert kesme (diyalog)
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
        if ad in YUMUSAK and t < b + .4: img = Image.blend(scene_z(*SC[idx - 1], t), img, ease(seg(t, b, b + .4)))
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
    FKK = ImageFont.truetype(os.path.join(HERE, 'fonts/Nunito.ttf'), 148); FKK.set_variation_by_axes([900])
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
