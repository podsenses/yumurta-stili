# Korkmak arka planı (1080x1920, 24 fps): kağıt + yer çizgisi + altyazı. Ressam klasik render.py'nin genel hâli.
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
# ---------------- Korkmak: sahneler ----------------
# Arabanın içi önden görünür: baba sağda (direksiyon), oğlu solda. Giriş hızlı ve sert kesmeli, araba durana kadar kademeli yavaşlar.
NIGHT = (30, 38, 66); GOLD = (250, 214, 120); CREAM = (250, 246, 236); TEN = (246, 238, 224); SAC = (60, 42, 36); BEYAZ = (248, 248, 246); MONTK = (176, 116, 30)
EKRAN = (190, 214, 255); GOMLEK = (78, 128, 178); KIZIL = (206, 88, 74); GRI = (176, 172, 166); LACI = (44, 60, 98); YESIL = (104, 146, 104)
B_ = dict(elbise=GOMLEK, kisa=True, sac='kisa', biyik=True); O_ = dict(elbise=YESIL, kisa=True, sac='cocuk')
SC = [('yol', 0), ('araba', T[0] + .55), ('ikili', T[1] - .1), ('sus', T[2] - .08), ('isik', T[3] - .08), ('sus2', T[4] - .08), ('cam', T[5] - .1), ('kontrol', T[6] - .1), ('bagir', T[7] - .12), ('kafayla', T[8] - .12),
      ('bina', T[9] - .15), ('mutfakta', T[10] - .2), ('okul', T[11] - .25), ('kapi', T[12] - .2), ('bakiyor', T[13] - .2), ('eller', T[14] - .2), ('soru', T[15] - .3), ('yokcanim', T[16] - .2), ('bekler', T[17] - .2),
      ('cekiyor', T[18] - .3), ('korkuyorum', T[19] - .2), ('guluyor', T[20] - .3), ('kork', T[21] - .2), ('donup', T[22] - .4), ('demiyor', T[23] - .2), ('el', T[24] - .25)]
def olaylar():
    O = {'kapak': [T[0] - .22, T[0] - .10], 'dur': T[11] + .75, 'sus': E[16] + .25, 'don': T[19] + .1, 'cek': C[18][1] - .05, 'gazete': E[24] + 2.1}
    O['kapanis'] = O['gazete'] + 4.3; O['sahne'] = {n: s for n, s in SC}; return O
OLAY = olaylar(); GIRIS = T[7]
def gerilim(t): return 1 - seg(t, T[0], OLAY['dur'])
def yol_x(t):
    """arabanın aldığı yol: hız düzgün azalır, okulun önünde sıfırlanır"""
    S = OLAY['dur']; u = min(t, S); return 1500 * (u - u * u / (2 * S))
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

# ---------- arabanın içi ----------
def binalar(d, x, y0, y1, gok=(206, 220, 226)):
    d.rectangle([0, y0, W, y1], fill=gok); r = np.random.default_rng(12)
    for k in range(14):
        w = int(r.uniform(150, 240)); h = r.uniform(.45, .95) * (y1 - y0); c = [(214, 178, 146), (196, 160, 140), (180, 178, 170), (222, 200, 160)][k % 4]; bx = (k * 235 - x) % (14 * 235) - 260; d.rectangle([bx, y1 - h, bx + w, y1], fill=c, outline=INK, width=5)
        for j in range(5):
            for i in range(2): wy = y1 - h + 34 + 92 * j; d.rectangle([bx + 28 + i * 74, wy, bx + 62 + i * 74, wy + 46], fill=(150, 172, 190), outline=INK, width=3) if wy < y1 - 50 else None
