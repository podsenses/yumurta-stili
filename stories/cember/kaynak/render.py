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

# ---------------- Çember: sahneler ----------------
# mutfak (g0-4, g29-31) · liste (g5-8, g20-24, g28) · sirakuza (g9-17) · kitap (g18-19) · ayna (g25) · daire (g26-27)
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
# zaman noktaları (karakter katmanı da bunları sahne.json → OLAY ile alır)
def olaylar():
    O = {}
    O['kapak'] = [T[0] - .15, T[0] + .35]
    O['yaz'] = C[1][1]; O['kapi'] = C[3][0]; O['balon'] = T[4]; O['ben'] = C[4][1]
    O['m'] = [T[5], T[6], C[7][0]]; O['hizli'] = [C[8][0] - .2, C[8][1] + .6]; O['cay'] = C[8][2]
    O['penc'] = T[10] - .1; O['kaldir'] = C[10][1]; O['egil'] = C[11][1]; O['ciz'] = [C[11][2], E[11] + .2]; O['duman'] = T[12]
    O['asker'] = T[13]; O['kilic'] = C[13][1]; O['kapat'] = C[14][1]; O['rica'] = T[15]; O['son'] = C[16][1]; O['iz'] = T[17]
    O['kitaplar'] = [T[18], E[18]]; O['acik'] = T[19]; O['sen'] = C[19][2]
    O['bardak'] = T[20]; O['halka'] = C[21][1]; O['bos'] = C[21][2]; O['on2'] = T[22]; O['direk'] = C[22][1]
    O['taksit'] = T[23]; O['yarim'] = C[23][2]; O['sonra'] = T[24]
    O['parmak'] = T[25] + .3; O['ayna'] = C[25][2]; O['don'] = [C[26][1], C[27][1] + .9]; O['vardi'] = C[27][1] + .9
    O['ehliyet'] = C[28][2]; O['anahtar'] = T[29]; O['ac'] = C[29][1] + .5; O['bas'] = T[30]; O['dakika'] = T[31]; O['bitir'] = C[31][1]
    O['sahne'] = {'mutfak1': 0, 'liste1': T[5], 'sirakuza': T[9], 'kitap': T[18], 'liste2': T[20], 'ayna': T[25], 'daire': T[26], 'liste3': T[28], 'mutfak2': T[29]}
    return O
OLAY = olaylar()
YELLOW = (228, 178, 52); SEA = (92, 150, 190); SAND = (232, 212, 168); RED = (196, 60, 48); STONE = (206, 190, 160)
WALL = (228, 218, 198); TEA = (164, 74, 34); FATURA = (250, 247, 238)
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

