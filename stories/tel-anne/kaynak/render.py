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

# ---------------- Tel Anne: sahneler ----------------
# kapi  (g1-3, g15-16): gece koridor, saat 1:40, kapının altından mavi ışık; hediye yığını; anının düşünce balonu
# oda   (g4, g14, g17-20): çocuk yatağın kenarında ekrana sarılı; sonda kapı açılır, annenin gölgesi, dönen kalp, sarılma
# kafes (g5-11): Wisconsin notu, kafes, tel anne (süt şişesi) ve bez anne; yavru (JS)
# punch (g12-13): telefon ekranında peluşa sarılan yavru, izlenme sayacı, kalpler; ağlayan seyirci, üstü çizilen "bırak şu oyuncağı"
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
    O['hediye'] = [C[2][i] for i in range(len(C[2]))]
    O['kafesNot'] = T[4]; O['kafes'] = T[5]; O['tel'] = C[6][0]; O['sise'] = C[6][1]; O['bez'] = C[7][0]
    O['yur1'] = T[8]; O['em'] = T[8] + 1.5; O['yur2'] = T[9]; O['sar1'] = T[9] + 1.7
    O['gez'] = E[9] - .1; O['oyuncak'] = T[10] + .45; O['kork'] = T[10] + .75; O['sar2'] = T[10] + 1.35
    O['sayac'] = [T[11], E[11]]; O['gozyasi'] = C[12][0]; O['balon'] = C[12][1]; O['ciz'] = C[12][1] + 1.0
    O['halka'] = C[13][2]
    O['ani'] = T[14] + .3; O['sil'] = [T[15], E[15] + .4]
    O['kapiAc'] = T[16]; O['golge'] = [T[16] + .6, C[16][2]]; O['kalp'] = T[17]; O['emir'] = C[18][0]
    O['yur3'] = [T[19], T[19] + 1.7]; O['otur'] = T[19] + 2.3; O['sarilma'] = T[19] + 2.4; O['dur'] = T[19] + 3.3
    O['kapak'] = [T[0] - .15, T[0] + .35]
    O['pencere'] = [T[3], T[4], T[13], T[14], T[16]]
    return O
OLAY = olaylar()

# ---------- kapı (koridor) ----------
ANNE_X = 380; KAPI = (640, 560, 900, FLOOR)
def saat(pen, d, c, r, a):
    if a <= 0: return
    pen.circle(c, r, fill=mix((250, 246, 236), a), outline=mix(INK, a), w=7)
    for i in range(12):
        u = i / 12 * 2 * math.pi; pen.line([(c[0] + math.sin(u) * r * .8, c[1] - math.cos(u) * r * .8), (c[0] + math.sin(u) * r * .9, c[1] - math.cos(u) * r * .9)], 4, mix(INK, a), jit=.3)
    for ang, L, w in ((math.radians(30 + 20), r * .45, 8), (math.radians(240), r * .72, 5)):   # 1:40
        pen.line([c, (c[0] + math.sin(ang) * L, c[1] - math.cos(ang) * L)], w, mix(INK, a), jit=.4)
def pencere_gece(pen, d, x0, y0, x1, y1, t):
    rect(pen, x0, y0, x1, y1, 7, fill=(70, 78, 104))
    pen.line([((x0 + x1) / 2, y0), ((x0 + x1) / 2, y1)], 6); pen.line([(x0, (y0 + y1) / 2), (x1, (y0 + y1) / 2)], 6)
    pen.circle((x1 - 50, y0 + 55), 26, fill=(240, 228, 186), outline=None)
    pen.circle((x1 - 38, y0 + 47), 22, fill=(70, 78, 104), outline=None)
    for i, (sx, sy) in enumerate([(x0 + 40, y0 + 40), (x0 + 90, y0 + 150), (x1 - 90, y1 - 50), (x0 + 50, y1 - 70)]):
        tw = .6 + .4 * math.sin(t * 3 + i * 2)
        d.ellipse([sx - 4, sy - 4, sx + 4, sy + 4], fill=mix((240, 232, 200), tw, base=(70, 78, 104)))
