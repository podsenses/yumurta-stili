# Babamın Mesleği arka planı (1080x1920, 24 fps): kağıt + yer çizgisi + altyazı. Ressam klasik render.py'nin genel hâli.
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
# ---------------- Babamın Mesleği: sahneler ----------------
# Tek masa: baba solda (bilgisayar), kız sağda (ödev). Babanın son satıra yazdığı kelime GÖSTERİLMEZ, eli kapatır.
# Eşlenen kareler: bu geceki pencere ↔ Prag 1912'deki pencere.
NIGHT = (30, 38, 66); GOLD = (250, 214, 120); CREAM = (250, 246, 236); TEN = (246, 238, 224); SAC = (60, 42, 36); BEYAZ = (248, 248, 246); MONTK = (176, 116, 30)
EKRAN = (190, 214, 255); GOMLEK = (78, 128, 178); KIZIL = (206, 88, 74); GRI = (176, 172, 166); LACI = (44, 60, 98)
B_ = dict(elbise=GOMLEK, kisa=True, sac='kisa'); K_ = dict(elbise=KIZIL, kisa=True, sac='kisa')
SC = [('mutfak', 0), ('rapor', T[1] - .2), ('odev', T[2] - .2), ('konu', C[2][2] - .25), ('neden', T[3] - .2), ('basini', T[4] - .2), ('puan', T[5] - .2), ('yaziyor', T[6] - .2),
      ('yil', T[7] - .3), ('bitmis', T[8] - .2), ('kabahat', T[9] - .2), ('yatti', T[10] - .2), ('vitamin', C[10][1] - .2), ('izin', C[10][2] - .2), ('herkes', T[11] - .2), ('birben', C[11][1] - .2),
      ('son', T[12] - .3), ('kagit', T[13] - .2), ('guluyor', T[14] - .2), ('eller', T[15] - .2), ('uyumus', T[16] - .4), ('bos', C[16][1] - .2), ('kapatir', T[17] - .2), ('kalem', T[18] - .2),
      ('bakiyor', T[19] - .2), ('yazar', T[20] - .2)]
def olaylar():
    O = {'kapak': [T[0] - .22, T[0] - .10], 'sus': C[15][1] + .3, 'don': T[18] - .3, 'kapa': C[17][1] + .5, 'yaz': C[20][1], 'gazete': E[20] + 1.7}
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
def telefoncuk(d, x, y, s=1., aci=0., isik=True):
    ca, sa = math.cos(aci), math.sin(aci); q = lambda a, b: (x + s * (a * ca - b * sa), y + s * (a * sa + b * ca)); d.polygon([q(-17, -34), q(17, -34), q(17, 34), q(-17, 34)], fill=(40, 42, 54), outline=INK, width=int(max(3, 4 * s))); d.polygon([q(-11, -25), q(11, -25), q(11, 25), q(-11, 25)], fill=EKRAN if isik else (80, 84, 100))
# ---------- mutfak ----------
MASA = 1040
def mutfak(img, k=1., ad=None):
    """k=1 akşam, .4 herkes yattıktan sonra (yalnız masanın lambası)"""
    def ciz(l, d, p):
        g = lambda c: tint(c, .34 + .66 * (k > .9)) if k > .9 else tuple(int(lerp(v, n, .62)) for v, n in zip(tint(c, .62), (40, 44, 78)))
        kutu(d, g((238, 210, 166))); d.rectangle([0, 1250, W, 1390], fill=g((168, 122, 86))); d.line([(0, 1250), (W, 1250)], fill=INK, width=7)
        d.rectangle([70, 250, 330, 600], fill=NIGHT, outline=INK, width=10); d.line([(200, 250), (200, 600)], fill=INK, width=7); d.ellipse([240, 300, 290, 350], fill=(236, 230, 200)); [d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(200, 206, 226)) for x, y in ((110, 320), (150, 470), (250, 520), (120, 560), (300, 430))]
        d.rectangle([740, 230, 1010, 520], fill=g((150, 172, 150)), outline=INK, width=9); d.line([(875, 230), (875, 520)], fill=INK, width=7); d.line([(850, 350), (850, 410)], fill=INK, width=9); d.line([(900, 350), (900, 410)], fill=INK, width=9)
        d.rectangle([740, 640, 1010, 656], fill=g((150, 104, 74)), outline=INK, width=5); [d.rounded_rectangle([x, 588, x + 44, 640], 8, fill=g(c), outline=INK, width=5) for x, c in ((765, KIZIL), (835, CREAM), (905, GOMLEK))]
        d.ellipse([430, 480, 540, 590], fill=g(CREAM), outline=INK, width=8) if False else None
        glow(l, (540, 440), 560, (255, 226, 150), .75 if k > .9 else .6); d = ImageDraw.Draw(l)
        d.line([(540, 150), (540, 330)], fill=INK, width=7); d.polygon([(500, 330), (580, 330), (640, 420), (440, 420)], fill=(196, 92, 62), outline=INK, width=8); d.ellipse([512, 404, 568, 446], fill=(255, 246, 200), outline=INK, width=5)
    return sabit(ad or f'mutfak{k}', img, ciz)