def bust(d, x, y, s, renk, bak=(0, 0), agiz=0., kas=0., ter=None, sac='kisa', biyik=False, kafa=(0, 0), t=0., yumuk=False):
    """önden yarım gövde; (x,y) omuz hizası; bak: göz bebeği yönü; kas +endişe −kızgın; agiz: −1 üzgün 0 düz 1 gülüş 2 açık"""
    n = 2.2 * s * math.sin(t * 1.9); w = int(9 * s); d.polygon([(x - 62 * s, y - 14 * s + n), (x + 62 * s, y - 14 * s + n), (x + 128 * s, y + 34 * s + n), (x + 140 * s, y + 420 * s), (x - 140 * s, y + 420 * s), (x - 128 * s, y + 34 * s + n)], fill=renk, outline=INK, width=w)
    d.rectangle([x - 26 * s, y - 60 * s, x + 26 * s, y + 6 * s + n], fill=TEN, outline=INK, width=w); d.polygon([(x - 46 * s, y - 14 * s + n), (x, y + 44 * s + n), (x + 46 * s, y - 14 * s + n)], fill=tint(renk, .8), outline=INK, width=int(6 * s))
    bx, by, r = x + kafa[0] * s, y - 142 * s + kafa[1] * s + n * .5, 100 * s
    for q in (-1, 1): d.ellipse([bx + q * r - 20 * s, by - 16 * s, bx + q * r + 20 * s, by + 30 * s], fill=TEN, outline=INK, width=w)
    d.ellipse([bx - r, by - r, bx + r, by + r], fill=TEN, outline=INK, width=int(11 * s)); d.pieslice([bx - r - 3, by - r - 6 * s, bx + r + 3, by + r * .75], 184, 356, fill=SAC); d.ellipse([bx - r * .87, by - r * .52, bx + r * .87, by + r * .6], fill=TEN)
    if sac == 'cocuk': [d.polygon([(bx + a * s - 20 * s, by - r * .86), (bx + a * 1.25 * s, by - r * 1.32), (bx + a * s + 20 * s, by - r * .86)], fill=SAC) for a in (-54, -20, 16, 50)]
    ex, ey = bx + bak[0] * 26 * s, by + 8 * s + bak[1] * 16 * s
    for q in (-1, 1):
        X = ex + q * 37 * s
        if yumuk or (t * .29 + s) % 1 < .022: d.arc([X - 16 * s, ey - 10 * s, X + 16 * s, ey + 14 * s], 190, 350, fill=INK, width=int(8 * s))
        else: d.ellipse([X - 10 * s, ey - 13 * s, X + 10 * s, ey + 13 * s], fill=INK)
        if kas: d.line([(X - q * 22 * s, ey - 36 * s - 12 * kas * s), (X + q * 24 * s, ey - 36 * s + 12 * kas * s)], fill=INK, width=int(9 * s))
    mx, my = bx + bak[0] * 20 * s, by + 56 * s + bak[1] * 8 * s; k = int(max(4, 8 * s))
    if biyik: d.pieslice([mx - 46 * s, my - 34 * s, mx + 2 * s, my + 14 * s], 180, 360, fill=SAC); d.pieslice([mx - 2 * s, my - 34 * s, mx + 46 * s, my + 14 * s], 180, 360, fill=SAC); my += 9 * s
    if agiz > 1.5: d.ellipse([mx - 24 * s, my - 10 * s, mx + 24 * s, my + (8 + 20 * (agiz - 1)) * s], fill=(120, 40, 40), outline=INK, width=k)
    elif agiz > 1: d.pieslice([mx - 40 * s, my - 34 * s, mx + 40 * s, my + 34 * s], 0, 180, fill=(120, 40, 40), outline=INK, width=k)
    elif agiz > .1: d.arc([mx - 34 * s, my - 30 * s, mx + 34 * s, my + 18 * s], 25, 155, fill=INK, width=k)
    elif agiz < -.1: d.arc([mx - 28 * s, my, mx + 28 * s, my + 36 * s], 205, 335, fill=INK, width=k)
    else: d.line([(mx - 22 * s, my + 6 * s), (mx + 22 * s, my + 6 * s)], fill=INK, width=k)
    if ter is not None:
        for q, f in ((1, 0.), (-1, .5)): v = (ter + f) % 1; X, Y = bx + q * 78 * s, by - 40 * s + 92 * s * v; d.polygon([(X, Y - 22 * s), (X + 12 * s, Y + 4 * s), (X - 12 * s, Y + 4 * s)], fill=(140, 190, 226)); d.ellipse([X - 13 * s, Y - 8 * s, X + 13 * s, Y + 16 * s], fill=(140, 190, 226), outline=INK, width=int(4 * s))
    return bx, by
def kol(d, om, el, L, renk, yon, w=58):
    e, h = eklem(om, el, L, yon); cizgi(d, [om, e, h], w); cizgi(d, [om, e, h], w - 18, renk)
def yumruk(d, x, y, s=1.):
    d.ellipse([x - 44 * s, y - 38 * s, x + 44 * s, y + 38 * s], fill=TEN, outline=INK, width=int(9 * s)); [d.line([(x + q * s, y - 34 * s), (x + q * s, y - 6 * s)], fill=INK, width=int(6 * s)) for q in (-20, 0, 20)]
DX, DY = 752, 1090          # direksiyon göbeği
def direksiyon(d, x=DX, y=DY, r=176, w=36):
    d.ellipse([x - r - w / 2, y - r * .82 - w / 2, x + r + w / 2, y + r * .82 + w / 2], outline=INK, width=w); d.ellipse([x - r - w / 2 + 8, y - r * .82 - w / 2 + 8, x + r + w / 2 - 8, y + r * .82 + w / 2 - 8], outline=(92, 80, 74), width=w - 16)
    for a in (0, math.pi, math.pi / 2): cizgi(d, [(x, y), (x + r * .95 * math.cos(a), y + r * .78 * math.sin(a))], 32); cizgi(d, [(x, y), (x + r * .95 * math.cos(a), y + r * .78 * math.sin(a))], 17, (92, 80, 74))
    d.ellipse([x - 54, y - 44, x + 54, y + 44], fill=(92, 80, 74), outline=INK, width=9)
