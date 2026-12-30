# Utanmak arka planı (1080x1920, 24 fps): kağıt + yer çizgisi + altyazı. Ressam klasik render.py'nin genel hâli.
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
# ---------------- Utanmak: sahneler ----------------
# Giriş hızlı ve sert kesmeli ("Okudu mu?" sorusuna kadar), sonra normal tempo. Hâtim el-Esam bölümü sıcak toprak renginde.
NIGHT = (30, 38, 66); GOLD = (250, 214, 120); CREAM = (250, 246, 236); TEN = (246, 238, 224); SAC = (60, 42, 36); BEYAZ = (248, 248, 246); MONTK = (176, 116, 30)
EKRAN = (190, 214, 255); GOMLEK = (78, 128, 178); KIZIL = (206, 88, 74); GRI = (176, 172, 166); LACI = (44, 60, 98); YESIL = (104, 146, 104); AL = (232, 112, 92); HARDAL = (206, 146, 62); KIR = (120, 112, 108); TOPRAK = (226, 184, 128)
A_ = dict(elbise=GOMLEK, kisa=True, sac='kisa')
SC = [('mutfak', 0), ('yaziyor', T[1] - .08), ('mesaj', T[2] - .08), ('gonder', T[3] - .08), ('cemale', T[4] - .08), ('sil', T[5] - .08), ('silindi', T[6] - .08), ('okudumu', T[7] - .2), ('yatak', T[8] - .3), ('isyeri', T[9] - .4), ('cay', T[10] - .3),
      ('yazmissin', T[11] - .25), ('kizar', T[12] - .3), ('yanlislikla', T[13] - .2), ('bakiyor', T[14] - .3), ('horasan', T[15] - .6), ('kadin', T[16] - .3), ('kacti', T[17] - .3), ('susuyor', T[18] - .25), ('kulak', T[19] - .3), ('duymuyorum', T[20] - .2),
      ('rahat', T[21] - .3), ('kus', T[22] - .4), ('yillar', T[23] - .3), ('sagir', T[24] - .3), ('yudum', T[25] - .6), ('silmissin', T[26] - .2), ('toplanti', T[27] - .5), ('uzun', T[28] - .3), ('iki', T[29] - .3), ('bukadar', T[30] - .2),
      ('kaldirir', T[31] - .3), ('okumus', T[32] - .25), ('kalkar', T[33] - .5), ('kalkmaz', T[34] - .25), ('sonra', T[35] - .25), ('yaklas', T[36] - .25)]
def olaylar():
    return {'kapak': [T[0] - .22, T[0] - .10], 'dur': T[7], 'sus': T[31] - .1, 'don': T[33] - .2, 'kapanis': E[36] + 2.5, 'sahne': {n: s for n, s in SC}}
OLAY = olaylar(); GIRIS = T[7] - .3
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
# ---------- telefon ekranı ----------
MSJ = ['Cemal bugün de', 'susmadı. Kafam şişti.']
def tik2(d, x, y, c, s=1.):
    for k in (0, 17): d.line([(x + k * s, y), (x + (k + 11) * s, y + 12 * s), (x + (k + 30) * s, y - 14 * s)], fill=c, width=int(6 * s), joint='curve')
def ekran(img, t, yazi=None, kutu_=0., silindi=0., bas=0., durum=''):
    """yakın plan mesajlaşma ekranı: yazi 0-1 yazılan oran, kutu_ 0-1 balonun alttan yukarı çıkışı, silindi 0-1, bas parmak basışı"""
    d = ImageDraw.Draw(img); kutu(d, NIGHT); glow(img, (540, 760), 620, EKRAN, .45); d = ImageDraw.Draw(img); rr(d, [170, 185, 910, 1500], 70, fill=(36, 38, 50), w=12); d.rectangle([198, 330, 882, 1390], fill=(232, 224, 208)); d.rounded_rectangle([198, 214, 882, 360], 44, fill=(66, 108, 104)); d.rectangle([198, 300, 882, 360], fill=(66, 108, 104)); d.line([(198, 360), (882, 360)], fill=INK, width=5)
    d.ellipse([232, 234, 342, 344], fill=HARDAL, outline=INK, width=6); yaz(d, (287, 288), 'C', 82, col=CREAM); yaz(d, (372, 270 if durum else 288), 'Cemal', 88, col=CREAM, anchor='lm')
    if durum: yaz(d, (374, 330), durum, 42, col=(206, 226, 214), anchor='lm')
    d.rounded_rectangle([222, 420, 640, 520], 28, fill=CREAM, outline=INK, width=5); yaz(d, (246, 470), 'Yarın görüşürüz abi', 54, anchor='lm')
    d.rounded_rectangle([222, 1120, 770, 1290], 44, fill=CREAM, outline=INK, width=6); d.ellipse([784, 1160, 874, 1250], fill=(66, 140, 110), outline=INK, width=6); d.polygon([(812, 1180), (856, 1205), (812, 1230)], fill=CREAM)
    if yazi is not None:
        n = int(yazi * sum(map(len, MSJ))); a = MSJ[0][:n]; b = MSJ[1][:max(0, n - len(MSJ[0]))]; yaz(d, (250, 1172), a, 66, anchor='lm'); yaz(d, (250, 1238), b, 60, anchor='lm')
        if (t * 3) % 1 < .6: w = d.textlength(b or a, font=(lambda f: (f.set_variation_by_axes([700]), f)[1])(ImageFont.truetype(os.path.join(HERE, 'fonts/Caveat.ttf'), 60 if b else 66))); y = 1238 if b else 1172; d.line([(258 + w, y - 26), (258 + w, y + 26)], fill=BLUE, width=5)
    if kutu_ > 0:
        u = ease(kutu_); y = lerp(1120, 600, u); k = 1 - .04 * bas; x0, x1 = 862 - 580 * k, 862
        d.rounded_rectangle([x0, y, x1, y + 210], 34, fill=mix((222, 222, 214), silindi, base=(196, 226, 190)) if not bas else (170, 204, 168), outline=INK, width=7)
        if silindi > .5: d.ellipse([x0 + 26, y + 78, x0 + 78, y + 130], outline=(110, 106, 100), width=6); d.line([(x0 + 36, y + 120), (x0 + 68, y + 88)], fill=(110, 106, 100), width=6); yaz(d, (x0 + 98, y + 104), 'Bu mesaj silindi.', 76, col=(96, 92, 88), anchor='lm')
        else: yaz(d, (x0 + 30, y + 62), MSJ[0], 68, anchor='lm'); yaz(d, (x0 + 30, y + 128), MSJ[1], 64, anchor='lm'); yaz(d, (x1 - 150, y + 182), '23.04', 38, col=(110, 116, 100), anchor='mm'); u >= 1 and tik2(d, x1 - 82, y + 182, (130, 130, 124), .9)
    return d
