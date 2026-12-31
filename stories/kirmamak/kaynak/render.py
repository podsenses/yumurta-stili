# Kırmamak arka planı (1080x1920, 24 fps): kağıt + yer çizgisi + altyazı. Ressam klasik render.py'nin genel hâli.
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
# Kırmamak: sahneler ----------------
# Giriş hızlı ve sert kesmeli ("Okudu mu?" sorusuna kadar), sonra normal tempo. Hâtim el-Esam bölümü sıcak toprak renginde.
NIGHT = (30, 38, 66); GOLD = (250, 214, 120); CREAM = (250, 246, 236); TEN = (246, 238, 224); SAC = (60, 42, 36); BEYAZ = (248, 248, 246); MONTK = (176, 116, 30)
EKRAN = (190, 214, 255); GOMLEK = (78, 128, 178); KIZIL = (206, 88, 74); GRI = (176, 172, 166); LACI = (44, 60, 98); YESIL = (104, 146, 104); AL = (232, 112, 92); HARDAL = (206, 146, 62); KIR = (120, 112, 108); TOPRAK = (226, 184, 128)
A_ = dict(elbise=GOMLEK, kisa=True, sac='kisa')
_AD = ['telefon', 'davet', 'salla', 'olur', 'karisi', 'evdeydik', 'kiramadim', 'yol', 'kapi', 'sofra', 'saat1', 'kaldir', 'saat2', 'teksas', 'domino', 'teklif', 'olurlar', 'sicakyol', 'donus', 'sessiz', 'anne', 'damat', 'baba', 'kapida', 'bagla', 'yatacaktim', 'susar', 'bende', 'gulus', 'haftaya', 'salla2', 'hayir', 'agzi', 'caydaha', 'dusunur', 'olur2', 'cikar']
_ONCE = {13: .6, 23: .6, 18: .4, 28: .35}          # bölüm başları sözden biraz önce gelir
SC = [(n, 0 if i == 0 else T[i] - _ONCE.get(i, .1 if i < 12 else .25)) for i, n in enumerate(_AD)]
def olaylar():
    return {'kapak': [T[0] - .20, T[0] - .06], 'dur': T[12], 'sus': T[26] - .1, 'don': T[28] - .2, 'kapanis': E[36] + 2.9, 'sahne': {n: s for n, s in SC}}
OLAY = olaylar(); GIRIS = T[12] - .3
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
def adam(d, x, y, s, t, **k): return bust(d, x, y, s, **{**dict(renk=GOMLEK, t=t), **k})
def cemal(d, x, y, s, t, **k): return bust(d, x, y, s, **{**dict(renk=HARDAL, biyik=True, kil=KIR, t=t + 1.3), **k})
def hatim(d, x, y, s, t, yas=0., **k): return bust(d, x, y, s, **{**dict(renk=(92, 120, 104), sac='sarik', sakal=mix((226, 222, 212), yas, base=(74, 60, 52)), t=t + .7), **k})
def hanim(d, x, y, s, t, **k): return bust(d, x, y, s, **{**dict(renk=(150, 86, 96), ortu=(196, 128, 120), t=t + 2.1), **k})
def telefoncuk(d, x, y, s=1., aci=0., isik=True):
    ca, sa = math.cos(aci), math.sin(aci); q = lambda a, b: (x + s * (a * ca - b * sa), y + s * (a * sa + b * ca)); d.polygon([q(-17, -34), q(17, -34), q(17, 34), q(-17, 34)], fill=(40, 42, 54), outline=INK, width=int(max(3, 4 * s))); d.polygon([q(-11, -25), q(11, -25), q(11, 25), q(-11, 25)], fill=EKRAN if isik else (80, 84, 100))
def bardak(d, x, y, s=1., dolu=1., t=0.):
    """ince belli çay bardağı; (x,y) tabağın altı"""
    q = lambda a, b: (x + a * s, y + b * s); d.ellipse([*q(-58, -16), *q(58, 12)], fill=BEYAZ, outline=INK, width=int(6 * s)); P = [q(-36, -118), q(36, -118), q(24, -66), q(32, -10), q(-32, -10), q(-24, -66)]; d.polygon(P, fill=(228, 236, 238)); h = lerp(-16, -100, dolu); l = 34 if h < -80 else 26
    d.polygon([q(-l, h), q(l, h), q(24, -66), q(30, -12), q(-30, -12), q(-24, -66)] if h < -66 else [q(-25, h), q(25, h), q(30, -12), q(-30, -12)], fill=(176, 72, 40)); d.line(P + [P[0]], fill=INK, width=int(7 * s), joint='curve')
    for k in (-14, 14): d.line([q(k + 7 * math.sin(v * 1.5 + t * 2.4), -132 - 14 * v) for v in range(5)], fill=GRI, width=int(5 * s), joint='curve')
# ---------- Kırmamak: kişiler ----------
SELIMK = (112, 72, 44); ADAMK = GOMLEK; KARIK = (150, 86, 120); GECE = (44, 50, 84); KUM = (232, 190, 130)
def selim(d, x, y, s, t, **k): return bust(d, x, y, s, **{**dict(renk=YESIL, kil=SELIMK, sakal=SELIMK, t=t + 1.3), **k})
def karisi(d, x, y, s, t, **k): return bust(d, x, y, s, **{**dict(renk=KARIK, sac='uzun', t=t + 2.1), **k})
def esi(d, x, y, s, t, **k): return bust(d, x, y, s, **{**dict(renk=HARDAL, sac='uzun', kil=(150, 78, 44), t=t + 3.4), **k})
def sapka(d, x, y, s, c=(196, 150, 96)):
    """kovboy şapkası; (x,y) baş merkezi"""
    q = lambda a, b: (x + a * s, y + b * s); d.polygon([q(-66, -58), q(-58, -150), q(-26, -170), q(0, -150), q(26, -170), q(58, -150), q(66, -58)], fill=c, outline=INK, width=int(8 * s)); d.ellipse([*q(-158, -84), *q(158, -34)], fill=c, outline=INK, width=int(8 * s)); d.polygon([q(-63, -84), q(63, -84), q(65, -62), q(-65, -62)], fill=tint(c, .6))
def kayinpeder(d, x, y, s, t, egik=0., **k): b = bust(d, x, y, s, **{**dict(renk=(84, 104, 140), biyik=True, kil=(150, 146, 140), t=t + .7), **k}); sapka(d, b[0], b[1] + 44 * s * egik, s); return b
def kayinvalide(d, x, y, s, t, **k): return bust(d, x, y, s, **{**dict(renk=(196, 120, 110), sac='uzun', kil=(178, 172, 168), t=t + 4.1), **k})
def kizi(d, x, y, s, t, **k): return bust(d, x, y, s, **{**dict(renk=(112, 156, 150), sac='uzun', kil=(214, 160, 70), t=t + 2.6), **k})
def damat(d, x, y, s, t, **k): return bust(d, x, y, s, **{**dict(renk=CREAM, kil=(92, 58, 40), t=t + 5.2), **k})
def hs(t, f=1.7): return math.sin(2 * math.pi * f * t)
def salla(t, g=1., f=1.7): return dict(bak=(1.1 * g * hs(t, f), 0), kafa=(20 * g * hs(t, f), 0))
def salla_iz(d, bx, by, s, g=1.):
    """başın iki yanında hareket çizgileri"""
    for q in (-1, 1):
        for k in range(2): a = math.radians(26); r = (150 + 34 * k) * s; d.arc([bx - r, by - r, bx + r, by + r], -26 + (180 if q < 0 else 0), 26 + (180 if q < 0 else 0), fill=GOLD if g > .5 else GRI, width=int((11 - 3 * k) * s))