def kabin(img, t, b={}, o={}, tut=True, kapi=0., git=True, elB=None):
    d = ImageDraw.Draw(img); g = gerilim(t); X = yol_x(t) if git else yol_x(T[3]); z = 7 * g * math.sin(t * 13) * git; tr = (3.2 + 2 * g) * math.sin(t * 47) if tut else 0; z += 0
    binalar(d, X, 150, 1000)
    if kapi: d.rectangle([0, 150, 150, 1390], fill=(226, 236, 236)); d.polygon([(0, 420), (96, 480), (96, 1240), (0, 1390)], fill=(176, 66, 56), outline=INK, width=9); d.rectangle([0, 520, 70, 780], fill=(196, 214, 222), outline=INK, width=6)
    k = (58, 60, 74); d.rectangle([0, 150, W, 236 + z * .4], fill=k); d.line([(0, 236 + z * .4), (W, 236 + z * .4)], fill=INK, width=8)
    d.rectangle([488, 236, 592, 296], fill=(40, 42, 54), outline=INK, width=6)          # dikiz aynası
    if not kapi: d.polygon([(0, 150), (96, 150), (40, 1390), (0, 1390)], fill=k, outline=INK, width=8)
    d.polygon([(W, 150), (W - 96, 150), (W - 40, 1390), (W, 1390)], fill=k, outline=INK, width=8)
    d.rectangle([110 if not kapi else 150, 900, 970, 1390], fill=(104, 96, 98), outline=INK, width=8)
    for x in (318, DX): d.rounded_rectangle([x - 142, (640 if x < 500 else 580) + z, x + 142, (800 if x < 500 else 760) + z], 46, fill=(128, 116, 112), outline=INK, width=8); d.rounded_rectangle([x - 172, 680 + z, x + 172, 1390], 60, fill=(128, 116, 112), outline=INK, width=8)
    bust(d, **{**dict(x=318, y=880 + z, s=1.0, renk=YESIL, sac='cocuk', t=t + 1.3), **o}); B = {**dict(x=DX, y=850 + z, s=1.12, renk=GOMLEK, biyik=True, t=t, kas=1., ter=t * .55), **b}; bust(d, **B)
    d.rounded_rectangle([-40, 1190, W + 40, 1480], 50, fill=(70, 72, 88), outline=INK, width=9); d.rounded_rectangle([120, 1250, 420, 1360], 20, fill=(56, 58, 72), outline=INK, width=6)
    direksiyon(d); ey = 1006
    for q in (-1, 1):
        h = (DX + q * 138 + tr, ey + tr * .6) if tut else (DX + q * 120, 1230)
        if q < 0 and elB: h = elB
        kol(d, (B['x'] + q * 128, B['y'] + 66), h, 116, GOMLEK, -q); yumruk(d, h[0], h[1], .95)
    return d
def konus(t, a, b): return 2.2 if a < t < b and (t * 6) % 2 < 1.1 else .0
def scene_yol(t, d, img):
    kutu(d, (206, 220, 226)); binalar(d, yol_x(t) * 1.3, 150, 960); d.rectangle([0, 960, W, 1390], fill=(120, 118, 122)); d.line([(0, 960), (W, 960)], fill=INK, width=7)
    for i in range(9): x = (i * 260 - yol_x(t) * 2.1) % 2340 - 260; d.rectangle([x, 1290, x + 150, 1314], fill=CREAM)
    for i in range(6): y = 700 + 90 * i; x = (i * 377 - t * 2600) % 1500 - 200; d.line([(x, y), (x + 190, y)], fill=CREAM, width=7)
    araba_yan(d, 540, 1230 + 5 * math.sin(t * 30), 1.5, t * 9)
def araba_yan(d, x, y, s, aci=0., renk=(176, 66, 56), bas=True):
    """sağa giden arabanın yandan görünüşü; (x,y) tekerlek altı"""
    q = lambda a, b: (x + a * s, y + b * s); d.polygon([q(-150, -128), q(-96, -222), q(76, -222), q(146, -128)], fill=renk, outline=INK, width=int(7 * s)); d.polygon([q(-124, -132), q(-84, -204), q(-14, -204), q(-14, -132)], fill=(206, 224, 230), outline=INK, width=int(5 * s)); d.polygon([q(4, -132), q(4, -204), q(66, -204), q(118, -132)], fill=(206, 224, 230), outline=INK, width=int(5 * s))
    if bas: X, Y = q(40, -160); r = 25 * s; d.ellipse([X - r, Y - r, X + r, Y + r], fill=TEN, outline=INK, width=int(5 * s)); d.pieslice([X - r, Y - r, X + r, Y + r * .6], 180, 360, fill=SAC); d.ellipse([X + 8 * s, Y - 3 * s, X + 14 * s, Y + 5 * s], fill=INK)
    a, b = q(-250, -132), q(250, -28); d.rounded_rectangle([a[0], a[1], b[0], b[1]], int(30 * s), fill=renk, outline=INK, width=int(7 * s)); d.line([q(-5, -128), q(-5, -34)], fill=INK, width=int(4 * s)); a, b = q(226, -104), q(252, -78); d.ellipse([a[0], a[1], b[0], b[1]], fill=GOLD, outline=INK, width=int(4 * s)); cizgi(d, [q(14, -100), q(44, -100)], 7 * s)
    for w in (-150, 150):
        X, Y = q(w, -42); r = 46 * s; d.ellipse([X - r, Y - r, X + r, Y + r], fill=(50, 50, 58), outline=INK, width=int(6 * s)); d.ellipse([X - r * .5, Y - r * .5, X + r * .5, Y + r * .5], fill=GRI, outline=INK, width=int(4 * s)); [d.line([(X, Y), (X + r * .48 * math.cos(aci + k * 2.094), Y + r * .48 * math.sin(aci + k * 2.094))], fill=INK, width=int(5 * s)) for k in range(3)]
