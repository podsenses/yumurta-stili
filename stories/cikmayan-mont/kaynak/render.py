# Çıkmayan Mont arka planı (1080x1920, 24 fps): kağıt + yer çizgisi + altyazı. Ressam klasik render.py'nin genel hâli.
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
# ---------------- Çıkmayan Mont: sahneler ----------------
# Bütün figürler burada çizilir (cizgi.js yalnız kareyi basar). Giriş (g0-3) sert kesme; "oturacağım"da ses durur, sonra normal tempo.
NIGHT = (38, 48, 78); DARK = (24, 27, 42); GOLD = (250, 214, 120); CREAM = (250, 246, 236); GREEN = (74, 160, 96); TEN = (246, 238, 224)
MONT = (222, 156, 46); MONTK = (176, 116, 30); ELB = (92, 132, 158); SAC = (60, 42, 36); DUVAR = (224, 206, 178); TAHTA = (150, 104, 74); TAS = (222, 208, 184)
SC = [('saat', 0), ('mutfak', C[0][1] - .06), ('yer', T[1] - .08), ('tencere', C[1][1] - .04), ('mont', T[2] - .08), ('sandalye', C[3][1] - .06),
      ('masa', T[4] - .5), ('bak1', T[6] - .2), ('bak2', T[7] - .2), ('mesaj', T[8] - .2),
      ('roma', T[10] - .3), ('iskele', T[11] - .2), ('boya', T[13] - .2), ('siir', T[14] - .2), ('uyku', T[15] - .2), ('cizme', T[16] - .2), ('beden', T[17] - .2), ('ayak', T[18] - .2),
      ('sure', T[19] - .3), ('kapi', T[21] - .3), ('yuz', T[23] - .2), ('bakis', T[24] - .2), ('giris', T[25] - .2), ('simit', T[26] - .2),
      ('as', T[27] - .3), ('tabak', T[28] - .2), ('otur', T[29] - .2)]
def olaylar():
    O = {'kapak': [T[0] - .22, T[0] - .10], 'kes': E[3] + .05, 'mesaj': T[8], 'damla': T[13], 'telefon': C[25][1], 'tas': C[25][2], 'tabak': C[28][1], 'otur': T[29]}
    O['sahne'] = {n: s for n, s in SC}; return O
OLAY = olaylar(); GIRIS = T[4] - .6
def bas_ad(n): return OLAY['sahne'][n]
def gec(t, a, s=.5): return ease(seg(t, a, a + s))
def kutu(d, c, y0=150, y1=FLOOR + 140): d.rectangle([0, y0, W, y1], fill=c)
def rr(d, b, r, fill=None, outline=INK, w=6): d.rounded_rectangle(b, r, fill=fill, outline=outline, width=w)
def tint(c, k): return tuple(int(clamp(v * k, 0, 255)) for v in c)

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
def fig(d, x, y, s, yon=1, elA=None, elB=None, otur=False, mont=None, elbise=None, sac='topuz', kafa=(0, 0), goz='nokta', agiz=0., arka=False, egim=0., t=0., kasA=1, kasB=1, cizme=None, sakal=False):
    """çöp adam: (x,y) ayak hizası; yon yüzün baktığı taraf; elA/elB el hedefi (sahne koordinatı); mont/elbise gövde rengi"""
    n = 1.6 * s * math.sin(t * 1.5); w = max(5, 12 * s); kol = 92 * s; hip = (x, y - (150 if not otur else 118) * s); om = (x + egim * s, hip[1] - 150 * s - n); bas = (om[0] + (egim * .35 + kafa[0]) * s, om[1] - (84 - kafa[1]) * s); r = 54 * s
    if otur:
        for k in (14, -10):
            diz = (hip[0] + yon * (104 + k) * s, hip[1] + 4 * s); cizgi(d, [hip, diz, (diz[0] + yon * 4 * s, y), (diz[0] + yon * 34 * s, y)], w)
    else:
        for k in (-1, 1):
            a = (x + 28 * k * s, y); cizgi(d, [hip, a, (a[0] + yon * 26 * s, y)], w)
            if cizme: d.polygon([(a[0] - 20 * s, y - 78 * s), (a[0] + 18 * s, y - 78 * s), (a[0] + 20 * s, y - 22 * s), (a[0] + yon * 50 * s, y - 14 * s), (a[0] + yon * 50 * s, y + 8 * s), (a[0] - 20 * s, y + 8 * s)], fill=cizme, outline=INK, width=int(max(3, 5 * s)))
    renk = mont or elbise; dw = int(max(4, 7 * s))
    def kolciz(el, bk, yan):
        e, h = eklem((om[0], om[1] + 10 * s), el or (x + yan * 48 * s, hip[1] + 14 * s), kol, bk)
        if mont: cizgi(d, [(om[0], om[1] + 12 * s), e, (lerp(e[0], h[0], .8), lerp(e[1], h[1], .8))], 38 * s); cizgi(d, [(om[0], om[1] + 12 * s), e, (lerp(e[0], h[0], .78), lerp(e[1], h[1], .78))], 26 * s, mont)
        cizgi(d, [lerp2(e, h, .8 if mont else 0), h] if mont else [(om[0], om[1] + 10 * s), e, h], w); return h
    hB = kolciz(elB, kasB, -yon) if elB or not arka else None
    cizgi(d, [(om[0], om[1] - 6 * s), (bas[0], bas[1] + r * .8)], w)
    if renk:
        alt = hip[1] + (62 if mont else 78) * s if not otur else hip[1] + 24 * s; g = 74 if mont else 62
        d.polygon([(om[0] - 36 * s, om[1] - 4 * s), (om[0] + 36 * s, om[1] - 4 * s), (x + g * s, alt), (x - g * s, alt)], fill=renk, outline=INK, width=dw)
        if otur: d.polygon([(x - 40 * s * yon, hip[1] - 22 * s), (x + yon * 104 * s, hip[1] - 22 * s), (x + yon * 112 * s, hip[1] + 26 * s), (x - 40 * s * yon, hip[1] + 26 * s)], fill=renk, outline=INK, width=dw)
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
        if agiz > .1: d.arc([fx - 16 * s, my - 14 * s, fx + 16 * s, my + 8 * s * agiz + 4 * s], 20, 160, fill=ac, width=max(3, int(5 * s)))
        elif agiz < -.1: d.arc([fx - 14 * s, my - 2 * s, fx + 14 * s, my + 18 * s], 200, 340, fill=ac, width=max(3, int(5 * s)))
        else: d.line([(fx - 12 * s, my + 2 * s), (fx + 12 * s, my + 2 * s)], fill=ac, width=max(3, int(5 * s)))
    return kolciz(elA, kasA, yon), hB, bas
def lerp2(a, b, k): return (lerp(a[0], b[0], k), lerp(a[1], b[1], k))
def saat(d, cx, cy, r, dk):
    """dk: gece yarısından dakika"""
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=CREAM, outline=INK, width=max(6, int(r * .07)))
    for k in range(12): a = k * math.pi / 6; q = .8 if k % 3 else .72; d.line([(cx + r * q * math.sin(a), cy - r * q * math.cos(a)), (cx + r * .88 * math.sin(a), cy - r * .88 * math.cos(a))], fill=INK, width=max(3, int(r * .04)))
    for a, L, w in ((dk / 720 * 2 * math.pi, .5, .08), (dk / 60 * 2 * math.pi, .72, .05)): cizgi(d, [(cx, cy), (cx + r * L * math.sin(a), cy - r * L * math.cos(a))], max(5, r * w))
    d.ellipse([cx - r * .06, cy - r * .06, cx + r * .06, cy + r * .06], fill=RED)
