# Ressam (defter açılışlı) — ressam-klasik sahnelerinin kopyası. Farklar: stüdyo baştan kurulu gelir (açılıştaki 360° kamera
# geçişi buraya bağlanır), palet ve fırça büyük ve açıkça görünür. Kareler OFS kadar kaydırılarak yazılır (açılış kareleri önde).
import numpy as np, math, subprocess, sys, json
from PIL import Image, ImageDraw, ImageFont
from multiprocessing import Pool

W, H, FPS = 1080, 1920, 24
OY = 70
PAPER = (239, 231, 215); INK = (43, 38, 34); BLUE = (47, 109, 181)
GOLD = (205, 160, 55); GOLDL = (238, 210, 128); CANVAS = (251, 248, 241)
GREY = (150, 145, 138); TAN = (222, 203, 168); SUN = (232, 150, 84)

# ---------------- zamanlama ( / = .45 sn, // = 1.0 sn, /// = 2.0 sn ) ----------------
GROUPS = [
    (["Ressam,", "dünyanın en kusursuz tablosunu", "yapma hayaliyle"], 1.0),
    (["fırçasına dokunmadı", "ve ömrünü tüketti."], 2.0),
    (["Oysa sıradan bir", "fırça darbesi bile,"], 1.0),
    (["hiç atılmamış bir hamleden", "daha değerlidir."], 2.0),
    (["Mükemmellik,", "eylemsizliğin uydurduğu", "en büyük yalandır;"], 1.0),
    (["hakikat ise o titreyen elin", "attığı ilk çizgidir."], 0.0),
]
LEAD, SLASH, TAIL = 1.6, 0.45, 5.5
T, C, E = [], [], []          # grup başı, parça başları, konuşma sonu
t = LEAD
for chunks, pause in GROUPS:
    T.append(t); cs = []
    for i, ch in enumerate(chunks):
        cs.append(t); t += 0.6 + 0.36 * len(ch.split())
        if i < len(chunks) - 1: t += SLASH
    C.append(cs); E.append(t); t += pause
DUR = E[-1] + TAIL
import os
KS = os.environ.get('KARAKTERSIZ')   # 1: çöp adamları çizme (eklemli karakterler ayrı katmanda, stories/ressam-klasik/cizgi.js)
if os.environ.get('REC'):   # kendi ses kaydına hizalı zamanlama (retime.py)
    _j = json.load(open('timing_rec.json')); T, C, E, DUR = _j['T'], _j['C'], _j['E'], _j['DUR']
KEY = {"kusursuz", "dokunmadı", "sıradan", "değerlidir", "mükemmellik", "yalandır", "titreyen", "ilk", "çizgidir"}

def clamp(x, a=0., b=1.): return max(a, min(b, x))
def seg(t, a, b): return clamp((t - a) / (b - a)) if b > a else float(t >= a)
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def lerp(a, b, x): return a + (b - a) * x
def lp(p, q, x): return (lerp(p[0], q[0], x), lerp(p[1], q[1], x))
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

# ---------------- kalem (titreşen çizgi) ----------------
def partial(pts, f):
    if f >= 1: return list(pts)
    if f <= 0 or len(pts) < 2: return []
    d = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]; L = sum(d) * f; out = [pts[0]]
    for i, s in enumerate(d):
        if L <= s:
            out.append(lp(pts[i], pts[i + 1], L / s if s else 0)); return out
        L -= s; out.append(pts[i + 1])
    return out

class Pen:
    def __init__(s, d, seed): s.d = d; s.r = np.random.default_rng(seed)
    def j(s, p, a=1.8): return (p[0] + s.r.normal(0, a), p[1] + OY + s.r.normal(0, a))
    def line(s, pts, w=8, c=INK, jit=1.8, frac=1.0):
        pts = partial(pts, frac)
        if len(pts) < 2: return
        pts = [s.j(p, jit) for p in pts]; s.d.line(pts, fill=c, width=int(w), joint='curve')
        for p in (pts[0], pts[-1]): s.d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=c)
    def poly(s, pts, fill=None, outline=INK, w=6, jit=1.2):
        pts = [s.j(p, jit) for p in pts]
        if fill: s.d.polygon(pts, fill=fill)
        if outline: s.d.line(pts + [pts[0]], fill=outline, width=int(w), joint='curve')
    def circle(s, c, r, fill=None, outline=INK, w=6, frac=1.0):
        n = 40; k = s.r.normal(0, 1, 3)
        a = np.linspace(-math.pi / 2, -math.pi / 2 + 2 * math.pi * frac, max(2, int(n * frac) + 1))
        pts = [(c[0] + (r + k[0] * math.sin(2 * t + k[1])) * math.cos(t), c[1] + (r + k[0] * math.sin(2 * t + k[2])) * math.sin(t)) for t in a]
        pts = [s.j(p, .5) for p in pts]
        if fill and frac >= 1: s.d.polygon(pts, fill=fill)
        if outline: s.d.line(pts, fill=outline, width=int(w), joint='curve')
    def stroke(s, pts, widths, c=BLUE, frac=1.0):
        """fırça darbesi: kalınlığı değişen dolu şerit"""
        n = len(pts); m = max(2, int(n * frac))
        if frac <= 0: return
        P = np.array(pts[:m], float); P[:, 1] += OY; Wd = np.array(widths[:m])
        tg = np.gradient(P, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None] + 1e-9
        nr = np.stack([-tg[:, 1], tg[:, 0]], 1)
        left = P + nr * Wd[:, None] / 2; right = P - nr * Wd[:, None] / 2
        s.d.polygon([tuple(p) for p in left] + [tuple(p) for p in right[::-1]], fill=c)
        for p, w in ((P[0], Wd[0]), (P[-1], Wd[-1])): s.d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=c)

def ik(sh, tg, l1, l2, bend=1):
    dx, dy = tg[0] - sh[0], tg[1] - sh[1]; d = clamp(math.hypot(dx, dy), 1, l1 + l2 - .01)
    base = math.atan2(dy, dx); a = math.acos(clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1))
    el = (sh[0] + l1 * math.cos(base + bend * a), sh[1] + l1 * math.sin(base + bend * a))
    hd = (sh[0] + d * math.cos(base), sh[1] + d * math.sin(base))
    return el, hd