def scene_araba(t, d, img): kabin(img, t, b=dict(bak=(0, 0)), o=dict(bak=(-.8, 0)))
def scene_ikili(t, d, img): kabin(img, t, b=dict(bak=(.1, -.2)), o=dict(bak=(-.8, .3))); yakin(img, 640, 800, 1.18 + .1 * seg(t, T[1], E[1]))
def scene_sus(t, d, img): kabin(img, t, b=dict(bak=(-.8, 0), agiz=konus(t, T[2], E[2])), o=dict(bak=(-.8, 0))); yakin(img, 700, 760, 1.6); balon(img, 60, 190, 860, 370, CREAM, ['Heyecanlanma.'], gec(t, T[2], .15), size=124)
def scene_isik(t, d, img):
    kutu(d, (206, 220, 226)); binalar(d, yol_x(T[3]), 150, 1390); glow(img, (540, 470), 420, (255, 90, 70), .75 + .2 * math.sin(t * 8)); d = ImageDraw.Draw(img); d.rectangle([515, 1090, 565, 1390], fill=(70, 72, 84), outline=INK, width=8); d.rounded_rectangle([385, 290, 695, 1110], 60, fill=(50, 52, 64), outline=INK, width=12)
    for y, c in ((430, (236, 66, 50)), (700, (96, 84, 50)), (970, (52, 88, 62))): d.ellipse([430, y - 108, 650, y + 108], fill=c, outline=INK, width=10)
    n = max(1, 9 - int(max(0, t - T[3]) * 2.6)); yaz(d, (540, 424), str(n), 190, col=CREAM); yakin(img, 540, 640, 1 + .12 * seg(t, T[3] - .1, E[3] + .3))
def scene_sus2(t, d, img): kabin(img, t, git=False, b=dict(bak=(-.8, 0), agiz=konus(t, T[4], E[4])), o=dict(bak=(-.9, .2), kas=.5)); yakin(img, 720, 780, 1.85); balon(img, 60, 180, 940, 400, CREAM, ['Heyecanlanacak', 'bir şey yok.'], gec(t, T[4], .15), size=112)
def scene_cam(t, d, img): kabin(img, t, o=dict(bak=(-1, 0), kafa=(-14, 0), agiz=-.5)); yakin(img, 300, 760, 1.75)
def scene_kontrol(t, d, img):
    kutu(d, (196, 150, 108)); d.rounded_rectangle([130, 210, 950, 1330], 34, fill=CREAM, outline=INK, width=11); d.rounded_rectangle([400, 176, 680, 256], 20, fill=GRI, outline=INK, width=8); iki = t > C[6][2] - .05
    for i, (s, a) in enumerate((('Kalem', C[6][0]), ('Kimlik', C[6][1]))):
        y = 560 + 420 * i; yaz(d, (400, y), s, 190, a=1); d.line([(200, y + 130), (880, y + 130)], fill=(196, 212, 230), width=5)
        for j, b in enumerate((a + .15, C[6][2] + .1 + .22 * i)):
            f = seg(t, b, b + .16)
            if f > 0: x0 = 660 + 120 * j; Pen(d, 3).line([(x0, y), (x0 + 38, y + 46), (x0 + 112, y - 70)], 22, KIZIL if j else YESIL, jit=0, frac=f)
    if not iki: el = (780, 700 + 380 * ease(seg(t, C[6][1] - .2, C[6][1] + .1))); kalem(Pen(d, 5), *el, .95)
def oda(img, gece=(78, 66, 84)):
    d = ImageDraw.Draw(img); kutu(d, gece); d.rectangle([0, 1250, W, 1390], fill=(96, 70, 62)); d.line([(0, 1250), (W, 1250)], fill=INK, width=7); d.rectangle([90, 260, 350, 640], fill=NIGHT, outline=INK, width=9); d.line([(220, 260), (220, 640)], fill=INK, width=6)
    glow(img, (330, 900), 330, (255, 226, 150), .7); d = ImageDraw.Draw(img); fig(d, 330, 1290, 1.15, yon=-1, t=1, otur=True, elA=(200, 1040), elB=(235, 1040), egim=-24, kafa=(-10, 20), goz='asagi', agiz=-1, **O_); d.rectangle([60, 1050, 290, 1078], fill=(150, 104, 74), outline=INK, width=7); d.rectangle([80, 1078, 100, 1290], fill=(150, 104, 74), outline=INK, width=5); [d.rectangle([90, 1050 - 26 * (i + 1), 190 - 8 * i, 1050 - 26 * i], fill=c, outline=INK, width=4) for i, c in enumerate((KIZIL, GOMLEK, GOLD))]
    return d
def scene_bagir(t, d, img):
    d = oda(img); d.rectangle([590, 300, 1010, 1290], fill=(236, 206, 150), outline=INK, width=11); u = ease(seg(t, T[7] - .1, T[7] + .35)); fig(d, 800, 1290, lerp(1.6, 1.85, u), yon=-1, t=t, elA=(lerp(700, 520, u), lerp(1010, 850, u) + 7 * math.sin(t * 21)), elB=(960, 1000), egim=-20, goz='nokta', agiz=1.5 if (t * 7) % 2 < 1.2 else .2, **B_)