def kahkaha(t): return dict(yumuk=True, agiz=2.0 + .5 * abs(math.sin(t * 9)), kafa=(0, 7 * math.sin(t * 18)))
def tel_kulak(d, x, y, s, t, renk, bas, yon=1):
    """(x,y) omuz; telefonu kulağına tutan el; bas: bust'ın döndürdüğü baş merkezi"""
    h = (bas[0] + yon * 118 * s, bas[1] + 26 * s); kol(d, (x + yon * 118 * s, y + 66 * s), h, 118 * s, renk, yon, int(58 * s)); telefoncuk(d, bas[0] + yon * 106 * s, bas[1] + 8 * s, 1.9 * s, yon * .12, False); yumruk(d, h[0] + yon * 10 * s, h[1] + 6 * s, .8 * s)
def bilek(d, om, el, L, renk, yon, s=1.):
    """kolunu kaldırıp saatine bakan el"""
    kol(d, om, el, L, renk, -yon, int(62 * s)); e, h = eklem(om, el, L, -yon); u = lerp2(e, h, .74); yumruk(d, h[0], h[1], .9 * s); r = 40 * s; d.ellipse([u[0] - r, u[1] - r, u[0] + r, u[1] + r], fill=INK); r = 31 * s; d.ellipse([u[0] - r, u[1] - r, u[0] + r, u[1] + r], fill=CREAM); d.line([(u[0], u[1] - 20 * s), u, (u[0] + 14 * s, u[1] + 6 * s)], fill=INK, width=int(6 * s))
# ---------- ev ----------
def ev(img):
    def ciz(l, d, p):
        kutu(d, (224, 190, 150)); d.rectangle([80, 240, 400, 620], fill=NIGHT, outline=INK, width=10); d.line([(240, 240), (240, 620)], fill=INK, width=7); d.ellipse([290, 290, 344, 344], fill=(236, 230, 200)); d.rectangle([690, 270, 960, 500], fill=(150, 172, 150), outline=INK, width=9); d.ellipse([770, 320, 880, 450], fill=(246, 220, 170), outline=INK, width=6)
        glow(l, (540, 420), 560, (255, 232, 170), .6); d = ImageDraw.Draw(l); d.line([(540, 150), (540, 290)], fill=INK, width=7); d.polygon([(490, 290), (590, 290), (650, 390), (430, 390)], fill=(196, 92, 62), outline=INK, width=8); d.rounded_rectangle([20, 860, W - 20, 1500], 90, fill=(128, 142, 120), outline=INK, width=10)
    return sabit('ev', img, ciz)[0]
def scene_telefon(t, d, img):
    d = ev(img); c = t > C[0][1] - .1; adam(d, 540, 850, 1.35, t, bak=(0, 1), kas=1.0 * c, agiz=.5 if not c else -.3); d.rectangle([-10, 1120, W + 10, 1420], fill=(170, 120, 82), outline=INK, width=9); j = 7 * math.sin(t * 70) * (t % .7 < .45); x, y = 540 + j, 1240
    if t % .7 < .45: [d.arc([x - r, y - r * .8, x + r, y + r * .8], a, a + 50, fill=KIZIL, width=10) for r in (250, 300) for a in (-25, 155)]
    d.polygon([(x - 190, y - 80), (x + 190, y - 80), (x + 220, y + 96), (x - 220, y + 96)], fill=(36, 38, 50), outline=INK, width=9); d.polygon([(x - 168, y - 64), (x + 168, y - 64), (x + 194, y + 78), (x - 194, y + 78)], fill=(66, 140, 110)); yaz(d, (x, y + 4), 'Selim arıyor', 84, col=CREAM); yakin(img, 540, lerp(840, 960, ease(seg(t, T[0], E[0]))), lerp(1.0, 1.22, ease(seg(t, T[0], E[0]))))
def hatta(img, t, a={}, s={}):
    """ikiye bölünmüş ekran: adam solda, Selim sağda telefonda"""
    d = ev(img); d.rectangle([540, 150, W, 1390], fill=(150, 184, 176)); d.rectangle([800, 240, 1000, 520], fill=NIGHT, outline=INK, width=8); d.line([(900, 240), (900, 520)], fill=INK, width=6)
    b = selim(d, 800, 900, 1.12, t, **s); tel_kulak(d, 800, 900, 1.12, t, YESIL, b, 1); d.rectangle([520, 150, 540, 1390], fill=CREAM); b = adam(d, 275, 900, 1.12, t, **a); tel_kulak(d, 275, 900, 1.12, t, ADAMK, b, -1); d.rectangle([524, 150, 548, 1390], fill=CREAM, outline=INK, width=5); return d
def scene_davet(t, d, img): hatta(img, t, a=dict(bak=(.4, 0), kas=1.0, agiz=.2), s=dict(bak=(-.6, 0), agiz=konus(t, T[1] - .1, E[1]) or .8)); balon(img, 300, 180, 1030, 420, CREAM, ['Pazar bize', 'gelsenize!'], gec(t, T[1] - .05, .2), size=124)
def adamtel(img, t, z=1., **k):
    d = ev(img); b = adam(d, 540, 940, 1.6, t, **k); tel_kulak(d, 540, 940, 1.6, t, ADAMK, b, 1); return d, b
def scene_salla(t, d, img):
    d, b = adamtel(img, t, kas=1.5, agiz=-.6, **salla(t)); salla_iz(d, 540, b[1], 1.6)
    for q, x in ((1, 850), (-1, 215)): a = clamp(q * hs(t) * 1.6); a > .05 and yaz(d, (x, 330 if q > 0 else 380), 'hayır', 150, col=KIZIL)
def scene_olur(t, d, img):
    u = gec(t, C[3][1] - .1, .15); d, b = adamtel(img, t, kas=1.6, agiz=2.4 if u > .5 and t < E[3] - .1 else -.4, **salla(t, .55 * (1 - u) + .3)); balon(img, 560, 178, 1010, 400, GOLD, ['Olur.'], u, size=190)