def kapi_ciz(pen, img, t, isik=1.0):
    x0, y0, x1, y1 = KAPI
    rect(pen, x0 - 18, y0 - 18, x1 + 18, y1, 8, fill=mix(WOOD, .35))
    rect(pen, x0, y0, x1, y1 - 14, 6, fill=mix(WOOD, .6))
    rect(pen, x0 + 40, y0 + 50, x1 - 40, y0 + 300, 4, mix(INK, .6)); rect(pen, x0 + 40, y0 + 360, x1 - 40, y1 - 80, 4, mix(INK, .6))
    pen.circle((x0 + 30, 930), 12, fill=GOLDC, w=4)
    f = isik * (.8 + .12 * math.sin(t * 7.3) + .08 * math.sin(t * 17.1))      # ekran titrer
    pen.poly([(x0, y1 - 14), (x1, y1 - 14), (x1, y1), (x0, y1)], fill=mix(BLUEL, .4 + .6 * f), outline=None)
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    for k in range(6):
        sp = 30 + k * 26; ld.polygon([(x0 - sp, y1 + 8 + k * 9), (x1 + sp, y1 + 8 + k * 9), (x1 + sp + 20, y1 + 17 + k * 9), (x0 - sp - 20, y1 + 17 + k * 9)], fill=BLUEL + (int(110 * f * (1 - k / 6)),))
    img.alpha_composite(lay); glow(img, ((x0 + x1) / 2, y1), 230, BLUEL, .45 * f)
def hediyeler(pen, d, t):
    H_ = OLAY['hediye']; a = [ease(seg(t, h - .1, h + .45)) for h in H_]
    def dus(k): return -60 * (1 - a[k])                         # yukarıdan düşerek iner
    if a[0] > 0:   # bilgisayar kutusu
        y = FLOOR + dus(0); rect(pen, 445, y - 110, 625, y, 6, fill=(232, 226, 214)); yaz(d, (535, y - 55), 'laptop', 44, a=a[0])
        pen.line([(495, y - 30), (575, y - 30)], 4, mix(INK, .6))
    if a[1] > 0:   # telefon kutusu
        y = FLOOR - 110 + dus(1); rect(pen, 470, y - 70, 560, y, 5, fill=(70, 70, 76)); pen.circle((515, y - 35), 9, fill=BLUEL, outline=None)
    if a[2] > 0:   # test kitapları
        for k, (w, c) in enumerate([(150, (181, 72, 60)), (140, (60, 110, 160)), (150, (90, 140, 90))]):
            y = FLOOR - 110 - 70 - k * 30 + dus(2) * (1 + k * .3); rect(pen, 445 + k * 6, y - 30, 445 + w + k * 6, y, 4, fill=c)
        yaz(d, (525, FLOOR - 245 + dus(2)), 'TEST', 40, a=a[2])
    if a[3] > 0:   # özel ders defteri
        y = FLOOR - 270 + dus(3); rect(pen, 455, y - 90, 590, y, 5, fill=(248, 240, 210)); yaz(d, (522, y - 45), 'özel ders', 36, a=a[3])
def ani_balonu(pen, d, img, t):
    a = ease(seg(t, OLAY['ani'], OLAY['ani'] + .8)) * (1 - ease(seg(t, *OLAY['sil'])))
    if a <= 0: return
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay); p2 = Pen(ld, 41)
    for (cx, cy, r) in [(430, 690, 12), (460, 640, 20)]: p2.circle((cx, cy), r, fill=(250, 246, 236, 255), outline=INK + (255,), w=5)
    pts = []
    for i in range(14):
        u = i / 14 * 2 * math.pi; pts.append((560 + 300 * math.cos(u) * (1 + .08 * math.sin(5 * u)), 420 + 190 * math.sin(u) * (1 + .08 * math.cos(5 * u))))
    p2.poly(pts, fill=(250, 246, 236, 255), outline=INK + (255,), w=6)
    p2.line([(330, 540), (790, 540)], 4, INK + (150,))                   # çocukluk odasının zemini
    rect(p2, 360, 330, 470, 440, 4, INK + (150,))                         # pencere
    if t > OLAY['sil'][0]:                                                 # hatırlayamıyor: karalama siliyor
        k = seg(t, OLAY['sil'][0], OLAY['sil'][0] + 1.2); r = np.random.default_rng(7)
        pts2 = [(300 + 520 * (i / 40) * k, 300 + 240 * ((i * 7) % 5) / 4 + r.normal(0, 8)) for i in range(41)]
        p2.line(pts2, 26, (236, 228, 211, 255))
    al = np.asarray(lay).copy(); al[..., 3] = (al[..., 3] * a).astype(np.uint8); img.alpha_composite(Image.fromarray(al))