def scene_kafayla(t, d, img): scene_bagir(t, d, img); balon(img, 40, 176, 690, 390, (252, 226, 214), ['Bu kafayla nereye', 'gireceksin sen?'], gec(t, T[8], .15), size=98)
# ---------- gece üç ----------
def scene_bina(t, d, img):
    kutu(d, NIGHT); r = np.random.default_rng(3); [d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(200, 206, 226)) for x, y in zip(r.uniform(20, 1060, 26), r.uniform(170, 520, 26))]; d.ellipse([820, 220, 940, 340], fill=(236, 230, 200)); d.rectangle([220, 420, 800, 1390], fill=(64, 68, 100), outline=INK, width=11)
    a = gec(t, C[9][1] - .15, .3)
    for j in range(5):
        for i in range(3): x, y = 275 + 175 * i, 480 + 180 * j; o = (i, j) == (1, 2); d.rectangle([x, y, x + 120, y + 116], fill=mix(GOLD, a, base=(40, 46, 74)) if o else (40, 46, 74), outline=INK, width=7)
    glow(img, (510, 898), 260, (255, 220, 130), .8 * a); yakin(img, 510, 850, 1 + .35 * ease(seg(t, C[9][1], E[9] + .5))); balon(img, 60, 180, 340, 330, NIGHT, [''], 1); yaz(ImageDraw.Draw(img), (200, 252), '03:00', 124, col=GOLD)
def scene_mutfakta(t, d, img):
    d, p = mutfak(img, .4); sandalye(d, 330, 1); el = (508, 1010); fig(d, 330, 1300, 1.4, yon=1, t=t, otur=True, elA=el, elB=(470, 1016), egim=26, kafa=(8, 18), goz='asagi', agiz=-1, **B_); masa(d, .4)
    d.polygon([(560, 960), (630, 960), (618, 1000), (626, 1036), (564, 1036), (572, 1000)], fill=(170, 70, 40), outline=INK, width=6); d.ellipse([540, 1028, 650, 1050], fill=CREAM, outline=INK, width=5); d.rectangle([720, 1000, 880, 1036], fill=CREAM, outline=INK, width=5); yaz(d, (800, 1018), 'DENEME', 38); yakin(img, 500, 850, 1.12 + .22 * ease(seg(t, T[10], E[10] + 1.6)))
# ---------- okulun önü ----------
def okul(d, y=1000):
    kutu(d, (190, 220, 232)); d.rectangle([90, 330, 990, y], fill=(228, 190, 130), outline=INK, width=10); d.polygon([(60, 330), (1020, 330), (960, 262), (120, 262)], fill=(168, 84, 66), outline=INK, width=9)
    for j in range(2):
        for i in range(5):
            if not (j and i == 2): X, Y = 136 + 174 * i, 480 + 236 * j; d.rectangle([X, Y, X + 112, Y + 140], fill=(176, 204, 218), outline=INK, width=7); d.line([(X + 56, Y), (X + 56, Y + 140)], fill=INK, width=5)
    d.rectangle([452, 716, 628, y], fill=(122, 78, 56), outline=INK, width=9); d.line([(540, 716), (540, y)], fill=INK, width=6); d.rectangle([400, 356, 680, 448], fill=CREAM, outline=INK, width=7); yaz(d, (540, 400), 'LİSE', 92)
    d.rectangle([0, y, W, 1390], fill=(196, 188, 176)); d.line([(0, y), (W, y)], fill=INK, width=7)
def scene_okul(t, d, img):
    okul(d); [fig(d, x, 1060, .62, yon=1 if x < 540 else -1, t=t + x, elbise=c, kisa=True, sac=s) for x, c, s in ((330, KIZIL, 'topuz'), (690, LACI, 'cocuk'), (780, GOLD, 'kisa'))]; d.rectangle([0, 1130, W, 1390], fill=(120, 118, 122)); d.line([(0, 1130), (W, 1130)], fill=INK, width=7)
    a = OLAY['sahne']['okul']; u = 1 - (1 - seg(t, a - .1, OLAY['dur'])) ** 2; araba_yan(d, lerp(-300, 520, u), 1340, 1.3, 11 * u)