def sandalye(d, x, yon, y=1300, h=300): c = (120, 84, 58); d.line([(x - yon * 62, y), (x - yon * 62, y - h)], fill=INK, width=20); d.line([(x - yon * 62, y), (x - yon * 62, y - h)], fill=c, width=9); d.rectangle([min(x - yon * 66, x + yon * 70), y - 142, max(x - yon * 66, x + yon * 70), y - 122], fill=c, outline=INK, width=5); d.line([(x + yon * 60, y - 124), (x + yon * 60, y)], fill=INK, width=12)
def masa(d, k=1.):
    c = (176, 122, 78) if k > .9 else (124, 88, 72); d.rectangle([150, MASA, 950, MASA + 30], fill=c, outline=INK, width=8)
    for x in (190, 890): d.rectangle([x, MASA + 30, x + 24, 1330], fill=tint(c, .85), outline=INK, width=6)
def laptop(img, d, ac=1., isik=1.):
    """yandan bilgisayar; menteşe (560,1034), ac=1 açık, 0 kapalı"""
    a = lerp(math.pi, 1.32, ac); q = (560 + 150 * math.cos(a), 1030 - 150 * math.sin(a))
    if isik > 0 and ac > .2: glow(img, (470, 950), 190, EKRAN, .75 * isik * ac); d = ImageDraw.Draw(img)
    cizgi(d, [(410, 1032), (560, 1032)], 16, (70, 74, 86)); cizgi(d, [(560, 1030), q], 18, INK); cizgi(d, [(560, 1030), q], 8, (120, 126, 140)); return d
def baba(d, t, elA=None, elB=None, **k):
    sandalye(d, 250, 1); r = fig(d, 250, 1300, 1.3, yon=1, t=t, otur=True, elA=elA or (452, 1018), elB=elB or (432, 1020), **{**B_, **dict(egim=20, goz='asagi'), **k}); return r
def kiz(d, t, elA=None, **k):
    sandalye(d, 850, -1); r = fig(d, 850, 1262, 1.02, yon=-1, t=t + 2, otur=True, elA=elA or (752, 1022), elB=(800, 1026), **{**K_, **dict(egim=-14, goz='asagi', kasA=-1, kasB=-1), **k}); x, y = r[2]
    for s in (-1, 1): d.ellipse([x + s * 66 - 21, y - 26, x + s * 66 + 21, y + 40], fill=SAC, outline=INK, width=5); d.ellipse([x + s * 56 - 9, y - 26, x + s * 56 + 9, y - 8], fill=GOLD, outline=INK, width=3)
    return r
def kagitcik(d): d.polygon([(640, 1034), (772, 1034), (752, 1022), (662, 1022)], fill=CREAM, outline=INK, width=4)
def yazi_eli(t, x=742): return (x + 9 * math.sin(t * 9), 1012 + 4 * math.sin(t * 14))
def ikisi(img, t, b={}, k={}, yaz_=True, tus=True):
    d, p = mutfak(img); v = 5 * math.sin(t * 17) if tus else 0
    baba(d, t, **{**dict(elA=(456, 1014 + v), elB=(430, 1016 - v)), **b}); e = yazi_eli(t) if yaz_ else (742, 1014); kiz(d, t, **{**dict(elA=e), **k}); masa(d); d = laptop(img, d); kagitcik(d)
    kalem(Pen(d, 5), e[0] - 6, e[1] + 14, .34); return d
def scene_mutfak(t, d, img): ikisi(img, t)
def scene_rapor(t, d, img): ikisi(img, t); yakin(img, 390, 860, 1.45 + .08 * seg(t, T[1], E[1] + 1))
def scene_odev(t, d, img): ikisi(img, t); yakin(img, 760, 920, 1.6)
def kagit(img, t, oy=0., cevap=0., vurgu=0.):
    oy = int(round(oy))          # ödev kâğıdı yakın plan; oy: kaydırma
    d = ImageDraw.Draw(img); kutu(d, (168, 114, 74)); [d.line([(0, y), (W, y + 14)], fill=(150, 100, 64), width=6) for y in range(230, 1390, 190)]
    d.rectangle([116, 236 + oy, 984, 2300 + oy], fill=(120, 78, 50)); d.rectangle([96, 216 + oy, 964, 2280 + oy], fill=CREAM, outline=INK, width=7)
    for y in range(470, 2200, 130): d.line([(130, y + oy), (930, y + oy)], fill=(196, 212, 230), width=4)
    d.line([(190, 220 + oy), (190, 2276 + oy)], fill=(226, 150, 140), width=4)
    yaz(d, (560, 350 + oy), 'Babamın Mesleği', 128, col=(178, 62, 52)); yaz(d, (215, 548 + oy), 'Bu işi neden seçtin?', 92, anchor='lm')
    u = None
    if cevap > 0: u = yaz_acil(img, d, (215, 680 + oy), 'Puanım oraya tutmuştu.', 88, cevap, col=(60, 90, 150))
    d = ImageDraw.Draw(img)
    if vurgu: d.rounded_rectangle([200, 1490 + oy, 200 + 730 * vurgu, 1740 + oy], 30, fill=(252, 232, 160))
    yaz(d, (215, 1555 + oy), 'Ne yaparken', 104, anchor='lm'); yaz(d, (215, 1675 + oy), 'hiç yorulmuyorsun?', 104, anchor='lm')
    d.line([(215, 1910 + oy), (915, 1910 + oy)], fill=INK, width=6); return d, u