# ---------- mutfak ----------
KAPI = (800, 470, 1010, FLOOR)
def scene_mutfak(t, d, img):
    O = OLAY; pen = Pen(d, 3); iki = t >= O['sahne']['mutfak2'] - .1
    pen.poly([(0, 150), (1080, 150), (1080, FLOOR), (0, FLOOR)], fill=WALL, outline=None, jit=0)
    for y in (1090, 1170): pen.line([(0, y), (1080, y)], 2, (214, 203, 182), jit=0)
    # pencere: akşam
    pen.poly([(90, 290), (350, 290), (350, 620), (90, 620)], fill=(70, 84, 124), w=8)
    for bx, bh in ((96, 120), (170, 180), (262, 90)):
        d.rectangle([bx, 616 - bh, bx + 74, 616], fill=(48, 58, 90))
        for k in range(3): d.rectangle([bx + 14 + 20 * k, 630 - bh + 18 * (k % 2), bx + 24 + 20 * k, 644 - bh + 18 * (k % 2)], fill=(246, 214, 130))
    pen.circle((300, 345), 20, fill=(246, 236, 206), w=3); pen.line([(220, 290), (220, 620)], 7); pen.line([(70, 624), (370, 624)], 10)
    # saat 7.30
    cx, cy = 640, 330; pen.circle((cx, cy), 66, fill=(250, 246, 236), w=7)
    for k in range(12): u = k * math.pi / 6; pen.line([(cx + 52 * math.sin(u), cy - 52 * math.cos(u)), (cx + 58 * math.sin(u), cy - 58 * math.cos(u))], 4, jit=0)
    dk = 30 + (min(t, 30) / 60 if not iki else 12); ua = 2 * math.pi * dk / 60; uh = 2 * math.pi * (7 + dk / 60) / 12
    pen.line([(cx, cy), (cx + 46 * math.sin(ua), cy - 46 * math.cos(ua))], 5, jit=0); pen.line([(cx, cy), (cx + 30 * math.sin(uh), cy - 30 * math.cos(uh))], 7, jit=0)
    # lamba
    glow(img, (430, 560), 380, (252, 226, 150), .38); d = ImageDraw.Draw(img); pen = Pen(d, 4)
    pen.line([(430, 150), (430, 250)], 5); pen.poly([(380, 310), (410, 250), (450, 250), (480, 310)], fill=(196, 96, 70), w=6)
    # kapı
    x0, y0, x1, y1 = KAPI; ac = ease(seg(t, O['ac'], O['ac'] + 1.2)) if iki else 0
    bek = ease(seg(t, O['kapi'], O['kapi'] + .6)) * (1 - ease(seg(t, O['balon'], O['balon'] + .5))) if not iki else 1
    if ac > 0:
        pen.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill=(250, 222, 150), w=8)
        def adam(ld, p2, l):
            cop(p2, ld, 890, FLOOR - 6, 2.7, col=(92, 80, 76, 255), sac=False)
            for s in (-1, 1): ld.ellipse([890 + 22 * s - 5, FLOOR - 472, 890 + 22 * s + 5, FLOOR - 458], fill=INK)
            ld.arc([868, FLOOR - 462, 912, FLOOR - 432], 20, 160, fill=INK, width=6); ld.arc([820, FLOOR - 538, 960, FLOOR - 398], 200, 340, fill=(74, 68, 64), width=18)
        katman(img, adam, ac, 15); d = ImageDraw.Draw(img); pen = Pen(d, 5)
    w = lerp(x1 - x0, 60, ac); yy = 26 * ac
    pen.poly([(x1 - w, y0 + yy), (x1, y0), (x1, y1), (x1 - w, y1 + yy)], fill=(150, 104, 74), w=8)
    if ac < .5:
        rect(pen, x0 + 40, y0 + 60, x1 - 40, y0 + 330, 4, (112, 74, 52)); rect(pen, x0 + 40, y0 + 410, x1 - 40, y1 - 60, 4, (112, 74, 52))
    don = math.sin(cl_(seg(t, O['anahtar'], O['anahtar'] + 1.1)) * math.pi) if iki else 0
    hx, hy = x1 - w + 26, y0 + 375; ang = don * .8
    pen.circle((hx, hy), 11, fill=YELLOW, w=4); pen.line([(hx, hy), (hx + 46 * math.cos(ang), hy + 46 * math.sin(ang))], 10, (120, 96, 40), jit=0)
    if bek > 0 and ac < .3: glow(img, ((x0 + x1) / 2, y1 - 6), 130, (252, 214, 120), .75 * bek); d = ImageDraw.Draw(img); pen = Pen(d, 6)
    zemin(pen, 0)
    # düşünce: o düzelirse → ben
    if not iki:
        def bal(ld, p2, l):
            dusunce(p2)
            cop(p2, ld, 470, 530, 1.15, sac=False)
            for k in range(3): p2.line([(520 + 14 * k, 330 - 12 * k), (536 + 14 * k, 350 - 12 * k)], 5, RED + (255,))
            q = ease(seg(t, O['ben'], O['ben'] + .5))
            if q > 0:
                c = mix(INK, .3 * q, base=(250, 246, 236)) + (255,); p2.line([(560, 430), (660, 430)], 6, c, frac=q); p2.line([(640, 412), (662, 430), (640, 448)], 6, c)
                cop(p2, ld, 750, 530, 1.15, col=c)
        katman(img, bal, bant(t, O['balon'], T[5]), 21)