def parmak(d, x, y): cizgi(d, [(x + 26, y + 40), (x + 330, y + 620)], 104); cizgi(d, [(x + 26, y + 40), (x + 330, y + 620)], 82, TEN); d.arc([x - 6, y + 4, x + 62, y + 72], 200, 320, fill=mix(INK, .5), width=6)
def scene_mutfak(t, d, img):
    d, p = mutfak(img, .4); sandalye(d, 330, 1); fig(d, 330, 1300, 1.4, yon=1, t=t, otur=True, elA=(540, 960), elB=(500, 985), egim=24, kafa=(8, 14), goz='asagi', agiz=0, **A_); masa(d, .4); glow(img, (552, 930), 190, EKRAN, .75); d = ImageDraw.Draw(img); telefoncuk(d, 556, 936, 1.3, .35); bardak(d, 760, 1038, .7, .5, t); yakin(img, 520, 850, 1.12 + .1 * seg(t, T[0], E[0])); d = ImageDraw.Draw(img); rr(d, [60, 190, 330, 330], 24, fill=NIGHT); yaz(d, (195, 258), '23:00', 112, col=GOLD)
def gecelik(img, t, **k):
    kutu(ImageDraw.Draw(img), (52, 56, 88)); d = ImageDraw.Draw(img); d.rectangle([90, 220, 360, 560], fill=NIGHT, outline=INK, width=9); d.ellipse([240, 270, 300, 330], fill=(236, 230, 200)); glow(img, (540, 1130), 520, EKRAN, .5); return ImageDraw.Draw(img)
def elde_tel(img, t, d, x=560, y=1190, s=3.6, om=((430, 1040), (700, 1040))):
    for q, (a, b) in zip((-1, 1), om): h = (x + q * 74, y + 40); kol(d, (a, b), h, 130, GOMLEK, -q, 72)
    P = [x - 66, y - 118, x + 66, y + 122]; d.rounded_rectangle(P, 20, fill=(44, 46, 60), outline=INK, width=9); d.ellipse([x - 40, y - 96, x - 10, y - 66], fill=(92, 98, 120), outline=INK, width=4)
    for q in (-1, 1): yumruk(d, x + q * 80, y + 44, 1.0)
def scene_yaziyor(t, d, img): d = gecelik(img, t); adam(d, 540, 930, 1.35, t, bak=(0, .9), kas=-.6, kafa=(0, 8)); elde_tel(img, t, d, 540 + 3 * math.sin(t * 24), 1200, om=((370, 1010), (710, 1010))); yakin(img, 540, 830, 1.04 + .06 * seg(t, T[1], E[1]))
def scene_mesaj(t, d, img): ekran(img, t, yazi=seg(t, T[2] - .05, E[2] - .15)); yakin(img, 540, 1160, 1.42)          # üstteki ad görünmez: kime yazdığı sonra açılır
def scene_gonder(t, d, img): d = ekran(img, t, kutu_=seg(t, T[3] + .12, T[3] + .5)); u = seg(t, T[3] - .08, T[3] + .1); parmak(d, 820, 1200 + 50 * (1 - u) + 90 * seg(t, T[3] + .3, T[3] + .6)); yakin(img, 540, lerp(1160, 900, ease(seg(t, T[3] + .12, T[3] + .5))), 1.3)
def scene_cemale(t, d, img):
    d = ekran(img, t, kutu_=1); u = ease(seg(t, T[4] - .1, C[4][1] + .1)); v = seg(t, C[4][1], C[4][1] + .35)
    if v > 0: Pen(d, 4).line([(400 + 220 * math.cos(a) * 1.18, 288 + 92 * math.sin(a)) for a in np.linspace(-2.4, 4.2, 40)], 12, KIZIL, jit=0, frac=v)
    yakin(img, lerp(540, 470, u), lerp(800, 430, u), lerp(1.25, 1.6, u) + .03 * seg(t, E[4], E[4] + 1))