def kucuk_el(d, x, y): kalem(Pen(d, 5), x, y, 1.); ciz_el(d, (x + 62, y - 40), (x + 330, y + 420), 78)
def scene_konu(t, d, img): d, _ = kagit(img, t); kucuk_el(d, 640 + 8 * math.sin(t * 2), 700)
def scene_neden(t, d, img): ikisi(img, t, yaz_=False, k=dict(goz='nokta', agiz=1.4 if (t * 5) % 2 < 1 and t < E[3] else .5, kafa=(-6, -4))); yakin(img, 640, 860, 1.28); balon(img, 330, 180, 1010, 400, CREAM, ['Baba, bu işi', 'neden seçtin?'], gec(t, T[3], .3), size=100)
def scene_basini(t, d, img): ikisi(img, t, yaz_=False, k=dict(goz='nokta')); yakin(img, 370, 850, 1.75)
def scene_puan(t, d, img): ikisi(img, t, yaz_=False, k=dict(goz='nokta'), b=dict(agiz=0)); yakin(img, 430, 880, 1.28); balon(img, 90, 180, 800, 400, CREAM, ['Puanım oraya', 'tutmuştu.'], gec(t, T[5], .3), size=100)
def scene_yaziyor(t, d, img):
    f = seg(t, T[6], E[6] + 1.1); d, u = kagit(img, t, cevap=max(f, .001)); kucuk_el(d, u[0] + 6, u[1] + 8 * math.sin(t * 22) * (f < 1))
# ---------- on iki yıl ----------
def scene_yil(t, d, img):
    kutu(d, (228, 206, 172)); f = seg(t, T[7] - .1, C[7][0] + 1.5); n = 1 + min(11, int(f * 12)); y = 2014 + n
    fig(d, 270, 1300, 1.5, yon=1, t=t, **B_, egim=26 * f, kafa=(8 * f, 16 * f), goz='asagi' if f > .6 else 'nokta', agiz=lerp(.6, -1, f))
    d.rectangle([500, 330, 970, 960], fill=(178, 62, 52), outline=INK, width=9); d.rectangle([500, 460, 970, 960], fill=CREAM, outline=INK, width=9); [d.ellipse([x - 13, 310, x + 13, 356], fill=INK) for x in (600, 735, 870)]
    yaz(d, (735, 400), f'{y}', 96, col=CREAM); yaz(d, (735, 690), f'{n}', 330); yaz(d, (735, 885), 'yıl', 96); d.line([(0, 1300), (W, 1300)], fill=INK, width=7)
def scene_bitmis(t, d, img):
    kutu(d, (206, 184, 160)); d.rectangle([0, 1300, W, 1390], fill=(150, 110, 82)); d.line([(0, 1300), (W, 1300)], fill=INK, width=7); d.rectangle([130, 420, 500, 1300], fill=NIGHT, outline=INK, width=10); d.polygon([(130, 420), (40, 470), (40, 1370), (130, 1300)], fill=(140, 90, 62), outline=INK, width=9)
    d.rectangle([760, 560, 990, 584], fill=(120, 84, 58), outline=INK, width=6); [d.line([(x, 584), (x, 624)], fill=INK, width=9) for x in (800, 875, 950)]
    u = ease(seg(t, bas_ad('bitmis'), E[8] + .4)); x = lerp(330, 570, u); h = 5 * abs(math.sin(t * 4.2)) * (u < .98); r = fig(d, x, 1300 - h, 1.45, yon=1, t=t, egim=46, kafa=(26, 30), goz='kapali' if u > .7 else 'asagi', agiz=-1, elA=(x + 90, 1130 - h), elB=(x + 20, 1150 - h), **B_)
    hx, hy = r[0]; d.rounded_rectangle([hx - 66, hy + 14, hx + 66, hy + 104], 14, fill=(110, 78, 56), outline=INK, width=7); d.arc([hx - 28, hy - 14, hx + 28, hy + 34], 180, 360, fill=INK, width=8)