def stick(pen, P, col=INK, w=9, r=40, frac=1.0):
    """P: noktalar sözlüğü; frac: çizilerek belirme"""
    f = lambda a, b: seg(frac, a, b)
    pen.line([P['hip'], P['kneeL'], P['footL']], w, col, frac=f(0, .3))
    pen.line([P['hip'], P['kneeR'], P['footR']], w, col, frac=f(.1, .4))
    pen.line([P['hip'], P['neck']], w, col, frac=f(.3, .55))
    pen.line([P['neck'], P['elbL'], P['handL']], w - 1, col, frac=f(.5, .75))
    pen.line([P['neck'], P['elbR'], P['handR']], w - 1, col, frac=f(.55, .8))
    if frac >= .8: pen.circle(P['head'], r, fill=col if frac >= .97 else None, outline=col, w=5, frac=f(.8, .97))

def head_at(neck, toward, r):
    dx, dy = toward[0] - neck[0], toward[1] - neck[1]; L = math.hypot(dx, dy)
    return (neck[0] + dx / L * (r + 6), neck[1] + dy / L * (r + 6))

# ---------------- STÜDYO (grup 1-3) ----------------
FLOOR = 1250
def painter_pose(age):
    y = dict(hip=(300, 1062), neck=(308, 896), kneeL=(392, 1060), footL=(394, FLOOR), kneeR=(382, 1066), footR=(372, FLOOR),
             elbL=(386, 1046), handL=(352, 900), elbR=(336, 992), handR=(388, 1044))
    o = dict(hip=(298, 1062), neck=(352, 930), kneeL=(392, 1060), footL=(394, FLOOR), kneeR=(382, 1066), footR=(372, FLOOR),
             elbL=(390, 1050), handL=(402, 958), elbR=(344, 1016), handR=(380, 1058))
    P = {k: lp(y[k], o[k], age) for k in y}
    P['head'] = head_at(P['neck'], lp((316, 800), (420, 880), age), 40)
    return P

def stroke_path(x0, y0, x1, y1, bow, n, seed, wmax, wob):
    r = np.random.default_rng(seed); s = np.linspace(0, 1, n)
    noise = np.cumsum(r.normal(0, 1, n)); noise = (noise - np.linspace(noise[0], noise[-1], n)) * wob
    pts = [(lerp(x0, x1, u), lerp(y0, y1, u) - bow * math.sin(math.pi * u) + noise[i]) for i, u in enumerate(s)]
    wn = np.convolve(r.normal(0, 1, n), np.ones(7) / 7, 'same')
    widths = [max(3, wmax * (0.55 + .45 * math.sin(math.pi * min(1, u * 1.15)) ** .5) * (1 + .18 * wn[i]) * (1 - .6 * max(0, u - .85) / .15)) for i, u in enumerate(s)]
    return pts, widths
STROKE3 = stroke_path(562, 1030, 800, 860, 46, 90, 7, 26, 1.2)

def easel(pen, rev, canvas_fill=CANVAS):
    pen.line([(560, FLOOR), (680, 560)], 8, frac=rev); pen.line([(800, FLOOR), (680, 560)], 8, frac=rev)
    pen.line([(680, 560), (712, FLOOR)], 6, mix(INK, .55), frac=rev)
    if rev > .4:
        a = seg(rev, .4, 1)
        pen.poly([(500, 640), (860, 640), (860, 1080), (500, 1080)], fill=mix(canvas_fill, a), outline=mix(INK, a), w=7)
        pen.line([(510, 1088), (850, 1088)], 9, mix(INK, a))

def atolye_esyalari(pen):
    """ressamın atölyesi: başkalarının ve kendi eski tabloları, eskizler, fırça kavanozları, boya tüpleri, yaslanmış tuvaller"""
    RED, GREEN, WOOD = (176, 64, 52), (70, 140, 90), (150, 104, 60)
    # sağ duvar: iki çerçeveli tablo
    pen.poly([(886, 520), (1044, 520), (1044, 660), (886, 660)], fill=GOLD, outline=INK, w=5)
    pen.poly([(900, 534), (1030, 534), (1030, 646), (900, 646)], fill=(170, 200, 222), outline=None)
    pen.poly([(900, 610), (940, 584), (980, 602), (1030, 578), (1030, 646), (900, 646)], fill=(80, 120, 160), outline=None)
    pen.circle((990, 562), 12, fill=SUN, outline=None)
    pen.poly([(904, 700), (1010, 700), (1010, 820), (904, 820)], fill=WOOD, outline=INK, w=5)
    pen.poly([(916, 712), (998, 712), (998, 808), (916, 808)], fill=(236, 214, 180), outline=None)
    pen.circle((957, 748), 18, fill=(214, 170, 130), outline=INK, w=3); pen.line([(934, 808), (957, 772), (980, 808)], 4, (120, 84, 52))
    # raf: fırça kavanozları ve boya tüpleri
    pen.line([(872, 930), (1056, 930)], 8, WOOD)
    for x0, cc in ((890, (200, 200, 205)), (960, (190, 210, 220))):
        pen.poly([(x0, 928), (x0 + 44, 928), (x0 + 40, 872), (x0 + 4, 872)], fill=cc, outline=INK, w=4)
        for i, c in enumerate([BLUE, RED, GOLD]):
            pen.line([(x0 + 10 + i * 12, 872), (x0 + 2 + i * 18, 812)], 5, WOOD); pen.circle((x0 + 2 + i * 18, 808), 6, fill=c, outline=None)
    for i, c in enumerate([RED, GREEN, BLUE]): pen.poly([(1016 + i * 0, 926 - i * 14), (1050, 920 - i * 14), (1050, 910 - i * 14), (1016, 916 - i * 14)], fill=c, outline=INK, w=2)
    # sol duvar: bantla tutturulmuş eskizler
    for (x, y, a) in ((70, 650, -6), (150, 690, 5)):
        c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
        q = [(x + px * c - py * s_, y + px * s_ + py * c) for px, py in ((0, 0), (96, 0), (96, 122), (0, 122))]
        pen.poly(q, fill=(250, 247, 238), outline=INK, w=3)
        pen.line([(q[0][0] + 30, q[0][1] - 4), (q[0][0] + 66, q[0][1] - 2)], 10, (232, 218, 170), jit=.3)
        pen.circle((q[0][0] + 48, q[0][1] + 44), 14, outline=(110, 110, 130), w=3)
        pen.line([(q[0][0] + 48, q[0][1] + 58), (q[0][0] + 48, q[0][1] + 96)], 3, (110, 110, 130))
    # zemin: yaslanmış tuvaller (arkaları dönük), fırça kovası, boya tüpleri ve bez
    for x0, w_, h_ in ((900, 150, 200), (944, 120, 150)):
        q = [(x0, FLOOR), (x0 + w_, FLOOR), (x0 + w_ + 24, FLOOR - h_), (x0 + 24, FLOOR - h_)]
        pen.poly(q, fill=(214, 186, 140), outline=INK, w=5)
        pen.line([(x0 + 12, FLOOR - h_ / 2), (x0 + w_ + 12, FLOOR - h_ / 2)], 4, WOOD)
    pen.poly([(60, FLOOR), (130, FLOOR), (138, 1170), (52, 1170)], fill=(150, 160, 170), outline=INK, w=4)
    for i, c in enumerate([GREEN, BLUE, RED, GOLD]): pen.line([(70 + i * 16, 1170), (60 + i * 22, 1080)], 6, WOOD); pen.circle((60 + i * 22, 1076), 7, fill=c, outline=None)
    pen.poly([(520, FLOOR - 2), (600, FLOOR - 10), (612, FLOOR - 2)], fill=(236, 230, 214), outline=INK, w=3)
    pen.poly([(600, FLOOR - 4), (640, FLOOR - 10), (642, FLOOR - 2), (602, FLOOR)], fill=RED, outline=INK, w=2)