def scene_kapi(t, d, img): u = ease(seg(t, T[12], C[12][0] + .5)); kabin(img, t, kapi=u > .3, b=dict(bak=(0, 0)), o=dict(bak=(-.9 if t < C[12][1] else 0, 0), kafa=(-14 if t < C[12][1] else 0, 0))); yakin(img, 400, 800, 1.12)
def scene_bakiyor(t, d, img): kabin(img, t, kapi=1, o=dict(bak=(1, .9), kafa=(12, 6)), b=dict(bak=(0, 0))); yakin(img, lerp(330, 620, ease(seg(t, C[13][1] - .3, E[13] + .3))), lerp(800, 960, seg(t, C[13][1], E[13])), 1.5)
def scene_eller(t, d, img, ac=0., in_=0.):
    kutu(d, (82, 84, 102)); d.rectangle([0, 150, W, 560], fill=(206, 220, 226)); d.rectangle([0, 540, W, 1390], fill=(70, 72, 88)); d.line([(0, 545), (W, 545)], fill=INK, width=9)
    for x in (270, 810): d.ellipse([x - 120, 600, x + 120, 840], fill=(40, 42, 54), outline=INK, width=9); d.line([(x, 720), (x - 74, 780)], fill=KIZIL, width=9)
    x, y, r = 540, 1180, 440; tr = (1 - ac) * 4 * math.sin(t * 47)
    for w_, c in ((104, INK), (80, (92, 80, 74))): d.ellipse([x - r - w_ / 2, y - r - w_ / 2, x + r + w_ / 2, y + r + w_ / 2], outline=c, width=w_) if c == INK else d.ellipse([x - r - w_ / 2, y - r - w_ / 2, x + r + w_ / 2, y + r + w_ / 2], outline=c, width=w_)
    d.rounded_rectangle([330, 1090, 750, 1300], 60, fill=(92, 80, 74), outline=INK, width=11)
    for q in (-1, 1):
        hx, hy = x + q * 372 + tr + q * 30 * in_, 960 + tr + 560 * in_; cizgi(d, [(hx + q * 30, hy + 30), (hx + q * 150, hy + 520)], 190); cizgi(d, [(hx + q * 30, hy + 30), (hx + q * 150, hy + 520)], 166, GOMLEK)
        d.ellipse([hx - 128, hy - 118, hx + 128, hy + 118], fill=TEN, outline=INK, width=12)
        for k in range(4): fy = hy - 84 + 54 * k; L = lerp(128, 176, ac); d.rounded_rectangle([min(hx - q * L, hx - q * 6), fy - 25, max(hx - q * L, hx - q * 6), fy + 25], 24, fill=TEN if ac > .2 else (250, 246, 240), outline=INK, width=9)
def eller_iyi(t): return ease(seg(t, OLAY['cek'], OLAY['cek'] + .45)), ease(seg(t, OLAY['cek'] + .4, OLAY['cek'] + 1.3))
def scene_soru(t, d, img): kabin(img, t, kapi=1, o=dict(bak=(1, 0), kafa=(12, 0), agiz=konus(t, T[15], E[15]), kas=.5), b=dict(bak=(0, 0))); yakin(img, 480, 800, 1.12); balon(img, 60, 176, 760, 396, CREAM, ['Baba, sen', 'korkuyor musun?'], gec(t, T[15], .3), size=110)
def scene_yokcanim(t, d, img): kabin(img, t, kapi=1, o=dict(bak=(1, 0), kafa=(12, 0)), b=dict(bak=(.7, -.3), agiz=konus(t, T[16], C[16][1]) or konus(t, C[16][2], E[16]) or .5, kas=1.2)); yakin(img, 660, 800, 1.25); balon(img, 90, 176, 700, 396, CREAM, ['Yok canım.', 'Ne korkması?'], gec(t, T[16], .3), size=110)
def scene_bekler(t, d, img): kabin(img, t, kapi=1, o=dict(bak=(1, 0), kafa=(12, 0)), b=dict(bak=(0, .2))); yakin(img, lerp(340, 400, ease(seg(t, T[17], T[18]))), 790, 1.7)
def scene_cekiyor(t, d, img): a, i = eller_iyi(t); scene_eller(t, d, img, a, i)
def scene_korkuyorum(t, d, img): kabin(img, t, kapi=1, tut=False, o=dict(bak=(1, 0), kafa=(12, 0)), b=dict(bak=(-.8, .3), kafa=(-8, 6), kas=1., ter=None, agiz=konus(t, T[19], C[19][1]) or -.5)); yakin(img, 700, 800, 1.5); balon(img, 130, 186, 760, 366, CREAM, ['Korkuyorum.'], gec(t, T[19], .3), size=124)
def scene_guluyor(t, d, img): h = 9 * abs(math.sin(t * 8)) * (t < E[20] + .4) * (t > T[20]); kabin(img, t, kapi=1, tut=False, o=dict(bak=(.8, 0), kafa=(8, -h), agiz=1.3, yumuk=t > C[20][1]), b=dict(bak=(-.9, 0), ter=None, kas=.5, agiz=.4)); yakin(img, 380, 800, 1.45)
def scene_kork(t, d, img):
    s = konus(t, T[21], C[21][0] + .4) or konus(t, C[21][1], E[21]); kabin(img, t, kapi=1, tut=False, o=dict(bak=(.9, 0), kafa=(8, 0), agiz=s or .8), b=dict(bak=(-.9, 0), ter=None, agiz=.6, kas=.4)); yakin(img, 520, 830, 1.08)
    balon(img, 60, 170, 800, 390, CREAM, ['Tamam.', 'Sen burada kork.'], gec(t, T[21], .3) * (1 - gec(t, C[21][2] - .32, .15)), size=112); balon(img, 60, 180, 800, 380, CREAM, ['Ben girip çıkayım.'], gec(t, C[21][2] - .05, .2), size=112)
def pencere(img, t, son={}, x=560, s=1.0):
    """arabanın içinden okula bakış"""
    d = ImageDraw.Draw(img); okul(d); fig(d, x, 1120, s, t=t, elbise=YESIL, kisa=True, **{**dict(yon=-1, sac='cocuk', agiz=.6), **son}); return d
