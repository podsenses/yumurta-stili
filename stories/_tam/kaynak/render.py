# Tam şablon arka plan (1080x1920, 24 fps): kağıt, sahne planından (../plan.json) mekân ve nesneler, sembol kartları, altyazı.
# Hikâyeye özel kod yok: mekân, nesne ve eylemler plan.json'dan; nesneler nesneler.py kütüphanesinden.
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

# ---------------- sahne planı → yerleşim ve zaman çizelgesi ----------------
import nesneler as N
PLAN = json.load(open(os.path.join(HERE, '..', 'plan.json'), encoding='utf-8'))
PG = PLAN['gruplar'][:NG] + [dict(sahne='mekan', eylemler=[dict(ad='dusun', parca=0)], sembol=None, ekler=[])] * max(0, NG - len(PLAN['gruplar']))
OTURAK = (300, FLOOR)                                       # karakterin oturduğu yer (tabure/sandalye tabanı)
ODAK = (640, FLOOR)                                         # şövale / masa / taht
BAS = (OTURAK[0] + 40, FLOOR - 410)                         # oturan karakterin başı (balon için yaklaşık)
TITREME = any(e['ad'] == 'titreme' for g in PG for e in g.get('ekler', []))
def grup_sonu(g): return T[g + 1] if g + 1 < NG else DUR
def eylem_zamanlari():
    """[[t0, t1, ad, grup], ...] mekân sahnelerinde karakterin eylemleri"""
    out = []
    for g, G in enumerate(PG):
        if G['sahne'] != 'mekan': continue
        ev = G['eylemler'] or [dict(ad='dusun', parca=0)]
        bas = [T[g] if i == 0 else C[g][min(e['parca'], len(C[g]) - 1)] - .3 for i, e in enumerate(ev)]
        for i, e in enumerate(ev): out.append([bas[i], bas[i + 1] if i + 1 < len(ev) else grup_sonu(g), e['ad'], g])
    return out
EYLEM = eylem_zamanlari()
def eylem_araligi(ad):
    return [(a, b) for a, b, e, _ in EYLEM if e == ad]
YAS = eylem_araligi('yaslan'); CIZ = eylem_araligi('ciz'); HAYAL = eylem_araligi('hayal')
def yas(t): return 0.0 if not YAS else ease(seg(t, YAS[0][0], YAS[0][1]))
DARBE = None
def darbe_hazirla():
    global DARBE, TUVAL
    if PLAN['odak'] == 'sovale':
        TUVAL = (ODAK[0] - 125, FLOOR - 520, ODAK[0] + 125, FLOOR - 180)
        DARBE = N.darbe_yolu(TUVAL[0] + 40, TUVAL[1] + 190, TUVAL[2] - 40, TUVAL[1] + 120, n=70, dalga=26, titreme=1.0 if TITREME else 0)
    else:
        TUVAL = (ODAK[0] - 110, FLOOR - 330, ODAK[0] + 30, FLOOR - 296)
        DARBE = N.darbe_yolu(TUVAL[0] + 15, TUVAL[1] + 18, TUVAL[2] - 15, TUVAL[1] + 14, n=40, dalga=3, titreme=1.0 if TITREME else 0)
darbe_hazirla()
def darbe_k(t): return 0.0 if not CIZ else ease(seg(t, CIZ[-1][0] + .4, CIZ[-1][0] + .4 + .8 * (CIZ[-1][1] - CIZ[-1][0] - .4)))