def scene_sil(t, d, img): b = seg(t, T[5], T[5] + .12) * (1 - seg(t, E[5] - .1, E[5])); d = ekran(img, t, kutu_=1, bas=b, durum='çevrimiçi'); parmak(d, 640, 690 + 70 * (1 - b)); yakin(img, 560, 640, 1.3)
def scene_silindi(t, d, img): ekran(img, t, kutu_=1, silindi=1., durum='çevrimiçi'); yakin(img, 540, 660, 1.12 + .3 * ease(seg(t, C[6][1], E[6])))
def scene_okudumu(t, d, img): d = gecelik(img, t); adam(d, 540, 900, 1.6, t, bak=(0, .8), kas=1.2, agiz=-.5, kizar=.25 * gec(t, T[7], .5)); elde_tel(img, t, d, 540, 1270, om=((350, 1000), (730, 1000))); yakin(img, 540, 760, 1.1 + .12 * ease(seg(t, T[7], T[8])))
def scene_yatak(t, d, img):
    iki = t > C[8][1] - .35; a = C[8][1] - .35 if iki else T[8] - .2; k = gec(t, a + .1, .2); g = (34, 38, 66); kutu(d, g); d.rectangle([700, 220, 980, 560], fill=NIGHT, outline=INK, width=9); d.line([(840, 220), (840, 560)], fill=INK, width=6)
    d.rounded_rectangle([60, 700, 200, 1290], 30, fill=(92, 68, 60), outline=INK, width=9); d.rounded_rectangle([120, 1000, 1030, 1240], 40, fill=(120, 116, 136), outline=INK, width=9); d.rounded_rectangle([190, 900, 460, 1030], 46, fill=(196, 194, 206), outline=INK, width=8)
    glow(img, (600, 900), 420, EKRAN, .75 * k); d = ImageDraw.Draw(img); bust(d, 400, 960, .95, (90, 104, 140), bak=(.9, .4), kas=1. * k, yumuk=k < .5, kafa=(10, 0), t=.4); d.polygon([(250, 1060), (640, 1020), (1030, 1060), (1030, 1240), (180, 1240)], fill=(78, 92, 128), outline=INK, width=9); d.rectangle([0, 1246, W, 1390], fill=(28, 30, 54)); d.line([(0, 1246), (W, 1246)], fill=INK, width=7)
    if k > 0: kol(d, (500, 1010), (640, 950), 100, (90, 104, 140), 1); telefoncuk(d, 660, 900, 1.9, .2, k > .5); yumruk(d, 650, 960, .7)
    d = ImageDraw.Draw(img); yaz(d, (250, 300), '04:35' if iki else '02:10', 150, col=GOLD)
# ---------- iş yeri ----------
def ofis(img, t, a={}, c=None, cay=(0, 0), z=None):
    def ciz(l, d, p):
        kutu(d, (226, 220, 204)); d.rectangle([90, 220, 990, 640], fill=(196, 222, 234), outline=INK, width=9); r = np.random.default_rng(8)
        for k in range(8): h = r.uniform(90, 260); d.rectangle([110 + 108 * k, 636 - h, 200 + 108 * k, 636], fill=[(214, 178, 146), (180, 178, 170), (222, 200, 160)][k % 3], outline=INK, width=4)
        glow(l, (860, 330), 230, (255, 236, 170), .9); d = ImageDraw.Draw(l); [d.line([(x, 220), (x, 640)], fill=INK, width=8) for x in (390, 690)]; d.rectangle([84, 640, 996, 664], fill=CREAM, outline=INK, width=6)
    d, p = sabit('ofis', img, ciz)
    if c is not None: cemal(d, **{**dict(x=770, y=770, s=1.12, t=t), **c})
    adam(d, **{**dict(x=320, y=900, s=1.12, t=t), **a}); d.rectangle([-10, 1130, W + 10, 1400], fill=(170, 120, 82), outline=INK, width=9); d.rectangle([-10, 1130, W + 10, 1160], fill=(190, 138, 96), outline=INK, width=6)
    d.polygon([(40, 1180), (300, 1180), (330, 1250), (10, 1250)], fill=(70, 74, 92), outline=INK, width=6); [d.line([(40 + 30 * i, 1196 + 18 * j), (60 + 30 * i, 1196 + 18 * j)], fill=GRI, width=8) for i in range(9) for j in range(3)]
    return d
def scene_isyeri(t, d, img): ofis(img, t, a=dict(bak=(0, .8), kas=.7, agiz=-.4)); yakin(img, 540, 800, 1.02 + .05 * seg(t, T[9], E[9] + 1)); d = ImageDraw.Draw(img); rr(d, [60, 190, 330, 320], 24, fill=CREAM); yaz(d, (195, 252), '08:45', 104)
def scene_cay(t, d, img):
    u = ease(seg(t, T[10] - .3, T[10] + .7)); v = ease(seg(t, C[10][1], C[10][2] + .5)); x = lerp(1260, 770, u); d = ofis(img, t, a=dict(bak=(.9 * u, -.2 * u), kas=.8, agiz=-.3), c=dict(x=x, bak=(-.7 * v, .5 * v), agiz=.7)); h1 = (lerp(x - 130, 470, v), lerp(1120, 1190, v)); h2 = (x + 150, lerp(1120, 1190, v))
    for h, o, y in ((h1, -1, 1), (h2, 1, -1)): kol(d, (x + o * 134, 840), h, 190, HARDAL, y, 62); bardak(d, h[0], h[1] + 24, .95, 1, t); yumruk(d, h[0] + 58, h[1] - 18, .72) if o < 0 else yumruk(d, h[0] - 58, h[1] - 18, .72)
