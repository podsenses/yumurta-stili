# nesneler.py — adlandırılmış nesne kütüphanesi (PIL, kalem çizgisi). Her nesne bir fonksiyon: ciz_<ad>(pen, x, y, **degisken).
# Sahne planı (plan.json) nesneleri adıyla çağırır; yeni nesne = yeni fonksiyon + NESNELER'e bir satır.
# Görünüm Mehmet'in onayladığı ressam-klasik ölçüsü: kâğıt, titreşen mürekkep çizgisi, canlı ama sınırlı renk.
import math
import numpy as np

INK = (43, 38, 34); PAPER = (239, 231, 215); BLUE = (47, 109, 181)
GOLD = (205, 160, 55); GOLDL = (238, 210, 128); CANVAS = (251, 248, 241)
RED, GREEN, WOOD, TAN = (176, 64, 52), (70, 140, 90), (150, 104, 60), (214, 186, 140)
SKY_DAY, SKY_NIGHT = (205, 224, 236), (70, 80, 120)

def clamp(x, a=0., b=1.): return max(a, min(b, x))
def lerp(a, b, x): return a + (b - a) * x
def lp(p, q, x): return (lerp(p[0], q[0], x), lerp(p[1], q[1], x))
def mix(c, a, base=PAPER): a = clamp(a); return tuple(int(base[i] + (c[i] - base[i]) * a) for i in range(3))
def renk_ara(c0, c1, a): return tuple(int(lerp(c0[i], c1[i], clamp(a))) for i in range(3))

def partial(pts, f):
    if f >= 1: return list(pts)
    if f <= 0 or len(pts) < 2: return []
    d = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]; L = sum(d) * f; out = [pts[0]]
    for i, s in enumerate(d):
        if L <= s: out.append(lp(pts[i], pts[i + 1], L / s if s else 0)); return out
        L -= s; out.append(pts[i + 1])
    return out

class Pen:
    def __init__(s, d, seed): s.d = d; s.r = np.random.default_rng(seed)
    def j(s, p, a=1.8): return (p[0] + s.r.normal(0, a), p[1] + s.r.normal(0, a))
    def line(s, pts, w=8, c=INK, jit=1.8, frac=1.0):
        pts = partial(pts, frac)
        if len(pts) < 2: return
        pts = [s.j(p, jit) for p in pts]; s.d.line(pts, fill=c, width=int(w), joint='curve')
        for p in (pts[0], pts[-1]): s.d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=c)
    def poly(s, pts, fill=None, outline=INK, w=6, jit=1.2):
        pts = [s.j(p, jit) for p in pts]
        if fill: s.d.polygon(pts, fill=fill)
        if outline: s.d.line(pts + [pts[0]], fill=outline, width=int(w), joint='curve')
    def circle(s, c, r, fill=None, outline=INK, w=6):
        a = np.linspace(0, 2 * math.pi, 40); k = s.r.normal(0, 1, 2)
        pts = [s.j((c[0] + (r + k[0] * math.sin(2 * t + k[1])) * math.cos(t), c[1] + (r + k[0] * math.sin(2 * t)) * math.sin(t)), .5) for t in a]
        if fill: s.d.polygon(pts, fill=fill)
        if outline: s.d.line(pts, fill=outline, width=int(w), joint='curve')
    def stroke(s, pts, widths, c=BLUE, frac=1.0):
        """fırça darbesi: kalınlığı değişen dolu şerit"""
        n = len(pts); m = max(2, int(n * frac))
        if frac <= 0: return
        P = np.array(pts[:m], float); Wd = np.array(widths[:m])
        tg = np.gradient(P, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None] + 1e-9
        nr = np.stack([-tg[:, 1], tg[:, 0]], 1)
        left = P + nr * Wd[:, None] / 2; right = P - nr * Wd[:, None] / 2
        s.d.polygon([tuple(p) for p in left] + [tuple(p) for p in right[::-1]], fill=c)
        for p, w in ((P[0], Wd[0]), (P[-1], Wd[-1])): s.d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=c)