def cl_(x): return clamp(x)

# ---------- liste (faturanın arkası, yakın plan) ----------
MAD = ['annesine hayır diyemiyor', 'kardeşine borç vermiş', 'o adamla ortak oldu', 'yine geç geldi', 'çöpü unuttu', 'hep telefonda', 'doğum günüm!', 'söz verdi, tutmadı', 'surat astı', 'faturayı ödemedi', 'beni dinlemiyor']
HAL = (690, 1120, 118)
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
def scene_liste(t, d, img):
    O = OLAY; S = O['sahne']; pen = Pen(d, 7)
    pen.poly([(0, 150), (1080, 150), (1080, 1370), (0, 1370)], fill=(170, 122, 86), outline=None, jit=0)          # masa üstü
    for k in range(7): pen.line([(0, 250 + 170 * k), (1080, 262 + 170 * k)], 3, (152, 106, 74), jit=0)
    pen.poly([(136, 196), (960, 190), (966, 1330), (130, 1336)], fill=(140, 98, 68), outline=None, jit=0)
    pen.poly([(120, 180), (948, 176), (954, 1318), (116, 1322)], fill=FATURA, w=6)
    d.line([(120, 750), (950, 748)], fill=(232, 226, 212), width=4)                                               # kat izi
    ters = Image.new('RGBA', (560, 60), (0, 0, 0, 0)); yaz(ImageDraw.Draw(ters), (280, 30), 'ELEKTRİK FATURASI · 612,40 TL', 40, col=(222, 214, 200)); img.alpha_composite(ters.transpose(Image.FLIP_LEFT_RIGHT), (260, 1250)); d = ImageDraw.Draw(img); pen = Pen(d, 8)
    ilk = t < S['sirakuza'] + .6; uc = None
    for i, s in enumerate(MAD):
        if ilk:
            if i < 3: a, b = O['m'][i], O['m'][i] + 1.3
            else:
                h0, h1 = O['hizli']; u = lambda k: h0 + (h1 - h0) * (k / 8) ** 1.5
                a, b = u(i - 3), u(i - 2) - .03
                if i == 10: b = h1 + .8
            f = seg(t, a, b)
            if t < a: break
        else: f = 1
        y = 250 + 62 * i
        p = yaz_acil(img, d, (170, y), f'{i + 1}. {s}', 54, f, col=INK if ilk or t < O['bardak'] else (90, 82, 76))
        if f < 1 or i == 10 and ilk: uc = p
        elif ilk: uc = (p[0] + 14, p[1])
    hx, hy, hr = HAL
    # ıslak halka
    kalk = ease(seg(t, O['bardak'] + .1, O['bardak'] + 1.5)) if not ilk else 0
    if not ilk:
        v = ease(seg(t, O['halka'] - .4, O['halka'] + .5))
        for rr, w, c in ((hr, 15, (206, 170, 128)), (hr + 7, 4, (178, 128, 84)), (hr - 7, 3, (186, 140, 98))):
            pen.circle((hx, hy), rr, outline=mix(c, .55 + .45 * v, base=FATURA), w=w)
        for (ax, ay, r) in ((hr + 26, 30, 7), (-hr - 20, -46, 5), (60, hr + 24, 6)): d.ellipse([hx + ax - r, hy + ay - r, hx + ax + r, hy + ay + r], fill=(214, 182, 144))
    if not ilk and t < S['ayna'] + .6:
        b = ease(seg(t, O['bos'], O['bos'] + .4)) * (1 - ease(seg(t, O['on2'], O['on2'] + .6)))
        if b > 0: glow(img, (hx, hy), 170, (255, 236, 170), .8 * b); d = ImageDraw.Draw(img); pen = Pen(d, 9)
        f = seg(t, O['on2'] + .1, O['on2'] + .5); 
        if f > 0: uc = yaz_acil(img, d, (170, 250 + 62 * 11), '12.', 54, f)
        # halka → direksiyon
        q = ease(seg(t, O['direk'] - .1, O['direk'] + .8)) * (1 - .75 * ease(seg(t, O['sonra'], O['sonra'] + 1.4)))
        if q > 0:
            don = .35 * math.sin((t - O['direk']) * 1.5); c = mix(BLUE, q, base=FATURA)
            pen.circle((hx, hy), hr, outline=c, w=16); pen.circle((hx, hy), 32, fill=mix((210, 224, 242), q, base=FATURA), outline=c, w=8)
            for u in (math.pi / 2, math.pi * 7 / 6, -math.pi / 6): pen.line([(hx + 34 * math.cos(u + don), hy + 34 * math.sin(u + don)), (hx + (hr - 8) * math.cos(u + don), hy + (hr - 8) * math.sin(u + don))], 14, c, jit=0)
        # kurs makbuzu
        def makbuz(ld, p2, l):
            p2.poly([(160, 1010), (510, 996), (520, 1236), (170, 1250)], fill=(214, 226, 240, 255), w=5)
            yaz(ld, (340, 1042), 'Direksiyon Kursu · 2020', 35, col=BLUE)
            k = ease(seg(t, O['taksit'] + .9, O['taksit'] + 1.3)); yaz(ld, (340, 1106), 'taksit 6/6', 48)
            if k > 0: yaz(ld, (340, 1160), 'ÖDENDİ', 50, col=(60, 130, 80))
            s = ease(seg(t, O['sonra'], O['sonra'] + .5))
            if s > 0: p2.poly([(176, 1130), (506, 1118), (510, 1200), (180, 1212)], fill=(246, 226, 140, 255), w=4); yaz(ld, (344, 1166), 'sonra...', 58, col=INK)
        katman(img, makbuz, ease(seg(t, O['taksit'], O['taksit'] + .5)), 31); d = ImageDraw.Draw(img); pen = Pen(d, 10)
    if t >= S['liste3'] - .1:
        yaz_acil(img, d, (170, 250 + 62 * 11), '12.', 54, 1)
        glow(img, (hx, hy), 210, (255, 236, 170), .8 * ease(seg(t, O['ehliyet'] + .6, O['ehliyet'] + 1.6))); d = ImageDraw.Draw(img); pen = Pen(d, 10)
        uc = yaz_acil(img, d, (hx, hy), 'Ehliyet', 80, seg(t, O['ehliyet'] - .1, O['ehliyet'] + 1.1), col=BLUE, anchor='mm')
        k = ease(seg(t, S['liste3'], O['ehliyet'] - .2)); uc = (lerp(300, uc[0], k), lerp(960, uc[1], k))
    # çay bardağı (üstten)
    if kalk < 1:
        def cay(ld, p2, l):
            y = hy - 420 * kalk; r = hr * (1 + .5 * kalk)
            if kalk == 0: ld.ellipse([hx - r + 16, y - r + 18, hx + r + 16, y + r + 18], fill=(196, 186, 168, 255))
            p2.circle((hx, y), r, fill=(236, 240, 240, 255), w=7); p2.circle((hx, y), r * .84, fill=TEA + (255,), outline=(120, 50, 24, 255), w=4)
            ld.arc([hx - r * .66, y - r * .66, hx + r * .66, y + r * .66], 200, 260, fill=(226, 150, 100, 255), width=8)
            if ilk:
                bu = 1 - ease(seg(t, O['cay'] - .5, O['cay'] + .5))
                if bu > 0:
                    for k in (-1, 0, 1): p2.line([(hx + 40 * k + 12 * math.sin(j * .9 + t * 3 + k), y - 20 - 24 * j) for j in range(7)], 6, mix((250, 246, 240), .8 * bu, base=TEA) + (int(200 * bu),), jit=0)
        katman(img, cay, 1 - ease(seg(kalk, .55, 1)), 41)
    if uc and (ilk or t >= S['liste3'] or O['on2'] < t < O['direk'] + .4): kalem(Pen(ImageDraw.Draw(img), 12), *uc)