def masada(img, t, a={}, c={}, ic=False): d = ofis(img, t, a=a, c=c); bardak(d, 470, 1214, .95, 1, t); ic or bardak(d, 920, 1214, .95, .95, t); return d
def scene_yazmissin(t, d, img): masada(img, t, a=dict(bak=(.9, -.2), kas=1.1), c=dict(bak=(-.8, .3), agiz=konus(t, T[11], E[11]) or .3)); yakin(img, 640, 830, 1.12); balon(img, 330, 176, 1040, 392, CREAM, ['Gece bir şey', 'yazmışsın.'], gec(t, T[11], .3), size=106)
def adam_yakin(img, t, z=1.9, cy=800, **k): d = masada(img, t, a=dict(**k), c=dict(bak=(-.8, .3))); yakin(img, 320, cy, z); return ImageDraw.Draw(img)
def scene_kizar(t, d, img):
    u = ease(seg(t, T[12] - .1, E[12])); adam_yakin(img, t, lerp(1.7, 2.1, u), 790, bak=(.5, .2), kas=1.3, agiz=-.4, kizar=u)
    for i in range(3): v = (t * .7 + i / 3) % 1; x = 270 + 250 * i + 14 * math.sin(t * 3 + i); katman(img, lambda l, p, q: l.line([(x + 12 * math.sin(k * 1.4 + t * 5), 420 - 120 * v - 16 * k) for k in range(5)], fill=AL + (255,), width=9, joint='curve'), .8 * u * math.sin(math.pi * v))
def scene_yanlislikla(t, d, img): adam_yakin(img, t, 1.9, 800, bak=(-.2 if t > C[13][2] - .2 else .5, .9 if t > C[13][2] - .2 else .3), kas=1.4, kizar=1, agiz=konus(t, T[13], C[13][1]) or -.6, kafa=(0, 10 * gec(t, C[13][2], .6))); balon(img, 60, 176, 640, 340, CREAM, ['Yanlışlıkla...'], gec(t, T[13], .25), size=112)
def scene_bakiyor(t, d, img): masada(img, t, a=dict(bak=(0, 1), kizar=1, kas=1.4, agiz=-.6), c=dict(bak=(-.8, .4), kas=.5 * gec(t, C[14][1], .8), agiz=0)); yakin(img, lerp(560, 740, ease(seg(t, T[14] - .2, C[14][1] + .5))), 740, lerp(1.15, 1.75, ease(seg(t, T[14] - .2, E[14] + 1.2))))
# ---------- Horasan ----------
def kubbe(d, x, y, w, h, c=(214, 164, 108)): d.pieslice([x - w * .42, y - h - w * .36, x + w * .42, y - h + w * .4], 180, 360, fill=tint(c, 1.06), outline=INK, width=7); d.rectangle([x - w / 2, y - h, x + w / 2, y], fill=c, outline=INK, width=7); d.pieslice([x - 30, y - 96, x + 30, y - 30], 180, 360, fill=(110, 74, 56)); d.rectangle([x - 30, y - 64, x + 30, y], fill=(110, 74, 56))
def scene_horasan(t, d, img):
    def ciz(l, d, p):
        kutu(d, (246, 214, 160)); glow(l, (800, 420), 380, (255, 240, 190), .95); d = ImageDraw.Draw(l); d.ellipse([740, 360, 860, 480], fill=(255, 236, 170), outline=INK, width=7); d.polygon([(0, 860), (180, 640), (330, 780), (520, 580), (760, 800), (900, 690), (W, 820), (W, 1000), (0, 1000)], fill=(204, 160, 124), outline=INK, width=6)
        d.rectangle([0, 960, W, 1390], fill=(222, 182, 126)); d.line([(0, 960), (W, 960)], fill=INK, width=6); [kubbe(d, *q) for q in ((150, 1010, 210, 150), (880, 1020, 240, 170), (400, 1060, 250, 180), (670, 1110, 280, 200))]
        for x in (90, 985): d.line([(x, 1180), (x, 980)], fill=(110, 80, 58), width=16); d.ellipse([x - 62, 850, x + 62, 1030], fill=(120, 150, 96), outline=INK, width=7)
    d, p = sabit('horasan', img, ciz); fig(d, lerp(120, 420, seg(t, T[15] - .5, T[16])), 1330, .8, yon=1, t=t, elbise=(150, 86, 96), uzun=True, sac='uzun', kil=(196, 128, 120), egim=6 * math.sin(t * 6)); yakin(img, 540, 850, 1.02 + .08 * seg(t, T[15] - .5, T[16])); yaz(ImageDraw.Draw(img), (540, 270), '9. yüzyıl · Horasan', 128, a=gec(t, T[15] - .1, .4), col=(92, 54, 40))
def avlu(img, t, h={}, k={}, x=(330, 760)):
    def ciz(l, d, p):
        kutu(d, TOPRAK); d.rectangle([0, 1180, W, 1390], fill=(184, 128, 88)); d.line([(0, 1180), (W, 1180)], fill=INK, width=7)
        for X in (190, 540, 890): d.pieslice([X - 120, 330, X + 120, 590], 180, 360, fill=(250, 226, 176), outline=INK, width=8); d.rectangle([X - 120, 460, X + 120, 860], fill=(250, 226, 176)); d.line([(X - 120, 460), (X - 120, 860), (X + 120, 860), (X + 120, 460)], fill=INK, width=8)
        for i in range(18): X = 30 + 60 * i; d.polygon([(X, 200), (X + 30, 170), (X + 60, 200), (X + 30, 230)], fill=(88, 140, 140) if i % 2 else KIZIL, outline=INK, width=4)
        d.rectangle([540 - 8, 800, 540 + 8, 860], fill=INK) if False else None
    d, p = sabit('avlu', img, ciz)
    if h is not None: hatim(d, **{**dict(x=x[1], y=880, s=1.12, t=t), **h})
    if k is not None: hanim(d, **{**dict(x=x[0], y=900, s=1.05, t=t), **k})
    d.rounded_rectangle([-30, 1200, W + 30, 1420], 20, fill=(150, 66, 58), outline=INK, width=9); [d.polygon([(x_, 1290), (x_ + 40, 1240), (x_ + 80, 1290), (x_ + 40, 1340)], fill=GOLD if i % 2 else CREAM, outline=INK, width=5) for i, x_ in enumerate(range(20, 1080, 120))]
    return d