def studio(t, d):
    pen = Pen(d, int(t * 8))
    rev = 1.0
    pen.line([(50, FLOOR), (1030, FLOOR)], 7)
    atolye_esyalari(Pen(d, 77))
    # pencere: zaman akışı
    days = 2.4 * max(0, min(t, E[1]) - T[1]) if t > T[1] else 0
    ph = days % 1; night = 0.5 - 0.5 * math.cos(2 * math.pi * ph)
    wa = 1.0
    if wa > 0:
        sky = mix(tuple(int(lerp(a_, b_, night)) for a_, b_ in zip((210, 224, 233), (58, 66, 92))), wa)
        pen.poly([(90, 330), (330, 330), (330, 580), (90, 580)], fill=sky, outline=mix(INK, wa), w=7)
        if t > T[1] and t < E[1] + .5:
            ang = math.pi * (ph * 2 % 1); cx = 100 + 220 * (ph * 2 % 1); cy = 560 - 190 * math.sin(ang)
            body = (238, 196, 92) if ph < .5 else (235, 232, 220)
            if 100 < cx < 320 and cy < 570: pen.circle((cx, max(345, cy)), 20, fill=body, outline=None)
        pen.line([(210, 334), (210, 576)], 6, mix(INK, wa)); pen.line([(94, 455), (326, 455)], 6, mix(INK, wa))
        # takvim
        yr = 1 + int(58 * ease(seg(t, T[1] + .2, E[1] - .3)))
        pen.poly([(880, 330), (1000, 330), (1000, 470), (880, 470)], fill=mix((250, 246, 236), wa), outline=mix(INK, wa), w=6)
        pen.d.rectangle([882, 332 + OY, 998, 366 + OY], fill=mix((176, 64, 52), wa))
        fnt = FY.font_variant(size=60) if False else FY
        txt = str(yr); tw = d.textlength(txt, font=fnt)
        d.text((940 - tw / 2, 372 + OY), txt, font=fnt, fill=mix(INK, wa))
        tws = d.textlength("YIL", font=FS); d.text((940 - tws / 2, 336 + OY), "YIL", font=FS, fill=mix((250, 246, 236), wa))
        # takvim yaprakları uçuşu
        if T[1] < t < E[1] - .3:
            for k in range(3):
                u = ((t - T[1]) * 2.2 + k / 3) % 1
                px, py = 940 - 260 * u + 40 * math.sin(6 * u + k), 400 + 520 * u * u
                ang = 3 * u + k; c, s_ = math.cos(ang), math.sin(ang)
                q = [(px + 24 * c - 16 * s_, py + 24 * s_ + 16 * c), (px - 24 * c - 16 * s_, py - 24 * s_ + 16 * c), (px - 24 * c + 16 * s_, py - 24 * s_ - 16 * c), (px + 24 * c + 16 * s_, py + 24 * s_ - 16 * c)]
                pen.poly(q, fill=mix((250, 246, 236), 1 - u), outline=mix(INK, (1 - u) * .7), w=3)
    easel(pen, rev)
    # tabure + yan sehpa + palet + fırça
    pen.line([(240, 1072), (356, 1072)], 9, frac=rev); pen.line([(256, 1072), (240, FLOOR)], 7, frac=rev); pen.line([(340, 1072), (356, FLOOR)], 7, frac=rev)
    pen.line([(388, 1150), (500, 1150)], 8, frac=rev); pen.line([(400, 1150), (394, FLOOR)], 6, frac=rev); pen.line([(488, 1150), (494, FLOOR)], 6, frac=rev)
    tpick = T[2] + 1.15
    if rev > .6:
        # palet (büyük, böbrek biçimli, başparmak deliği) + üstünde duran fırça: metindeki "fırça" sahnede görünsün
        pal = [(372, 1140), (380, 1112), (412, 1094), (462, 1090), (506, 1100), (522, 1120), (510, 1142), (470, 1150), (410, 1150)]
        pen.poly(pal, fill=(214, 186, 140), outline=INK, w=5)
        pen.circle((400, 1128), 9, fill=(239, 231, 215), outline=INK, w=3)
        for i, cc in enumerate([BLUE, (190, 70, 55), GOLD, (70, 140, 90), (250, 246, 236)]):
            pen.circle((432 + i * 18, 1108 + (i % 2) * 8), 8, fill=cc, outline=None)
        if t < tpick:                       # fırça: sapı ahşap, ucu mavi; yenisi gelip alana kadar yerinde
            pen.line([(420, 1138), (520, 1088)], 7, (150, 104, 60))
            pen.line([(512, 1092), (526, 1085)], 7, (190, 190, 186))
            pen.circle((532, 1082), 7, fill=BLUE, outline=None)
        # örümcek ağı (fırça ile sehpa ayağı arasında)
        cob = ease(seg(t, T[1] + .6, E[1])) * (1 - seg(t, tpick, tpick + .15))
        if cob > 0:
            cw = mix(GREY, cob)
            for k in range(5):
                a = k / 4; pen.line([(470, 1120), lp((412, 1170), (412, 1240), a)], 2, cw, jit=.5)
            for rr in (.35, .65, .9):
                pen.line([lp((470, 1120), lp((412, 1170), (412, 1240), k / 4), rr) for k in range(5)], 2, cw, jit=.5)
            # toz
            for k in range(6):
                pen.d.ellipse([500 + k * 55, 1090 + OY + (k % 2) * 4, 504 + k * 55, 1094 + OY + (k % 2) * 4], fill=mix(GREY, cob * .7))
    # ressam
    age = ease(seg(t, T[1] - .2, C[1][1] + .4))
    fade = 1 - ease(seg(t, C[1][1] + .3, E[1] + .2))
    if fade > 0 and not KS:
        P = painter_pose(age)
        bob = math.sin(t * 2.0) * 3 * (1 - age)
        P = {k: (v[0], v[1] + (bob if k in ('head', 'neck') else 0)) for k, v in P.items()}
        col = mix(lp(INK, GREY, age) if False else INK, fade)
        col = mix(tuple(int(lerp(INK[i], 112, age * .6)) for i in range(3)), fade)
        stick(pen, P, col, 9, 40, frac=ease(seg(t, .7, 1.9)))
        if age > .2 and t > 1.9:   # sakal
            hx, hy = P['head']; b = seg(age, .2, 1) * fade
            for k in range(5):
                pen.line([(hx - 18 + k * 9, hy + 26), (hx - 14 + k * 8 + 4, hy + 34 + 30 * b)], 4, mix((235, 232, 226), b * .9, base=col), jit=.6)
    # düşünce balonu: kusursuz tablo
    ba = ease(seg(t, C[0][1] - .3, C[0][1] + .7)) * (1 - ease(seg(t, E[1] - .2, E[1] + .3)))
    if ba > 0:
        for i, (x, y, r) in enumerate([(392, 790, 10), (430, 730, 15), (476, 664, 21)]):
            if ba > i * .2: pen.circle((x, y), r, fill=mix(CANVAS, ba), outline=mix(INK, ba), w=4)
        k = ease(seg(ba, .45, 1))
        if k > 0:
            cx, cy, rx, ry = 640, 420, 190 * k, 135 * k
            n = 13; pts = []
            for i in range(n * 6):
                a = 2 * math.pi * i / (n * 6); bump = 1 + .09 * abs(math.sin(n * a / 2))
                pts.append((cx + rx * bump * math.cos(a), cy + ry * bump * math.sin(a)))
            pen.poly(pts, fill=mix(CANVAS, ba), outline=mix(INK, ba), w=5, jit=.6)
            golden_frame(pen, cx, cy, 118 * k, 82 * k, t, ba * k)