def scene_kabahat(t, d, img):
    kutu(d, (186, 204, 206)); [d.line([(0, y), (W, y)], fill=(170, 188, 190), width=5) for y in range(150, 1390, 120)]; [d.line([(x, 150), (x, 1390)], fill=(170, 188, 190), width=5) for x in range(60, W, 120)]
    d.rounded_rectangle([560, 300, 980, 1000], 40, fill=(222, 236, 240), outline=INK, width=12); u = gec(t, C[9][1] - .2, .4); el = lambda x, y, s: (x + s * lerp(60, 150, u), y - lerp(230, 330, u))
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay); fig(ld, 770, 1230, 1.4, yon=-1, t=t, goz='nokta', agiz=-1, elA=el(770, 1230, -1), **{**B_, 'elbise': tint(GOMLEK, 1.12)}); m = Image.new('L', img.size, 0); ImageDraw.Draw(m).rounded_rectangle([568, 308, 972, 992], 34, fill=255); img.paste(lay, (0, 0), Image.fromarray(np.minimum(np.asarray(m), np.asarray(lay.getchannel('A')))))
    d = ImageDraw.Draw(img); d.rectangle([540, 1080, 1010, 1120], fill=CREAM, outline=INK, width=8); fig(d, 270, 1330, 1.55, yon=1, t=t, goz='nokta', agiz=-1, elA=el(290, 1300, 1), **B_)
# üç çare
def etiket(d, s): yaz(d, (540, 245), s, 104)
def scene_yatti(t, d, img):
    kutu(d, (52, 58, 96)); d.ellipse([820, 220, 920, 320], fill=(236, 230, 200)); d.rectangle([90, 960, 990, 1150], fill=(140, 96, 66), outline=INK, width=9); d.rectangle([90, 760, 130, 1300], fill=(120, 80, 56), outline=INK, width=8); d.rectangle([950, 900, 990, 1300], fill=(120, 80, 56), outline=INK, width=8)
    d.rounded_rectangle([140, 850, 400, 965], 40, fill=BEYAZ, outline=INK, width=7); d.ellipse([240, 770, 400, 930], fill=TEN, outline=INK, width=13); d.pieslice([236, 764, 404, 930], 180, 360, fill=SAC); d.ellipse([252, 812, 392, 926], fill=TEN)
    [d.ellipse([x - 8, 848, x + 8, 870], fill=INK) for x in (322, 366)]; d.line([(334, 900), (360, 900)], fill=INK, width=7); d.rounded_rectangle([380, 850 - 6 * math.sin(t * 1.6), 950, 1060], 60, fill=GOMLEK, outline=INK, width=9); d.rectangle([640, 470, 850, 590], fill=(30, 34, 50), outline=INK, width=8); yaz(d, (745, 530), '21:30', 84, col=(250, 120, 90))
def scene_vitamin(t, d, img):
    kutu(d, (240, 220, 182)); u = ease(seg(t, C[10][1] - .1, C[10][1] + .7)); h = (lerp(520, 455, u), lerp(900, 700, u)); fig(d, 330, 1330, 1.75, yon=1, t=t, elA=h, agiz=1.5 if u > .6 else 0, **B_); d.ellipse([h[0] - 4, h[1] - 36, h[0] + 36, h[1] - 12], fill=(236, 140, 50), outline=INK, width=5)
    d.rectangle([600, 1090, 1010, 1120], fill=(150, 104, 74), outline=INK, width=7); rr(d, [690, 780, 900, 1090], 26, fill=(236, 140, 50)); d.rectangle([710, 720, 880, 784], fill=BEYAZ, outline=INK, width=8); d.rectangle([690, 870, 900, 1000], fill=CREAM, outline=INK, width=6); yaz(d, (795, 935), 'vitamin', 66)
def scene_izin(t, d, img):
    kutu(d, (170, 214, 232)); d.ellipse([800, 210, 930, 340], fill=(252, 220, 110), outline=INK, width=7); d.rectangle([0, 760, W, 1010], fill=(72, 146, 178)); [d.arc([x + 30 * math.sin(t * 1.3), 790 + 60 * (i % 3), x + 110 + 30 * math.sin(t * 1.3), 820 + 60 * (i % 3)], 200, 340, fill=(200, 230, 240), width=6) for i, x in enumerate(range(20, 1000, 120))]; d.rectangle([0, 1010, W, 1390], fill=(238, 214, 160))
    d.line([(250, 1250), (300, 560)], fill=INK, width=12); d.pieslice([60, 480, 540, 800], 188, 368, fill=KIZIL, outline=INK, width=8); d.line([(420, 1290), (560, 1180), (860, 1180)], fill=(120, 84, 58), width=26); d.line([(560, 1180), (420, 930)], fill=(120, 84, 58), width=26)
    cizgi(d, [(500, 1070), (620, 1150), (760, 1110), (880, 1160)], 15); d.polygon([(440, 960), (520, 930), (650, 1110), (590, 1160)], fill=GOMLEK, outline=INK, width=9); d.ellipse([370, 800, 520, 950], fill=TEN, outline=INK, width=13); d.pieslice([366, 794, 524, 950], 150, 330, fill=SAC); d.arc([440, 860, 466, 880], 15, 165, fill=INK, width=6); d.arc([478, 868, 504, 888], 15, 165, fill=INK, width=6); d.arc([452, 906, 492, 934], 200, 340, fill=INK, width=6)
    a = gec(t, C[10][2] + .35, .35); balon(img, 560, 420, 900, 590, CREAM, ['yorgun'], a, size=92)