def scene_kadin(t, d, img):
    u = ease(seg(t, T[16] - .3, T[16] + .9)); avlu(img, t, h=dict(bak=(-.8, 0), agiz=.6), k=dict(x=lerp(-200, 330, u), bak=(.8, 0), agiz=konus(t, C[16][2], E[16]))); yakin(img, 540, 800, 1.04); balon(img, 90, 180, 560, 350, CREAM, ['Hocam...'], gec(t, C[16][2] + .1, .3), size=112)
    v = gec(t, C[16][1], .4) * (1 - gec(t, C[16][2], .3)); balon(img, 610, 200, 960, 340, GOLD, ['Hâtim'], v, size=112)
def bulut(img, x, y, u):
    """kaçan yel: küçük, dağılan bulut"""
    if .06 < u < 1: katman(img, lambda l, p, q: [(l.ellipse([x - 90 * u - r_ * u + a, y - 40 * u - r_ * u + b, x - 90 * u + r_ * u + a, y - 40 * u + r_ * u + b], fill=(214, 206, 150, 255), outline=INK, width=6)) for a, b, r_ in ((-50, 10, 46), (0, -24, 58), (48, 12, 44))], (1 - u) ** .6)
def scene_kacti(t, d, img):
    a = C[17][1] + .35; u = seg(t, a, a + 1.5); z = seg(t, a, a + .25); avlu(img, t, h=dict(bak=(-.8, 0), agiz=0), k=dict(bak=(.8, 0) if t < a else (0, 0), agiz=konus(t, T[17] - .3, a) or -.2, kas=1.4 * z, kizar=.6 * ease(seg(t, a + .2, a + 1)), kafa=(0, -8 * math.sin(math.pi * z)))); bulut(img, 170, 1130, u); yakin(img, lerp(540, 380, ease(seg(t, T[17], a))), 860, lerp(1.05, 1.3, ease(seg(t, T[17], a))))
def scene_susuyor(t, d, img): u = gec(t, C[18][1] - .2, .7); avlu(img, t, h=dict(bak=(-.7, .1)), k=dict(bak=(0, lerp(.2, 1, u)), kafa=(0, 20 * u), kas=1.5, agiz=-.7, kizar=1)); yakin(img, 330, 800, 1.7)
def kulakta(img, t, u, z=1.55, cx=740, yas=0., **k):
    d = avlu(img, t, h=dict(**{**dict(bak=(-.8, 0), kafa=(-8 * u, 4 * u)), **k}), k=dict(bak=(.8 * (u > .6), -.1), kafa=(0, 16 * (u < .6)), kas=1.4, agiz=-.5, kizar=1), x=(300, 760)); el = (lerp(905, 895, u), lerp(1330, 742, u)); kol(d, (895, 950), el, 175, (92, 120, 104), 1, 66)
    d.ellipse([el[0] - 40, el[1] - 52, el[0] + 34, el[1] + 44], fill=TEN, outline=INK, width=9); [cizgi(d, [(el[0] - 14, el[1] - 34 + 22 * i), (el[0] - 56, el[1] - 44 + 22 * i)], 24) or cizgi(d, [(el[0] - 14, el[1] - 34 + 22 * i), (el[0] - 56, el[1] - 44 + 22 * i)], 12, TEN) for i in range(4)]
    yakin(img, cx, 800, z); return ImageDraw.Draw(img)
def scene_kulak(t, d, img): kulakta(img, t, ease(seg(t, C[19][1] - .1, E[19])), lerp(1.3, 1.55, ease(seg(t, T[19] - .2, E[19]))))
def scene_duymuyorum(t, d, img): kulakta(img, t, 1, 1.2, 600, agiz=konus(t, T[20], E[20]) or .2); balon(img, 60, 176, 640, 340, CREAM, ['Duymuyorum.'], gec(t, T[20], .3) * (t < C[20][1] - .1), size=112); balon(img, 60, 176, 640, 400, CREAM, ['Biraz yüksek', 'sesle söyle.'], gec(t, C[20][1] - .1, .2), size=112)
def scene_rahat(t, d, img): u = ease(seg(t, T[21] - .1, E[21])); avlu(img, t, h=dict(bak=(-.8, 0), agiz=.5), k=dict(bak=(.6 * u, lerp(.9, 0, u)), kafa=(0, 18 * (1 - u)), kas=1.2 * (1 - u), agiz=-.4 if u < .4 else .8, kizar=1 - .85 * u)); yakin(img, 380, 810, 1.5)
def kuscuk(d, x, y, t): d.ellipse([x - 44, y - 30, x + 40, y + 34], fill=GOMLEK, outline=INK, width=7); d.ellipse([x - 78, y - 62, x - 22, y - 8], fill=GOMLEK, outline=INK, width=7); d.polygon([(x - 78, y - 40), (x - 106, y - 32 - 5 * ((t * 5) % 2 < 1)), (x - 76, y - 24)], fill=GOLD, outline=INK, width=5); d.ellipse([x - 60, y - 46, x - 50, y - 36], fill=INK); d.polygon([(x + 34, y - 8), (x + 92, y - 24), (x + 40, y + 20)], fill=tint(GOMLEK, .8), outline=INK, width=6); [d.line([(x + q, y + 32), (x + q, y + 56)], fill=INK, width=6) for q in (-10, 12)]
def nota(d, x, y, a=1.): c = mix((150, 60, 50), a, base=(250, 226, 176)); d.ellipse([x - 20, y - 14, x + 14, y + 14], fill=c); d.line([(x + 11, y), (x + 11, y - 72), (x + 42, y - 52)], fill=c, width=8)
def scene_kus(t, d, img):          # kuş öter, Hâtim başını çevirir: duyuyor
    b = T[22] + .05; u = gec(t, b + .35, .35); d = avlu(img, t, h=dict(x=640, bak=(lerp(-.6, -1, u), lerp(0, -1, u)), kafa=(-12 * u, -4 * u), agiz=.6 * u), k=None); d.line([(110, 640), (400, 622)], fill=INK, width=18); kuscuk(d, 270, 572, t)
    for i in range(3): v = (t - b) * .8 - .3 * i; v > 0 and nota(d, 160 + 60 * (i % 2) - 20 * v, 480 - 110 * (v % 1), 1 - v % 1)
    yakin(img, 480, 760, 1.2 + .08 * seg(t, T[22], T[23]))