def darbe_yolu(x0, y0, x1, y1, n=60, dalga=18, seed=3, titreme=0.0):
    """tuvalde fırça darbesi / çizgi: yol ve kalınlıklar (titreme > 0: titreyen el)"""
    r = np.random.default_rng(seed); u = np.linspace(0, 1, n)
    xs = lerp(x0, x1, u); ys = lerp(y0, y1, u) + dalga * np.sin(u * math.pi * 1.6)
    if titreme: ys = ys + np.convolve(r.normal(0, 1, n), np.ones(5) / 5, 'same') * 6 * titreme
    wd = 16 + 6 * np.sin(u * math.pi) - 8 * np.clip((u - .85) / .15, 0, 1)
    return [(float(x), float(y)) for x, y in zip(xs, ys)], [float(w) for w in wd]

# ---------------- nesneler (x, y = tabanın ortası; ölçek s) ----------------
def ciz_pencere(p, x, y, s=1.0, gece=0.0):
    w, h = 200 * s, 260 * s
    p.poly([(x - w / 2, y - h), (x + w / 2, y - h), (x + w / 2, y), (x - w / 2, y)], fill=renk_ara(SKY_DAY, SKY_NIGHT, gece), w=7)
    p.line([(x, y - h), (x, y)], 6); p.line([(x - w / 2, y - h / 2), (x + w / 2, y - h / 2)], 6)
    if gece > .5: p.circle((x + w * .22, y - h * .75), 16 * s, fill=(240, 236, 210), outline=None)

def ciz_takvim(p, x, y, s=1.0, yil=1):
    w, h = 96 * s, 110 * s
    p.poly([(x - w / 2, y - h), (x + w / 2, y - h), (x + w / 2, y), (x - w / 2, y)], fill=(250, 247, 238), w=5)
    p.poly([(x - w / 2, y - h), (x + w / 2, y - h), (x + w / 2, y - h + 30 * s), (x - w / 2, y - h + 30 * s)], fill=RED, w=5)
    p.d.text((x - 14 * s, y - h + 4 * s), 'YIL', fill=(250, 247, 238), font=FONT.font_variant(size=int(20 * s)))
    t = str(int(yil)); f = FONT.font_variant(size=int(54 * s)); tw = p.d.textlength(t, font=f)
    p.d.text((x - tw / 2, y - h + 34 * s), t, fill=INK, font=f)

def ciz_duvar_tablolari(p, x, y, s=1.0):
    p.poly([(x - 60, y - 200), (x + 60, y - 200), (x + 60, y - 110), (x - 60, y - 110)], fill=GOLD, w=5)
    p.poly([(x - 46, y - 190), (x + 46, y - 190), (x + 46, y - 120), (x - 46, y - 120)], fill=(170, 200, 222), w=2)
    p.poly([(x - 50, y - 145), (x - 20, y - 165), (x + 10, y - 140), (x + 46, y - 160), (x + 46, y - 120), (x - 46, y - 120)], fill=(90, 130, 160), outline=None, jit=.5)
    p.circle((x + 22, y - 172), 9, fill=(240, 186, 80), outline=None)
    p.poly([(x - 36, y - 80), (x + 36, y - 80), (x + 36, y), (x - 36, y)], fill=WOOD, w=5)
    p.poly([(x - 26, y - 70), (x + 26, y - 70), (x + 26, y - 10), (x - 26, y - 10)], fill=(236, 214, 180), w=2)
    p.circle((x, y - 48), 12, outline=INK, w=3); p.line([(x - 14, y - 14), (x, y - 34), (x + 14, y - 14)], 3)