def scene_herkes(t, d, img):
    kutu(d, (226, 216, 196)); u = gec(t, C[11][1] - .1, .5)
    for k in range(9):
        j, i = divmod(k, 3); x, y = 200 + 330 * i, 560 + 370 * j; o = k == 4; e = dict(egim=30, kafa=(20, 34), goz='kapali', agiz=-1) if o else dict(egim=6, goz='asagi', agiz=.5); v = 0 if o else 4 * math.sin(t * 16 + k)
        fig(d, x - 46, y + 60, .86, yon=1, t=t + k, otur=True, elA=(x + 74, y - 72 + v), **e, **(B_ if o else dict(elbise=mix(GRI, 1), kisa=True, sac='kisa' if k % 2 else 'topuz')))
        d.rectangle([x + 4, y - 62, x + 140, y - 46], fill=(150, 104, 74), outline=INK, width=5); d.rectangle([x + 124, y - 46, x + 136, y + 60], fill=(150, 104, 74), outline=INK, width=4); cizgi(d, [(x + 92, y - 66), (x + 108, y - 140)], 9)
def scene_birben(t, d, img): scene_herkes(t, d, img); u = ease(seg(t, bas_ad('birben'), E[11] + .6)); yakin(img, lerp(540, 510, u), lerp(770, 850, u), lerp(1.02, 2.5, u))
# ---------- son soru ----------
def scene_son(t, d, img): ikisi(img, t, yaz_=False, k=dict(goz='nokta', agiz=1.4 if (t * 5) % 2 < 1 and t < E[12] else .4)); yakin(img, 640, 860, 1.28); balon(img, 380, 190, 1010, 370, CREAM, ['Baba, son soru.'], gec(t, T[12], .3), size=104)
def scene_kagit(t, d, img): u = ease(seg(t, T[13] + .1, C[13][1] + .1)); kagit(img, t, oy=-1130 * u, cevap=1, vurgu=ease(seg(t, C[13][1], E[13])))
def scene_guluyor(t, d, img): h = 5 * abs(math.sin(t * 7)) * (t < E[14] + .3); ikisi(img, t, yaz_=False, tus=False, k=dict(goz='nokta', agiz=.3), b=dict(goz='nokta', agiz=1.4, kafa=(6, -4 - h))); yakin(img, 400, 860, 1.6)
def scene_eller(t, d, img):
    kutu(d, (176, 122, 78)); s = t > C[15][1]; rr(d, [150, 180, 930, 700], 30, fill=(50, 54, 68), w=10); d.rectangle([186, 214, 894, 668], fill=(236, 242, 252)); yaz(d, (540, 280), 'RAPOR', 84); [d.rectangle([250 + 110 * i, 600 - h, 320 + 110 * i, 600], fill=GOMLEK, outline=INK, width=4) for i, h in enumerate((120, 170, 90, 210, 150))]; d.line([(230, 602), (850, 602)], fill=INK, width=6)
    if (t * 1.1) % 1 < .55: d.line([(812, 380), (812, 440)], fill=INK, width=8)
    d.polygon([(130, 710), (950, 710), (1010, 1200), (70, 1200)], fill=(120, 126, 140), outline=INK, width=10)
    for j in range(5):
        for i in range(10): x = 128 + 84 * i - j * 5 + i * j * 1.4; y = 748 + 74 * j; d.rounded_rectangle([x, y, x + 68, y + 56], 10, fill=(58, 62, 76), outline=INK, width=3)
    v = 0 if s else 14 * math.sin(t * 17); ciz_el(d, (370, 930 + v), (180, 1420), 92); ciz_el(d, (710, 930 - v), (900, 1420), 92)
    for x, w_ in ((370, v), (710, -v)): [cizgi(d, [(x + q * .7, 930 + w_), (x + q * 1.5, 850 + w_ + abs(q) * .35)], 24, INK) or cizgi(d, [(x + q * .7, 930 + w_), (x + q * 1.5, 850 + w_ + abs(q) * .35)], 13, TEN) for q in (-42, -15, 14, 42)]
# ---------- gece ----------
def scene_uyumus(t, d, img):
    kutu(d, (62, 60, 98)); d.rectangle([640, 230, 930, 560], fill=NIGHT, outline=INK, width=9); d.ellipse([800, 280, 860, 340], fill=(236, 230, 200)); d.rectangle([90, 960, 990, 1150], fill=(168, 128, 128), outline=INK, width=9); [d.rectangle([x, 800, x + 40, 1300], fill=(140, 104, 108), outline=INK, width=8) for x in (90, 950)]
    d.rounded_rectangle([140, 856, 410, 965], 40, fill=BEYAZ, outline=INK, width=7); [d.ellipse([x - 24, 850, x + 24, 930], fill=SAC, outline=INK, width=6) for x in (212, 392)]; d.ellipse([230, 790, 374, 934], fill=TEN, outline=INK, width=11); d.pieslice([226, 784, 378, 930], 180, 360, fill=SAC); d.ellipse([240, 826, 364, 930], fill=TEN); [d.arc([x - 13, 862, x + 13, 882], 15, 165, fill=INK, width=6) for x in (280, 326)]; d.arc([288, 890, 320, 912], 20, 160, fill=INK, width=5)
    h = 8 * math.sin(t * 1.7); d.rounded_rectangle([350, 880 - h, 950, 1060], 60, fill=KIZIL, outline=INK, width=9); [yaz(d, (440 + 60 * i, 740 - 70 * i - 10 * math.sin(t * 2 + i)), 'z', 70 + 26 * i, col=(200, 206, 236)) for i in range(3)]