def scene_yillar(t, d, img):          # yıllar geçer: ağaç mevsim değiştirir, sakal ağarır, herkes bağırarak konuşur
    a, b = T[23] - .3, T[24] - .3; u = seg(t, a, b); m = min(3, int(u * 4)); kutu(d, [(246, 220, 170), (244, 226, 178), (238, 204, 160), (222, 222, 224)][m]); d.rectangle([0, 1080, W, 1390], fill=[(206, 178, 120), (214, 184, 122), (200, 150, 104), (236, 236, 236)][m]); d.line([(0, 1080), (W, 1080)], fill=INK, width=7); kubbe(d, 180, 1080, 270, 230); d.line([(840, 1180), (840, 760)], fill=(110, 80, 58), width=34); [cizgi(d, [(840, 860), (840 + q, 700)], 18, (110, 80, 58)) for q in (-90, 80)]
    if m < 3: [d.ellipse([840 + q[0] - 105, 620 + q[1] - 95, 840 + q[0] + 105, 620 + q[1] + 95], fill=[(236, 176, 176), (120, 156, 96), (214, 130, 60)][m], outline=INK, width=7) for q in ((-95, 40), (95, 30), (0, -60))]
    else: r = np.random.default_rng(5); [d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=BEYAZ) for x, y in ((r.uniform(0, W), (r.uniform(150, 1390) + t * 130) % 1240 + 150) for _ in range(60))]
    yas = u; hatim(d, 620, 960, 1.05, t, yas=yas, bak=(-.8, 0), kafa=(-6, 2), agiz=.5); kol(d, (752, 1026), (748, 832), 170, (92, 120, 104), 1, 62); d.ellipse([712, 786, 784, 878], fill=TEN, outline=INK, width=8)
    v = (u * 4) % 1; x = 230 if m < 3 else 230; renk, or_ = [((150, 86, 96), (196, 128, 120)), ((78, 128, 178), None), ((206, 146, 62), None), ((150, 86, 96), (196, 128, 120))][m]; bust(d, x, 1000, .92, renk, bak=(.8, 0), agiz=2.6 if (t * 5) % 2 < 1.2 else 1.7, kil=[SAC, SAC, (90, 60, 40), SAC][m], t=t, ortu=or_); [d.line([(x + 130 + 22 * k, 800 - 40 * k), (x + 190 + 26 * k, 770 - 40 * k)], fill=KIZIL, width=9) for k in range(3)]
    d.rectangle([0, 1250, W, 1390], fill=[(206, 178, 120), (214, 184, 122), (200, 150, 104), (236, 236, 236)][m]); d.line([(0, 1250), (W, 1250)], fill=INK, width=7); yakin(img, 540, 800, 1.04)
def scene_sagir(t, d, img): u = gec(t, C[24][1] - .1, .5); avlu(img, t, h=dict(x=540, y=900, s=1.35, yas=1., bak=(0, 0), agiz=.8, yumuk=t > E[24] + .3), k=None); yakin(img, 540, 800, 1.08 + .06 * seg(t, T[24], T[25])); balon(img, 200, 178, 880, 350, GOLD, ['Sağır Hâtim'], u, size=136)
# ---------- çay ve toplantı ----------
def scene_yudum(t, d, img):
    u = ease(seg(t, C[25][1] - .3, C[25][1] + .35)) * (1 - ease(seg(t, E[25] + .1, E[25] + .7))); d = masada(img, t, a=dict(bak=(.8, -.2), kizar=1, kas=1.4, agiz=-.5), c=dict(bak=(-.5, .2 * u), yumuk=u > .8, agiz=0), ic=True); h = (lerp(900, 800, u), lerp(1190, 742, u)); kol(d, (900, 850), h if u > .02 else (920, 1160), 185, HARDAL, -1, 62) if u > .02 else None; bardak(d, h[0], h[1] + 24, .95 if u < .02 else .8, lerp(1, .8, u), t); u > .02 and yumruk(d, h[0] + 44, h[1] - 14, .72); yakin(img, 700, 800, 1.3)