def tencere(d, cx, y, s, c=(186, 70, 58)):
    d.rounded_rectangle([cx - 105 * s, y - 120 * s, cx + 105 * s, y], 22 * s, fill=c, outline=INK, width=int(7 * s)); d.ellipse([cx - 105 * s, y - 138 * s, cx + 105 * s, y - 100 * s], fill=(236, 178, 90), outline=INK, width=int(6 * s))
    for k in (-1, 1): d.arc([cx + k * 122 * s - 24 * s, y - 96 * s, cx + k * 122 * s + 24 * s, y - 48 * s], 90 if k < 0 else 270, 270 if k < 0 else 90, fill=INK, width=int(8 * s))
def buhar(d, x, y, t, s=1., c=(250, 248, 240)):
    for k in range(3):
        u = (t * .4 + k / 3) % 1; pts = [(x + (k - 1) * 42 * s + 10 * s * math.sin(q * 5 + t * 2 + k), y - (150 * u + 60 * q) * s) for q in np.linspace(0, 1, 9)]; d.line(pts, fill=c, width=max(3, int(9 * s * (1 - u))), joint='curve')
def tabak(d, x, y, s, dolu=False, a=1.):
    d.ellipse([x - 88 * s, y - 26 * s, x + 88 * s, y + 26 * s], fill=CREAM, outline=INK, width=int(max(4, 6 * s))); d.ellipse([x - 54 * s, y - 14 * s, x + 54 * s, y + 14 * s], fill=(226, 156, 74) if dolu else (232, 226, 212), outline=INK, width=int(max(2, 3 * s)))
def sandalye(d, x, y, s, yon=1, c=TAHTA):
    """arkalık yon'un tersinde"""
    for q in (-58, 58): cizgi(d, [(x + q * s, y - 120 * s), (x + q * s, y)], 12 * s)
    cizgi(d, [(x - yon * 58 * s, y - 120 * s), (x - yon * 74 * s, y - 330 * s)], 14 * s); d.polygon([(x - yon * 52 * s, y - 218 * s), (x - yon * 82 * s, y - 218 * s), (x - yon * 92 * s, y - 336 * s), (x - yon * 58 * s, y - 336 * s)], fill=c, outline=INK, width=int(6 * s))
    d.rounded_rectangle([x - 78 * s, y - 138 * s, x + 78 * s, y - 108 * s], 8, fill=c, outline=INK, width=int(6 * s))
def montaskida(d, x, y, s):
    d.polygon([(x - 46 * s, y), (x + 46 * s, y), (x + 86 * s, y + 250 * s), (x - 86 * s, y + 250 * s)], fill=MONT, outline=INK, width=int(7 * s)); d.line([(x, y), (x, y + 250 * s)], fill=INK, width=int(5 * s))
    for k in (-1, 1): d.polygon([(x + 44 * k * s, y + 4 * s), (x + 82 * k * s, y + 40 * s), (x + 112 * k * s, y + 190 * s), (x + 70 * k * s, y + 196 * s)], fill=MONT, outline=INK, width=int(6 * s))
    d.polygon([(x - 40 * s, y - 2 * s), (x + 40 * s, y - 2 * s), (x + 26 * s, y - 30 * s), (x - 26 * s, y - 30 * s)], fill=MONTK, outline=INK, width=int(6 * s))
    for k in (70, 130, 190): d.ellipse([x + 14 * s, y + k * s, x + 28 * s, y + (k + 14) * s], fill=INK)
ZEM = 1215                                    # mutfak yer çizgisi (arka)
def mutfak(img, isik=1., kapi=False, duvar=DUVAR):
    def ciz(l, d, p):
        kutu(d, tint(duvar, isik)); d.rectangle([0, ZEM, W, FLOOR + 140], fill=tint((166, 128, 98), isik)); p.line([(0, ZEM), (W, ZEM)], 6)
        for k in range(7): d.line([(k * 180 - 40, ZEM), (k * 180 - 130, FLOOR + 140)], fill=tint((140, 104, 78), isik), width=4)
        if not kapi:
            p.poly([(640, 290), (930, 290), (930, 600), (640, 600)], fill=NIGHT, w=10); d.ellipse([820, 330, 880, 390], fill=(246, 236, 196)); p.line([(785, 290), (785, 600)], 8); p.line([(640, 445), (930, 445)], 8)
        else:
            d.rectangle([690, 480, 990, ZEM], fill=tint((250, 224, 150), isik), outline=INK, width=9); d.line([(690, ZEM), (990, ZEM)], fill=INK, width=6)
        # tezgâh + ocak
        p.poly([(0, 880), (420, 880), (420, ZEM + 40), (0, ZEM + 40)], fill=tint((120, 150, 146), isik), w=8); d.rectangle([0, 850, 440, 884], fill=tint((236, 226, 208), isik), outline=INK, width=6)
        d.rounded_rectangle([170, 940, 390, 1150], 14, fill=tint((70, 76, 84), isik), outline=INK, width=6); d.line([(200, 966), (360, 966)], fill=INK, width=8)
        d.polygon([(150, 430), (400, 430), (350, 330), (200, 330)], fill=tint((150, 160, 166), isik), outline=INK, width=7); d.rectangle([235, 150, 315, 330], fill=tint((150, 160, 166), isik), outline=INK, width=6)
    return sabit(f'mutfak{isik}{kapi}', img, ciz)
def lamba(img, x, y, r=420, a=.55): glow(img, (x, y), r, (255, 232, 170), a)
# ---------- giriş ----------
def scene_saat(t, d, img):
    kutu(d, (232, 206, 160)); lamba(img, 540, 760, 620, .7); d = ImageDraw.Draw(img); saat(d, 540, 750, 400, lerp(18 * 60, 21 * 60 + 30, ease(seg(t, T[0] - .2, T[0] + .7))))
def scene_mutfak(t, d, img):
    d, p = mutfak(img); lamba(img, 280, 640); d = ImageDraw.Draw(img); tencere(d, 280, 850, 1.); buhar(d, 280, 730, t); fig(d, 560, 1330, 1.45, yon=-1, arka=False, mont=MONT, elA=(350, 760), kasA=-1, t=t, goz='asagi', kafa=(0, 6))
def scene_yer(t, d, img):
    d, p = mutfak(img); lamba(img, 280, 600); d = ImageDraw.Draw(img); u = .5 - .5 * math.cos((t - T[1]) * 6.2); tencere(d, 250, 850, 1.15); buhar(d, 250, 700, t)
    ag = (452, 640); el_ = (lerp(300, 440, u), lerp(740, 690, u)); fig(d, 560, 1390, 1.75, yon=-1, mont=MONT, elA=el_, t=t, goz='asagi', kafa=(-6, 6), egim=-14, kasA=-1)
    d = ImageDraw.Draw(img); q = (el_[0] - 46, el_[1] + 10 - 22 * u); cizgi(d, [el_, q], 10, (170, 170, 178)); d.ellipse([q[0] - 24, q[1] - 14, q[0] + 14, q[1] + 16], fill=(200, 202, 208), outline=INK, width=5)