def golden_frame(pen, cx, cy, hw, hh, t, a, sparkle=True):
    if hw < 5: return
    pen.poly([(cx - hw, cy - hh), (cx + hw, cy - hh), (cx + hw, cy + hh), (cx - hw, cy + hh)], fill=mix(GOLD, a), outline=mix(INK, a), w=5)
    iw, ih = hw * .78, hh * .7
    sky = mix((246, 226, 170), a)
    pen.poly([(cx - iw, cy - ih), (cx + iw, cy - ih), (cx + iw, cy + ih), (cx - iw, cy + ih)], fill=sky, outline=mix((150, 110, 30), a), w=3)
    pen.circle((cx + iw * .35, cy - ih * .3), ih * .25, fill=mix((240, 186, 80), a), outline=None)
    m = [(cx - iw, cy + ih), (cx - iw, cy + ih * .2), (cx - iw * .4, cy - ih * .35), (cx, cy + ih * .15), (cx + iw * .45, cy - ih * .15), (cx + iw, cy + ih * .3), (cx + iw, cy + ih)]
    pen.poly(m, fill=mix((214, 170, 80), a), outline=None)
    for sx, sy in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
        pen.circle((cx + sx * hw, cy + sy * hh), hw * .09, fill=mix(GOLDL, a), outline=mix(INK, a), w=3)
    if sparkle:
        for i in range(5):
            ph = (t * .9 + i * .37) % 1; s = math.sin(math.pi * ph) * hw * .12
            x = cx + hw * 1.15 * math.cos(i * 2.4 + 1); y = cy + hh * 1.2 * math.sin(i * 2.4 + 1)
            pen.poly([(x, y - s * 2), (x + s * .4, y - s * .4), (x + s * 2, y), (x + s * .4, y + s * .4), (x, y + s * 2), (x - s * .4, y + s * .4), (x - s * 2, y), (x - s * .4, y - s * .4)],
                     fill=mix(GOLDL, a), outline=None, jit=.3)

def walker(x, phase, amp, s=1.0):
    TH = SH = 80 * s; TR = 130 * s
    la = amp * math.sin(phase); ra = -la
    def leg(a):
        th = math.radians(a); kn = (TH * math.sin(th), TH * math.cos(th))
        sh = math.radians(a - 18 * max(0, math.sin(phase + (0 if a == la else math.pi))) * (amp > 0))
        return kn, (kn[0] + SH * math.sin(sh), kn[1] + SH * math.cos(sh))
    (kL, fL), (kR, fR) = leg(la), leg(ra)
    hipy = FLOOR - max(fL[1], fR[1])
    hip = (x, hipy); neck = (x + 4, hipy - TR)
    return dict(hip=hip, neck=neck, kneeL=(x + kL[0], hipy + kL[1]), footL=(x + fL[0], hipy + fL[1]),
                kneeR=(x + kR[0], hipy + kR[1]), footR=(x + fR[0], hipy + fR[1]))