def scene_silmissin(t, d, img): o = t > C[26][2] - .15; masada(img, t, a=dict(bak=(.8, -.2), kizar=lerp(1, .35, gec(t, E[26] + .1, 1.)), kas=1.3 - 1.1 * gec(t, E[26], .6), agiz=-.5 if t < E[26] + .2 else .4), c=dict(bak=(-.8, .3), agiz=konus(t, T[26], C[26][1]) or konus(t, C[26][2], E[26]) or .4)); yakin(img, 580, 820, 1.1); balon(img, 400, 176, 1020, 350, CREAM, ['Okuyamadım.' if o else 'Silmişsin.'], gec(t, T[26], .25), size=120)
MX = (110, 390, 690, 970)
def salon(img, t, a={}, c={}, kal=1., y1=None, y2=None, masa_=True):
    def ciz(l, d, p): kutu(d, (206, 216, 206)); d.rectangle([250, 220, 830, 560], fill=BEYAZ, outline=INK, width=10); d.line([(310, 500), (430, 420), (540, 450), (650, 340), (760, 300)], fill=KIZIL, width=10, joint='curve'); d.line([(300, 270), (300, 520), (780, 520)], fill=INK, width=6); d.ellipse([900, 230, 1020, 350], fill=CREAM, outline=INK, width=8); d.line([(960, 290), (960, 246)], fill=INK, width=7); d.line([(960, 290), (964, 262)], fill=INK, width=9)
    d, p = sabit('salon', img, ciz); q = 1 - kal
    if kal > 0: bust(d, MX[0] - 420 * q, 930 - 70 * math.sin(math.pi * min(1, 2 * q)), .92, (150, 86, 120), sac='uzun', bak=(.8, 0) if not q else (-.9, 0), t=t); bust(d, MX[3] + 420 * q, 930 - 70 * math.sin(math.pi * min(1, 2 * q)), .92, YESIL, bak=(-.8, 0) if not q else (.9, 0), t=t + 3, kil=(120, 76, 44))
    cemal(d, **{**dict(x=MX[2], y=920, s=1.05, t=t), **c}); adam(d, **{**dict(x=MX[1], y=930, s=1.05, t=t), **a}); d.polygon([(-10, 1120), (W + 10, 1120), (W + 10, 1400), (-10, 1400)], fill=(170, 120, 82), outline=INK, width=9); d.rectangle([-10, 1120, W + 10, 1148], fill=(190, 138, 96), outline=INK, width=6)
    d.polygon([(610, 1180), (770, 1180), (790, 1280), (600, 1280)], fill=BEYAZ, outline=INK, width=6); [d.line([(632, 1204 + 22 * j), (752, 1204 + 22 * j)], fill=GRI, width=5) for j in range(3)]
    return d
def scene_toplanti(t, d, img): salon(img, t, a=dict(bak=(0, 1), agiz=-.2, kizar=.2), c=dict(bak=(0, 0), agiz=.3)); yakin(img, 540, 800, 1.0 + .06 * seg(t, T[27], E[27]))
def scene_uzun(t, d, img):          # her zamanki Cemal: balonlar üst üste birikir
    salon(img, 2., a=dict(yumuk=True, agiz=-.2), c=dict(agiz=konus(t, T[28] - .2, E[28] + .8), bak=(.3, 0), t=t)); n = seg(t, T[28] - .1, E[28] + .5) * 7
    for i, (x, y, w) in enumerate(((560, 560, 300), (300, 470, 280), (640, 440, 330), (120, 350, 320), (420, 320, 320), (700, 300, 320), (260, 200, 420))):
        def ciz(l, p, q): l.rounded_rectangle([x, y, x + w, y + 130], 34, fill=CREAM + (255,), outline=INK, width=6); [l.line([(x + 34, y + 38 + 27 * j), (x + w - 34 - 50 * (j == 2), y + 38 + 27 * j)], fill=mix(INK, .55), width=9) for j in range(3)]
        katman(img, ciz, seg(n, i, i + .5))
def kisa(img, t, z, yazi, a, **k): salon(img, t, a=dict(bak=(.2, .9), kizar=.2), c=dict(**k)); yakin(img, 640, 820, z); balon(img, 90, 176, 720, 176 + 130 * max(1, len(yazi)) + 40 * (len(yazi) < 2), CREAM, yazi, a, size=120)
def scene_iki(t, d, img):
    salon(img, t, a=dict(bak=(.2, .9), kizar=.2), c=dict(bak=(0, .4), agiz=konus(t, C[29][1], E[29]))); yakin(img, 640, 820, 1.2)
    for j in range(2): a = gec(t, C[29][1] + .45 * j, .3); katman(img, lambda l, p, q: (l.rounded_rectangle([200, 190 + 120 * j, 760, 290 + 120 * j], 34, fill=CREAM + (255,), outline=INK, width=6), l.line([(240, 240 + 120 * j), (720 - 120 * j, 240 + 120 * j)], fill=mix(INK, .55), width=11)), a)
def scene_bukadar(t, d, img): kisa(img, t, 1.35, ['Bu kadar.'], gec(t, T[30], .25), bak=(0, .8), agiz=konus(t, T[30], E[30]) or -.2, kas=.4)
def scene_kaldirir(t, d, img): u = ease(seg(t, C[31][1] - .1, E[31])); salon(img, t, a=dict(bak=(.9 * u, lerp(1, -.1, u)), kafa=(0, 18 * (1 - u)), kizar=.2), c=dict(bak=(0, .9), agiz=-.2)); yakin(img, 420, 800, lerp(1.4, 1.7, u))
def scene_okumus(t, d, img):
    u = ease(seg(t, T[32], T[32] + 1.3)); salon(img, t, a=dict(bak=(.9, -.1), kas=1.4 * u, agiz=-.4, kizar=u), c=dict(bak=(0, .9), agiz=-.2)); yakin(img, 390, 800, 1.7 + .12 * u)
    def ciz(l, p, q): l.rounded_rectangle([210, 180, 870, 420], 34, fill=(196, 226, 190, 255), outline=INK, width=7); yaz(l, (246, 246), MSJ[0], 80, anchor='lm'); yaz(l, (246, 322), MSJ[1], 74, anchor='lm'); tik2(l, 790, 388, BLUE, 1.1)
    katman(img, ciz, gec(t, T[32] + .15, .4))