def cift(img, t, a={}, k={}): d = ev(img); karisi(d, **{**dict(x=790, y=890, s=1.15, t=t), **k}); adam(d, **{**dict(x=310, y=900, s=1.2, t=t), **a}); return d
def scene_karisi(t, d, img): u = gec(t, T[4] - .1, .3); d = cift(img, t, a=dict(bak=(.5, .8), kas=1.2, agiz=-.4), k=dict(bak=(lerp(.6, -.9, u), 0), kas=-.7 * u, agiz=-.4)); yakin(img, 620, 830, 1.1 + .1 * u)
def scene_evdeydik(t, d, img): cift(img, t, a=dict(bak=(0, 1), kas=1.4, agiz=-.4), k=dict(bak=(-.9, 0), kas=-.8, agiz=konus(t, T[5] - .1, E[5]) or -.4)); yakin(img, 640, 840, 1.12); balon(img, 350, 176, 1040, 400, CREAM, ['Hani bu pazar', 'evdeydik?'], gec(t, T[5] - .05, .25), size=116)
def scene_kiramadim(t, d, img): o = t > C[6][2] - .12; u = gec(t, C[6][2] - .1, .4); cift(img, t, a=dict(bak=(.7 * (1 - u), .9 * u), kas=1.5, agiz=konus(t, T[6], C[6][1]) or konus(t, C[6][2], E[6]) or -.5, kafa=(0, 12 * u), kizar=.35 * u), k=dict(bak=(-.9, 0), kas=-.6, agiz=-.4)); yakin(img, 400, 820, 1.35); balon(img, 60, 176, 640, 360, CREAM, ['Kıramadım.' if o else 'Aradı.'], gec(t, T[6], .2), size=130)
# ---------- yol ----------
def araba(d, x, y, s, t, c, yuz, eski=False):
    """yandan araba, sola gider; yuz: [(kişi rengi, saç rengi, ağız)]"""
    n = 4 * math.sin(t * 15) * s; q = lambda a, b: (x + a * s, y + b * s + n); w = int(9 * s)
    if eski: d.polygon([q(300, -180), q(420, -250), q(400, -120)], fill=tint(c, .8), outline=INK, width=w)
    d.polygon([q(-190, -180), q(-120, -350), q(210, -350), q(290, -180)], fill=c, outline=INK, width=w); d.polygon([q(-150, -188), q(-98, -326), q(190, -326), q(250, -188)], fill=(206, 226, 232), outline=INK, width=int(6 * s))
    for (X, r, sc, ag) in yuz:
        a, b = q(X, -236); R_ = 42 * s; d.ellipse([a - R_, b - R_, a + R_, b + R_], fill=TEN, outline=INK, width=int(6 * s)); d.pieslice([a - R_ - 2, b - R_ - 3, a + R_ + 2, b + R_ * .6], 180, 360, fill=sc); d.ellipse([a - R_ * .84, b - R_ * .5, a + R_ * .84, b + R_ * .5], fill=TEN); [d.ellipse([a - 14 * s + g * s - 5 * s, b - 8 * s, a - 14 * s + g * s + 5 * s, b + 5 * s], fill=INK) for g in (-12, 14)]; m = b + 20 * s
        d.arc([a - 26 * s, m - (12 if ag > 0 else 0) * s, a + 4 * s, m + (6 if ag > 0 else 18) * s], *((20, 160) if ag > 0 else (200, 340)), fill=INK, width=int(5 * s))
    d.polygon([q(-400, -90), q(-370, -180), q(330, -190), q(400, -150), q(410, -50), q(-405, -50)], fill=c, outline=INK, width=w); d.line([q(40, -330), q(46, -56)], fill=INK, width=int(6 * s)); d.ellipse([*q(-398, -150), *q(-356, -108)], fill=GOLD, outline=INK, width=int(6 * s))
    for X in (-240, 240):
        a, b = x + X * s, y - 46 * s; r = 70 * s; d.ellipse([a - r, b - r, a + r, b + r], fill=(52, 50, 54), outline=INK, width=w); r = 34 * s; d.ellipse([a - r, b - r, a + r, b + r], fill=GRI, outline=INK, width=int(6 * s)); [d.line([(a, b), (a + r * math.cos(-t * 9 + g), b + r * math.sin(-t * 9 + g))], fill=INK, width=int(5 * s)) for g in (0, 2.1, 4.2)]
def scene_yol(t, d, img):
    kutu(d, (150, 160, 176)); k = t - T[7]
    for i in range(9): x = (i * 190 + 260 * k) % 1710 - 300; h = 200 + 90 * ((i * 7) % 4); d.rectangle([x, 960 - h, x + 150, 960], fill=[(176, 150, 140), (160, 164, 172), (188, 176, 150)][i % 3], outline=INK, width=6); [d.rectangle([x + 24 + 60 * a, 990 - h + 70 * b, x + 58 + 60 * a, 1030 - h + 70 * b], fill=(250, 226, 150) if (i + a + b) % 3 else (96, 104, 124)) for a in range(2) for b in range(2)]
    d.rectangle([0, 960, W, 1390], fill=(98, 100, 110)); d.line([(0, 960), (W, 960)], fill=INK, width=7); [d.rectangle([(i * 260 + 700 * k) % 1560 - 260, 1290, (i * 260 + 700 * k) % 1560 - 110, 1308], fill=CREAM) for i in range(6)]
    araba(d, 540, 1240, 1.12, t, GOMLEK, [(-50, 0, SAC, -1), (120, 0, SAC, -1)]); a = gec(t, C[7][1] - .15, .3); r = np.random.default_rng(4)
    if a > 0: [d.line([(x := r.uniform(-60, W), y := (r.uniform(0, 1240) + 1700 * t) % 1240 + 150), (x + 14, y + 52)], fill=(206, 220, 238), width=6) for _ in range(int(80 * a))]
    s = 'Pazar' if t < C[7][2] - .1 else '1,5 saat'; rr(d, [60, 190, 500 if s != 'Pazar' else 370, 350], 24, fill=CREAM); yaz(d, (280 if s != 'Pazar' else 215, 266), s, 128)
def scene_kapi(t, d, img):
    u = ease(seg(t, T[8] - .1, T[8] + .7)); kutu(d, (206, 200, 188)); d.rectangle([200, 210, 880, 1390], fill=(250, 226, 170), outline=INK, width=12); glow(img, (540, 700), 480, (255, 240, 190), .8); d = ImageDraw.Draw(img); b = selim(d, 540, 850, 1.45, t, bak=(0, 0), agiz=2.0 if .2 < u and (t * 5) % 2 < 1.4 else .9, kas=.3); d.rectangle([190, 200, 214, 1390], fill=(110, 78, 56), outline=INK, width=6); d.rectangle([866, 200, 890, 1390], fill=(110, 78, 56), outline=INK, width=6)
    x = lerp(866, 230, 1 - u); d.polygon([(866, 210), (x, 210 - 50 * u * (u < 1)), (x, 1400), (866, 1390)], fill=(150, 104, 74), outline=INK, width=9); u < .8 and d.ellipse([x + 26, 800, x + 62, 836], fill=GOLD, outline=INK, width=6)
    d.rounded_rectangle([914, 700, 1000, 830], 12, fill=CREAM, outline=INK, width=6); yaz(d, (957, 764), '7', 90); balon(img, 60, 180, 640, 350, CREAM, ['Hoş geldiniz!'], gec(t, C[8][1] + .1, .25), size=112)
# ---------- sofra ----------
def tabak(d, x, y, s, k):
    d.ellipse([x - 92 * s, y - 34 * s, x + 92 * s, y + 34 * s], fill=BEYAZ, outline=INK, width=int(7 * s)); d.ellipse([x - 66 * s, y - 23 * s, x + 66 * s, y + 21 * s], fill=(232, 230, 224)); c = [(196, 92, 62), (120, 160, 90), (232, 190, 90), (150, 92, 60), (240, 236, 220), (206, 120, 60)][k]
    if k in (0, 3, 5): [d.ellipse([x + g * s - 24 * s, y - 40 * s, x + g * s + 24 * s, y - 2 * s], fill=c, outline=INK, width=int(5 * s)) for g in (-38, 38, 0)]
    else: d.pieslice([x - 60 * s, y - 56 * s, x + 60 * s, y + 40 * s], 180, 360, fill=c, outline=INK, width=int(6 * s)); d.ellipse([x - 60 * s, y - 20 * s, x + 60 * s, y + 6 * s], fill=c); [d.ellipse([x + g * s - 6 * s, y - 34 * s, x + g * s + 6 * s, y - 22 * s], fill=KIZIL) for g in (-24, 4, 28)]