def scene_kapi(t, d, img):
    b = KAYNAMA(t); pen = Pen(d, b)
    pencere_gece(pen, d, 110, 330, 330, 560, t)
    saat(pen, d, (520, 400), 78, 1 - ease(seg(t, OLAY['ani'] - .2, OLAY['ani'] + .4)))
    zemin(pen, b); kapi_ciz(pen, img, t)
    d = ImageDraw.Draw(img); pen = Pen(d, b + 3)
    hediyeler(pen, d, t)
    ani_balonu(pen, d, img, t)

# ---------- oda ----------
def scene_oda(t, d, img):
    b = KAYNAMA(t); pen = Pen(d, b)
    zemin(pen, b)
    pencere_gece(pen, d, 640, 330, 900, 600, t)
    # yatak
    rect(pen, 400, 1080, 1010, 1150, 7, fill=(214, 206, 230)); pen.line([(1010, 1150), (1010, 900)], 9); pen.line([(410, 1150), (410, FLOOR)], 8); pen.line([(1000, 1150), (1000, FLOOR)], 8)
    pen.circle((900, 1052), 60, ry=26, fill=(246, 242, 232), w=5)
    # kapı (solda): son bölümde açılır, koridorun sıcak ışığı ve annenin gölgesi
    x0, y0, x1, y1 = 70, 560, 290, FLOOR
    ac = ease(seg(t, OLAY['kapiAc'], OLAY['kapiAc'] + 1.0)) if t > OLAY['kapiAc'] - .1 else 0
    rect(pen, x0 - 16, y0 - 16, x1 + 16, y1, 8, fill=mix(WOOD, .35))
    if ac > 0:
        pen.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill=(246, 214, 140), outline=None)
        glow(img, ((x0 + x1) / 2, 900), 360, (250, 214, 140), .35 * ac); d = ImageDraw.Draw(img); pen = Pen(d, b + 1)
    w = (x1 - x0) * (1 - .82 * ac)
    pen.poly([(x0, y0), (x0 + w, y0 + 30 * ac), (x0 + w, y1 - 30 * ac), (x0, y1)], fill=mix(WOOD, .6), w=6)
    # annenin gölgesi: kapıdan çocuğa uzanır (yaşanmamış hayat çocuğun üstüne düşer)
    g0, g1 = OLAY['golge']; ga = ease(seg(t, g0, g1)) * (1 - ease(seg(t, OLAY['yur3'][0], OLAY['yur3'][0] + 1.2)))
    if ga > 0:
        lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        L = lerp(0, 1, ga); tip = (lerp(230, 700, L), lerp(FLOOR, 760, L))
        ld.polygon([(150, FLOOR), (240, FLOOR), (tip[0] + 60, tip[1]), (tip[0] - 40, tip[1] - 20)], fill=(43, 38, 34, 70))
        img.alpha_composite(lay); d = ImageDraw.Draw(img); pen = Pen(d, b + 2)
    kalp(pen, d, img, t)
def kalp_pts(cx, cy, s, sx):
    pts = []
    for i in range(48):
        u = i / 48 * 2 * math.pi; x = 16 * math.sin(u) ** 3; y = -(13 * math.cos(u) - 5 * math.cos(2 * u) - 2 * math.cos(3 * u) - math.cos(4 * u))
        pts.append((cx + x * s * sx, cy + y * s))
    return pts