def newcomer(pen, t):
    """sıradan biri gelir, fırçayı alır, tek darbe vurur"""
    t0 = T[2]
    if t < t0: return
    s3 = max(C[2][1], t0 + 1.95); dur3 = 1.4
    tb = 0
    if t < t0 + 1.1:
        u = ease(seg(t, t0, t0 + 1.1)); x = lerp(-80, 432, u); P = walker(x, (t - t0) * 10, 24)
        P['elbL'], P['handL'] = (x - 24, P['neck'][1] + 70), (x - 14, P['neck'][1] + 150)
        P['elbR'], P['handR'] = (x + 26, P['neck'][1] + 72), (x + 20, P['neck'][1] + 150)
        brush = None
    elif t < s3:
        u = ease(seg(t, t0 + 1.4, t0 + 1.9)); x = lerp(432, 440, u)
        P = walker(x, (t - t0) * 8, 12 * (0 < u < 1))
        if t < t0 + 1.4:  # eğilip fırçayı al
            k = math.sin(math.pi * seg(t, t0 + 1.1, t0 + 1.4)); hand = lp((x + 30, P['neck'][1] + 140), (468, 1128), k)
        else: hand = (x + 50, P['neck'][1] + 40)
        P['elbR'], P['handR'] = ik(P['neck'], hand, 80, 80, -1)
        P['elbL'], P['handL'] = (x - 22, P['neck'][1] + 72), (x - 12, P['neck'][1] + 150)
        brush = (P['handR'], (P['handR'][0] + 40, P['handR'][1] - 70)) if t > t0 + 1.25 else None
    else:
        k = ease(seg(t, s3, s3 + dur3)); pts, ws = STROKE3; i = int(k * (len(pts) - 1)); tip = pts[i]
        back = ease(seg(t, s3 + dur3 + .3, s3 + dur3 + 1.0))
        x = lerp(440, 530, k); x = lerp(x, 360, back)
        P = walker(x, (t - s3) * 9, 10 * (0 < k < 1) + 20 * (0 < back < 1))
        if back <= 0:
            hand = (tip[0] - 80, tip[1] + 95)
            P['elbR'], P['handR'] = ik(P['neck'], hand, 80, 80, 1)
            brush = (P['handR'], tip)
        else:
            P['elbR'], P['handR'] = ik(P['neck'], (x + 60, P['neck'][1] + 30), 80, 80, 1)
            brush = (P['handR'], (P['handR'][0] + 50, P['handR'][1] - 60))
        P['elbL'], P['handL'] = (x - 30, P['neck'][1] + 60), (x - 20, P['neck'][1] + 138)
    P['head'] = (P['neck'][0] + (8 if t > t0 + 1.1 else 4), P['neck'][1] - 46)
    stick(pen, P, INK, 9, 38)
    if brush:
        pen.line([brush[0], brush[1]], 6, (150, 104, 60))
        pen.circle(brush[1], 6, fill=BLUE, outline=None)

def scene_studio(t, d):
    studio(t, d)
    pen = Pen(d, int(t * 8) + 99)
    if t > T[2]:
        s3 = max(C[2][1], T[2] + 1.95)
        k = ease(seg(t, s3, s3 + 1.4)); pts, ws = STROKE3
        if k > 0: pen.stroke(pts, ws, BLUE, k)
        if not KS: newcomer(pen, t)
    elif t <= T[2] + 1.25:
        pass
    if t < T[2] + 1.25 + (0 if t > T[2] else 99):   # sehpadaki fırça
        pen.line([(424, 1124), (500, 1104)], 6, (150, 104, 60)); pen.circle((424, 1124), 5, fill=mix(BLUE, .5), outline=None)

# ---------------- TERAZİ (grup 4) ----------------
def scene_scale(t, d):
    pen = Pen(d, int(t * 8) + 7)
    t0 = T[3]; rev = ease(seg(t, t0, t0 + .7))
    pen.line([(140, FLOOR), (940, FLOOR)], 7)
    pen.poly([(470, FLOOR), (610, FLOOR), (560, 1200), (520, 1200)], fill=(214, 186, 140), outline=INK, w=6)
    pen.line([(540, 1200), (540, 640)], 10, frac=rev)
    x = t - C[3][1]
    th = 0 if x < 0 else 13 * (1 - math.exp(-3.2 * x) * math.cos(8 * x))
    land = [t0 + .55, C[3][0] + 1.3]
    for k, tl in enumerate(land):  # konarken küçük sallantı
        if t > tl: th += (-1 if k == 0 else 1) * 3.5 * math.exp(-5 * (t - tl)) * math.sin(14 * (t - tl))
    a = math.radians(th); L = 300
    pl = (540 - L * math.cos(a), 640 - L * math.sin(a)); pr = (540 + L * math.cos(a), 640 + L * math.sin(a))
    if rev > .5:
        pen.line([pl, pr], 10); pen.circle((540, 640), 16, fill=GOLD, outline=INK, w=5)
        pen.poly([(540, 600), (556, 628), (524, 628)], fill=INK, outline=None)
    for side, p in ((0, pl), (1, pr)):
        if rev < .6: continue
        py = p[1] + 260
        pen.line([p, (p[0] - 110, py)], 3); pen.line([p, (p[0] + 110, py)], 3)
        bowl = [(p[0] - 130 + 260 * i / 16, py + 34 * math.sin(math.pi * i / 16)) for i in range(17)]
        pen.poly(bowl, fill=(214, 186, 140), outline=INK, w=6)
        tl = land[side]; u = seg(t, tl - .45, tl); dy = -380 * (1 - u * u)
        if t > tl - .45:
            cx, cy = p[0], py - 70 + dy
            pen.poly([(cx - 75, cy - 58), (cx + 75, cy - 58), (cx + 75, cy + 58), (cx - 75, cy + 58)], fill=CANVAS, outline=INK, w=6)
            if side == 1:
                pts, ws = stroke_path(cx - 55, cy + 30, cx + 52, cy - 30, 18, 40, 7, 13, .6)
                pen.stroke(pts, ws, BLUE)
            else:
                pen.d.text((cx - 14, cy - 40 + OY), "?", font=FB, fill=mix(INK, .25))