TABAK = [(170, 1190), (400, 1180), (640, 1180), (890, 1190), (300, 1290), (770, 1290)]
SX = (330, 750)
def sofra(img, t, a={}, s={}, k={}, e={}, n=6, once=None, kisi=True):
    def ciz(l, d, p): kutu(d, (212, 204, 184)); d.rectangle([90, 230, 330, 520], fill=(168, 178, 190), outline=INK, width=9); r = np.random.default_rng(3); [d.line([(x, y), (x + 6, y + 26)], fill=(220, 230, 240), width=4) for x, y in zip(r.uniform(100, 310, 26), r.uniform(245, 480, 26))]; d.line([(210, 230), (210, 520)], fill=INK, width=7); d.rectangle([740, 260, 990, 470], fill=(188, 128, 96), outline=INK, width=9); d.line([(770, 430), (850, 330), (900, 390), (960, 310)], fill=CREAM, width=9)
    d = sabit('sofra', img, ciz)[0]
    if kisi: karisi(d, **{**dict(x=100, y=870, s=.92, t=t, bak=(.5, .3), agiz=.3), **k}); esi(d, **{**dict(x=985, y=870, s=.92, t=t, bak=(-.5, .3), agiz=.6), **e})
    selim(d, **{**dict(x=SX[1], y=900, s=1.1, t=t), **s}); adam(d, **{**dict(x=SX[0], y=900, s=1.1, t=t), **a}); once and once(d)
    d.rectangle([-10, 1120, W + 10, 1420], fill=(186, 74, 66), outline=INK, width=9); [d.rectangle([x, 1124, x + 60, 1390], fill=(206, 104, 92)) for x in range(0, W, 120)]; d.line([(0, 1122), (W, 1122)], fill=INK, width=9)
    for i in range(6): v = clamp(n - i); v > 0 and tabak(d, TABAK[i][0], TABAK[i][1] - 60 * (1 - ease(v)), 1.05 * (.5 + .5 * ease(v)), i)
    return d
def scene_sofra(t, d, img):
    n = 6 * seg(t, C[9][1] - .3, E[9] - .1); sofra(img, t, n=n, a=dict(bak=(0, .9), kas=1.0, agiz=.4), s=dict(bak=(-.5, .5), agiz=1.)); yakin(img, 540, 900, 1.0 + .05 * seg(t, T[9], E[9]))
    if n > .3: d = ImageDraw.Draw(img); r = 100; d.ellipse([540 - r, 290 - r, 540 + r, 290 + r], fill=GOLD, outline=INK, width=8); yaz(d, (540, 288), str(min(6, max(1, math.ceil(n)))), 170)
def saatli(d, x, y, s, u, renk, yon=1): bilek(d, (x + yon * 126 * s, y + 70 * s), (x - yon * 40 * s, lerp(y + 330 * s, y + 130 * s, u)), 172 * s, renk, yon, s) if u > .02 else None
def scene_saat1(t, d, img):
    u = ease(seg(t, C[10][1] - .3, C[10][1] + .35)); g = -.8 if t < C[10][1] - .1 else 0; sofra(img, t, a=dict(bak=(lerp(.8 * (g != 0), .1, u), u), kas=.9, agiz=-.3, kafa=(0, 8 * u)), s=dict(bak=(.8, .2), agiz=1.), once=lambda d: saatli(d, SX[0], 900, 1.1, u, ADAMK)); z = lerp(1.2, 1.75, u); yakin(img, lerp(430, 330, u), lerp(840, 860, u), z)
def scene_kaldir(t, d, img):
    u = ease(seg(t, T[11], E[11])); sofra(img, t, a=dict(bak=(.95 * u, lerp(1, 0, u)), kas=.9 + .4 * u, agiz=-.2, kafa=(0, 8 * (1 - u))), s=dict(bak=(0, 1), agiz=0), once=lambda d: (saatli(d, SX[0], 900, 1.1, 1, ADAMK), saatli(d, SX[1], 900, 1.1, 1, YESIL))); yakin(img, lerp(330, 380, u), 850, lerp(1.75, 1.6, u))
def scene_saat2(t, d, img):          # Selim de saatine bakıyor; sonra göz göze gelirler
    u = ease(seg(t, T[12] - .2, T[12] + .5)); v = gec(t, E[12] + .25, .15); w = gec(t, E[12] + .85, .25); sofra(img, t, a=dict(bak=(lerp(.95, -.8, w), -.6 * w), kas=1.3, agiz=.9 * w, kizar=.4 * w), s=dict(bak=(lerp(0, -.95, v) + 1.8 * w, 1 - v - .6 * w), kas=1.3 * v, agiz=.9 * w, kizar=.4 * w), once=lambda d: (saatli(d, SX[0], 900, 1.1, 1 - w, ADAMK), saatli(d, SX[1], 900, 1.1, 1 - w, YESIL))); yakin(img, lerp(lerp(380, 740, u), 540, v), 850, lerp(1.6, 1.25, v))
# ---------- Teksas ----------
def rozet(d, s, x0=60, x1=520, a=1.): rr(d, [x0, 190, x1, 340], 24, fill=CREAM); yaz(d, ((x0 + x1) / 2, 262), s, 116, col=(92, 54, 40))
def gunes(l, x, y, r=74): glow(l, (x, y), 340, (255, 240, 170), .95); d = ImageDraw.Draw(l); d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 226, 130), outline=INK, width=7); return d
def kaktus(d, x, y, s): c = (106, 146, 92); [cizgi(d, p, 58 * s) or cizgi(d, p, 42 * s, c) for p in ([(x - 78 * s, y - 210 * s), (x - 78 * s, y - 130 * s), (x, y - 120 * s)], [(x + 78 * s, y - 250 * s), (x + 78 * s, y - 170 * s), (x, y - 160 * s)], [(x, y), (x, y - 300 * s)])]
def scene_teksas(t, d, img):
    def ciz(l, d, p):
        kutu(d, (250, 214, 150)); d = gunes(l, 810, 380); d.polygon([(0, 860), (60, 700), (300, 700), (350, 860)], fill=(206, 122, 82), outline=INK, width=7); d.rectangle([0, 860, W, 1390], fill=KUM); d.line([(0, 860), (W, 860)], fill=INK, width=7); d.polygon([(420, 1400), (560, 860), (580, 860), (820, 1400)], fill=(196, 150, 104), outline=INK, width=6)
        d.rectangle([610, 830, 1010, 1100], fill=(238, 224, 196), outline=INK, width=9); d.polygon([(570, 840), (690, 690), (940, 690), (1050, 840)], fill=(166, 82, 62), outline=INK, width=9); d.rectangle([590, 930, 1030, 950], fill=(150, 104, 74), outline=INK, width=6); [d.rectangle([x, 950, x + 18, 1110], fill=CREAM, outline=INK, width=5) for x in (600, 730, 880, 1004)]; d.rectangle([590, 1100, 1036, 1126], fill=(150, 104, 74), outline=INK, width=6); d.rectangle([780, 980, 850, 1100], fill=(110, 78, 56), outline=INK, width=6); kaktus(d, 190, 1180, 1.); kaktus(d, 430, 1000, .5)
    d = sabit('teksas', img, ciz)[0]
    for k in range(3): v = (t * .5 + k / 3) % 1; yy = 860 - 60 * v; katman(img, lambda l, p, q: l.line([(500 + 26 * i, yy - 40 * k + 10 * math.sin(i * 1.1 + t * 6)) for i in range(5)], fill=(255, 250, 230, 255), width=8, joint='curve'), .7 * math.sin(math.pi * v))
    yakin(img, 640, 850, 1.02 + .14 * ease(seg(t, T[13], T[14]))); d = ImageDraw.Draw(img); rozet(d, 'Teksas'); t > C[13][1] - .1 and (rr(d, [550, 190, 880, 340], 24, fill=KIZIL), yaz(d, (715, 262), 'Temmuz', 116, col=CREAM))