def kalp(pen, d, img, t):
    k0 = OLAY['kalp']
    if t < k0: return
    fr = seg(t, k0, k0 + 1.0); dur = ease(seg(t, OLAY['sarilma'], OLAY['dur']))
    # dönüp durma (takallüb): sürekli döner; sarılınca yavaşlar ve öne dönük durur
    om = 2.4 * (1 - dur); ph = om * (t - k0) if dur <= 0 else OLAY_FAZ(t)
    sx = math.cos(ph) * (1 - dur) + dur
    if abs(sx) < .06: sx = .06 * (1 if sx >= 0 else -1)
    cx, cy = 450, 390 + 10 * math.sin(t * 1.7)
    col = mix(BLUE, .25 + .75 * dur) if sx > 0 else mix(INK, .25)
    pts = kalp_pts(cx, cy, 9, sx)
    if fr >= 1: pen.poly(pts, fill=col if dur > 0 or sx > 0 else mix(INK, .18), w=7)
    else: pen.line(pts, 7, frac=fr)
    if dur > 0: glow(img, (cx, cy), 240, BLUE, .25 * dur)
def OLAY_FAZ(t):
    # sarılma başladıktan sonra faz: dönüş hızı azalarak ilerler, sonunda 2π'nin katında (öne dönük) durur
    k0, s0, s1 = OLAY['kalp'], OLAY['sarilma'], OLAY['dur']
    ph0 = 2.4 * (s0 - k0); hedef = math.ceil(ph0 / (2 * math.pi) + .25) * 2 * math.pi
    return lerp(ph0, hedef, 1 - (1 - seg(t, s0, s1)) ** 2)