# ---------------- SERAP: KUSURSUZ TABLO PARÇALANIR (grup 5) ----------------
SHARDS = None
def scene_mirage(t, d, img):
    pen = Pen(d, int(t * 8) + 3)
    t0 = T[4]; tc = C[4][2] + .15; tb = tc + .75
    st = ease(seg(t, C[4][1], C[4][1] + .8))
    if st > 0:   # eylemsizlik: boş tabure ve ondan yükselen düşünce
        pen.line([(470, 1180), (610, 1180)], 9, mix(INK, st)); pen.line([(488, 1180), (470, FLOOR)], 7, mix(INK, st)); pen.line([(592, 1180), (610, FLOOR)], 7, mix(INK, st))
        pen.line([(380, FLOOR), (700, FLOOR)], 6, mix(INK, st))
        for i, (y, r) in enumerate([(1120, 10), (1060, 15), (995, 21)]):
            if st > i * .25: pen.circle((540 + 8 * math.sin(t * 2 + i), y), r, fill=CANVAS, outline=INK, w=4)
    a = ease(seg(t, t0, t0 + .6))
    bob = 12 * math.sin(t * 1.7)
    cx, cy = 540, 640 + bob
    if t < tb:
        layer = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(layer)
        lp_ = Pen(ld, int(t * 8) + 5)
        golden_frame(lp_, cx, cy, 300 * (.85 + .15 * a), 240 * (.85 + .15 * a), t, 1.0)
        if t > tc:   # çatlaklar
            k = ease(seg(t, tc, tc + .5)); r = np.random.default_rng(11)
            for j in range(9):
                ang = j * 2 * math.pi / 9 + r.normal(0, .25); pts = [(cx, cy)]; p = (cx, cy)
                for s in range(6):
                    ang += r.normal(0, .35); p = (p[0] + 62 * math.cos(ang), p[1] + 50 * math.sin(ang)); pts.append(p)
                lp_.line(pts, 5, INK, jit=.4, frac=k)
        if a < 1:
            al = np.asarray(layer).copy(); al[:, :, 3] = (al[:, :, 3] * a).astype(np.uint8); layer = Image.fromarray(al)
        img.alpha_composite(layer)
        if t > tc: shatter_cache(layer, cx, cy)
    else:   # parçalar düşer
        x = t - tb
        for (box, v, w0, pc) in SHARDS:
            g = 1400; dx = v[0] * x; dy = v[1] * x + .5 * g * x * x
            al = 1 - seg(x, .5, 1.5)
            if al <= 0: continue
            pp = pc.rotate(w0 * x * 60, expand=True, resample=Image.BICUBIC)
            if al < 1:
                arr = np.asarray(pp).copy(); arr[:, :, 3] = (arr[:, :, 3] * al).astype(np.uint8); pp = Image.fromarray(arr)
            cxp = (box[0] + box[2]) / 2 + dx; cyp = (box[1] + box[3]) / 2 + dy
            img.alpha_composite(pp, (int(cxp - pp.width / 2), int(cyp - pp.height / 2)))
        # toz
        r = np.random.default_rng(4)
        for k in range(40):
            px = cx + r.normal(0, 160) + r.normal(0, 60) * x; py = cy + OY + r.normal(0, 130) + 300 * x * r.uniform(.3, 1)
            al = 1 - seg(x, .2, 1.4)
            if al > 0: ImageDraw.Draw(img).ellipse([px - 3, py - 3, px + 3, py + 3], fill=mix(GOLD, al) + (255,))

_last_layer = {}
def shatter_cache(layer, cx, cy):
    _last_layer['l'] = (layer, cx, cy)

def build_shards():
    """parçalanma anındaki çatlak çerçeveyi döşeme parçalarına böl"""
    global SHARDS
    tc = C[4][2] + .15; tb = tc + .75
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    scene_mirage(tb - 1e-3, d, img)
    layer, cx, cy = _last_layer['l']
    r = np.random.default_rng(21); SHARDS = []
    x0, y0, x1, y1 = cx - 320, cy - 260 + OY, cx + 320, cy + 260 + OY
    nx, ny = 5, 6
    for i in range(nx):
        for j in range(ny):
            bx0 = int(x0 + (x1 - x0) * i / nx); bx1 = int(x0 + (x1 - x0) * (i + 1) / nx)
            by0 = int(y0 + (y1 - y0) * j / ny); by1 = int(y0 + (y1 - y0) * (j + 1) / ny)
            pc = layer.crop((bx0, by0, bx1, by1))
            if np.asarray(pc)[:, :, 3].max() == 0: continue
            vx = ((bx0 + bx1) / 2 - cx) * 1.2 + r.normal(0, 60); vy = -r.uniform(150, 450)
            SHARDS.append(((bx0, by0, bx1, by1), (vx, vy), r.normal(0, 2.5), pc))

# ---------------- TİTREYEN EL VE İLK ÇİZGİ (grup 6) ----------------
LINE6 = None
def make_line6():
    r = np.random.default_rng(3); n = 220; xs = np.linspace(170, 910, n)
    walk = np.convolve(np.cumsum(r.normal(0, 1, n)), np.ones(9) / 9, 'same')
    walk -= np.linspace(walk[0], walk[-1], n)
    ys = 960 + 5 * np.sin(xs * .09) + 3 * np.sin(xs * .23 + 1) + walk * 1.6 + 2 * r.normal(0, 1, n)
    ys = np.convolve(ys, np.ones(3) / 3, 'same'); ys[0], ys[-1] = ys[1], ys[-2]
    u = np.linspace(0, 1, n)
    wd = 15 + 4 * np.convolve(r.normal(0, 1, n), np.ones(11) / 11, 'same') * 2
    wd = wd * (1 - .55 * np.clip((u - .88) / .12, 0, 1)); wd[:8] += np.linspace(9, 0, 8)
    return [(float(x), float(y)) for x, y in zip(xs, ys)], [float(w) for w in wd]

def tremor(t, amp):
    return (amp * (math.sin(2 * math.pi * 7.3 * t) * .6 + math.sin(2 * math.pi * 11.7 * t + 1) * .4 + math.sin(2 * math.pi * 3.1 * t + 2) * .5),
            amp * (math.sin(2 * math.pi * 8.9 * t + .5) * .6 + math.sin(2 * math.pi * 5.3 * t + 2) * .5))