VX = (125, 400, 680, 955)
def veranda(img, t, k={}, da={}, b={}, v={}, aksam=False, tas=1., ter=0.):
    def ciz(l, d, p):
        kutu(d, (238, 158, 112) if aksam else (250, 220, 160)); d = gunes(l, 860, 640 if aksam else 400); d.rectangle([0, 760, W, 1390], fill=tint(KUM, .84 if aksam else 1)); d.line([(0, 760), (W, 760)], fill=INK, width=6); kaktus(d, 540, 840, .7); d.rectangle([0, 150, W, 240], fill=(166, 82, 62), outline=INK, width=9); [d.line([(x, 150), (x, 240)], fill=INK, width=4) for x in range(60, W, 90)]
        for x in (20, 250, 800, 1030): d.rectangle([x, 240, x + 30, 1390], fill=CREAM, outline=INK, width=7)
    d = sabit('veranda%d' % aksam, img, ciz)[0]; kz = .55 * ter
    kizi(d, **{**dict(x=VX[0], y=890, s=.95, t=t, kizar=kz), **k}); damat(d, **{**dict(x=VX[1], y=890, s=1., t=t, kizar=kz), **da}); kayinpeder(d, **{**dict(x=VX[2], y=890, s=1., t=t, kizar=kz), **b}); kayinvalide(d, **{**dict(x=VX[3], y=890, s=.95, t=t, kizar=kz), **v})
    if ter: [d.polygon([(X - 62 + 124 * (i % 2), (yy := 700 + 90 * ((t * .5 + i * .27) % 1))), (X - 72 + 124 * (i % 2), yy + 26), (X - 52 + 124 * (i % 2), yy + 26)], fill=(150, 200, 230), outline=INK, width=3) for i, X in enumerate(VX)]
    d.rectangle([-10, 1130, W + 10, 1420], fill=(160, 112, 76), outline=INK, width=9); d.rectangle([-10, 1130, W + 10, 1158], fill=(182, 132, 92), outline=INK, width=6)
    for i, (a, b_) in enumerate(((6, 4), (4, 2), (2, 5), (5, 5), (5, 1), (1, 3))):
        if i < 6 * tas:
            x, y = 200 + 116 * i, 1240; d.rounded_rectangle([x, y, x + 108, y + 58], 9, fill=BEYAZ, outline=INK, width=5); d.line([(x + 54, y + 4), (x + 54, y + 54)], fill=INK, width=4)
            for X, n in ((x + 27, a), (x + 81, b_)): [d.ellipse([X + q - 4, y + 29 + w - 4, X + q + 4, y + 29 + w + 4], fill=INK) for q, w in [[(0, 0)], [(-12, -12), (12, 12)], [(-12, -12), (0, 0), (12, 12)], [(-12, -12), (12, 12), (-12, 12), (12, -12)], [(-12, -12), (12, 12), (-12, 12), (12, -12), (0, 0)], [(-12, -14), (-12, 0), (-12, 14), (12, -14), (12, 0), (12, 14)]][n - 1]]
    return d
def scene_domino(t, d, img): veranda(img, t, k=dict(bak=(.6, .6), agiz=.8), da=dict(bak=(.3, .8), agiz=1.), b=dict(bak=(-.3, .8), agiz=.9), v=dict(bak=(-.6, .5), agiz=konus(t, C[14][2], E[14]) or .9), tas=.34 + .67 * seg(t, T[14], E[14])); yakin(img, 540, 820, 1.0 + .06 * seg(t, T[14], T[15]))
def scene_teklif(t, d, img): veranda(img, t, k=dict(bak=(.9, 0), agiz=.2), da=dict(bak=(.9, 0), agiz=.1), b=dict(bak=(-.4, 0), agiz=konus(t, C[15][1], C[15][2]) or .9), v=dict(bak=(-.9, 0), agiz=.2)); yakin(img, 640, 830, 1.28); balon(img, 230, 170, 1010, 400, GOLD, ["Abilene'e yemeğe", 'gidelim mi?'], gec(t, C[15][1] - .1, .25), size=112)
def scene_olurlar(t, d, img):
    f = lambda i: konus(t, C[16][i], C[16][i] + .5) or (.7 if t > C[16][i] else -.2); g = lambda i: .9 * (t < C[16][i] or t > C[16][i] + .5); veranda(img, t, k=dict(bak=(.7, 0), agiz=f(1), kas=g(1)), da=dict(bak=(.7, 0), agiz=f(3), kas=g(3)), b=dict(bak=(-.5, 0), agiz=.9), v=dict(bak=(-.7, 0), agiz=f(5), kas=g(5))); yakin(img, 540, 850, 1.0)
    for i, x in ((1, 150), (3, 415), (5, 930)): balon(img, x - 122, 390, x + 122, 540, GOLD, ['Olur.'], gec(t, C[16][i] - .08, .15), size=112)