def karart(img, a): img.alpha_composite(Image.new('RGBA', (W, 1240), (24, 26, 56, int(255 * a))), (0, 150))
def scene_bos(t, d, img): kagit(img, t, oy=-1130, cevap=1); glow(img, (600, 640), 520, (255, 226, 150), .3); karart(img, .22); a = gec(t, C[16][2] - .1, .5); d = ImageDraw.Draw(img); d.rounded_rectangle([196, 640, 196 + 740 * a, 800], 26, outline=(200, 60, 48), width=9) if a > .05 else None
def yalniz(img, t, ac=0., tut=False, **k):
    d, p = mutfak(img, .4); sandalye(d, 850, -1); e = k.pop('el', None); r = baba(d, t, **{**dict(elA=e or (470, 1016), elB=(430, 1020)), **k}); masa(d, .4); d = laptop(img, d, ac, ac) if ac is not None else d; return d, r
def scene_kapatir(t, d, img):
    u = ease(seg(t, C[17][1] - .1, OLAY['kapa'])); a = lerp(math.pi, 1.32, 1 - u); el = (560 + 150 * math.cos(a), 1024 - 150 * math.sin(a)); d, r = yalniz(img, t, 1 - u, el=el); kagitcik(d); kalem(Pen(d, 5), 790, 1034, .34); yakin(img, 470, 880, 1.35)
def scene_kalem(t, d, img):
    d, _ = kagit(img, t, oy=-1130, cevap=1); karart(img, .2); d = ImageDraw.Draw(img); u = ease(seg(t, T[18] - .1, C[18][1] + .2)); v = ease(seg(t, C[18][1] + .4, E[18] + .5)); x, y = 560 - 60 * v, 1130 - 160 * v; kalem(Pen(d, 5), x, y, 1.25); ciz_el(d, (lerp(1000, x + 96, u), lerp(1330, y - 96, u)), (lerp(1240, 900, u), 1560), 104)
def scene_bakiyor(t, d, img):
    d, p = mutfak(img, .4); sandalye(d, 850, -1); e = (524, 978); masa(d, .4); d.polygon([(440, 1036), (690, 1036), (664, 1014), (466, 1014)], fill=CREAM, outline=INK, width=4); kalem(Pen(d, 5), 497, 1020, .5); baba(d, t, elA=e, elB=(430, 1022), egim=34, kafa=(16, 16), agiz=0); yakin(img, 420, 860, 1.4 + .5 * ease(seg(t, T[19], E[19] + 1)))
def scene_yazar(t, d, img):
    d, _ = kagit(img, t, oy=-1130, cevap=1); glow(img, (600, 640), 520, (255, 226, 150), .35); karart(img, .16); d = ImageDraw.Draw(img); f = seg(t, OLAY['yaz'], E[20] + 1.2); b = 0 < f < 1; x = 330 + 230 * f + 7 * math.sin(t * 19) * b; y = 752 + 12 * math.sin(t * 25) * b
    kalem(Pen(d, 5), x + 40, y + 10, 1.25); ox = (x - 330) * .55
    for w_, c in ((0, INK), (12, TEN)):          # avuç ve parmaklar satırı kapatır; yazılan kelime gösterilmez
        cizgi(d, [(520 + ox, 830), (820 + ox * .4, 1500)], 250 - 2 * w_, c); d.rounded_rectangle([190 + ox + w_, 640 + w_, 700 + ox - w_, 960 - w_], 130, fill=c)
    for k in range(3): cizgi(d, [(212 + ox, 735 + 62 * k), (330 + ox - 18 * k, 735 + 62 * k)], 8)