def scene_kalkar(t, d, img): salon(img, t, a=dict(bak=(.6, .5), kizar=.6, kas=.8), c=dict(bak=(0, .9)), kal=1 - ease(seg(t, C[33][1] - .5, E[33] + .5))); yakin(img, 540, 800, 1.0)
def scene_kalkmaz(t, d, img): salon(img, t, a=dict(bak=(.9, 0), kizar=.5, kas=.8), c=dict(bak=(.2, .9)), kal=0); yakin(img, lerp(540, 470, ease(seg(t, T[34], E[34] + .6))), 810, lerp(1.05, 1.3, ease(seg(t, T[34], E[34] + .6))))
def scene_sonra(t, d, img):
    g = C[35][1]; u = gec(t, C[35][0] + .4, .4); salon(img, t, a=dict(bak=(.9, 0), kizar=.35, agiz=konus(t, T[35], C[35][2]) or konus(t, C[35][3], E[35]) or .5), c=dict(bak=(-.9 * u, .8 * (1 - u)), kas=.6 * u, agiz=.0 if t < C[35][3] + .5 else .6), kal=0); yakin(img, 540, 820, 1.12); s = t > C[35][3] - .15
    balon(img, 60, 176, 720, 400, CREAM, ['Cemal abi,', 'yarım kaldı.'], gec(t, T[35], .3) * (not s), size=112); balon(img, 60, 176, 720, 340, CREAM, ['Sonra ne oldu?'], gec(t, C[35][3] - .12, .2), size=112)
def scene_yaklas(t, d, img):
    u = ease(seg(t, C[36][1] - .3, E[36] + .1)); k = t > E[36] + .5; x = MX[1] + 78 * u; d = salon(img, t, a=dict(x=x, bak=(.9, 0), kizar=.35 - .25 * u, agiz=.6), c=dict(x=MX[2] + 50, bak=(-.9, 0), agiz=konus(t, E[36] + .5, 999) or .8, kafa=(0, 0)), kal=0)
    if k: v = gec(t, E[36] + .5, .4); h = (965 + 14 * math.sin(t * 5), lerp(1160, 960, v) + 18 * math.sin(t * 7)); kol(d, (866, 986), h, 96, HARDAL, 1, 58); yumruk(d, h[0], h[1], .85)
    yakin(img, 590, 820, 1.12 + .06 * seg(t, T[36], E[36] + 2.5))
    def ciz(l, p, q): l.rounded_rectangle([500, 200, 960, 400], 38, fill=CREAM + (255,), outline=INK, width=6); [l.line([(540, 246 + 54 * j), (920 - 90 * (j == 2), 246 + 54 * j)], fill=mix(INK, .55), width=11) for j in range(min(3, 1 + int(max(0, t - E[36] - .5) * 1.8)))]
    katman(img, ciz, gec(t, E[36] + .5, .3))
# ---------- kapanış: takip daveti + yorum sorusu ----------
DAVET, SORU = ["Her akşam 20:00'de", 'yeni bir hikâye'], ['Utandığını görüp', 'susan biri oldu mu?']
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
KAPAK_YAZI, KAPAK_ALT = 'UTANMAK', 'Kafka Çay Evi Notları'
KANCA = ['Yanlış kişiye', 'mesaj attın mı', 'hiç?']
KAPAK_SON = T[0] - .22
_KAPAK = {}
def kapak_img(tit=0):
    if tit in _KAPAK: return _KAPAK[tit]
    KZ = (26, 32, 54); img = Image.new('RGBA', (W, H), KZ + (255,)); glow(img, (532, 1120), 430, EKRAN, .55); d = ImageDraw.Draw(img); adam(d, 532 + 3 * tit, 1050, 1.5, .5, bak=(0, .3), kas=1.6, agiz=-.7, kizar=1)
    kol(d, (712, 1130), (790, 1270), 120, GOMLEK, -1, 78); d.rounded_rectangle([700, 1010, 930, 1390], 34, fill=(36, 38, 50), outline=INK, width=11); d.rounded_rectangle([718, 1032, 912, 1372], 20, fill=(232, 224, 208)); d.rectangle([718, 1032, 912, 1090], fill=(66, 108, 104)); yaz(d, (815, 1060), 'Cemal', 56, col=CREAM); d.rounded_rectangle([730, 1130, 904, 1244], 18, fill=(196, 226, 190), outline=INK, width=5); [d.line([(746, 1158 + 24 * j), (886 - 40 * j, 1158 + 24 * j)], fill=mix(INK, .6), width=7) for j in range(2)]; tik2(d, 852, 1224, (120, 126, 116), .8); yumruk(d, 716, 1290, 1.)
    d.rectangle([0, 1420, W, H], fill=KZ); d.rectangle([0, 0, 52, H], fill=(18, 22, 40)); d.line([(54, 0), (54, H)], fill=(60, 74, 108), width=4)
    for i, s in enumerate(KANCA): w = d.textlength(s, font=FKK); d.text((532 - w / 2, 216 + i * 122), s, font=FKK, fill=GOLD if i == 0 else CREAM)
    d.rectangle([1010, 0, 1028, H], fill=(181, 72, 60)); d.rectangle([1028, 0, W, H], fill=KZ)
    pen = Pen(d, 6); pen.poly([(170, 1400), (900, 1392), (904, 1640), (166, 1646)], fill=(246, 240, 226), w=7); yaz(d, (535, 1488), KAPAK_YAZI, 150); pen.line([(300, 1568), (770, 1566)], 4, mix(INK, .5)); yaz(d, (535, 1604), KAPAK_ALT, 48, col=(90, 80, 70))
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
    if t < T[0] - .24: img = kapak_t(t)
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