def ciz_eskizler(p, x, y, s=1.0):
    for dx, dy, a in ((0, 0, -6), (60, 30, 5)):
        cx, cy = x + dx, y + dy; ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        R = lambda u, v: (cx + u * ca - v * sa, cy + u * sa + v * ca)
        p.poly([R(-38, -48), R(38, -48), R(38, 48), R(-38, 48)], fill=(250, 247, 238), w=3)
        p.circle(R(0, -14), 12, outline=INK, w=3); p.line([R(0, -2), R(0, 26)], 3); p.line([R(-12, 40), R(0, 26), R(12, 40)], 3)
        p.circle(R(0, -44), 5, fill=RED, outline=None)

def ciz_yasli_tuvaller(p, x, y, s=1.0):
    for dx, w_, h_ in ((0, 120, 200), (40, 110, 170)):
        p.poly([(x + dx, y), (x + dx + w_, y), (x + dx + w_ + 26, y - h_), (x + dx + 26, y - h_)], fill=TAN if dx else CANVAS, w=5)

def ciz_firca_kavanozu(p, x, y, s=1.0):
    p.poly([(x - 34, y), (x + 34, y), (x + 40, y - 80), (x - 40, y - 80)], fill=(150, 160, 170), w=5)
    for i, c in enumerate([BLUE, RED, GOLD, GREEN]):
        p.line([(x - 20 + i * 14, y - 80), (x - 30 + i * 22, y - 190)], 6, WOOD); p.circle((x - 30 + i * 22, y - 194), 7, fill=c, outline=None)

def ciz_palet(p, x, y, s=1.0, h=140):
    p.poly([(x - 70, y), (x + 70, y), (x + 70, y - 14), (x - 70, y - 14)], fill=(196, 160, 110), w=4)   # sehpa
    for dx in (-60, 60): p.line([(x + dx, y), (x + dx, y + h)], 6)
    pts = [(x + 62 * math.cos(a), y - 24 + 22 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 16)[:-1]]
    p.poly(pts, fill=TAN, w=4)
    for i, c in enumerate([BLUE, RED, GOLD, GREEN]): p.circle((x - 34 + i * 22, y - 28 + (i % 2) * 8), 7, fill=c, outline=None)

def ciz_sovale(p, x, y, s=1.0, darbe=None, darbe_k=0.0):
    """şövale + tuval. darbe: (yol, kalınlık); darbe_k: 0..1 çizilen kısmı"""
    tw, th, ty = 250 * s, 340 * s, y - 520 * s                     # tuval şövale ayaklarının üstünde (ressam-klasik oranı)
    for a, b in (((x, ty - 40 * s), (x - 110 * s, y)), ((x, ty - 40 * s), (x + 110 * s, y)), ((x, ty - 40 * s), (x, y))): p.line([a, b], 8)
    p.line([(x - tw / 2 - 10, ty + th + 6), (x + tw / 2 + 10, ty + th + 6)], 10)
    p.poly([(x - tw / 2, ty), (x + tw / 2, ty), (x + tw / 2, ty + th), (x - tw / 2, ty + th)], fill=CANVAS, w=7)
    if darbe and darbe_k > 0: p.stroke(darbe[0], darbe[1], BLUE, darbe_k)
    return (x - tw / 2, ty, x + tw / 2, ty + th)

def ciz_masa(p, x, y, s=1.0, darbe=None, darbe_k=0.0):
    p.poly([(x - 210, y - 300), (x + 210, y - 300), (x + 210, y - 280), (x - 210, y - 280)], fill=WOOD, w=6)
    for dx in (-190, 190): p.line([(x + dx, y - 280), (x + dx, y)], 8)
    p.poly([(x - 110, y - 304), (x + 30, y - 310), (x + 34, y - 300), (x - 106, y - 296)], fill=CANVAS, w=3)
    if darbe and darbe_k > 0: p.stroke(darbe[0], darbe[1], BLUE, darbe_k)
    return (x - 110, y - 330, x + 30, y - 296)