def scene_tencere(t, d, img):
    kutu(d, (70, 76, 84)); p = Pen(d, 6)
    for r_ in (430, 330): d.ellipse([540 - r_ - 60, 800 - r_ - 60, 540 + r_ + 60, 800 + r_ + 60], outline=(96, 102, 112), width=14)
    d.ellipse([130, 390, 950, 1210], fill=(186, 70, 58), outline=INK, width=14); d.ellipse([190, 450, 890, 1150], fill=(236, 170, 84), outline=INK, width=9)
    r = np.random.default_rng(4)
    for k in range(16): a, q = r.uniform(0, 6.28), r.uniform(40, 290); x, y = 540 + q * math.cos(a), 800 + q * math.sin(a); d.ellipse([x - 20, y - 14, x + 20, y + 14], fill=[(206, 90, 50), (120, 150, 70), (250, 226, 170)][k % 3], outline=INK, width=4)
    for x in (92, 988): d.rounded_rectangle([x - 46, 710, x + 46, 890], 26, fill=(186, 70, 58), outline=INK, width=10)
    u = ease(seg(t, bas_ad('tencere'), bas_ad('tencere') + .7)); x, y = lerp(900, 640, u), lerp(1300, 860, u)
    cizgi(d, [(x + 330, y + 420), (x + 60, y + 60)], 40); cizgi(d, [(x + 330, y + 420), (x + 60, y + 60)], 24, (206, 208, 214)); d.ellipse([x - 86, y - 70, x + 86, y + 82], fill=(206, 208, 214), outline=INK, width=10)
def scene_mont(t, d, img):
    kutu(d, (206, 186, 160)); q = gec(t, C[2][1] - .1, .6); lamba(img, 540, 760, 600, .5); d = ImageDraw.Draw(img); s = 2.3 + .25 * q
    saat(d, 200, 380, 120, lerp(1080, 1290, ease(seg(t, T[2] + .1, C[2][2] + .5))))
    fig(d, 600, 1620, s, yon=-1, mont=MONT, t=t, goz='asagi', kafa=(0, 4))
def scene_sandalye(t, d, img):
    kutu(d, (46, 44, 58)); k = gec(t, OLAY['kes'] - .1, .25); glow(img, (540, 860), 560, (255, 226, 160), .75 - .15 * k); d = ImageDraw.Draw(img); d.ellipse([250, 1180, 830, 1290], fill=(96, 84, 82)); sandalye(d, 540, 1240, 1.9, 1)
# ---------- ev ----------
def scene_masa(t, d, img):
    def ciz(l, d, p):
        kutu(d, DUVAR); d.rectangle([0, 1000, W, FLOOR + 140], fill=(166, 128, 98)); p.line([(0, 1000), (W, 1000)], 6); d.line([(540, 150), (540, 330)], fill=INK, width=7); d.polygon([(440, 410), (640, 410), (590, 320), (490, 320)], fill=(196, 90, 70), outline=INK, width=7)
    d, p = sabit('masa', img, ciz); lamba(img, 540, 640, 520, .6); d = ImageDraw.Draw(img); g = seg(t, C[4][1] - .1, C[4][1] + 1.1)
    if g < 1:
        for i, (x, s, r, sc, yn) in enumerate(((200, 1.15, (96, 124, 92), 'usta', -1), (840, .92, RED, 'cocuk', 1), (540, .8, (146, 110, 160), 'cocuk', 1))):
            X = x + yn * 620 * ease(g); y = 1130 - (0 if g < .02 else 14 * abs(math.sin(t * 9 + i))); fig(d, X, y, s, yon=yn if g > .02 else (1 if x < 500 else -1), elbise=r, sac=sc, t=t + i, agiz=.4)
    for x in (230, 850): d.line([(x, 1010), (x - 10 if x < 500 else x + 10, 1330)], fill=INK, width=20)
    d.ellipse([90, 860, 990, 1110], fill=TAHTA, outline=INK, width=10); d.ellipse([90, 840, 990, 1090], fill=(186, 134, 96), outline=INK, width=8)
    n = seg(t, C[5][0], C[5][0] + 1.0)
    for i, (x, y) in enumerate(((270, 950), (540, 895), (810, 950))):
        v = 1 + .14 * math.sin(math.pi * clamp(n * 3 - i)); tabak(d, x, y, 1.15 * v); d.line([(x + 30, y + 8), (x + 62, y - 14)], fill=(150, 150, 158), width=7)
    b = gec(t, C[5][1], .5)
    if b > 0:
        for k in range(20):
            a0 = 2 * math.pi * k / 20 + t * .25; pts = [(540 + 118 * math.cos(a0 + u), 1025 + 38 * math.sin(a0 + u)) for u in np.linspace(0, .17, 4)]; d.line(pts, fill=mix(RED, b, base=(186, 134, 96)), width=8)
def pano(img, x0, y0, x1, y1, c, a, ciz):
    """beliren pencere: içi kırpılır"""
    if a <= 0: return
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay); ld.rectangle([x0, y0, x1, y1], fill=c + (255,)); ciz(ld, lay)
    m = Image.new('L', img.size, 0); ImageDraw.Draw(m).rounded_rectangle([x0, y0, x1, y1], 26, fill=int(255 * a)); img.paste(lay, (0, 0), m)
    if a > .5: ImageDraw.Draw(img).rounded_rectangle([x0, y0, x1, y1], 26, outline=INK, width=9)
def scene_bak1(t, d, img):
    kutu(d, (196, 178, 156))
    def odev(d, l):
        d.rectangle([40, 640, 1040, 760], fill=(186, 134, 96)); d.polygon([(330, 660), (700, 640), (730, 730), (320, 740)], fill=CREAM, outline=INK, width=6)
        for k in range(3): d.line([(370, 675 + 18 * k), (660, 664 + 18 * k)], fill=(150, 160, 190), width=4)
        fig(d, 260, 900, 1.25, yon=1, elbise=RED, sac='cocuk', elA=(470 + 6 * math.sin(t * 8), 680), t=t, goz='asagi'); fig(d, 850, 960, 1.6, yon=-1, mont=MONT, t=t, goz='asagi', kafa=(-8, 8), egim=-26, elA=(660, 690))
    def tans(d, l):
        d.rectangle([40, 1190, 1040, 1390], fill=(150, 112, 128)); fig(d, 290, 1370, 1.3, yon=1, elbise=(128, 104, 150), sac='topuz', elA=(560, 1130), t=t, otur=True, agiz=.4); fig(d, 880, 1450, 1.35, yon=-1, mont=MONT, t=t, goz='asagi', kafa=(-6, 6), egim=-18, elA=(700, 1130), kasA=-1)
        d.rounded_rectangle([430, 1085, 520, 1165], 12, fill=(70, 100, 160), outline=INK, width=6); d.rounded_rectangle([560, 960, 750, 1070], 16, fill=(236, 240, 240), outline=INK, width=6); yaz(d, (655, 1012), '14 / 9', 66); d.line([(480, 1085), (560, 1040)], fill=INK, width=6)
    pano(img, 40, 180, 1040, 750, (238, 222, 192), gec(t, C[6][0] - .15, .3), odev); pano(img, 40, 790, 1040, 1370, (222, 206, 206), gec(t, C[6][1] - .15, .3), tans)