def scene_sicakyol(t, d, img):
    if t > C[17][2] - .15:          # lokanta tabağı
        u = seg(t, C[17][2], E[17] + .3); kutu(d, (190, 206, 200)); [d.rectangle([x, y, x + 90, y + 90], fill=(214, 226, 220)) for x in range(0, W, 180) for y in range(150, 1390, 180)]; d.ellipse([150, 560, 930, 1180], fill=BEYAZ, outline=INK, width=12); d.ellipse([240, 640, 840, 1090], fill=(232, 230, 224), outline=GRI, width=6); d.polygon([(330 + 0, 900), (380, 770), (520, 720), (690, 760), (760, 890), (680, 1000), (460, 1020)], fill=(140, 122, 96), outline=INK, width=10); [d.ellipse([x - 15, y - 15, x + 15, y + 15], fill=(120, 146, 84), outline=INK, width=4) for x, y in ((420, 1010), (720, 960), (610, 1030))]
        for q in (-1, 1): x = 545 + q * 60; d.line([(x - 18, 824), (x + 18, 860)], fill=INK, width=9); d.line([(x + 18, 824), (x - 18, 860)], fill=INK, width=9)
        d.arc([500, 890, 590, 960], 200, 340, fill=INK, width=9); a = t * 5; x, y = 560 + 230 * math.cos(a), 640 + 90 * math.sin(2 * a); d.ellipse([x - 14, y - 10, x + 14, y + 10], fill=INK); [d.ellipse([x + g - 12, y - 26, x + g + 12, y - 6], fill=(210, 220, 226), outline=INK, width=3) for g in (-10, 10)]; yakin(img, 540, 830, 1 + .08 * u); return
    k = t - T[17]; kutu(d, (250, 206, 136)); d = gunes(img, 830, 340); [d.polygon([((x := (i * 620 + 60 * k) % 1860 - 500), 880), (x + 60, 720), (x + 300, 720), (x + 370, 880)], fill=(206, 122, 82), outline=INK, width=7) for i in range(3)]; d.rectangle([0, 880, W, 1390], fill=KUM); d.line([(0, 880), (W, 880)], fill=INK, width=7); [kaktus(d, (i * 560 + 420 * k) % 1680 - 200, 1010, .75) for i in range(3)]; d.rectangle([0, 1130, W, 1340], fill=(130, 120, 116), outline=INK, width=6)
    [d.rectangle([(i * 260 + 760 * k) % 1560 - 260, 1290, (i * 260 + 760 * k) % 1560 - 110, 1306], fill=CREAM) for i in range(6)]; [d.ellipse([930 + 60 * i + 20 * math.sin(t * 9 + i) - 40 - 8 * i, 1200 - 24 * i - 34, 930 + 60 * i + 40 + 8 * i, 1200 - 24 * i + 34], fill=(240, 214, 170), outline=INK, width=5) for i in range(3)]
    ag = -1; araba(d, 500, 1240, 1.05, t, (170, 92, 74), [(-78, 0, (150, 146, 140), ag), (10, 0, (178, 172, 168), ag), (110, 0, (92, 58, 40), ag), (190, 0, (214, 160, 70), ag)], eski=True)
    if t > C[17][1] - .1: yakin(img, 520, 990, lerp(1.0, 1.5, ease(seg(t, C[17][1] - .1, C[17][1] + .4)))); d = ImageDraw.Draw(img); rozet(d, '41 derece', x1=600) if False else None
    d = ImageDraw.Draw(img); rozet(d, '80 km' if t < C[17][1] - .1 else 'Klima yok', x1=430 if t < C[17][1] - .1 else 560)
BIK = dict(kas=1.0, agiz=-.6)
def scene_donus(t, d, img): u = 1 - gec(t, C[18][1] - .3, .7); veranda(img, t, k=dict(x=VX[0] - 500 * u, bak=(0, .9), **BIK), da=dict(x=VX[1] - 700 * u, bak=(0, .9), **BIK), b=dict(x=VX[2] - 900 * u, bak=(0, .9), **BIK), v=dict(x=VX[3] - 1100 * u, bak=(0, .9), **BIK), aksam=True, ter=1. if u < .1 else 0.); yakin(img, 540, 820, 1.02); d = ImageDraw.Draw(img); rozet(d, '4 saat sonra', x1=640)
def scene_sessiz(t, d, img): veranda(img, t, k=dict(bak=(-.9, 0), **BIK), da=dict(bak=(0, 1), **BIK), b=dict(bak=(0, -.8), **BIK), v=dict(bak=(.9, 0), kas=-.6, agiz=-.6), aksam=True, ter=1.); yakin(img, 540, 830, 1.04 + .06 * seg(t, T[19], E[19] + 1)); a = t * 4; x, y = 540 + 300 * math.cos(a * .8), 430 + 60 * math.sin(a * 2.3); d = ImageDraw.Draw(img); d.ellipse([x - 11, y - 8, x + 11, y + 8], fill=INK); [d.ellipse([x + g - 10, y - 22, x + g + 10, y - 5], fill=(236, 226, 214), outline=INK, width=3) for g in (-8, 8)]
def scene_anne(t, d, img): u = gec(t, C[20][1] - .2, .4); veranda(img, t, k=dict(bak=(.9, 0), **BIK), da=dict(bak=(.9 * u, 1 - u), **BIK), b=dict(bak=(.9 * u, 0), **BIK), v=dict(bak=(-.3, .3), kas=1.0, agiz=konus(t, C[20][1], C[20][2]) or -.3), aksam=True, ter=1.); yakin(img, 760, 830, lerp(1.2, 1.4, u)); balon(img, 300, 170, 1040, 400, CREAM, ['Ben aslında gitmek', 'istemiyordum.'], gec(t, C[20][1] - .1, .25), size=106)
def scene_damat(t, d, img): a, b = C[21][0] + .35, C[21][1] - .05; veranda(img, t, k=dict(bak=(.9, 0), kas=1., agiz=konus(t, b, b + .6) or -.4), da=dict(bak=(.8, 0), kas=1., agiz=konus(t, a, a + .6) or -.3), b=dict(bak=(-.9, 0), kas=1.2, agiz=-.4), v=dict(bak=(-.9, 0), kas=1., agiz=0), aksam=True, ter=1.); yakin(img, 330, 840, 1.25); balon(img, 330, 330, 700, 480, CREAM, ['Ben de.'], gec(t, a, .2), size=112); balon(img, 30, 176, 380, 320, CREAM, ['Ben de.'], gec(t, b, .2), size=106)
def scene_baba(t, d, img): u = gec(t, C[22][1] - .15, .35); veranda(img, t, k=dict(bak=(.9, 0), kas=-.5, agiz=-.3), da=dict(bak=(.9, 0), kas=-.5, agiz=-.3), b=dict(bak=(0, .8 * u), kas=1.5, agiz=konus(t, C[22][1], E[22]) or -.4, kafa=(0, 10 * u), kizar=.55 + .4 * u, egik=.35 * u), v=dict(bak=(-.9, 0), kas=-.7, agiz=-.4), aksam=True, ter=1.); yakin(img, 680, 830, lerp(1.15, 1.4, ease(seg(t, T[22], C[22][1])))); balon(img, 330, 176, 1010, 350, CREAM, ['Sıkıldınız sandım.'], u, size=104)
# ---------- Selim'in kapısı ----------
def hol(img, t, a={}, s={}, once=None):
    def ciz(l, d, p):
        kutu(d, (222, 208, 180)); d.rectangle([60, 260, 440, 1390], fill=NIGHT, outline=INK, width=12); [d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(220, 226, 240)) for x, y in ((120, 340), (210, 480), (330, 380), (390, 560), (150, 640))]; d.ellipse([290, 320, 360, 390], fill=(236, 230, 200)); d.rectangle([660, 330, 1000, 352], fill=(150, 104, 74), outline=INK, width=6)
        for x, c in ((720, KARIK), (840, HARDAL), (940, GRI)): d.line([(x, 352), (x, 380)], fill=INK, width=8); d.polygon([(x - 36, 380), (x + 36, 380), (x + 54, 640), (x - 54, 640)], fill=c, outline=INK, width=6)
        glow(l, (600, 260), 420, (255, 236, 180), .55)
    d = sabit('hol', img, ciz)[0]; s is None or selim(d, **{**dict(x=770, y=880, s=1.2, t=t), **s}); a is None or adam(d, **{**dict(x=310, y=900, s=1.2, t=t), **a}); once and once(d); return d