# ---------- Sirakuza ----------
CEM = (560, 1290, 170, 46)       # tozdaki çember: merkez, yarıçaplar
def gemi(pen, x, y, s=1., eg=0.):
    ca, sa = math.cos(eg), math.sin(eg); q = lambda a, b: (x + (a * ca - b * sa) * s, y + (a * sa + b * ca) * s)
    pen.line([q(0, -10), q(0, -110)], 6, jit=0); pen.poly([q(-44, -104), q(44, -104), q(38, -40), q(-38, -40)], fill=(196, 80, 64, 255), w=4, jit=0)
    pen.poly([q(-90, -24), q(90, -24), q(62, 16), q(-66, 16)], fill=(128, 88, 60, 255), w=5, jit=0)
    for k in range(4): pen.line([q(-48 + 30 * k, 6), q(-62 + 30 * k, 40)], 4, jit=0)
def scene_sirakuza(t, d, img):
    O = OLAY; pen = Pen(d, 9); dus = ease(seg(t, O['duman'] - .6, O['duman'] + 1))
    pen.poly([(0, 150), (1080, 150), (1080, 520), (0, 520)], fill=tuple(int(lerp(a, b, dus)) for a, b in zip((216, 226, 230), (226, 200, 176))), outline=None, jit=0)
    pen.poly([(0, 470), (1080, 470), (1080, 800), (0, 800)], fill=SEA, outline=None, jit=0)
    for k in range(9):
        x = (k * 233 + 20 * math.sin(t + k)) % 1000; y = 500 + 34 * (k % 5); pen.line([(x, y), (x + 30, y - 6), (x + 60, y)], 3, (150, 196, 220), jit=0)
    yaz(d, (540, 215), 'MÖ 212 · Sirakuza', 54, a=ease(seg(t, T[9], T[9] + .6)))
    for i, (x, y) in enumerate(((640, 560), (880, 530), (800, 640))): gemi(pen, x + 6 * math.sin(t * .8 + i), y + 4 * math.sin(t * 1.3 + i), .8)
    # Arşimet'in pençesi: gemiyi kaldırır
    p = ease(seg(t, O['penc'], O['penc'] + .8)); k = ease(seg(t, O['kaldir'], O['kaldir'] + 1.4)) * (1 - ease(seg(t, T[11] - .2, T[11] + .6)))
    sal = .12 * math.sin(t * 2.2) * k; gx, gy = 330, 640 - 150 * k
    gemi(pen, gx, gy, .95, -.5 * k + sal)
    if p > 0:
        uc = (lerp(170, 330, p), 340); pen.line([(120, 780), (150, 430)], 16, (120, 84, 58), jit=0); pen.line([(60, 470), uc], 14, (120, 84, 58), jit=0)
        pen.line([uc, (uc[0], lerp(360, gy - 118, p))], 5, jit=0); yy = lerp(360, gy - 118, p)
        for s in (-1, 1): pen.line([(uc[0], yy), (uc[0] + 26 * s, yy + 18), (uc[0] + 12 * s, yy + 40)], 7, (90, 90, 96), jit=0)
    # sur
    for x in range(-20, 1080, 110): pen.poly([(x, 722), (x + 64, 722), (x + 64, 780), (x, 780)], fill=STONE, w=5, jit=0)
    pen.poly([(-10, 770), (1090, 770), (1090, 930), (-10, 930)], fill=STONE, w=6, jit=0)
    for r in range(3):
        for x in range(-40 + 60 * (r % 2), 1080, 130): pen.line([(x, 776 + 50 * r), (x, 822 + 50 * r)], 3, (176, 160, 130), jit=0)
        pen.line([(0, 826 + 50 * r), (1080, 826 + 50 * r)], 3, (176, 160, 130), jit=0)
    if dus > 0:                                       # surlar aşıldı: duman, merdiven, kızıl sancaklar
        def dum(ld, p2, l):
            for i in range(14):
                u = (t * .12 + i * .37) % 1; x = 700 + 60 * (i % 5) + 40 * math.sin(u * 5 + i); r = 30 + 60 * u
                ld.ellipse([x - r, 730 - 430 * u - r, x + r, 730 - 430 * u + r], fill=(110, 100, 96, int(120 * (1 - u))))
            for x in (740, 930):
                y = 730 - 130 * dus; p2.line([(x, 760), (x, y)], 7, jit=0); p2.poly([(x, y), (x + 74, y + 8), (x + 74, y + 74), (x, y + 66)], fill=RED + (255,), w=5)
            for x in (610, 650): p2.line([(x, 780), (x, 660)], 7, (120, 84, 58, 255), jit=0)
            for y in (680, 712, 744): p2.line([(610, y), (650, y)], 5, (120, 84, 58, 255), jit=0)
        katman(img, dum, dus, 51); d = ImageDraw.Draw(img); pen = Pen(d, 10)
    pen.poly([(0, 930), (1080, 930), (1080, 1390), (0, 1390)], fill=SAND, outline=None, jit=0)
    r = np.random.default_rng(4)
    for _ in range(60): x, y = r.uniform(0, 1080), r.uniform(950, 1380); d.ellipse([x, y, x + 5, y + 3], fill=(206, 184, 138))
    pen.poly([(260, 1165), (420, 1160), (440, 1240), (246, 1246)], fill=(190, 176, 150), w=6)            # oturduğu taş
    cx, cy, rx, ry = CEM; iz = ease(seg(t, O['iz'], O['iz'] + 1)); f = ease(seg(t, *O['ciz']))
    if iz > 0: glow(img, (cx, cy - 10), 330, (255, 240, 190), .8 * iz); d = ImageDraw.Draw(img); pen = Pen(d, 11)
    if f > 0:
        col = tuple(int(lerp(a, b, iz)) for a, b in zip((128, 98, 60), BLUE)); pen.circle((cx, cy), rx, ry=ry, outline=col, w=8, frac=f)
        g = ease(seg(t, O['ciz'][1], O['ciz'][1] + .5))
        if g > 0: pen.line([(cx - rx, cy), (cx + rx, cy)], 5, col, frac=g); pen.line([(cx - rx, cy), (cx + 60, cy - ry * .93), (cx + rx, cy)], 5, col, frac=g)