# ---------- gazete ----------
# Son sözden sonra açılır pencere gibi beliren gazete; izleyeni açıklamaya yönlendirir (seslendirme yok).
_GAZETE = []
def gazete_img():
    if _GAZETE: return _GAZETE[0]
    w, h = 900, 1090; g = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(g); p = Pen(d, 9); K = (247, 241, 226); G = (120, 110, 98)
    d.rectangle([6, 6, w - 6, h - 6], fill=K, outline=INK, width=8)
    fb = lambda s: (lambda f: (f.set_variation_by_axes([900]), f)[1])(ImageFont.truetype(os.path.join(HERE, 'fonts/Nunito.ttf'), s))
    d.text((w / 2, 88), 'KAFKA ÇAYEVİ GAZETESİ', font=fb(64), fill=INK, anchor='mm'); [d.line([(40, y), (w - 40, y)], fill=INK, width=k) for y, k in ((142, 7), (154, 3), (206, 3))]
    yaz(d, (50, 181), 'Pazar baskısı', 40, col=G, anchor='lm'); yaz(d, (w - 50, 181), '1880 · Belçika', 40, col=G, anchor='rm')
    for i, s_ in enumerate(MANSET): d.text((w / 2, 276 + 86 * i), s_, font=fb(62), fill=(178, 62, 52) if i == len(MANSET) - 1 else INK, anchor='mm')
    # kafesteki kuş
    x0, y0, x1, y1 = 60, 440, 440, 850; d.rectangle([x0, y0, x1, y1], fill=(222, 212, 190), outline=INK, width=6); cx = 250
    d.line([(cx, 452), (cx, 490)], fill=INK, width=6); d.arc([130, 486, 370, 720], 180, 360, fill=INK, width=8); d.rectangle([124, 790, 376, 812], fill=INK); d.line([(170, 742), (330, 742)], fill=INK, width=8)
    d.ellipse([196, 640, 300, 730], fill=GOLD, outline=INK, width=7); d.ellipse([264, 600, 332, 668], fill=GOLD, outline=INK, width=7); d.polygon([(328, 626), (356, 638), (328, 648)], fill=(214, 120, 52), outline=INK, width=4); d.ellipse([298, 622, 310, 636], fill=INK); d.polygon([(204, 690), (150, 720), (210, 712)], fill=(214, 160, 60), outline=INK, width=5); [d.line([(x, 732), (x, 744)], fill=INK, width=5) for x in (240, 262)]
    for x in (132, 172, 212, 288, 328, 368): d.line([(x, 604 - math.sqrt(max(0, 118 ** 2 - (x - cx) ** 2))), (x, 792)], fill=INK, width=6)
    r = np.random.default_rng(6)
    for k in range(7): y = 456 + 31 * k; d.rounded_rectangle([474, y, 474 + (366 if k % 5 != 4 else 210) - int(r.uniform(0, 22)), y + 12], 6, fill=(188, 178, 160))
    # fırça ve ilk boya izi
    pts = [(500 + 30 * i, 800 - 16 * math.sin(i * .9)) for i in range(8)]; d.line(pts, fill=(62, 104, 168), width=30, joint='curve'); u = (.8, -.6); n = (.6, .8); q = lambda a, b: (706 + u[0] * a + n[0] * b, 792 + u[1] * a + n[1] * b)
    d.polygon([q(62, -9), q(178, -6), q(178, 6), q(62, 9)], fill=(196, 92, 62), outline=INK, width=5); d.polygon([q(36, -15), q(64, -12), q(64, 12), q(36, 15)], fill=(200, 200, 196), outline=INK, width=5); d.polygon([q(-14, 0), q(14, -19), q(38, -15), q(38, 15), q(14, 19)], fill=(62, 104, 168), outline=INK, width=5)
    d.rounded_rectangle([44, 894, w - 44, 1050], 30, fill=GOLD, outline=INK, width=7); yaz(d, (w / 2 - 40, 972), 'Haberin devamı açıklamada', 72)
    _GAZETE.append(g); return g