def scene_kapida(t, d, img): hol(img, t, a=dict(bak=(.7, 0), agiz=.6, kas=.4), s=dict(bak=(-.8, 0), agiz=.8)); yakin(img, 540, 800, 1.0 + .05 * seg(t, T[23], E[23])); d = ImageDraw.Draw(img); rr(d, [660, 190, 990, 320], 24, fill=NIGHT); yaz(d, (825, 252), '21:10', 104, col=GOLD)
def ayakkabi(d, x, y, s, c=(120, 74, 48), bagli=1.):
    """yandan ayakkabı, burnu sağda; bagli 0-1 bağcık fiyongu"""
    q = lambda a, b: (x + a * s, y + b * s); d.polygon([q(-190, 0), q(-190, -190), q(-150, -210), q(-20, -200), q(40, -130), q(170, -100), q(230, -50), q(236, 0)], fill=c, outline=INK, width=int(11 * s)); d.rounded_rectangle([*q(-200, -8), *q(244, 34)], int(12 * s), fill=(70, 56, 50), outline=INK, width=int(8 * s)); [d.line([q(-6 + 28 * i, -186 + 30 * i), q(-64 + 28 * i, -150 + 30 * i)], fill=CREAM, width=int(11 * s)) for i in range(3)]
    p = q(-10, -196)
    if bagli > .1: [d.line([p] + [(p[0] + g * 86 * s * bagli * math.sin(a) , p[1] - 62 * s * bagli * math.sin(2 * a) - 10 * s) for a in np.linspace(0, math.pi / 2, 9)] + [p], fill=CREAM, width=int(12 * s), joint='curve') for g in (-1, 1)]
    [d.line([p, (p[0] + g * 70 * s, p[1] + 74 * s)], fill=CREAM, width=int(11 * s)) for g in (-1, 1)]
def yer(img): kutu(d := ImageDraw.Draw(img), (222, 208, 180)); d.rectangle([0, 1120, W, 1390], fill=(168, 122, 86)); d.line([(0, 1120), (W, 1120)], fill=INK, width=8); d.rounded_rectangle([110, 1180, 970, 1370], 24, fill=(150, 66, 58), outline=INK, width=8); return d
def bacak(d, x, y, s, c=LACI): d.polygon([(x - 190 * s, y - 190 * s), (x - 20 * s, y - 190 * s), (x + 30 * s, 100), (x - 230 * s, 100)], fill=c, outline=INK, width=int(11 * s))
def scene_bagla(t, d, img):
    d = yer(img); u = ease(seg(t, C[24][1] - .3, E[24])); bacak(d, 430, 1300, 1.7); ayakkabi(d, 430, 1300, 1.7, bagli=u); px, py = 413, 967
    for g in (-1, 1): h = (px + g * lerp(40, 170, u), py - lerp(10, 90, u)); ciz_el(d, h, (px + g * 420, 420), 92)
    yakin(img, 500, 950, 1.0 + .08 * u)
def scene_yatacaktim(t, d, img): o = t > C[25][2] - .15; hol(img, t, a=dict(y=1010, bak=(.8, -.8), kas=1.2, agiz=konus(t, T[25], C[25][1]) or konus(t, C[25][2], E[25]) or -.3, kizar=.35), s=dict(bak=(-.8, .7), agiz=.7 if not o else 0)); yakin(img, 460, 850, 1.12); balon(img, 60, 176, 790, 400 if o else 340, CREAM, ['Ben bugün evde', 'yatacaktım.'] if o else ['Selim...'], gec(t, T[25], .2), size=112)
def scene_susar(t, d, img): hol(img, t, a=dict(bak=(.9, -.3), kas=1.4, agiz=-.4, kizar=.35), s=dict(bak=(-.8, .3), kas=.5, agiz=0)); yakin(img, lerp(620, 770, ease(seg(t, T[26] - .2, E[26]))), 780, lerp(1.2, 1.7, ease(seg(t, T[26] - .2, E[26] + .3))))
def scene_bende(t, d, img):
    i = 0 if t < C[27][2] - .12 else 1 if t < C[27][3] - .12 else 2; s = [['Ben de.'], ['Geçen ay siz', 'çağırdınız.'], ['Ayıp olmasın', 'dedim.']][i]; a = [T[27], C[27][2] - .12, C[27][3] - .12][i]; hol(img, t, a=dict(bak=(.9, 0), kas=lerp(1.4, .2, gec(t, C[27][1], .5)), agiz=-.2 if i < 2 else .4), s=dict(bak=(-.7, .5 * (i == 2)), kas=1.2, agiz=konus(t, T[27], C[27][1]) or konus(t, C[27][2], E[27]) or -.2, kizar=.4 * (i == 2))); yakin(img, 640, 820, 1.18); balon(img, 330, 176, 1010, 350 if i == 0 else 410, CREAM, s, gec(t, a, .2), size=118)
def scene_gulus(t, d, img): a = C[28][1] + .15; b = E[28] + .1; hol(img, t, a=dict(bak=(.9, 0), kas=.5, agiz=.2) if t < b else dict(kas=.3, **kahkaha(t)), s=dict(bak=(-.9, 0), kas=.5, agiz=.2) if t < a else dict(kas=.3, **kahkaha(t + .1))); yakin(img, 540, 800, lerp(1.0, 1.14, ease(seg(t, T[28], a))))
def scene_haftaya(t, d, img): hol(img, t, a=dict(bak=(.9, 0), agiz=1.), s=dict(bak=(-.8, 0), agiz=konus(t, T[29], E[29]) or 1., yumuk=t > E[29])); yakin(img, 600, 820, 1.12); balon(img, 330, 176, 1030, 400, CREAM, ['Haftaya da gelin', 'diyecektim.'], gec(t, T[29], .2), size=110)
def adamkapi(img, t, **k): d = hol(img, t, s=None, a=None); return d, adam(d, 540, 940, 1.6, t, **k)
def scene_salla2(t, d, img):          # açılıştaki kare: bu sefer gülerek
    d, b = adamkapi(img, t, agiz=1., kas=.2, **salla(t)); salla_iz(d, 540, b[1], 1.6)
def scene_hayir(t, d, img): d, b = adamkapi(img, t, agiz=2.4 if t < T[31] + .5 else 1.2, yumuk=t > E[31], **salla(t, .7 * (1 - gec(t, E[31], .4)))); balon(img, 500, 178, 1010, 400, KIZIL, [''], gec(t, T[31] - .05, .12)); a = gec(t, T[31] - .05, .12); katman(img, lambda l, p, q: yaz(l, (755, 288), 'Hayır.', 190, col=CREAM), a)
def scene_agzi(t, d, img): hol(img, t, a=dict(bak=(.8, 0), agiz=1.3), s=dict(kas=.3, **kahkaha(t)) if t < E[32] + .4 else dict(bak=(-.8, 0), agiz=1.)); yakin(img, 540, 800, 1.04 + .05 * seg(t, T[32], T[33]))
def scene_caydaha(t, d, img):
    u = gec(t, T[33], .4); h = (955, lerp(1420, 1080, u)); hol(img, t, a=dict(bak=(.8, 0), agiz=.8), s=dict(bak=(-.8, 0), agiz=konus(t, T[33], C[33][1]) or 1.), once=lambda d: (kol(d, (912, 970), h, 130, YESIL, 1, 68), bardak(d, h[0], h[1] + 10, 1.15, 1, t), yumruk(d, h[0] + 6, h[1] - 6, .9))); yakin(img, 600, 830, 1.06); balon(img, 270, 176, 990, 400, CREAM, ['Bir çay daha', 'koyayım mı?'], gec(t, T[33], .2), size=116)