# ---------- kitap ----------
def scene_kitap(t, d, img):
    O = OLAY; pen = Pen(d, 13); k0, k1 = O['kitaplar']; RENK = [(214, 120, 70), (92, 140, 170), (226, 180, 80), (150, 104, 130), (110, 150, 110)]
    zemin(pen, 0)
    ac = ease(seg(t, O['acik'] - .2, O['acik'] + .7))
    for i in range(24):
        a = k0 + (k1 - k0) * i / 24 * .9; q = ease(seg(t, a, a + .45))
        if q <= 0: continue
        s, r = i % 4, i // 4; x = 130 + 215 * s; y = FLOOR - 60 - 62 * r - 500 * (1 - q) + 700 * ac * 0
        c = mix(RENK[(i * 3 + r) % 5], q * (1 - .7 * ac)); pen.poly([(x, y), (x + 190, y), (x + 190, y + 54), (x, y + 54)], fill=c, outline=mix(INK, q * (1 - .7 * ac)), w=5, jit=0)
        pen.line([(x + 40, y + 27), (x + 150, y + 27)], 5, mix((250, 246, 236), q * (1 - .7 * ac)), jit=0)
    def acik(ld, p2, l):
        p2.poly([(140, 330), (540, 370), (940, 330), (940, 890), (540, 930), (140, 890)], fill=(190, 92, 70, 255), w=7)
        p2.poly([(165, 310), (540, 350), (540, 905), (165, 865)], fill=(250, 246, 236, 255), w=5); p2.poly([(915, 310), (540, 350), (540, 905), (915, 865)], fill=(250, 246, 236, 255), w=5)
        soluk = (150, 142, 134, 255); cop(p2, ld, 350, 700, 1.6, col=soluk, sac=False); yaz(ld, (350, 780), 'o', 70, col=(150, 142, 134))
        p2.line([(230, 420), (470, 740)], 10, RED + (255,), frac=ease(seg(t, O['acik'] + .4, O['acik'] + 1)))
        q = ease(seg(t, O['sen'], O['sen'] + .5)); 
        if q > 0: yaz(ld, (728, 580), 'Peki sen?', 96, col=mix(BLUE, q, base=(250, 246, 236)))
    katman(img, acik, ac, 61)