# ---------------- sahneler ----------------
def scene_mekan(t, d, img):
    b = int(t * 8); p = N.Pen(d, b); esya = PLAN.get('esya', [])
    ink(d, [(60 + 960 * i / 12, FLOOR + 3 * math.sin(i * 1.7)) for i in range(13)], 6, INK, seed=b)
    ya = yas(t)
    gece = 0.0
    if YAS and YAS[0][0] < t < YAS[0][1] + .5: gece = (math.sin((t - YAS[0][0]) * 7) + 1) / 2 * (1 - seg(t, YAS[0][1], YAS[0][1] + .5))
    if 'pencere' in esya: N.ciz_pencere(p, 220, 560, 1.0, gece)
    if PLAN.get('takvim'): N.ciz_takvim(p, 900, 420, 1.0, 1 + round(58 * ya))
    if 'duvar_tablolari' in esya: N.ciz_duvar_tablolari(p, 900, 760)
    if 'eskizler' in esya: N.ciz_eskizler(p, 420, 520)
    if 'kitaplik' in esya: N.ciz_kitaplik(p, 920, FLOOR)
    if 'sutunlar' in esya: N.ciz_sutunlar(p, 540, FLOOR)
    if 'perde' in esya: N.ciz_perde(p, 540, FLOOR)
    if 'yasli_tuvaller' in esya: N.ciz_yasli_tuvaller(p, 920, FLOOR)
    if 'firca_kavanozu' in esya: N.ciz_firca_kavanozu(p, 100, FLOOR)
    if 'palet' in esya:                                           # palet elinin yanında: tabure ile şövale arasında alçak sehpa
        N.ciz_palet(p, (OTURAK[0] + ODAK[0]) // 2 - 15, FLOOR - 100, h=100)
    if 'lamba' in esya: N.ciz_lamba(p, ODAK[0] + 150, FLOOR - 300)
    odak = PLAN['odak']; k = darbe_k(t)
    if odak == 'sovale': N.ciz_sovale(p, ODAK[0], FLOOR, darbe=DARBE, darbe_k=k)
    elif odak == 'taht': N.ciz_taht(p, OTURAK[0], FLOOR)
    else: N.ciz_masa(p, ODAK[0], FLOOR, darbe=DARBE, darbe_k=k)
    if odak != 'taht': (N.ciz_sandalye if PLAN.get('oturak') == 'sandalye' else N.ciz_tabure)(p, OTURAK[0], FLOOR)
    # hayal: düşünce balonu (gruptaki kusursuz nesne içinde)
    for a, b2 in HAYAL:
        g = [x for x in EYLEM if x[0] == a][0][3]; son = grup_sonu(g) if not YAS else min(grup_sonu(g), YAS[0][0] + .6)
        al = ease(seg(t, a + .2, a + .8)) * (1 - ease(seg(t, son - .6, son)))
        if al > 0:
            N.ciz_balon(p, 560, 300, 150 * al, BAS, al)
            if any(e['ad'] == 'altin_cerceve' for e in PG[g].get('ekler', [])): N.ciz_altin_cerceve(p, 560, 300, 110 * al, 76 * al, t, al)

def scene_sembol(t, d, img):
    b = int(t * 8); p = N.Pen(d, b)
    g = max(i for i in range(NG) if T[i] <= t) if t >= T[0] else 0
    S = PG[g]['sembol'] or dict(ad='altin_cerceve', parca=0)
    tk = C[g][min(S.get('parca', 0), len(C[g]) - 1)]
    if S['ad'] == 'terazi':
        egim = 16 * ease(seg(t, tk, tk + 1.2))
        N.ciz_terazi(p, 540, 640, egim, S.get('sol', 'bos_tuval'), S.get('sag', 'darbe'))
    elif S['ad'] == 'kirilan_cerceve':
        once = C[g][min(S.get('once', 0), len(C[g]) - 1)]
        if t < tk + .5:
            N.ciz_altin_cerceve(p, 540, 760, 320, 240, t, ease(seg(t, T[g], T[g] + .6)))
            if t > tk:                                                   # çatlaklar
                cr = seg(t, tk, tk + .5)
                for a in (.3, 1.4, 2.6, 4.0, 5.1):
                    p.line([(540, 760), (540 + 300 * math.cos(a) * cr, 760 + 230 * math.sin(a) * cr)], 4, INK)
        else: kirik(img, t - tk - .5)
    else: N.ciz_altin_cerceve(p, 540, 760, 320, 240, t, 1.0)
    ink(d, [(60 + 960 * i / 12, FLOOR + 3 * math.sin(i * 1.7)) for i in range(13)], 5, mix(INK, .55), seed=b)

PARCALAR = None
def kirik(img, u):
    """çerçeve parçaları düşer (yerçekimi + dönüş)"""
    global PARCALAR
    if PARCALAR is None:
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); N.ciz_altin_cerceve(N.Pen(ImageDraw.Draw(lay), 1), 540, 760, 320, 240, 0, 1.0, sparkle=False)
        r = np.random.default_rng(21); PARCALAR = []
        for i in range(5):
            for j in range(4):
                x0, x1 = 540 - 340 + 136 * i, 540 - 340 + 136 * (i + 1); y0, y1 = 760 - 260 + 130 * j, 760 - 260 + 130 * (j + 1)
                pc = lay.crop((x0, y0, x1, y1))
                if np.asarray(pc)[:, :, 3].max() == 0: continue
                PARCALAR.append(((x0, y0), ((x0 + x1) / 2 - 540) * 1.3 + r.normal(0, 60), -r.uniform(150, 420), r.normal(0, 90), pc))
    for (x0, y0), vx, vy, rot, pc in PARCALAR:
        uu = u
        y = y0 + vy * u + 1400 * u * u
        if y > FLOOR - pc.height * .6:                                   # yere düşen parça orada kalır
            disc = vy * vy + 4 * 1400 * (FLOOR - pc.height * .6 - y0); uu = (-vy + math.sqrt(max(0, disc))) / 2800; y = FLOOR - pc.height * .6
        x = x0 + vx * uu
        q = pc.rotate(rot * uu, expand=True, resample=Image.BICUBIC)
        img.alpha_composite(q, (int(x), int(y)))