# ---------- kafes ----------
TEL_X, BEZ_X = 330, 770
def scene_kafes(t, d, img):
    b = KAYNAMA(t); pen = Pen(d, b)
    zemin(pen, b)
    an = ease(seg(t, OLAY['kafesNot'], OLAY['kafesNot'] + .8))
    if an > 0:
        pen.poly([(90, 250), (420, 236), (428, 360), (98, 372)], fill=mix((250, 244, 220), an), outline=mix(INK, an), w=5)
        yaz(d, (258, 285), 'Wisconsin', 58, a=an); yaz(d, (258, 340), "1950'lerin sonu", 40, a=an)
    kf = seg(t, OLAY['kafes'], OLAY['kafes'] + 1.6)
    if kf > 0:
        for i, x in enumerate(range(110, 980, 87)):
            pen.line([(x, 470), (x, FLOOR)], 5, mix(INK, .45), frac=seg(kf, i * .05, i * .05 + .5))
        pen.line([(100, 470), (990, 470)], 8, frac=kf)
    # tel anne: tel örgü gövde, tahta baş, göğsünde süt şişesi
    ft = seg(t, OLAY['tel'], OLAY['tel'] + 1.4)
    if ft > 0:
        x0, x1, y0, y1 = TEL_X - 65, TEL_X + 65, 860, FLOOR
        for k in range(9): pen.line([(x0 + k * 16.25, y0), (x0 + k * 16.25, y1)], 3, mix(INK, .7), jit=.6, frac=ft)
        for k in range(14): pen.line([(x0, y0 + k * 28), (x1, y0 + k * 28)], 3, mix(INK, .7), jit=.6, frac=ft)
        rect(pen, x0, y0, x1, y1, 6, frac=ft)
        pen.line([(TEL_X, 860), (TEL_X, 800)], 6, frac=ft)
        if ft >= 1:
            rect(pen, TEL_X - 52, 690, TEL_X + 52, 800, 6, fill=mix(WOOD, .55))
            for ex in (-20, 20): d.ellipse([TEL_X + ex - 6, 735 - 6, TEL_X + ex + 6, 735 + 6], fill=INK)
            pen.line([(TEL_X - 18, 772), (TEL_X + 18, 772)], 4)
    fs = ease(seg(t, OLAY['sise'], OLAY['sise'] + .5))
    if fs > 0:      # şişe: emzik ucu (412, 1015)
        pen.poly([(TEL_X + 40, 985), (TEL_X + 72, 985), (TEL_X + 72, 1045), (TEL_X + 40, 1045)], fill=mix(MILK, fs), outline=mix(INK, fs), w=5)
        pen.poly([(TEL_X + 72, 1004), (TEL_X + 86, 1008), (TEL_X + 86, 1022), (TEL_X + 72, 1026)], fill=mix((225, 170, 120), fs), outline=mix(INK, fs), w=4)
    # bez anne: yumuşak havlu gövde, yuvarlak yüz
    fb = seg(t, OLAY['bez'], OLAY['bez'] + 1.4)
    if fb > 0:
        body = []
        for i in range(31):
            u = i / 30; y = lerp(870, FLOOR, u); w = 78 + 18 * math.sin(u * math.pi)
            body.append((BEZ_X - w + 3 * math.sin(u * 23), y))
        body += [(BEZ_X + 78 + 18 * math.sin(u * math.pi) + 3 * math.sin(u * 19), lerp(870, FLOOR, u)) for u in [1 - i / 30 for i in range(31)]]
        if fb >= 1:
            pen.poly(body, fill=CLOTH, w=6)
            rr = np.random.default_rng(3)
            for k in range(40):
                px, py = BEZ_X + rr.uniform(-80, 80), rr.uniform(890, FLOOR - 20); d.arc([px - 7, py - 7, px + 7, py + 7], 200, 340, fill=mix(INK, .35), width=3)
            pen.circle((BEZ_X, 800), 66, fill=CLOTH, w=6)
            for ex in (-24, 24): pen.circle((BEZ_X + ex, 792), 13, fill=(250, 246, 236), w=4); d.ellipse([BEZ_X + ex - 5, 789, BEZ_X + ex + 5, 799], fill=INK)
            pen.line([(BEZ_X - 20, 830), (BEZ_X, 838), (BEZ_X + 20, 830)], 4)
        else:
            pen.line(body + [body[0]], 6, frac=fb); pen.circle((BEZ_X, 800), 66, w=6, frac=fb)
    # korkutan oyuncak (davul çalan kurmalı ayı): birden fırlar, sallanır
    fo = seg(t, OLAY['oyuncak'], OLAY['oyuncak'] + .25)
    if fo > 0:
        ox, oy = 520 + 6 * math.sin(t * 40), FLOOR - 60 * ease(fo)
        pen.circle((ox, oy - 40), 46, fill=(150, 150, 160), w=6); pen.circle((ox, oy - 120), 36, fill=(150, 150, 160), w=6)
        for ex in (-30, 30): pen.circle((ox + ex, oy - 150), 12, fill=(150, 150, 160), w=4)
        d.ellipse([ox - 16, oy - 130, ox - 6, oy - 120], fill=(200, 40, 40)); d.ellipse([ox + 6, oy - 130, ox + 16, oy - 120], fill=(200, 40, 40))
        pen.circle((ox, oy - 30), 26, fill=(205, 80, 70), w=5)
        for k in range(5):
            u = -2.6 + k * .5; pen.line([(ox + math.cos(u) * 80, oy - 110 + math.sin(u) * 80), (ox + math.cos(u) * 120, oy - 110 + math.sin(u) * 120)], 5, frac=ease(fo))