def ciz_tabure(p, x, y, s=1.0):
    p.poly([(x - 60, y - 170), (x + 60, y - 170), (x + 60, y - 155), (x - 60, y - 155)], fill=WOOD, w=5)
    for dx in (-50, 50): p.line([(x + dx, y - 155), (x + dx * 1.2, y)], 7)

def ciz_sandalye(p, x, y, s=1.0):
    ciz_tabure(p, x, y, s); p.line([(x - 55, y - 170), (x - 60, y - 380)], 8); p.line([(x - 60, y - 380), (x - 60, y - 300)], 4)

def ciz_taht(p, x, y, s=1.0):
    p.poly([(x - 80, y - 170), (x + 80, y - 170), (x + 80, y), (x - 80, y)], fill=(150, 40, 50), w=6)
    p.poly([(x - 80, y - 170), (x - 60, y - 460), (x + 60, y - 460), (x + 80, y - 170)], fill=GOLD, w=6)

def ciz_kitaplik(p, x, y, s=1.0):
    p.poly([(x - 120, y - 520), (x + 120, y - 520), (x + 120, y), (x - 120, y)], fill=TAN, w=6)
    r = np.random.default_rng(2); renk = [BLUE, RED, GOLD, GREEN, WOOD]
    for i, yy in enumerate([y - 380, y - 240, y - 100]):
        p.line([(x - 114, yy), (x + 114, yy)], 6); bx = x - 108
        while bx < x + 100:
            bw = int(r.integers(18, 30)); p.poly([(bx, yy), (bx + bw, yy), (bx + bw, yy - int(r.integers(80, 120))), (bx, yy - 100)], fill=renk[int(r.integers(5))], w=3, jit=.4); bx += bw + 2

def ciz_lamba(p, x, y, s=1.0):
    p.line([(x, y), (x, y - 120)], 6); p.poly([(x - 50, y - 120), (x + 50, y - 120), (x + 30, y - 180), (x - 30, y - 180)], fill=GOLDL, w=5)

def ciz_kagitlar(p, x, y, s=1.0):
    for i in range(3): p.poly([(x - 40 + i * 30, y), (x + 40 + i * 30, y - 6), (x + 44 + i * 30, y - 16), (x - 36 + i * 30, y - 10)], fill=CANVAS, w=3)

def ciz_sutunlar(p, x, y, s=1.0):
    for dx in (-380, 380): p.poly([(x + dx - 40, y - 700), (x + dx + 40, y - 700), (x + dx + 40, y), (x + dx - 40, y)], fill=(230, 222, 205), w=6)

def ciz_perde(p, x, y, s=1.0):
    for dx in (-470, 410): p.poly([(x + dx, 120), (x + dx + 60, 120), (x + dx + 80, y), (x + dx - 10, y)], fill=(150, 40, 50), w=5)

def ciz_altin_cerceve(p, cx, cy, hw, hh, t=0.0, a=1.0, sparkle=True):
    if hw < 5: return
    p.poly([(cx - hw, cy - hh), (cx + hw, cy - hh), (cx + hw, cy + hh), (cx - hw, cy + hh)], fill=mix(GOLD, a), outline=mix(INK, a), w=5)
    iw, ih = hw * .78, hh * .7
    p.poly([(cx - iw, cy - ih), (cx + iw, cy - ih), (cx + iw, cy + ih), (cx - iw, cy + ih)], fill=mix((246, 226, 170), a), outline=mix((150, 110, 30), a), w=3)
    p.circle((cx + iw * .35, cy - ih * .3), ih * .25, fill=mix((240, 186, 80), a), outline=None)
    m = [(cx - iw, cy + ih), (cx - iw, cy + ih * .2), (cx - iw * .4, cy - ih * .35), (cx, cy + ih * .15), (cx + iw * .45, cy - ih * .15), (cx + iw, cy + ih * .3), (cx + iw, cy + ih)]
    p.poly(m, fill=mix((214, 170, 80), a), outline=None)
    for sx, sy in [(-1, -1), (1, -1), (1, 1), (-1, 1)]: p.circle((cx + sx * hw, cy + sy * hh), hw * .09, fill=mix(GOLDL, a), outline=mix(INK, a), w=3)
    if sparkle:
        for i in range(5):
            ph = (t * .9 + i * .37) % 1; s = math.sin(math.pi * ph) * hw * .12
            x = cx + hw * 1.15 * math.cos(i * 2.4 + 1); y = cy + hh * 1.2 * math.sin(i * 2.4 + 1)
            p.poly([(x, y - s * 2), (x + s * .4, y - s * .4), (x + s * 2, y), (x + s * .4, y + s * .4), (x, y + s * 2), (x - s * .4, y + s * .4), (x - s * 2, y), (x - s * .4, y - s * .4)], fill=mix(GOLDL, a), outline=None, jit=.3)