def draw_hand(pen, tip, ang_deg=-38, col=INK):
    a = math.radians(ang_deg); bd = (math.cos(a), math.sin(a))     # uçtan ele doğru
    hand = (tip[0] + bd[0] * 250, tip[1] + bd[1] * 250)
    nx, ny = -bd[1], bd[0]
    # kol ve manşet
    far = (hand[0] + bd[0] * 700, hand[1] + bd[1] * 700)
    for s in (-1, 1):
        pen.line([(hand[0] + bd[0] * 70 + nx * 52 * s, hand[1] + bd[1] * 70 + ny * 52 * s), (far[0] + nx * 70 * s, far[1] + ny * 70 * s)], 8, col)
    cuff = [(hand[0] + bd[0] * (120 + k) + nx * (60 + .1 * k) * s, hand[1] + bd[1] * (120 + k) + ny * (60 + .1 * k) * s) for k, s in ((0, -1), (0, 1), (40, 1), (40, -1))]
    pen.poly(cuff, fill=(198, 186, 165), outline=col, w=6)
    # fırça sapı
    pen.line([(tip[0] + bd[0] * 22, tip[1] + bd[1] * 22), (hand[0] + bd[0] * 60, hand[1] + bd[1] * 60)], 12, (150, 104, 60))
    pen.poly([(tip[0] + bd[0] * 20 + nx * 9, tip[1] + bd[1] * 20 + ny * 9), (tip[0] + bd[0] * 44 + nx * 9, tip[1] + bd[1] * 44 + ny * 9),
              (tip[0] + bd[0] * 44 - nx * 9, tip[1] + bd[1] * 44 - ny * 9), (tip[0] + bd[0] * 20 - nx * 9, tip[1] + bd[1] * 20 - ny * 9)], fill=(170, 170, 176), outline=col, w=3)
    pen.poly([(tip[0], tip[1]), (tip[0] + bd[0] * 22 + nx * 9, tip[1] + bd[1] * 22 + ny * 9), (tip[0] + bd[0] * 22 - nx * 9, tip[1] + bd[1] * 22 - ny * 9)], fill=BLUE, outline=None)
    # avuç
    pts = []
    for i in range(36):
        q = 2 * math.pi * i / 36; rx, ry = 78, 58
        lx, ly = rx * math.cos(q), ry * math.sin(q)
        pts.append((hand[0] + bd[0] * lx + nx * ly, hand[1] + bd[1] * lx + ny * ly))
    pen.poly(pts, fill=(246, 236, 220), outline=col, w=7, jit=.8)
    # parmaklar (sapı saran)
    for k in range(4):
        o = -34 + k * 22
        c0 = (hand[0] + bd[0] * o - nx * 54, hand[1] + bd[1] * o - ny * 54)
        c1 = (hand[0] + bd[0] * (o - 6) - nx * 8, hand[1] + bd[1] * (o - 6) - ny * 8)
        pen.line([c0, c1], 5, col, jit=.6)
    # başparmak
    pen.line([(hand[0] + bd[0] * 10 + nx * 40, hand[1] + bd[1] * 10 + ny * 40), (hand[0] - bd[0] * 70 + nx * 14, hand[1] - bd[1] * 70 + ny * 14)], 7, col, jit=.6)
    # yaşlı el kırışıkları
    for k in range(3):
        o = 18 + k * 14
        pen.line([(hand[0] + bd[0] * o + nx * 20, hand[1] + bd[1] * o + ny * 20), (hand[0] + bd[0] * (o + 5) + nx * 38, hand[1] + bd[1] * (o + 5) + ny * 38)], 3, mix(INK, .5), jit=.4)

def scene_line(t, d):
    pen = Pen(d, int(t * 8) + 13)
    pts, ws = LINE6
    t0 = T[5]; ls = C[5][1] + .1; ld = 2.3; le = ls + ld
    enter = ease(seg(t, t0 + .1, t0 + 1.0)); leave = ease(seg(t, le + .3, le + 1.3))
    k = seg(t, ls, le); k = k * k * (3 - 2 * k) * .3 + k * .7
    # ufuk sonrası: güneş, toprak, kuşlar, küçük ressam
    post = seg(t, le + .6, le + 2.4)
    if post > 0:
        hor = lambda x: float(np.interp(x, [p[0] for p in pts], [p[1] for p in pts]))
        r = 110 * ease(post); sx = 640; sy = hor(sx) + 10 - 130 * ease(post)
        img = d._image
        sun = Image.new('L', (W, H), 0); sd = ImageDraw.Draw(sun); sd.ellipse([sx - r, sy - r + OY, sx + r, sy + r + OY], fill=255)
        mask = Image.new('L', (W, H), 0); md = ImageDraw.Draw(mask)
        md.polygon([(0, 0)] + [(x, y + OY) for x, y in pts] + [(W, 0)], fill=255)
        md.rectangle([0, 0, 170, H], fill=0); md.rectangle([910, 0, W, H], fill=0)
        sun = Image.fromarray(np.minimum(np.asarray(sun), np.asarray(mask)))
        img.paste(Image.new('RGB', (W, H), mix(SUN, .85)), (0, 0), sun)
        g = ease(seg(post, .2, 1))
        pen.poly(pts + [(910, 1250), (170, 1250)], fill=mix(TAN, g * .8), outline=None, jit=.3)
        for i, (bx, by) in enumerate([(380, 700), (450, 650)]):
            bp = seg(t, le + 1.2 + i * .3, le + 6); x = bx + 300 * bp; y = by - 60 * bp; f = 14 * math.sin(t * 9 + i)
            if bp > 0: pen.line([(x - 24, y - f), (x, y), (x + 24, y - f)], 5)
        fa = ease(seg(t, le + 1.4, le + 2.4))
        if fa > 0 and not KS:
            fx = 330; fy = hor(fx)
            P = dict(hip=(fx, fy - 66), neck=(fx + 2, fy - 136), kneeL=(fx - 8, fy - 33), footL=(fx - 14, fy), kneeR=(fx + 10, fy - 33), footR=(fx + 14, fy),
                     elbL=(fx - 20, fy - 104), handL=(fx - 16, fy - 74), elbR=(fx + 24, fy - 108), handR=(fx + 44, fy - 128))
            P['head'] = (fx + 6, fy - 162)
            stick(pen, P, mix(INK, fa), 6, 22)
            pen.line([P['handR'], (P['handR'][0] + 18, P['handR'][1] - 30)], 4, mix((150, 104, 60), fa)); pen.circle((P['handR'][0] + 18, P['handR'][1] - 30), 4, fill=mix(BLUE, fa), outline=None)
    if k > 0: pen.stroke(pts, ws, BLUE, k)
    # el
    if leave < 1:
        tr = tremor(t, 6 if k <= 0 else 2.2)
        if k <= 0:
            hover = 18 * (1 - ease(seg(t, ls - .35, ls)))
            tip = (pts[0][0] + tr[0], pts[0][1] - 26 - hover + tr[1])
            tip = (tip[0] + 380 * (1 - enter), tip[1] - 520 * (1 - enter))
        else:
            i = min(len(pts) - 1, int(k * (len(pts) - 1))); tip = (pts[i][0] + tr[0] * .3, pts[i][1] + tr[1] * .3)
            tip = (tip[0] + 380 * leave, tip[1] - 520 * leave)
        draw_hand(pen, tip)
        if k <= 0 and enter >= 1:   # titreme izleri
            for s in (-1, 1):
                pen.line([(tip[0] + 300 + s * 70, tip[1] - 300), (tip[0] + 312 + s * 78, tip[1] - 318)], 4, mix(INK, .5), jit=.4)