SAHNELER = [G['sahne'] for G in PG]

def scene_img(name, t):
    img = PAPERS[int(t * 8) % 3].copy().convert('RGBA'); d = ImageDraw.Draw(img)
    globals()['scene_' + name](t, d, img)
    return img

# ---------------- altyazı ----------------
def subtitle(img, t):
    d = ImageDraw.Draw(img)
    for g, (chunks, _) in enumerate(GROUPS):
        last = g == NG - 1; nxt = DUR if last else T[g + 1]
        if not (T[g] <= t < nxt): continue
        endfade = 1 - seg(t, DUR - 1.0, DUR - .3) if last else 1 - seg(t, nxt - .3, nxt)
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
    if t > DUR - 1.0:
        a = seg(t, DUR - 1.0, DUR - .2); img = Image.blend(img, PAPERS[0].convert('RGBA'), a * .85)
#    if t < .25: img = Image.blend(PAPERS[0].convert('RGBA'), img, t / .25)
    subtitle(img, t)
    return img.convert('RGB')

def init():
    global PAPERS, FT
    PAPERS = [paper(s) for s in (1, 2, 3)]
    FT = ImageFont.truetype(os.path.join(HERE, 'fonts/Nunito.ttf'), 62); FT.set_variation_by_axes([800])
    N.init(FT)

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
        json.dump(dict(T=T, C=C, E=E, DUR=DUR, FPS=FPS, OY=OY, FLOOR=FLOOR, DUYGU=duygu_listesi(), SAHNELER=SAHNELER,
                       PLAN=PLAN, EYLEM=EYLEM, OTURAK=OTURAK, ODAK=ODAK, TUVAL=TUVAL, DARBE=DARBE[0], YAS=YAS), open(os.environ['SAHNE'], 'w'))
    d = os.environ.get('KARELER', os.path.join(HERE, '..', 'arka')); os.makedirs(d, exist_ok=True)
    with Pool(4, initializer=init) as pool:
        for i, b in enumerate(pool.imap(work, range(n), chunksize=6)):
            Image.frombytes('RGB', (W, H), b).save(f'{d}/{i:05d}.jpg', quality=93)
    print('ok kareler', n, round(DUR, 2))