def scene_dusunur(t, d, img): u = gec(t, T[34], .3); adamkapi(img, t, bak=(lerp(.6, -.5, u) + .9 * gec(t, E[34], .4), -.9 * u), agiz=.0, kas=.4, kafa=(-8 * u, 0)); d = ImageDraw.Draw(img); n = int(seg(t, T[34], E[34] + .4) * 3.99); [d.ellipse([350 - 62 * i - (g := 16 + 8 * i), 560 - 74 * i - g, 350 - 62 * i + g, 560 - 74 * i + g], fill=CREAM, outline=INK, width=6) for i in range(n)]
def scene_olur2(t, d, img): adamkapi(img, t, bak=(0, 0), agiz=2.2 if t < E[35] else 1.3, yumuk=t > E[35] + .1, kafa=(0, 22 * abs(math.sin((t - T[35]) * 7)) * (t < T[35] + .95))); balon(img, 560, 178, 1010, 400, GOLD, ['Olur.'], gec(t, T[35] - .05, .12), size=190)
def scene_cikar(t, d, img):
    if t > E[36] + .55:          # içeride iki çay
        d = sofra(img, t, n=0, a=dict(bak=(.8, 0), agiz=1.1), s=dict(kas=.2, **kahkaha(t)), kisi=False); bardak(d, 330, 1300, 1.3, .9, t); bardak(d, 750, 1300, 1.3, .9, t); yakin(img, 540, 850, 1.05 + .04 * seg(t, E[36], E[36] + 3)); return
    d = yer(img); u = ease(seg(t, T[36] - .1, C[36][1] + .1)); v = ease(seg(t, C[36][1], E[36] + .3)); y = 1300 - 260 * v; q = lambda a, b: (430 + a * 1.7, y + b * 1.7); d.polygon([q(-186, -150), q(-60, -160), q(30, -96), q(170, -80), q(206, -30), q(196, 0), q(-186, 0)], fill=(206, 92, 78), outline=INK, width=16); bacak(d, 430, y + 60, 1.7); ayakkabi(d, 430 + 260 * v, 1300, 1.7, bagli=1 - u)
    if v < .9: ciz_el(d, (lerp(560, 760, v), lerp(930, 1010, u)), (960, 380), 92)
    yakin(img, 540, 950, 1.04)
# ---------- kapanış: takip daveti + yorum sorusu ----------
DAVET, SORU = ["Her akşam 20:00'de", 'yeni bir hikâye'], ['Sen en çok kime', 'hayır diyemiyorsun?']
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
KAPAK_YAZI, KAPAK_ALT = 'KIRMAMAK', 'Kafka Çay Evi Notları'
KANCA = ['Hayır diyemediğin', 'için kaç pazarın', 'gitti?']
KAPAK_SON = T[0] - .20
_KAPAK = {}
def kapak_img(tit=0):
    if tit in _KAPAK: return _KAPAK[tit]
    KZ = (26, 32, 54); img = Image.new('RGBA', (W, H), KZ + (255,)); glow(img, (532, 1060), 470, (255, 214, 140), .55); d = ImageDraw.Draw(img); u = tit / 6; b = adam(d, 470, 1080, 1.5, .5, bak=(1.1 * u, 0), kafa=(20 * u, 0), kas=1.6, agiz=2.2); tel_kulak(d, 470, 1080, 1.5, .5, GOMLEK, b, -1); salla_iz(d, 470, 868, 1.5)
    d.rounded_rectangle([730, 640, 985, 810], 40, fill=GOLD, outline=INK, width=9); d.polygon([(770, 804), (836, 804), (742, 880)], fill=GOLD); d.line([(770, 808), (742, 880), (836, 808)], fill=INK, width=9); yaz(d, (856, 722), 'Olur.', 122)
    d.rectangle([0, 1420, W, H], fill=KZ); d.rectangle([0, 0, 52, H], fill=(18, 22, 40)); d.line([(54, 0), (54, H)], fill=(60, 74, 108), width=4)
    for i, s in enumerate(KANCA): w = d.textlength(s, font=FKK); d.text((532 - w / 2, 216 + i * 122), s, font=FKK, fill=GOLD if i == 0 else CREAM)
    d.rectangle([1010, 0, 1028, H], fill=(181, 72, 60)); d.rectangle([1028, 0, W, H], fill=KZ)
    pen = Pen(d, 6); pen.poly([(170, 1400), (900, 1392), (904, 1640), (166, 1646)], fill=(246, 240, 226), w=7); yaz(d, (535, 1488), KAPAK_YAZI, 150); pen.line([(300, 1568), (770, 1566)], 4, mix(INK, .5)); yaz(d, (535, 1604), KAPAK_ALT, 48, col=(90, 80, 70))
    _KAPAK[tit] = img; return img
def kapak_t(t): return kapak_img(0 if t > KAPAK_SON + 1 else round(6 * math.sin(2 * math.pi * 1.7 * t)))          # kapakta baş iki yana sallanır; ilk ve son kare aynı
def kapak_ust(img, t):
    if t >= T[0] - .06: return img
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
    if t < T[0] - .22: img = kapak_t(t)
    else:
        img = scene_z(ad, b, t)
        if b >= GIRIS and t < b + .5: img = Image.blend(scene_z(*SC[idx - 1], t), img, ease(seg(t, b, b + .5)))
        img = img.convert('RGBA'); img = kapanis(img, t)
        if t > DUR - 1.4: img = Image.blend(img, kapak_img(), ease(seg(t, DUR - 1.4, DUR - .3)))      # döngü: son kare = ilk kare
        img = kapak_ust(img, t)
    if T[0] - .06 < t < T[4] - .1: d = ImageDraw.Draw(img); s = ' '.join(KANCA); w = d.textlength(s, font=FKS); d.text((W / 2 - w / 2, 66), s, font=FKS, fill=INK)          # kanca ilk sahnelerde üstte kalır
    subtitle(img, t)
    return img.convert('RGB')

def init():
    global PAPERS, FT, FK, FKB, FKK, FKS
    PAPERS = [paper(s) for s in (1, 2, 3)]
    FT = ImageFont.truetype(os.path.join(HERE, 'fonts/Nunito.ttf'), 62); FT.set_variation_by_axes([800])
    FKB = ImageFont.truetype(os.path.join(HERE, 'fonts/Nunito.ttf'), 118); FKB.set_variation_by_axes([900])
    FKK = ImageFont.truetype(os.path.join(HERE, 'fonts/Nunito.ttf'), 98); FKK.set_variation_by_axes([900])
    FKS = ImageFont.truetype(os.path.join(HERE, 'fonts/Nunito.ttf'), 46); FKS.set_variation_by_axes([900])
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