# ---------- punch (telefon ekranı) ----------
PH = (270, 330, 810, 1200)
def scene_punch(t, d, img):
    b = KAYNAMA(t); pen = Pen(d, b)
    x0, y0, x1, y1 = PH
    pen.poly([(x0, y0 + 40), (x0 + 40, y0), (x1 - 40, y0), (x1, y0 + 40), (x1, y1 - 40), (x1 - 40, y1), (x0 + 40, y1), (x0, y1 - 40)], fill=(60, 58, 64), w=8)
    rect(pen, x0 + 24, y0 + 70, x1 - 24, y1 - 70, 4, fill=(244, 238, 226))
    pen.line([(x0 + 40, 1060), (x1 - 40, 1060)], 4, mix(INK, .5))
    # peluş orangutan (yavru ona sarılı, JS)
    pen.circle((600, 990), 70, ry=74, fill=ORANGE, w=6); pen.circle((600, 890), 46, fill=ORANGE, w=6)
    pen.circle((600, 900), 26, ry=20, fill=(240, 200, 160), w=4)
    for ex in (-14, 14): d.ellipse([600 + ex - 5, 878, 600 + ex + 5, 888], fill=INK)
    for sx in (-1, 1): pen.line([(600 + sx * 60, 960), (600 + sx * 90, 1030), (600 + sx * 70, 1055)], 14, ORANGE)
    # izlenme sayacı
    s0, s1 = OLAY['sayac']; n = lerp(.3, 41, ease(seg(t, s0, s1 + 2)))
    pen.poly([(x0 + 55, y0 + 92), (x0 + 85, y0 + 110), (x0 + 55, y0 + 128)], fill=(200, 60, 50), outline=None, jit=.3)
    yaz(d, (x0 + 100, y0 + 110), f'{n:.1f} M izlenme'.replace('.', ','), 50, anchor='lm')
    yaz(d, (x0 + 60, y1 - 105), 'Punch', 46, anchor='lm')
    for k in range(7):             # yükselen kalpler
        ph = (t - s0) * .5 + k / 7
        if t < s0 + k * .35: continue
        u = ph % 1; hx = x1 - 80 + 26 * math.sin(u * 9 + k); hy = y1 - 140 - u * 560
        pen.poly(kalp_pts(hx, hy, 1.6, 1), fill=mix((214, 80, 80), 1 - u), outline=None, jit=.3)
    # seyirciler ağlıyor
    ga = ease(seg(t, OLAY['gozyasi'] - .3, OLAY['gozyasi'] + .3))
    if ga > 0:
        for k, hx in enumerate((200, 380, 700, 880)):
            hy = 1300; pen.circle((hx, hy), 44, fill=mix((246, 242, 232), ga), outline=mix(INK, ga), w=5)
            for ex in (-14, 14):
                d.ellipse([hx + ex - 4, hy - 8, hx + ex + 4, hy], fill=mix(INK, ga))
                ty = hy + 4 + ((t * 1.3 + k * .37 + ex) % 1) * 40
                if t > OLAY['gozyasi']: d.ellipse([hx + ex - 5, ty - 7, hx + ex + 5, ty + 7], fill=mix(BLUE, ga))
            d.arc([hx - 14, hy + 12, hx + 14, hy + 30], 200, 340, fill=mix(INK, ga), width=4)
    # "bırak şu oyuncağı": kimse demedi → üstü çizilir
    ba = ease(seg(t, OLAY['balon'] - .2, OLAY['balon'] + .3))
    if ba > 0:
        pen.circle((540, 215), 300, ry=80, fill=mix((250, 246, 236), ba), outline=mix(INK, ba), w=6)
        yaz(d, (540, 212), '"bırak şu oyuncağı"', 64, a=ba)
        cz = seg(t, OLAY['ciz'], OLAY['ciz'] + .45)
        pen.line([(290, 250), (790, 180)], 12, (200, 60, 50), frac=cz)

# ---------- kapak + kanca (ilk ~2,5 sn): defter kapağında bölüm adı, altında kanca ----------
KAPAK_YAZI, KAPAK_ALT = 'SARILMAK', 'Kafka Çay Evi Notları · Tel Anne'
KANCA = ['Her şeyi var.', 'Sarılacak kimsesi yok.']
KAPAK_SON = T[0] - .15                      # kapak bu ana kadar tam görünür, sonra 0,5 sn'de sahneye geçer
_KAPAK = None
def kapak_img():
    global _KAPAK
    if _KAPAK is not None: return _KAPAK
    img = PAPERS[0].copy().convert('RGBA'); d = ImageDraw.Draw(img); pen = Pen(d, 5)
    x0, y0, x1, y1 = 170, 250, 910, 1150
    pen.poly([(x0 + 14, y0 + 14), (x1 + 14, y0 + 14), (x1 + 14, y1 + 14), (x0 + 14, y1 + 14)], fill=(214, 204, 186), outline=None)   # gölge
    pen.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill=(52, 70, 104), w=8)
    pen.line([(x0 + 46, y0), (x0 + 46, y1)], 5, (36, 50, 78))                                   # sırt
    pen.line([(x1 - 70, y0), (x1 - 70, y1)], 14, (181, 72, 60))                                 # lastik
    pen.poly([(270, 520), (800, 520), (800, 800), (270, 800)], fill=(246, 240, 226), w=6)       # etiket
    yaz(d, (535, 640), KAPAK_YAZI, 100)
    pen.line([(340, 715), (740, 715)], 4, mix(INK, .5))
    yaz(d, (540, 760), KAPAK_ALT, 40, col=(90, 80, 70))
    # Punch: peluş orangutanına sarılı yavru (kapağa yapıştırılmış küçük fotoğraf)
    punch_foto(d, Pen(d, 9), 540, 985)
    for i, satir in enumerate(KANCA):
        f = FT; w = d.textlength(satir, font=f)
        d.text((540 - w / 2, 1330 + i * 92), satir, font=f, fill=INK)
    _KAPAK = img; return img