# ---------- ayna (yansıtma) ve daire ----------
def scene_ayna(t, d, img):
    pen = Pen(d, 15); pen.poly([(0, 150), (1080, 150), (1080, FLOOR), (0, FLOOR)], fill=(222, 214, 206), outline=None, jit=0)
    pen.poly([(590, 360), (990, 360), (990, 1235), (590, 1235)], fill=(196, 140, 70), w=8)
    pen.poly([(625, 395), (955, 395), (955, 1200), (625, 1200)], fill=(214, 228, 232), w=6)
    for k in range(3): pen.line([(650 + 34 * k, 560 - 20 * k), (730 + 34 * k, 440 - 20 * k + 10)], 6, (238, 244, 246), jit=0)
    zemin(pen, 0)
def scene_daire(t, d, img):
    O = OLAY; a, b = O['don']; f = clamp(.75 * ease(seg(t, a, T[27])) + .25 * ease(seg(t, T[27], b))); cx, cy, r = 540, 720, 330
    v = ease(seg(t, O['vardi'] - .1, O['vardi'] + .6)); glow(img, (cx, cy - r), 200, (255, 226, 140), .4 + .6 * v); 
    if v > 0: glow(img, (cx, cy), 430, (255, 236, 180), .6 * v)
    d = ImageDraw.Draw(img); pen = Pen(d, 17)
    pen.circle((cx, cy), r, outline=(216, 206, 188), w=5)
    if f > 0: pen.circle((cx, cy), r, outline=BLUE, w=14, frac=f)
    u = -math.pi / 2 + 2 * math.pi * f; px, py = cx + r * math.cos(u), cy + r * math.sin(u)
    d.ellipse([cx - 13, cy - r - 13, cx + 13, cy - r + 13], fill=INK); pen.circle((px, py), 26 + 8 * v, fill=(205, 160, 55), w=6)