# ---------------- altyazı ----------------
PALET = bool(os.environ.get('PALET'))
if PALET: from palet import paletle
def subtitle_palet(img, t):
    """yeni stil: sola dayalı, grafit, ince; anahtar kelimenin altında oksit el çizgisi (kelimeyle birlikte belirir)"""
    d = ImageDraw.Draw(img); GR, OK, KG = (52, 52, 49), (166, 93, 72), (233, 229, 219)
    for g, (chunks, _) in enumerate(GROUPS):
        nxt = T[g + 1] if g < 5 else DUR
        if not (T[g] <= t < nxt): continue
        endfade = 1 - seg(t, nxt - .3, nxt) if g < 5 else 1 - seg(t, DUR - 1.0, DUR - .3)
        words = [(w, i) for i, ch in enumerate(chunks) for w in ch.split()]
        lines = [[]]; cur = 0; sp = d.textlength(" ", font=FTP)
        for w, i in words:
            wl = d.textlength(w, font=FTP)
            if lines[-1] and cur + sp + wl > 860: lines.append([]); cur = 0
            cur += (sp if lines[-1] else 0) + wl; lines[-1].append((w, i, wl))
        y0 = 1470
        for li, line in enumerate(lines):
            x = 110
            for w, i, wl in line:
                a = ease(seg(t, C[g][i], C[g][i] + .35)) * endfade
                if a > 0:
                    d.text((x, y0 + li * 92), w, font=FTP, fill=mix(GR, a, base=KG))
                    if w.strip(",.;").lower() in KEY:
                        u = ease(seg(t, C[g][i] + .15, C[g][i] + .6)) * endfade; ww = d.textlength(w.strip(",.;"), font=FTP)
                        if u > 0:
                            yb = y0 + li * 92 + 84; n = 24; pts = [(x - 4 + (ww + 10) * u * k / n, yb + 3 * math.sin(k / n * 3.1 + .6) - 2 * k / n) for k in range(n + 1)]
                            for k in range(n): d.line([pts[k], pts[k + 1]], fill=mix(OK, a, base=KG), width=int(7 * (1 - .5 * k / n)))
                x += wl + sp

def subtitle(img, t):
    if PALET: return subtitle_palet(img, t)
    d = ImageDraw.Draw(img)
    for g, (chunks, _) in enumerate(GROUPS):
        nxt = T[g + 1] if g < 5 else DUR
        if not (T[g] <= t < nxt): continue
        endfade = 1 - seg(t, nxt - .3, nxt) if g < 5 else 1 - seg(t, DUR - 1.0, DUR - .3)
        words = []
        for i, ch in enumerate(chunks):
            for w in ch.split(): words.append((w, i))
        lines = [[]]; cur = 0; sp = d.textlength(" ", font=FT)
        for w, i in words:
            wl = d.textlength(w, font=FT)
            if lines[-1] and cur + sp + wl > 940: lines.append([]); cur = 0
            cur += (sp if lines[-1] else 0) + wl; lines[-1].append((w, i, wl))
        y0 = 1520 - len(lines) * 86 / 2 + 40
        for li, line in enumerate(lines):
            tot = sum(x[2] for x in line) + sp * (len(line) - 1); x = W / 2 - tot / 2
            for w, i, wl in line:
                a = ease(seg(t, C[g][i], C[g][i] + .35)) * endfade
                if a > 0:
                    key = w.strip(",.;").lower() in KEY
                    d.text((x, y0 + li * 86), w, font=FT, fill=mix(BLUE if key else INK, a, base=(236, 228, 211)))
                x += wl + sp

# ---------------- kare ----------------
def scene_img(name, t):
    img = PAPERS[0 if PALET else int(t * 8) % 3].copy().convert('RGBA'); d = ImageDraw.Draw(img)
    if name == 'studio': scene_studio(t, d)
    elif name == 'scale': scene_scale(t, d)
    elif name == 'mirage': scene_mirage(t, d, img)
    elif name == 'line': scene_line(t, d)
    return img

def frame(t):
    sc = [('studio', 0), ('scale', T[3]), ('mirage', T[4]), ('line', T[5])]
    idx = max(i for i, (_, s) in enumerate(sc) if t >= s)
    img = scene_img(sc[idx][0], t)
    if idx > 0 and t < sc[idx][1] + .5:
        prev = scene_img(sc[idx - 1][0], t); img = Image.blend(prev, img, ease(seg(t, sc[idx][1], sc[idx][1] + .5)))
    if t > DUR - 1.0:   # kapanış
        a = seg(t, DUR - 1.0, DUR - .2); img = Image.blend(img, PAPERS[0].convert('RGBA'), a * .85)
    if PALET: img = paletle(img)
    subtitle(img, t)
    return img.convert('RGB')

def init():
    global PAPERS, FT, FY, FS, FB, LINE6
    PAPERS = [paper(s) for s in (1, 2, 3)]
    FT = ImageFont.truetype('fonts/Nunito.ttf', 62); FT.set_variation_by_axes([800])
    FY = ImageFont.truetype('fonts/Nunito.ttf', 70); FY.set_variation_by_axes([800])
    FS = ImageFont.truetype('fonts/Nunito.ttf', 24); FS.set_variation_by_axes([800])
    FB = ImageFont.truetype('fonts/Caveat.ttf', 80)
    global FTP; FTP = ImageFont.truetype('fonts/Nunito.ttf', 60); FTP.set_variation_by_axes([500])
    LINE6 = make_line6()
    build_shards()

def work(i): return frame(i / FPS).tobytes()

if __name__ == '__main__':
    init()
    if len(sys.argv) > 1 and sys.argv[1] == 'still':
        for ts in sys.argv[2:]:
            frame(float(ts)).save(f'still_{ts}.png')
        sys.exit()
    n = int(DUR * FPS)
    if os.environ.get('SAHNE'):     # karakter katmanı için zamanlar ve yollar
        json.dump(dict(T=T, C=C, E=E, DUR=DUR, FPS=FPS, OY=OY, FLOOR=FLOOR, STROKE3=STROKE3[0], LINE6=LINE6[0]), open(os.environ['SAHNE'], 'w'))
    if os.environ.get('KARELER'):   # kareleri jpg olarak yaz (karakter katmanı bunların üstüne çizer)
        d = os.environ['KARELER']; os.makedirs(d, exist_ok=True)
        with Pool(4, initializer=init) as pool:
            for i, b in enumerate(pool.imap(work, range(n), chunksize=6)):
                Image.frombytes('RGB', (W, H), b).save(f'{d}/{i + int(os.environ.get("OFS", 0)):05d}.jpg', quality=93)
        print('ok kareler', n, DUR); sys.exit()
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-crf', '19', '-preset', 'medium', '-pix_fmt', 'yuv420p', os.environ.get('OUT', 'video.mp4')], stdin=subprocess.PIPE)
    with Pool(4, initializer=init) as pool:
        for b in pool.imap(work, range(n), chunksize=6): ff.stdin.write(b)
    ff.stdin.close(); ff.wait(); print('ok', n, DUR)