def cerceve(d): k = (58, 60, 74); d.rectangle([0, 150, W, 250], fill=k); d.line([(0, 250), (W, 250)], fill=INK, width=9); d.rectangle([0, 150, 70, 1390], fill=k); d.line([(70, 250), (70, 1190)], fill=INK, width=9); d.rectangle([1010, 150, W, 1390], fill=k); d.line([(1010, 250), (1010, 1190)], fill=INK, width=9); d.rectangle([0, 1190, W, 1390], fill=(176, 66, 56)); d.line([(0, 1190), (W, 1190)], fill=INK, width=11); d.rounded_rectangle([420, 1270, 660, 1320], 22, fill=(120, 44, 40), outline=INK, width=7)
def scene_donup(t, d, img):
    u = ease(seg(t, T[22] - .5, C[22][1] - .1)); g = t > C[22][1] - .15; d = pencere(img, t, son=dict(arka=not g, sac='cocuk' if g else 'kisa', goz='nokta', agiz=.4), x=lerp(620, 540, u), s=lerp(1.25, 1.0, u)); cerceve(d); yakin(img, 540, 820, 1 + .35 * ease(seg(t, C[22][1], E[22] + .8)))
def scene_demiyor(t, d, img): kabin(img, t, tut=False, o=dict(x=-900), b=dict(bak=(-.9, 0), ter=None, kas=.7, agiz=.0 if t < E[23] else .4)); yakin(img, 740, 790, lerp(1.35, 1.55, seg(t, T[23], E[23] + .8)))
def scene_el(t, d, img):
    v = gec(t, T[24] + .7, .4); d = pencere(img, t, son=dict(agiz=1., elA=(230 - 128 + 16 * math.sin(t * 9), 1120 - 400 + 90 * (1 - v)) if v > 0 else None, kasA=-1), x=230); cerceve(d); u = ease(seg(t, T[24] - .1, T[24] + .45)); x = 860          # babanın arkadan görünüşü ve kalkan eli
    d.polygon([(620, 1390), (690, 1080), (1040, 1080), (1080, 1180), (1080, 1390)], fill=GOMLEK, outline=INK, width=12); d.ellipse([x - 150, 770, x + 150, 1070], fill=SAC, outline=INK, width=13); [d.ellipse([x + q * 150 - 26, 900, x + q * 150 + 26, 970], fill=TEN, outline=INK, width=9) for q in (-1, 1)]
    a = .32 * math.sin((t - T[24]) * 8.5) * u; px, py = 640, lerp(1500, 1120, u); hx, hy = px - 60 + 330 * math.sin(a - .12), py - 330 * math.cos(a - .12); cizgi(d, [(740, 1330), (px, py + 110), (hx, hy)], 104); cizgi(d, [(740, 1330), (px, py + 110), (lerp(px, hx, .55), lerp(py + 110, hy, .55))], 80, GOMLEK); cizgi(d, [(lerp(px, hx, .62), lerp(py + 110, hy, .62)), (hx, hy)], 80, TEN)
    for k in range(5): b = a + (-.62, -.3, -.04, .22, .85)[k]; L = (118, 138, 144, 128, 104)[k]; tip = (hx + L * math.sin(b), hy - L * math.cos(b)); cizgi(d, [(hx, hy), tip], 44); 
    d.ellipse([hx - 68, hy - 66, hx + 68, hy + 66], fill=TEN, outline=INK, width=11)
    for k in range(5): b = a + (-.62, -.3, -.04, .22, .85)[k]; L = (118, 138, 144, 128, 104)[k]; tip = (hx + L * math.sin(b), hy - L * math.cos(b)); cizgi(d, [(hx, hy), tip], 24, TEN)
# ---------- gazete ----------
# Son sözden sonra açılan gazete izleyeni açıklamaya yönlendirir; ardından takip daveti ve yorum sorusu gelir (seslendirme yok).
_GAZETE = []
def gazete_img():
    if _GAZETE: return _GAZETE[0]
    w, h = 900, 1090; g = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(g); K = (247, 241, 226); G = (120, 110, 98)
    d.rectangle([6, 6, w - 6, h - 6], fill=K, outline=INK, width=8)
    fb = lambda s: (lambda f: (f.set_variation_by_axes([900]), f)[1])(ImageFont.truetype(os.path.join(HERE, 'fonts/Nunito.ttf'), s))
    d.text((w / 2, 88), 'KAFKA ÇAYEVİ GAZETESİ', font=fb(64), fill=INK, anchor='mm'); [d.line([(40, y), (w - 40, y)], fill=INK, width=k) for y, k in ((142, 7), (154, 3), (206, 3))]
    yaz(d, (50, 181), 'Pazar baskısı', 40, col=G, anchor='lm'); yaz(d, (w - 50, 181), '1985 · Amerika', 40, col=G, anchor='rm')
    for i, s_ in enumerate(MANSET): d.text((w / 2, 268 + 74 * i), s_, font=fb(56), fill=(178, 62, 52) if i == len(MANSET) - 1 else INK, anchor='mm')
    # cam: solda dolu zemin, sağda boşluk; bebek kenarda, annesi karşıda
    x0, y0, x1, y1 = 60, 480, w - 60, 860; d.rectangle([x0, y0, x1, y1], fill=(222, 212, 190)); q = 38
    for j in range(3):
        for i in range(11): d.rectangle([x0 + i * q, 740 + j * q, x0 + i * q + q, 740 + j * q + q], fill=KIZIL if (i + j) % 2 else K) if x0 + i * q + q <= 480 else None
    for i in range(16): d.rectangle([480 + i * 22, 838, 480 + i * 22 + 22, 860], fill=KIZIL if i % 2 else K)
    d.rectangle([x0, 728, x1, 742], fill=(176, 208, 222), outline=INK, width=4); d.line([(478, 742), (478, 860)], fill=INK, width=6)
    d.ellipse([200, 612, 370, 706], fill=GOLD, outline=INK, width=7); cizgi(d, [(236, 690), (214, 724), (180, 724)], 14); cizgi(d, [(340, 684), (356, 724), (384, 724)], 14); d.ellipse([336, 548, 448, 660], fill=TEN, outline=INK, width=7); d.arc([372, 520, 412, 566], 90, 300, fill=INK, width=7); [d.ellipse([X - 6, 594, X + 6, 610], fill=INK) for X in (398, 428)]; d.line([(404, 630), (424, 630)], fill=INK, width=5)
    lay = Image.new('RGBA', (w, h), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay); ld.rounded_rectangle([628, 516, 812, 740], 70, fill=SAC); bust(ld, 720, 690, .8, KIZIL, bak=(-.8, .3), agiz=1.9, kas=1.5, t=.5); m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rectangle([x0, y0, x1, 727], fill=255); g.paste(lay, (0, 0), Image.fromarray(np.minimum(np.asarray(m), np.asarray(lay.getchannel('A'))))); d = ImageDraw.Draw(g); d.rectangle([x0, y0, x1, y1], outline=INK, width=6)
    d.rounded_rectangle([44, 894, w - 44, 1050], 30, fill=GOLD, outline=INK, width=7); yaz(d, (w / 2 - 40, 972), 'Haberin devamı açıklamada', 72)
    _GAZETE.append(g); return g