# ---------- kapak + kanca ----------
KAPAK_YAZI, KAPAK_ALT = 'SAYMAK', 'Kafka Çay Evi Notları · Çember'
KANCA = ['Karımın/Kocamın', 'hataları']
KAPAK_SON = T[0] - .15
_KAPAK = None
def kapak_img():
    global _KAPAK
    if _KAPAK is not None: return _KAPAK
    img = PAPERS[0].copy().convert('RGBA'); d = ImageDraw.Draw(img); pen = Pen(d, 5)
    x0, y0, x1, y1 = 170, 250, 910, 1150
    pen.poly([(x0 + 14, y0 + 14), (x1 + 14, y0 + 14), (x1 + 14, y1 + 14), (x0 + 14, y1 + 14)], fill=(214, 204, 186), outline=None)
    pen.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill=(52, 70, 104), w=8)
    pen.line([(x0 + 46, y0), (x0 + 46, y1)], 5, (36, 50, 78))
    pen.line([(x1 - 70, y0), (x1 - 70, y1)], 14, (181, 72, 60))
    pen.poly([(250, 500), (820, 500), (820, 800), (250, 800)], fill=(246, 240, 226), w=6)
    yaz(d, (535, 620), KAPAK_YAZI, 100)
    pen.line([(320, 700), (750, 700)], 4, mix(INK, .5))
    yaz(d, (535, 748), KAPAK_ALT, 33, col=(90, 80, 70))
    # fatura arkası: liste ve çay halkası
    cx, cy = 540, 985
    pen.poly([(cx - 190, cy - 150), (cx + 190, cy - 160), (cx + 196, cy + 150), (cx - 184, cy + 158)], fill=FATURA, w=5)
    for k in range(5): yaz(d, (cx - 160, cy - 118 + 42 * k), f'{k + 1}.', 36, anchor='lm'); pen.line([(cx - 125, cy - 114 + 42 * k), (cx - 20 + 24 * (k * 2 % 3), cy - 114 + 42 * k)], 5, (90, 82, 76))
    pen.circle((cx + 100, cy + 62), 62, outline=(196, 152, 108), w=12)
    for i, satir in enumerate(KANCA):
        f = FK; w = d.textlength(satir, font=f)
        d.text((540 - w / 2, 1290 + i * 112), satir, font=f, fill=INK)
    _KAPAK = img; return img