def scene_bak2(t, d, img):
    kutu(d, (196, 178, 156))
    def ocak(d, l): d.rectangle([40, 480, 1040, 560], fill=(90, 96, 104)); tencere(d, 330, 480, 1.25); buhar(d, 330, 330, t); fig(d, 790, 790, 1.2, yon=-1, mont=MONT, t=t, goz='asagi', kafa=(-8, 8), elA=(510, 420), kasA=-1)
    def cam(d, l):
        d.line([(40, 640), (1040, 650)], fill=INK, width=6)
        for k, (x, c) in enumerate(((150, RED), (290, CREAM), (430, BLUE))): y = 644; sw = 6 * math.sin(t * 1.6 + k); d.polygon([(x - 50, y), (x + 50, y), (x + 46 + sw, y + 130), (x - 46 + sw, y + 130)], fill=c, outline=INK, width=6); d.polygon([(x - 50, y), (x - 82, y + 50), (x - 48, y + 62)], fill=c, outline=INK, width=5); d.polygon([(x + 50, y), (x + 82, y + 50), (x + 48, y + 62)], fill=c, outline=INK, width=5)
        fig(d, 790, 1200, 1.2, yon=-1, mont=MONT, t=t + 1, kafa=(-4, -4), elA=(590, 690), elB=(620, 740), kasA=-1, kasB=-1)
    def kap(d, l): d.rectangle([150, 1010, 400, 1390], fill=(160, 84, 62), outline=INK, width=8); d.ellipse([350, 1190, 378, 1218], fill=GOLD, outline=INK, width=4); [d.arc([400 + 24 * k, 1060 - 14 * k, 460 + 24 * k, 1130 + 14 * k], 300, 60, fill=INK, width=6) for k in range(1 + int(t * 5) % 3)]; fig(d, 790, 1600, 1.2, yon=-1, mont=MONT, t=t + 2, kafa=(-6, 0), egim=-10)
    pano(img, 40, 175, 1040, 545, (238, 222, 192), gec(t, C[7][0] - .15, .25), ocak); pano(img, 40, 585, 1040, 955, (190, 210, 218), gec(t, C[7][1] - .15, .25), cam); pano(img, 40, 995, 1040, 1370, (226, 200, 168), gec(t, C[7][2] - .15, .25), kap)
def balon(img, x0, y0, x1, y1, c, yazi, a, sag=False, size=74):
    if a <= 0: return
    def ciz(d, p, l):
        d.rounded_rectangle([x0, y0, x1, y1], 40, fill=c + (255,), outline=INK, width=6)
        for i, s in enumerate(yazi): yaz(d, ((x0 + x1) / 2, (y0 + y1) / 2 + (i - (len(yazi) - 1) / 2) * size * .95), s, size)
    katman(img, ciz, a)
def scene_mesaj(t, d, img):
    kutu(d, (54, 56, 78)); glow(img, (540, 760), 640, (170, 200, 240), .7); d = ImageDraw.Draw(img); rr(d, [200, 180, 880, 1480], 80, fill=(28, 28, 34), w=9); rr(d, [230, 214, 850, 1450], 56, fill=(226, 234, 238), w=4); d.rectangle([232, 270, 848, 380], fill=(120, 160, 156)); yaz(d, (540, 326), 'İş', 70, col=CREAM)
    a = gec(t, C[8][0] - .1, .3); balon(img, 270, 440, 740, 700 , CREAM, ['Cumartesi', 'yerime gelir', 'misin?'], a)
    yz = seg(t, T[9] - .9, T[9]); d = ImageDraw.Draw(img)
    if 0 < yz < 1:
        for k in range(3): yy = 800 - 10 * math.sin(t * 9 - k); d.ellipse([690 + 40 * k, yy, 714 + 40 * k, yy + 24], fill=(120, 130, 140))
    balon(img, 560, 760, 810, 890, (190, 226, 180), ['Olur.'], gec(t, C[9][0] - .05, .2), size=84); balon(img, 330, 930, 810, 1060, (190, 226, 180), ['Bana fark etmez.'], gec(t, C[9][1] - .05, .2), size=74)
    el_ = gec(t, T[9] - 1.1, .5) * (1 - gec(t, E[9] + .2, .5))
    if el_ > 0: lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); el(lay, lerp(1500, 900, el_), 1240, ip=False, aci=.12, s=.95); img.alpha_composite(lay)
# ---------- Roma ----------
def scene_roma(t, d, img):
    def ciz(l, d, p):
        kutu(d, (244, 206, 150)); glow(l, (820, 480), 330, (255, 240, 190), 1.); d = ImageDraw.Draw(l); p = Pen(d, 4)
        for x, h in ((70, 200), (230, 130), (930, 210), (1040, 150)): p.poly([(x - 90, 1130 - h), (x + 90, 1130 - h), (x + 90, 1130), (x - 90, 1130)], fill=(206, 150, 110), w=6); p.poly([(x - 106, 1130 - h), (x, 1070 - h), (x + 106, 1130 - h)], fill=(176, 92, 66), w=6)
        p.poly([(330, 560), (750, 560), (750, 1130), (330, 1130)], fill=TAS, w=9); p.poly([(306, 560), (540, 420), (774, 560)], fill=(196, 122, 90), w=9)
        for x in (400, 540, 680): d.rounded_rectangle([x - 30, 640, x + 30, 800], 30, fill=(90, 84, 96), outline=INK, width=6)
        d.rounded_rectangle([480, 930, 600, 1190], 56, fill=(96, 62, 48), outline=INK, width=7); d.rectangle([0, 1130, W, FLOOR + 140], fill=(186, 154, 112)); p.line([(0, 1130), (W, 1130)], 6)
    d, p = sabit('roma', img, ciz); yaz(d, (540, 270), '1508 · Roma', 120, a=gec(t, T[10] - .1), col=INK); X = lerp(-60, 420, ease(seg(t, bas_ad('roma'), T[11] - .3))); yur = X < 418
    fig(d, X, 1330 - (10 * abs(math.sin(t * 8)) if yur else 0), 1.15, yon=1, elbise=(86, 92, 74), sac='usta', sakal=True, cizme=(92, 60, 42), t=t, elA=(X + 70, 1140))
def beden(d, x, y, s, k, c):
    """tavandaki figür (kaslı, uzanan)"""
    a = (k * 47 % 60 - 30) * math.pi / 180; q = lambda u, v: (x + s * (u * math.cos(a) - v * math.sin(a)), y + s * (u * math.sin(a) + v * math.cos(a)))
    kum = [(196, 96, 84), (92, 124, 160), (128, 150, 96), (220, 170, 90)][k % 4]; d.ellipse([*q(-60, -34), *q(-60, -34)]); d.polygon([q(-70, 30), q(-10, -30), q(76, -8), q(60, 44), q(-20, 56)], fill=kum)
    cizgi(d, [q(-34, 0), q(22, 8), q(66, -14), q(96, 26)], 20 * s, c); cizgi(d, [q(22, 8), q(58, 34), q(98, 48)], 18 * s, c); cizgi(d, [q(-30, 0), q(-60, 34), q(-92, 14)], 13 * s, c); cizgi(d, [q(-30, -2), q(-14, -44), q(26, -60)], 13 * s, c); hx, hy = q(-54, -24); r = 19 * s; d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=c)