def ciz_balon(p, cx, cy, r, bas, a=1.0):
    """düşünce balonu: başın üstünden noktalarla yükselir"""
    for i, k in enumerate((.25, .5)):
        q = lp(bas, (cx - r * .6, cy + r * .7), k); p.circle(q, 10 + i * 8, fill=mix(CANVAS, a), outline=mix(INK, a), w=4)
    pts = []
    for i in range(48):
        u = i / 48 * 2 * math.pi; bump = 1 + .08 * math.sin(u * 8)
        pts.append((cx + r * 1.3 * bump * math.cos(u), cy + r * .8 * bump * math.sin(u)))
    p.poly(pts, fill=mix(CANVAS, a), outline=mix(INK, a), w=5, jit=.6)

def ciz_terazi(p, cx, cy, egim, sol, sag, a=1.0):
    """terazi: egim derece (+ sağ aşağı). sol/sag: kefelerdeki nesne adı"""
    p.poly([(cx - 90, cy + 520), (cx + 90, cy + 520), (cx + 40, cy + 480), (cx - 40, cy + 480)], fill=GOLD, w=5)
    p.line([(cx, cy + 480), (cx, cy - 20)], 10); p.circle((cx, cy - 30), 16, fill=GOLD, outline=INK, w=4)
    e = math.radians(egim); L = 330
    A, B = (cx - L * math.cos(e), cy - 20 - L * math.sin(e)), (cx + L * math.cos(e), cy - 20 + L * math.sin(e))
    p.line([A, B], 9)
    for (ux, uy), ad in ((A, sol), (B, sag)):
        ky = uy + 260
        p.line([(ux, uy), (ux - 110, ky)], 3); p.line([(ux, uy), (ux + 110, ky)], 3)
        p.poly([(ux - 130, ky), (ux + 130, ky), (ux + 100, ky + 30), (ux - 100, ky + 30)], fill=GOLDL, w=5)
        if ad in ('bos_tuval', 'bos_sayfa'):
            p.poly([(ux - 70, ky - 8), (ux + 70, ky - 8), (ux + 70, ky - 140), (ux - 70, ky - 140)], fill=CANVAS, w=5)
            p.d.text((ux - 12, ky - 120), '?', fill=mix(INK, .35), font=FONT.font_variant(size=60))
        elif ad in ('darbe', 'yazili_sayfa'):
            p.poly([(ux - 70, ky - 8), (ux + 70, ky - 8), (ux + 70, ky - 140), (ux - 70, ky - 140)], fill=CANVAS, w=5)
            yol, wd = darbe_yolu(ux - 50, ky - 50, ux + 50, ky - 100, n=30, dalga=12, seed=5)
            p.stroke(yol, [w * .7 for w in wd], BLUE)

FONT = None
def init(font):
    global FONT; FONT = font

NESNELER = {k[4:]: v for k, v in globals().items() if k.startswith('ciz_')}