MANSET = ['DÖRT İŞTE TUTUNAMADI.', 'SONRA ELİNE FIRÇA ALDI.']
def gazete(img, t):
    a = OLAY['gazete']; u = seg(t, a, a + .5)
    if u <= 0: return
    img.alpha_composite(Image.new('RGBA', (W, H), (24, 26, 50, int(150 * ease(u))))); g = gazete_img(); v = 1 - (1 - u) ** 3; z = max(.05, v * (1 + .10 * math.sin(math.pi * u))); c = g.rotate(-3 + 26 * (1 - v), Image.BICUBIC, expand=True); c = c.resize((max(2, int(c.width * z)), max(2, int(c.height * z))), Image.BICUBIC if z < 1 else Image.BILINEAR); img.alpha_composite(c, (int(max(0, 540 - c.width / 2)), int(max(0, 800 - c.height / 2)))) if c.width <= W else img.paste(c.crop(((c.width - W) // 2, 0, (c.width + W) // 2, c.height)), (0, int(800 - c.height / 2)), c.crop(((c.width - W) // 2, 0, (c.width + W) // 2, c.height)))
    if u >= 1: d = ImageDraw.Draw(img); y = 1175 + 16 * math.sin((t - a) * 6); cizgi(d, [(880, y - 50), (880, y + 46)], 15); cizgi(d, [(846, y + 12), (880, y + 50), (914, y + 12)], 15)
# ---------- kapak + kanca ----------
KAPAK_YAZI, KAPAK_ALT = 'BULMAK', 'Kafka Çay Evi Notları · Babamın Mesleği'
KANCA = ['Yaptığın işi', 'seviyor', 'musun?']
KAPAK_SON = T[0] - .22
_KAPAK = {}
def kapak_img(tit=0):
    if tit in _KAPAK: return _KAPAK[tit]
    # Van Gogh'u andıran adam, daireyi üçgen boşluğa sığdırmaya çalışıyor; arkada dönen yıldızlar
    img = Image.new('RGBA', (W, H), (26, 32, 54, 255)); d = ImageDraw.Draw(img); d.rectangle([54, 600, 1010, 1420], fill=(38, 62, 118)); r = np.random.default_rng(8)
    for k in range(11):          # fırça izi gibi dalgalar
        for x0 in range(40, 1010, 92):
            q = [(x0 + 11 * i, 668 + 74 * k + 20 * math.sin((x0 + 11 * i) / 95 + k * .8)) for i in range(7)]; c = [(52, 84, 150), (70, 112, 178), (44, 70, 132), (92, 138, 190)][int(r.integers(4))]; d.line(q, fill=c, width=13, joint='curve')
    for x, y, m in ((150, 745, 1.), (560, 720, .8), (905, 705, 1.25)):          # yıldızlar
        for j, c in ((78, (92, 138, 190)), (60, (150, 176, 150)), (42, (226, 196, 96))):
            for u in range(0, 360, 45): R_ = j * m; d.arc([x - R_, y - R_, x + R_, y + R_], u + j, u + j + 32, fill=c, width=int(11 * m))
        d.ellipse([x - 22 * m, y - 22 * m, x + 22 * m, y + 22 * m], fill=(252, 220, 110))
    d.rectangle([54, 1370, 1010, 1420], fill=(120, 96, 60))
    d.rectangle([590, 830, 965, 1372], fill=(176, 122, 78), outline=INK, width=11); [d.line([(604, y), (952, y + 6)], fill=(156, 106, 66), width=5) for y in range(880, 1360, 62)]
    d.polygon([(790, 905), (655, 1150), (925, 1150)], fill=(30, 26, 40)); d.line([(790, 905), (655, 1150), (925, 1150), (790, 905), (655, 1150)], fill=INK, width=11, joint='curve')
    kil = (206, 104, 42); dx, dy = 618 + 3 * tit, 1030; elA, elB = (dx - 66, dy + 62), (dx - 84, dy - 22)
    d.ellipse([dx - 100, dy - 100, dx + 100, dy + 100], fill=(250, 206, 84), outline=INK, width=11); d.arc([dx - 74, dy - 74, dx + 74, dy + 74], 200, 285, fill=(255, 238, 170), width=11)
    _, _, (bx, by) = fig(d, 262, 1392, 1.62, yon=1, t=.5, egim=24, kafa=(12, 6), agiz=-1, elA=elA, elB=elB, elbise=(58, 92, 140), sac='kisa', kil=kil)
    d.polygon([(bx - 84, by - 26), (bx - 82, by + 38), (bx - 58, by + 84), (bx - 34, by + 104), (bx - 14, by + 98), (bx + 8, by + 122), (bx + 28, by + 100), (bx + 50, by + 102), (bx + 68, by + 72), (bx + 84, by + 34), (bx + 85, by - 26)], fill=kil, outline=INK, width=9)
    d.ellipse([bx - 58, by - 66, bx + 82, by + 42], fill=TEN); fx = bx + 24; [d.ellipse([fx + q - 10, by - 16, fx + q + 10, by + 12], fill=INK) for q in (-27, 27)]; [d.line([(fx + q - 17, by - 30 + e), (fx + q + 17, by - 30 - e)], fill=kil, width=9) for q, e in ((-27, 5), (27, -5))]
    d.pieslice([fx - 44, by + 20, fx + 2, by + 62], 180, 360, fill=kil); d.pieslice([fx - 2, by + 20, fx + 44, by + 62], 180, 360, fill=kil); d.line([(fx - 14, by + 56), (fx + 14, by + 56)], fill=INK, width=7)
    d.ellipse([bx - 142, by - 84, bx + 142, by - 30], fill=(232, 190, 92), outline=INK, width=10); d.pieslice([bx - 78, by - 158, bx + 78, by + 26], 180, 360, fill=(232, 190, 92), outline=INK, width=10); d.rectangle([bx - 73, by - 86, bx + 73, by - 62], fill=(62, 82, 120)); [d.line([(bx - 118 + 26 * i, by - 50), (bx - 104 + 26 * i, by - 44)], fill=(196, 150, 60), width=5) for i in range(10)]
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
        endfade = 1 - seg(t, OLAY['gazete'] - .3, OLAY['gazete']) if last else 1 - seg(t, nxt - .3, nxt)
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
    if t < T[0] - .24: img = kapak_t(t)
    else:
        img = scene_z(ad, b, t)
        if b >= GIRIS and t < b + .5: img = Image.blend(scene_z(*SC[idx - 1], t), img, ease(seg(t, b, b + .5)))
        img = img.convert('RGBA'); gazete(img, t)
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