def tavan(d, p, y0, y1, n=4, m=2, boyali=99, s=1.):
    d.rectangle([0, y0, W, y1], fill=(236, 220, 190)); g = W / n; h = (y1 - y0) / m; k = 0
    for j in range(m):
        for i in range(n):
            b = [i * g + 14, y0 + j * h + 14, (i + 1) * g - 14, y0 + (j + 1) * h - 14]; d.rectangle(b, fill=(176, 200, 206) if k < boyali else (226, 212, 184), outline=(150, 116, 84), width=8)
            if k < boyali: beden(d, (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, min(g, h) / 250 * s, k, (232, 178, 136))
            k += 1
def scene_iskele(t, d, img):
    q = gec(t, T[12] - .1, 1.2)
    def ciz(l, d, p):
        kutu(d, (120, 104, 98)); tavan(d, p, 150, 640, 4, 2, 5); p.line([(0, 640), (W, 640)], 12)
        for x in (180, 900): cizgi(d, [(x, 1130), (x, 1400)], 24, TAHTA)
        for x, y in ((180, 1180), (900, 1180)): d.line([(180, 1180), (900, 1390)], fill=TAHTA, width=14); d.line([(900, 1180), (180, 1390)], fill=TAHTA, width=14)
        d.rectangle([90, 1100, 990, 1140], fill=(176, 126, 86), outline=INK, width=7); d.rounded_rectangle([700, 1030, 790, 1100], 8, fill=BLUE, outline=INK, width=6); d.rounded_rectangle([810, 1040, 890, 1100], 8, fill=RED, outline=INK, width=6)
    d, p = sabit('iskele', img, ciz); u = t * 2.2; hx, hy = 640 + 46 * math.sin(u), 610 + 10 * math.cos(u * 1.7)
    if q > 0: yaz(d, (170, 750), f'{1 + int(3.99 * seg(t, C[12][0], C[12][1]))}. yıl', 90, col=CREAM, a=q)
    fig(d, 520, 1100, 1.0, yon=1, elbise=(86, 92, 74), sac='usta', sakal=True, cizme=(92, 60, 42), t=t, elA=(hx - 10, hy + 90), goz='yukari', kafa=(-10 - 18 * gec(t, C[12][2] - .1), 6 + 8 * gec(t, C[12][2] - .1)), egim=-10 * gec(t, C[12][2] - .1), kasA=-1)
    cizgi(d, [(hx - 8, hy + 84), (hx, hy + 30)], 10, (120, 80, 50)); cizgi(d, [(hx, hy + 32), (hx + 2, hy + 6)], 18, RED)
def scene_boya(t, d, img):
    kutu(d, (104, 92, 92)); d.rectangle([0, 150, W, 300], fill=(236, 220, 190)); d.line([(0, 300), (W, 300)], fill=INK, width=10); cx, cy, r = 540, 860, 330
    d.pieslice([cx - r - 20, cy - r - 40, cx + r + 20, cy + r], 180, 360, fill=(74, 60, 52)); d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=TEN, outline=INK, width=18); d.pieslice([cx - r * .98, cy - r * .7, cx + r * .98, cy + r * 1.3], 12, 168, fill=(74, 60, 52), outline=INK, width=10); d.line([(cx - 60, cy + 210), (cx + 60, cy + 210)], fill=TEN, width=14)
    kir = seg(t, C[13][1], C[13][1] + .3)
    for q in (-120, 120):
        if kir > 0 and (t - C[13][1]) % 1.1 < .35: cizgi(d, [(cx + q - 40, cy - 110), (cx + q + 40, cy - 90)], 16)
        else: d.ellipse([cx + q - 26, cy - 150, cx + q + 26, cy - 84], fill=INK)
    for i, (x, c, y1) in enumerate(((470, BLUE, 640), (650, RED, 700), (400, (228, 178, 52), 830), (560, BLUE, 800), (720, (128, 150, 96), 860))):
        z = T[13] - .1 + .45 * i; u = seg(t, z, z + .4)
        if u <= 0: continue
        if u < 1: y = lerp(300, y1, u * u); d.polygon([(x, y - 46), (x + 17, y), (x - 17, y)], fill=c); d.ellipse([x - 18, y - 16, x + 18, y + 20], fill=c)
        else: L = 90 * ease(seg(t, z + .4, z + 1.8)); d.ellipse([x - 40, y1 - 26, x + 40, y1 + 26], fill=c); [d.ellipse([x + a - 9, y1 + b - 9, x + a + 9, y1 + b + 9], fill=c) for a, b in ((-58, -12), (54, 20), (30, -42))]; cizgi(d, [(x + 10, y1), (x + 12, y1 + L)], 18, c)
def tuy(d, x, y):
    d.polygon([(x + 34, y - 50), (x + 60, y - 150), (x + 150, y - 260), (x + 176, y - 250), (x + 150, y - 130), (x + 70, y - 44)], fill=(250, 248, 240), outline=INK, width=6); cizgi(d, [(x, y), (x + 60, y - 84), (x + 160, y - 244)], 7)
def scene_siir(t, d, img):
    kutu(d, (124, 88, 64)); p = Pen(d, 6); p.poly([(150, 230), (930, 210), (950, 1290), (130, 1310)], fill=(244, 230, 196), w=9); yaz(d, (300, 330), 'Giovanni,', 100, a=gec(t, T[14], .4))
    u1 = seg(t, C[14][1], C[14][1] + .9); u2 = seg(t, C[14][2], C[14][2] + 1.1); yaz_acil(img, d, (220, 500), 'belim büküldü,', 118, u1); uc = yaz_acil(img, d, (220, 660), 'ben ressam değilim.', 100, u2, col=(150, 50, 40))
    if u1 < 1: uc = (220 + 560 * u1, 510)
    if C[14][1] - .1 < t < C[14][2] + 1.5: tuy(d, *uc)
    a = gec(t, T[14] + .3, .6)
    def kendi(ld, p2, l):
        k = 760; ld.line([(560, k), (860, k)], fill=INK, width=9); pts = [(640, 1200), (660, 1080), (620, 990), (560, 930)]; cizgi(ld, pts, 13); cizgi(ld, [(660, 1080), (740, 1140), (730, 1200)], 13); ld.ellipse([480, 850, 570, 940], fill=(244, 230, 196), outline=INK, width=11); cizgi(ld, [(590, 960), (680, 900), (700, 790)], 11); cizgi(ld, [(700, 790), (704, 762)], 16, RED)
    katman(img, kendi, a)
def cizmesekil(d, x, y, s, c=(112, 72, 48), yon=1, aci=0.):
    ca, sa = math.cos(aci), math.sin(aci); q = lambda a, b: (x + s * (a * yon * ca - b * sa), y + s * (a * yon * sa + b * ca))
    d.polygon([q(-70, -330), q(66, -330), q(62, -110), q(90, -70), q(200, -46), q(214, 0), q(-66, 0)], fill=c, outline=INK, width=int(10 * s)); d.line([q(-70, -270), q(64, -270)], fill=INK, width=int(7 * s))
    for k in range(3): d.line([q(-30 + 8 * k, -120 - 46 * k), q(56, -104 - 46 * k)], fill=tint(c, .7), width=int(6 * s))
    d.line([q(-66, 0), q(214, 0)], fill=INK, width=int(18 * s))