MANSET = ['ON YEDİ BEBEK', 'ANNESİNİN YÜZÜNE BAKTI.', 'HİÇBİRİ GEÇMEDİ.']
def gazete(img, t):
    a = OLAY['gazete']; u = seg(t, a, a + .5)
    if u <= 0: return
    img.alpha_composite(Image.new('RGBA', (W, H), (24, 26, 50, int(150 * ease(u))))); g = gazete_img(); v = 1 - (1 - u) ** 3; z = max(.05, v * (1 + .10 * math.sin(math.pi * u))); c = g.rotate(-3 + 26 * (1 - v), Image.BICUBIC, expand=True); c = c.resize((max(2, int(c.width * z)), max(2, int(c.height * z))), Image.BICUBIC if z < 1 else Image.BILINEAR); img.alpha_composite(c, (int(max(0, 540 - c.width / 2)), int(max(0, 800 - c.height / 2)))) if c.width <= W else img.paste(c.crop(((c.width - W) // 2, 0, (c.width + W) // 2, c.height)), (0, int(800 - c.height / 2)), c.crop(((c.width - W) // 2, 0, (c.width + W) // 2, c.height)))
    if u >= 1: d = ImageDraw.Draw(img); y = 1175 + 16 * math.sin((t - a) * 6); cizgi(d, [(880, y - 50), (880, y + 46)], 15); cizgi(d, [(846, y + 12), (880, y + 50), (914, y + 12)], 15)

# ---------- kapanış: takip daveti + yorum sorusu ----------
DAVET, SORU = ["Her akşam 20:00'de", 'yeni bir hikâye'], ['Sizin evde sınavdan', 'en çok kim korkuyor?']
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
KAPAK_YAZI, KAPAK_ALT = 'KORKMAK', 'Kafka Çay Evi Notları'
KANCA = ['Senin de', 'korktuğun', 'bir şey var.']
KAPAK_SON = T[0] - .22
_KAPAK = {}
def kapak_img(tit=0):
    if tit in _KAPAK: return _KAPAK[tit]
    img = Image.new('RGBA', (W, H), (26, 32, 54, 255)); ic = Image.new('RGBA', (W, H), (26, 32, 54, 255)); kabin(ic, .55, git=False, b=dict(bak=(0, 0), kas=1.5, agiz=-.6, ter=.35, x=DX + 3 * tit), o=dict(bak=(1, .1), kafa=(12, 0)))
    img.paste(ic.crop((40, 400, 1040, 1300)).resize((956, 860), Image.LANCZOS), (54, 590)); sis = Image.new('L', (1, 130)); sis.putdata([255 - int(255 * i / 130) for i in range(130)]); img.paste((26, 32, 54, 255), (0, 590), sis.resize((W, 130)))
    d = ImageDraw.Draw(img); d.rectangle([0, 1420, W, H], fill=(26, 32, 54)); d.rectangle([0, 0, 52, H], fill=(18, 22, 40)); d.line([(54, 0), (54, H)], fill=(60, 74, 108), width=4)
    for i, s in enumerate(KANCA): w = d.textlength(s, font=FKK); d.text((532 - w / 2, 216 + i * 122), s, font=FKK, fill=GOLD if i == 1 else CREAM)
    d.rectangle([1010, 0, 1028, H], fill=(181, 72, 60)); d.rectangle([1028, 0, W, H], fill=(26, 32, 54))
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
        img = img.convert('RGBA'); gazete(img, t); img = kapanis(img, t)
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