def punch_foto(d, pen, cx, cy):
    BR = (107, 74, 50); x0, y0, x1, y1 = cx - 200, cy - 135, cx + 200, cy + 135
    pen.poly([(x0, y0 + 6), (x1, y0 - 4), (x1 + 4, y1), (x0 + 2, y1 + 6)], fill=(246, 240, 226), w=5)
    pen.line([(x0 + 20, y1 - 22), (x1 - 20, y1 - 28)], 3, mix(INK, .4))
    px, py = cx + 60, cy + 20                                                  # peluş orangutan
    pen.circle((px, py + 15), 58, ry=62, fill=ORANGE, w=5); pen.circle((px, py - 62), 40, fill=ORANGE, w=5)
    pen.circle((px, py - 54), 22, ry=17, fill=(240, 200, 160), w=4)
    for ex in (-12, 12): d.ellipse([px + ex - 4, py - 74, px + ex + 4, py - 66], fill=INK)
    for sd in (-1, 1): pen.line([(px + sd * 50, py - 5), (px + sd * 74, py + 50), (px + sd * 58, py + 72)], 13, ORANGE)
    mx, my = cx - 40, cy - 10                                                  # yavru Punch
    pen.line([(mx - 20, my + 40), (mx - 70, my + 50), (mx - 88, my + 10), (mx - 70, my - 12)], 7, BR)   # kuyruk
    for sd in (-1, 1): pen.circle((mx + sd * 30, my - 40), 11, fill=(201, 164, 126), outline=BR, w=4)  # kulaklar
    pen.circle((mx, my - 40), 27, fill=(246, 240, 226), outline=BR, w=6)
    for ex in (2, 20): d.arc([mx + ex - 7, my - 50, mx + ex + 7, my - 38], 200, 340, fill=INK, width=4)   # kapalı, huzurlu gözler
    pen.line([(mx + 4, my - 26), (mx + 12, my - 22), (mx + 20, my - 26)], 3)
    pen.line([(mx - 6, my - 13), (mx - 16, my + 45)], 8, BR)                   # gövde
    pen.line([(mx - 16, my + 45), (mx - 30, my + 82)], 7, BR); pen.line([(mx - 16, my + 45), (mx + 6, my + 82)], 7, BR)
    pen.line([(mx - 8, my + 2), (mx + 36, my + 18), (px - 30, py + 4)], 7, BR)        # kollar peluşu sarar
    pen.line([(mx - 8, my + 6), (mx + 30, my - 6), (px - 22, py - 30)], 7, BR)

def kapak_ust(img, t):
    if t >= KAPAK_SON + .5: return img
    return Image.blend(img, kapak_img(), 1 - ease(seg(t, KAPAK_SON, KAPAK_SON + .5)))

SAHNELER = ['kapi'] * 3 + ['oda'] + ['kafes'] * 7 + ['punch'] * 2 + ['oda'] + ['kapi'] * 2 + ['oda'] * 4
assert len(SAHNELER) == NG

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
    global PAPERS, FT
    PAPERS = [paper(s) for s in (1, 2, 3)]
    FT = ImageFont.truetype(os.path.join(HERE, 'fonts/Nunito.ttf'), 62); FT.set_variation_by_axes([800])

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