def scene_uyku(t, d, img):
    def ciz(l, d, p):
        kutu(d, (62, 60, 86)); d.rounded_rectangle([700, 260, 920, 560], 110, fill=NIGHT, outline=INK, width=9); d.ellipse([800, 330, 860, 390], fill=(246, 236, 196)); d.rectangle([0, 1180, W, 1390], fill=(84, 66, 66)); d.line([(0, 1180), (W, 1180)], fill=INK, width=6)
        d.rectangle([80, 1000, 1000, 1110], fill=(120, 78, 54), outline=INK, width=8); [d.rectangle([x, 1100, x + 36, 1240], fill=(120, 78, 54), outline=INK, width=6) for x in (100, 944)]; d.rounded_rectangle([90, 930, 990, 1016], 30, fill=(206, 196, 180), outline=INK, width=8); d.rounded_rectangle([110, 860, 330, 950], 36, fill=CREAM, outline=INK, width=7)
    d, p = sabit('uyku', img, ciz); n = 6 * math.sin(t * 1.6); d.ellipse([190, 800, 310, 920], fill=TEN, outline=INK, width=11); d.pieslice([184, 790, 316, 930], 100, 260, fill=(74, 60, 52)); d.pieslice([200, 850, 312, 960], 20, 140, fill=(74, 60, 52)); d.arc([256, 838, 290, 862], 15, 165, fill=INK, width=6)
    d.polygon([(320, 880), (430, 838 - n), (640, 846 - n), (660, 936), (330, 940)], fill=(86, 92, 74), outline=INK, width=9); cizgi(d, [(400, 880 - n), (500, 912 - n), (590, 880 - n)], 14)
    cizgi(d, [(650, 900), (770, 896)], 16); cizgi(d, [(650, 926), (770, 926)], 16); b = gec(t, C[15][1] + .7, .5); glow(img, (870, 850), 240, GOLD, .55 * b); d = ImageDraw.Draw(img)
    for dy in (0, 26): d.polygon([(750, 880 + dy), (900, 874 + dy), (900, 800 + dy), (952, 800 + dy), (966, 922 + dy), (750, 926 + dy)], fill=(112, 72, 48), outline=INK, width=9)
    for k in range(3): u = (t * .3 + k / 3) % 1; yaz(d, (330 + 70 * u, 760 - 240 * u), 'z', int(60 + 50 * u), col=CREAM, a=1) if u < .85 else None
def scene_cizme(t, d, img):
    kutu(d, (206, 184, 152)); d.rectangle([0, 1200, W, 1390], fill=(150, 116, 88)); d.line([(0, 1200), (W, 1200)], fill=INK, width=7); q = ease(seg(t, C[16][0] + 1.2, C[16][1] + .5)); dr = gec(t, C[16][1], .5); X, Y = 420 + 250 * q, 1120 + 20 * q
    cizgi(d, [(-20, 640), (250, 700), (330, 960)], 46); cizgi(d, [(-20, 640), (250, 700), (330, 960)], 28, TEN)
    d.polygon([(304, 960), (356, 950), (380, 1060), (470, 1092), (470, 1124), (320, 1124)], fill=TEN, outline=INK, width=10)
    if q > .15:                                # yılan gömleği gibi ince, yarı saydam deri
        def deri(ld, p2, l):
            ust = [(lerp(350, X - 20, k), lerp(985, Y - 300, k) + 14 * math.sin(k * 11 + 1)) for k in np.linspace(0, 1, 14)]; alt = [(lerp(440, X + 40, k), lerp(1112, Y - 250, k) + 12 * math.sin(k * 9)) for k in np.linspace(1, 0, 14)]; ld.polygon(ust + alt, fill=(238, 206, 176, 210), outline=(150, 110, 90, 255), width=6)
            for k in range(1, 9): a, b = ust[k + 2], alt[12 - k]; ld.line([a, b], fill=(190, 150, 126, 255), width=4)
        katman(img, deri, dr); d = ImageDraw.Draw(img)
    cizmesekil(d, X, Y, 1.25, aci=.10 * q); cizgi(d, [(X + 330, Y - 560), (X + 210, Y - 470), (X + 70, Y - 380)], 34); cizgi(d, [(X + 330, Y - 560), (X + 210, Y - 470), (X + 70, Y - 380)], 18, TEN); d.ellipse([X + 30, Y - 420, X + 100, Y - 350], fill=TEN, outline=INK, width=9)
def scene_beden(t, d, img):
    d, p = sabit('beden', img, lambda l, d, p: (kutu(d, (236, 220, 190)), tavan(d, p, 150, 1390, 5, 7))); u = clamp(seg(t, T[17], E[17])) * 34.99; k = int(u); j, i = divmod(k, 5); g, h = W / 5, 1240 / 7
    x, y = (i + .5) * g, 150 + (j + .5) * h; glow(img, (x, y), 170, (255, 250, 200), .8); d = ImageDraw.Draw(img); d.rectangle([i * g + 8, 150 + j * h + 8, (i + 1) * g - 8, 150 + (j + 1) * h - 8], outline=RED, width=10)
def scene_ayak(t, d, img):
    kutu(d, (52, 48, 60)); d.rectangle([0, 1130, W, 1390], fill=(92, 72, 62)); d.line([(0, 1130), (W, 1130)], fill=INK, width=7); q = gec(t, C[18][1] - .1, .6); glow(img, (520, 1000), 470, (255, 226, 160), .2 + .4 * q); d = ImageDraw.Draw(img)
    for x in (330, 640): cizgi(d, [(x, 140), (x, 700)], 34, INK); cizmesekil(d, x, 1220, 1.35, c=(112, 72, 48))
    d.rectangle([0, 0, W, 149], fill=PAPER)
    for x, y, c in ((300, 1050, BLUE), (420, 1170, RED), (650, 980, (228, 178, 52)), (800, 1185, BLUE), (690, 1100, CREAM)): d.ellipse([x - 13, y - 10, x + 13, y + 10], fill=c)
# ---------- bugün ----------
def halka(d, cx, cy, r, f, c, w=70):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(226, 212, 188), width=w); d.arc([cx - r, cy - r, cx + r, cy + r], -90, -90 + 360 * f, fill=c, width=w)
    for q in (r, r - w): d.ellipse([cx - q, cy - q, cx + q, cy + q], outline=INK, width=6)