def kapak_ust(img, t):
    if t >= KAPAK_SON + .5: return img
    return Image.blend(img, kapak_img(), 1 - ease(seg(t, KAPAK_SON, KAPAK_SON + .5)))

SAHNELER = ['mutfak'] * 5 + ['liste'] * 4 + ['sirakuza'] * 9 + ['kitap'] * 2 + ['liste'] * 5 + ['ayna'] + ['daire'] * 2 + ['liste'] + ['mutfak'] * 3
assert len(SAHNELER) == NG, (len(SAHNELER), NG)

def scene_img(name, t):
    img = PAPERS[KAYNAMA(t) % 3].copy().convert('RGBA'); d = ImageDraw.Draw(img)
    globals()['scene_' + name](t, d, img)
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
def frame(t):
    sc = [(SAHNELER[0], 0)] + [(SAHNELER[g], T[g]) for g in range(1, NG) if SAHNELER[g] != SAHNELER[g - 1]]
    idx = max(i for i, (_, s) in enumerate(sc) if t >= s)
    img = scene_img(sc[idx][0], t)
    if idx > 0 and t < sc[idx][1] + .5:
        prev = scene_img(sc[idx - 1][0], t); img = Image.blend(prev, img, ease(seg(t, sc[idx][1], sc[idx][1] + .5)))
    if t > DUR - 1.4:                       # döngü: son kare ilk kareyle (kapak + kanca) aynı
        img = Image.blend(img, kapak_img(), ease(seg(t, DUR - 1.4, DUR - .3)))
    img = kapak_ust(img, t)
    subtitle(img, t)
    return img.convert('RGB')

def init():
    global PAPERS, FT, FK
    PAPERS = [paper(s) for s in (1, 2, 3)]
    FT = ImageFont.truetype(os.path.join(HERE, 'fonts/Nunito.ttf'), 62); FT.set_variation_by_axes([800])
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
        json.dump(dict(T=T, C=C, E=E, DUR=DUR, FPS=FPS, OY=OY, FLOOR=FLOOR, DUYGU=duygu_listesi(), SAHNELER=SAHNELER, OLAY=OLAY), open(os.environ['SAHNE'], 'w'))
    d = os.environ.get('KARELER', os.path.join(HERE, '..', 'arka')); os.makedirs(d, exist_ok=True)
    with Pool(4, initializer=init) as pool:
        for i, b in enumerate(pool.imap(work, range(n), chunksize=6)):
            Image.frombytes('RGB', (W, H), b).save(f'{d}/{i:05d}.jpg', quality=93)
    print('ok kareler', n, round(DUR, 2))