def scene_sure(t, d, img):
    kutu(d, (240, 228, 204)); k = gec(t, T[20] - .15, .6); f = ease(seg(t, C[19][2], C[19][3] + .9)); y1 = lerp(760, 520, k); r1 = lerp(400, 270, k); halka(d, 540, y1, r1, 243 / 1440 * f, MONT, int(lerp(90, 64, k)))
    o = 1 - gec(t, C[19][2] - .3, .4)
    if o > 0: katman(img, lambda ld, p2, l: fig(ld, 540, 985, 1.0, yon=1, mont=MONT, t=t), o * gec(t, C[19][1] - .2, .5)); d = ImageDraw.Draw(img)
    if f > 0: m = round(243 * f); yaz(d, (540, y1 - 22), f'{m // 60} sa {m % 60} dk', int(lerp(150, 98, k))); yaz(d, (540, y1 + lerp(90, 62, k)), 'eve ve aileye', int(lerp(74, 52, k)), col=(110, 98, 86))
    if k > 0:
        def sp(ld, p2, l): u = ease(seg(t, C[20][1] - .1, C[20][1] + .5)); halka(ld, 540, 1090, 220, 9 / 1440 * u, RED, 54); yaz(ld, (540, 1070), f'{int(9 * u)} dk', 100); yaz(ld, (540, 1134), 'spora', 52, col=(110, 98, 86))
        katman(img, sp, k); d = ImageDraw.Draw(img)
    yaz(d, (940, 1360), 'TÜİK, 2025', 40, col=(120, 108, 96))
def scene_kapi(t, d, img):
    d, p = mutfak(img, 1., True); lamba(img, 270, 620); d = ImageDraw.Draw(img); tencere(d, 210, 850, 1.); buhar(d, 210, 730, t); k = gec(t, T[22] + .1, .5); X = lerp(1010, 830, ease(seg(t, bas_ad('kapi'), T[21] + .8)))
    dn = gec(t, E[22] - .2, .3); fig(d, 440, 1330, 1.4, yon=-1 if dn < .5 else 1, mont=MONT, elA=(280, 770) if dn < .5 else None, kasA=-1, t=t, goz='asagi' if dn < .5 else 'nokta', kafa=(0, 4 if dn < .5 else 0))
    fig(d, X, 1300, .95, yon=-1, elbise=RED, sac='cocuk', t=t + 1, elA=(X - 90 * k + 30, 1080 - 40 * k) if k > 0 else None, goz='yukari')
    if k > 0: balon(img, 560, 230, 1030, 460, CREAM, ['Anne, bir yere', 'mi gidiyorsun?'], k, size=78)
def scene_yuz(t, d, img):
    kutu(d, (232, 214, 184)); lamba(img, 540, 700, 560, .5); d = ImageDraw.Draw(img); b = .9 * math.sin((t - T[23]) * 2.2); fig(d, 540, 2290, 3.9, yon=1 if b > 0 else -1, mont=MONT, t=t, kafa=(0, 0)); a = gec(t, T[23], .4); yaz(d, (860, 330), '?', 220, a=a)
def scene_bakis(t, d, img):
    # kendi gözünden aşağı: mont, düğmeler, terlikler
    q = gec(t, C[24][1] - .1, .7); kutu(d, (166, 128, 98)); [d.line([(k * 180, 150), (k * 180, 1390)], fill=(140, 104, 78), width=5) for k in range(7)]
    for x in (430, 650): d.rounded_rectangle([x - 62, 280, x + 62, 520], 60, fill=(196, 90, 110), outline=INK, width=9); d.arc([x - 50, 380, x + 50, 480], 180, 360, fill=INK, width=8)
    y0 = lerp(760, 560, q); d.polygon([(250, y0), (830, y0), (1010, 1420), (70, 1420)], fill=MONT, outline=INK, width=13); d.line([(540, y0), (540, 1400)], fill=INK, width=9)
    for k in range(4): y = y0 + 110 + 190 * k; d.ellipse([570, y, 626, y + 56], fill=(90, 58, 30), outline=INK, width=6); d.ellipse([590, y + 20, 606, y + 36], fill=MONT)
    for s in (-1, 1): d.line([(540 + 230 * s, y0 + 330), (540 + 380 * s, y0 + 400)], fill=INK, width=10)
def scene_giris(t, d, img):
    i = 0 if t < C[25][1] - .15 else 1 if t < C[25][2] - .15 else 2
    if i == 0:
        kutu(d, (206, 186, 160)); d.rectangle([90, 260, 470, 1260], fill=(160, 84, 62), outline=INK, width=10); d.rectangle([0, 1260, W, 1390], fill=(166, 128, 98)); [d.ellipse([x - 12, 500, x + 12, 524], fill=INK) for x in (800, 900, 1000)]; saat(d, 890, 340, 90, 1080); fig(d, 620, 1330, 1.8, yon=1, mont=MONT, t=t, elA=(650, 890), elB=(630, 960), goz='asagi', kafa=(4, 4), kasA=-1)
    elif i == 1:
        tit = math.sin(t * 75); kutu(d, (52, 46, 60)); glow(img, (540, 740), 600, (170, 200, 240), .7); halka_ses(Pen(ImageDraw.Draw(img), 3), 540, 740, 300, t * 1.6); koy(img, telefon(430, 780, ad='Okul'), 540 + 7 * tit, 760, 2.2 * tit)
    else:
        kutu(d, (70, 76, 84)); d.rectangle([0, 1090, W, 1390], fill=(50, 54, 62)); d.line([(0, 1090), (W, 1090)], fill=INK, width=7); u = ease(seg(t, C[25][2] - .1, C[25][2] + .8)); c = (236, 178, 90)
        [d.polygon([(x - 26, 1120), (x + 26, 1120), (x + 8 * math.sin(t * 9 + x), 1040)], fill=(90, 150, 220)) for x in range(400, 700, 60)]; tencere(d, 540, 1070, 2.6)
        for k, x in enumerate((300, 420, 560, 690, 780)): L = u * (190 + 60 * (k % 3)); cizgi(d, [(x, 770), (x + 4 * math.sin(t * 6 + k), 770 + L)], 52, INK); cizgi(d, [(x, 760), (x + 4 * math.sin(t * 6 + k), 770 + L)], 38, c)
        for k in range(9): a = k * .7; r_ = (30 + 14 * (k % 3)) * (.6 + .5 * u); x, y = 290 + 62 * k, 748 - 22 * u - 12 * abs(math.sin(t * 5 + k)); d.ellipse([x - r_, y - r_, x + r_, y + r_], fill=(250, 214, 150), outline=INK, width=6)
def simit(d, x, y, s):
    b = [x - 170 * s, y - 170 * s, x + 170 * s, y + 170 * s]; d.arc(b, 170, 370, fill=INK, width=int(96 * s)); b2 = [b[0] + 9 * s, b[1] + 9 * s, b[2] - 9 * s, b[3] - 9 * s]; d.arc(b2, 172, 368, fill=(196, 124, 58), width=int(78 * s)); r = np.random.default_rng(2)
    for _ in range(54): a = r.uniform(math.radians(178), math.radians(362)); q = r.uniform(96, 152) * s; X, Y = x + q * math.cos(a), y + q * math.sin(a); d.ellipse([X - 7 * s, Y - 4 * s, X + 7 * s, Y + 4 * s], fill=(250, 232, 190))
def scene_simit(t, d, img):
    kutu(d, MONT); d.line([(150, 150), (110, 1390)], fill=INK, width=10); [d.ellipse([170, y, 230, y + 60], fill=(90, 58, 30), outline=INK, width=6) for y in (330, 700, 1070)]; q = ease(seg(t, C[26][0] + .1, C[26][1] + .5)); y = lerp(1120, 700, q)
    simit(d, 620, y + 40, 1.35); b = CREAM; d.polygon([(370, y + 30), (470, y - 10), (610, y + 50), (760, y - 20), (880, y + 36), (850, y + 420), (400, y + 420)], fill=b, outline=INK, width=9)      # peçete, kapalı
    for x in (500, 690): d.line([(x, y + 60), (x + 14, y + 380)], fill=(206, 198, 180), width=6)
    d.rounded_rectangle([330, 960, 920, 1460], 40, fill=MONT, outline=INK, width=11); d.rectangle([330, 960, 920, 1040], fill=MONTK, outline=INK, width=9)
    a = gec(t, C[26][2] - .1, .5)
    if a > 0: d.ellipse([596, y + 190, 664, y + 258], fill=mix(RED, a, base=CREAM), outline=mix(INK, a, base=CREAM), width=5); d.rectangle([560, y + 218, 700, y + 230], fill=mix(RED, a, base=CREAM))
# ---------- son ----------
def sofra(img): return sabit('sofra', img, lambda l, d, p: (kutu(d, DUVAR), d.rectangle([0, ZEM, W, 1390], fill=(166, 128, 98)), d.line([(0, ZEM), (W, ZEM)], fill=INK, width=6), d.polygon([(560, 420), (800, 420), (740, 320), (620, 320)], fill=(196, 90, 70), outline=INK, width=7), d.line([(680, 150), (680, 320)], fill=INK, width=7), Pen(d, 3).poly([(90, 300), (330, 300), (330, 600), (90, 600)], fill=NIGHT, w=10), d.ellipse([230, 340, 285, 395], fill=(246, 236, 196)), d.line([(210, 300), (210, 600)], fill=INK, width=7)))
def masaon(d, dolu=False):
    [d.rectangle([x, 1010, x + 28, 1330], fill=TAHTA, outline=INK, width=6) for x in (570, 960)]; d.rounded_rectangle([510, 970, 1050, 1020], 10, fill=(186, 134, 96), outline=INK, width=8)
def scene_as(t, d, img):
    d, p = sofra(img); lamba(img, 680, 700, 480, .5); d = ImageDraw.Draw(img); q = ease(seg(t, C[27][1] - .3, C[27][1] + .7)); sandalye(d, 300, 1330, 1.5, 1); masaon(d)
    mx, my = lerp(560, 200, q), lerp(700, 850, q); ch = t < T[27] + .25
    if ch: fig(d, 620, 1370, 1.5, yon=-1, mont=MONT, t=t, elA=(560, 900), elB=(640, 860), goz='asagi')
    else: fig(d, 620, 1370, 1.5, yon=-1, elbise=ELB, t=t, elA=(mx + 60, my + 30), goz='asagi', agiz=.3); montaskida(d, mx, my, 1.15)
def scene_tabak(t, d, img):
    kutu(d, (186, 134, 96)); [d.line([(0, y), (W, y + 20)], fill=(166, 116, 80), width=5) for y in range(260, 1390, 190)]; lamba(img, 540, 760, 620, .5); d = ImageDraw.Draw(img)
    def tb(x, y, r, dolu=0): d.ellipse([x - r, y - r, x + r, y + r], fill=CREAM, outline=INK, width=9); d.ellipse([x - r * .62, y - r * .62, x + r * .62, y + r * .62], fill=(238, 230, 214), outline=(180, 168, 150), width=5)
    tb(170, 420, 170); tb(540, 330, 170); tb(910, 420, 170); q = ease(seg(t, C[28][1] - .3, C[28][1] + .5)); y = lerp(1640, 950, q); tb(540, y, 260)
    if q < 1 or t < E[28] + .3:
        for s in (-1, 1): cizgi(d, [(540 + 420 * s, y + 520), (540 + 262 * s, y + 60)], 50); cizgi(d, [(540 + 420 * s, y + 520), (540 + 262 * s, y + 60)], 30, TEN)
def scene_otur(t, d, img):
    d, p = sofra(img); q = ease(seg(t, T[29] - .1, T[29] + .7)); lamba(img, 680, 720, 560, .5 + .35 * q); d = ImageDraw.Draw(img); sandalye(d, 330, 1330, 1.5, 1); montaskida(d, 215, 850, 1.0)
    u = .5 - .5 * math.cos(max(0, t - T[29] - 1.4) * 2.2); el_ = (lerp(640, 520, u), lerp(930, 830, u))
    if q < .5: fig(d, 380, 1340 , 1.5, yon=1, elbise=ELB, t=t, agiz=.2)
    else: fig(d, 350, 1345, 1.5, yon=1, elbise=ELB, otur=True, t=t, agiz=.6, elA=el_, goz='asagi' if u < .5 else 'kapali', kasA=1, elB=(560, 960), kasB=-1)
    masaon(d); tabak(d, 680, 958, 1.1, True); buhar(d, 680, 930, t, .7)
    if q >= .5: cizgi(d, [el_, (el_[0] + 34, el_[1] + 4)], 9, (170, 170, 178)); d.ellipse([el_[0] + 26, el_[1] - 8, el_[0] + 58, el_[1] + 14], fill=(206, 208, 214), outline=INK, width=4)

# ---------- kapak + kanca ----------
# gece mutfağı: ayakta, tencereden yiyen montlu kadın, yanında boş sandalye; kanca en üstte
KAPAK_YAZI, KAPAK_ALT = 'BAKMAK', 'Kafka Çay Evi Notları · Çıkmayan Mont'
KANCA = ['En son ne zaman', 'kendinle', 'ilgilendin?']
KAPAK_SON = T[0] - .22
_KAPAK = {}
def kapak_img(tit=0):
    if tit in _KAPAK: return _KAPAK[tit]
    img = Image.new('RGBA', (W, H), (26, 32, 54, 255)); d = ImageDraw.Draw(img); glow(img, (440, 1010), 700, (255, 206, 130), .6); d = ImageDraw.Draw(img); pen = Pen(d, 5)
    d.rectangle([0, 0, 52, H], fill=(18, 22, 40)); d.line([(54, 0), (54, H)], fill=(60, 74, 108), width=4); d.rectangle([1010, 0, 1028, H], fill=(181, 72, 60))
    for i, s in enumerate(KANCA): w = d.textlength(s, font=FKK); d.text((532 - w / 2, 226 + i * 116), s, font=FKK, fill=GOLD if i == 2 else CREAM)
    d.rectangle([56, 1130, 360, 1385], fill=(96, 124, 122), outline=INK, width=7); d.rectangle([56, 1104, 376, 1134], fill=(236, 226, 208), outline=INK, width=6); tencere(d, 220, 1104, .95); buhar(d, 220, 980, .4 + .1 * tit, .9, (200, 196, 190))
    sandalye(d, 840, 1375, 1.35, -1); u = .5 + .3 * tit; el_ = (lerp(300, 392, u), lerp(1000, 960, u)); fig(d, 510, 1378, 1.42, yon=-1, mont=MONT, elA=el_, kasA=-1, goz='asagi', kafa=(-6, 6), egim=-12, t=1.)
    q = (el_[0] - 38, el_[1] + 4); cizgi(d, [el_, q], 9, (190, 190, 198)); d.ellipse([q[0] - 20, q[1] - 11, q[0] + 12, q[1] + 13], fill=(206, 208, 214), outline=INK, width=4)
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
