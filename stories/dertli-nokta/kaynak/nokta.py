# "Nokta" (Boyutlar giriş bölümü): tüm arka plan kareleri (PIL). Ses kaydı yok; altyazı okuma hızında, müzik/efekt ayrı (muzik.py).
# Akış: onaylı açılış (bordo defter → kalem sayfaya NOKTA koyar → dalış → KAM 1 kulis: karakter yalnız bir nokta, kamerayı fark edip camına tıklatır)
#   → 3B boş sahne (KAM 2 kulis yanı, KAM 3 salon, KAM 4 seyirci; ışık dimmer gibi açılır) → noktaya odaklanan geçiş (nokta ekranı doldurur, içi Sahne Karası)
#   → hikâye: boyut anları Sahne Karası (siyah, tebeşir, kehribar), insan belirince krem kâğıt + canlı renk (insan katmanı cizgi.js) → final sahne, perde açılır.
# Kullanım (kaynak/ içinde): python3 nokta.py ../arka            tüm kareler + ../sahne.json
#                            python3 nokta.py ../arka still 3 25 50   yalnız bazı anlar (png)
import os, sys, math, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'acilis', 'kaynak'))
import acilis as A
# Titreme yok (Mehmet 2026-12-08): kalem saniyede 8 kez yeni rastgele sapma üretiyordu (Ressam'dan kalan "kaynayan çizgi").
# Kusur bilinçli olmalı, rastgele gürültü olmamalı: tüm çizgiler sabit, temiz. KAYNAMA=1 ile eski davranış.
if os.environ.get('KAYNAMA') != '1': A.Kalem.j = lambda s, p, a: (p[0], p[1])

W, H, FPS = 1080, 1920, 24
clamp, seg, ease, lerp, partial = A.clamp, A.seg, A.ease, A.lerp, A.partial
INK, BLUE, GOLD, PAPER = A.INK, A.BLUE, A.GOLD, A.PAPER
KARA, TEBESIR, KEHRIBAR, KIRMIZI = (22, 20, 19), (236, 231, 218), (232, 170, 72), (196, 64, 52)
ACIK_MAVI = (126, 172, 236)
FLOOR = 1320                                   # krem odada zemin çizgisi (iskelet katmanı da kullanır)
DOT0 = (540, 860)                              # hikâyede noktanın yeri

# ---------------- zaman çizelgesi ----------------
PRE = A.P['PRE']                               # 12.9: defter + kulis
G0, G1 = PRE, PRE + 5.6                        # 3B sahne girişi
K2, K3 = G0 + 1.7, G0 + 3.6                    # kamera kesmeleri: KAM 2 kulis yanı → KAM 3 salon → KAM 4 sahne
GEC = 3.0; S0 = G1 + GEC                       # odak geçişi, hikâye başlangıcı
METIN = [
    ["Her şey bir *noktayla* başladı."],
    ["Ne *uzunluğu* vardı ne *genişliği*.", "Ne *geçmişi* ne *geleceği*..."],
    ["Ama bir *ihtimali* vardı."],
    ["Nokta *hareket* etti.", "Bir *çizgiye* dönüştü.", "Artık bir *yönü* vardı."],
    ["Çizgi genişledi, bir *düzlem* oldu.", "Birbirine dokunan çizgiler bir *yüzey*,", "yüzeyler bir *hacim* oluşturdu."],
    ["Artık içinde bulunduğumuz bir *dünya* vardı."],
    ["Fakat gördüğümüz her şey *gerçekten* var olduğumuz yer miydi?"],
    ["Bir ekran bize *derinliği* gösterebilirdi.", "Ama derinliği görmek, onun içinde *yaşamak* değildi."],
    ["Sonra bir *insan* belirdi."],
    ["Artık yalnızca bir mekân değil,", "o mekânın içinde geçen bir *hayat* vardı."],
    ["Çünkü insanı yalnızca bulunduğu yer değil,", "orada geçirdiği *zaman* da tanımlıyordu."],
    ["Nokta bir *başlangıçtı*.", "Uzay bir *dünyaya* dönüştü.", "Zaman ise ona bir *hikâye* verdi."],
    ["Ve şimdi hikâye *başlıyor*."],
]
SURE = [3.0, 6.0, 2.6, 5.6, 8.0, 3.3, 4.4, 6.6, 3.6, 6.0, 6.0, 6.6, 4.6]   # 2026-12-08: toplam 89 sn (cümle sonrası boşluklar kısaltıldı)
T = [S0]
for d in SURE: T.append(T[-1] + d)
SON = 1.2; DUR = T[-1] + SON
KREM = (T[8], T[11])                            # insanlı krem dünya (sahne 9-11)
# sahne 9-11 eylem anları (cizgi.js ile ortak, sahne.json'a yazılır)
EY = {'belir': [T[8] + .9, T[8] + 1.4], 'ciz': [T[8] + 1.4, T[8] + 3.4], 'pencereye': [T[9] + .2, T[9] + 2.2], 'ac': [T[9] + 2.2, T[9] + 3.0],
      'masaya': [T[9] + 3.2, T[9] + 5.2], 'otur': [T[9] + 5.2, T[9] + 5.9]}
PENCERE = (170, 420, 410, 690); MASA = (700, 950, 1105); TABURE = (630, 1135); SAAT = (880, 330)


LEAD = .4                                       # ses kaydı: her grubun sesi sahnesi başladıktan LEAD sn sonra girer
_HZ = os.path.join(HERE, '..', 'voice', 'hizalama.json')
HIZ = json.load(open(_HZ))['gruplar'] if os.path.exists(_HZ) else None
def parcalar(g, bitis=False):
    """grup g'nin parçaları ve başlangıç anları: ses kaydı varsa hizalamadan, yoksa kelime sayısına göre (okuma hızı)"""
    p = METIN[g]
    if HIZ:
        g0 = HIZ[g][0][0]; out = [(T[g] + LEAD + a - g0, s, T[g] + LEAD + b - g0) for s, (a, b) in zip(p, HIZ[g])]
    else:
        n = [len(s.split()) + 1.5 for s in p]; a = T[g]; d = SURE[g] - .4; out = []
        for s, k in zip(p, n): out.append((a, s, a + d * k / sum(n) * .8)); a += d * k / sum(n)
    return out if bitis else [(a, s) for a, s, _ in out]
def PT(g, k): return parcalar(g)[k][0] - T[g]     # parçanın sahne içi başlangıcı

# ---------------- ortak çizim ----------------
def init():
    global FN, FNB, FC, TOZ, KARA0, ODA, PAPER0, KAFKA
    KAFKA = Image.open(os.path.join(HERE, 'gorsel', 'kafka-cayevi.png')).convert('RGB')
    A.init(); PAPER0 = A.PAPER0
    fd = os.path.join(HERE, 'fonts')
    FN = ImageFont.truetype(f'{fd}/Nunito.ttf', 54); FNB = ImageFont.truetype(f'{fd}/Nunito.ttf', 54)
    try: FN.set_variation_by_axes([700]); FNB.set_variation_by_axes([900])
    except Exception: pass
    FC = ImageFont.truetype(f'{fd}/Caveat.ttf', 70)
    try: FC.set_variation_by_axes([600])
    except Exception: pass
    r = np.random.default_rng(11); n = r.normal(0, 1, (H // 6, W // 6))
    big = np.asarray(Image.fromarray(((n - n.min()) / (n.max() - n.min()) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), float) / 255
    yy, xx = np.mgrid[0:H, 0:W]; vig = 1 - .35 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H * .45) / (H / 2)) ** 2)
    a = np.array(KARA, float)[None, None, :] + (big[:, :, None] - .5) * 10 + r.normal(0, 2.0, (H, W, 1))
    KARA0 = Image.fromarray(np.clip(a * vig[:, :, None], 0, 255).astype(np.uint8))
    TOZ = None
    ODA = oda_tebesir()


class Tebesir(A.Kalem):
    """tebeşir: hafif titrek, kenarı tozlu çizgi"""
    def line(s, pts, w=6, c=TEBESIR, jit=1.2, frac=1.0):
        pts = partial(pts, frac)
        if len(pts) < 2: return
        pts = [s.j(p, jit) for p in pts]
        soluk = tuple(int(KARA[i] + (c[i] - KARA[i]) * .35) for i in range(3))
        s.d.line(pts, fill=soluk, width=int(w + 4), joint='curve'); s.d.line(pts, fill=c, width=int(w), joint='curve')
        for p in (pts[0], pts[-1]): s.d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=c)


def nokta(im, c, r, renk=TEBESIR, parilti=0.0):
    if parilti > 0:
        g = Image.new('L', (W, H), 0); ImageDraw.Draw(g).ellipse([c[0] - r * 4, c[1] - r * 4, c[0] + r * 4, c[1] + r * 4], fill=int(110 * parilti))
        g = g.filter(ImageFilter.GaussianBlur(r * 1.6)); im.paste(Image.new('RGB', (W, H), KEHRIBAR), (0, 0), g)
    ImageDraw.Draw(im).ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=renk)


def sayac(d, n, a=1.0, vurgu=0.0, kara=True):
    """sağ üstte boyut sayacı (Caveat): 'boyut' + rakam"""
    if a <= 0: return
    zemin = KARA if kara else PAPER
    c = tuple(int(zemin[i] + ((KEHRIBAR if vurgu > .5 else TEBESIR if kara else INK)[i] - zemin[i]) * a) for i in range(3))
    k = (Tebesir if kara else A.Kalem)(d, 21)
    k.line([(840, 200), (980, 200), (980, 330), (840, 330), (840, 200)], 4, c, jit=.6)
    f = FC.font_variant(size=40); d.text((910 - d.textlength('boyut', font=f) / 2, 206), 'boyut', font=f, fill=c)
    f2 = FC.font_variant(size=int(80 + 30 * vurgu)); s = str(n); d.text((910 - d.textlength(s, font=f2) / 2, 236 - 15 * vurgu), s, font=f2, fill=c)


def altyazi(im, t, kara):
    """onaylı altyazı: Nunito, ortalı, anahtar kelime mavi; kelimeler okuma hızında belirir. Siyah zeminde açık renk."""
    g = next((i for i in range(len(SURE)) if T[i] <= t < T[i + 1]), None)
    if g is None: return
    pb = parcalar(g, True); ps = [(a, s_) for a, s_, _ in pb]; idx = max(i for i, (a, _) in enumerate(ps) if a <= t) if t >= ps[0][0] else None
    if idx is None: return
    a0, s = ps[idx]; son = ps[idx + 1][0] if idx + 1 < len(ps) else T[g + 1] - .15
    kel = s.split(); n_gor = (t - a0 + .1) / max(.5, pb[idx][2] - a0) * len(kel) * 1.1     # kelimeler konuşmayla birlikte belirir
    sol = clamp((son - t) / .25)                                     # parça biterken söner
    d = ImageDraw.Draw(im)
    yazi, vurgu = (TEBESIR, ACIK_MAVI) if kara else (INK, BLUE)
    zemin = KARA if kara else PAPER
    satirlar, cur = [], []
    for w_ in kel:
        tst = ' '.join(x.strip('*') for x in cur + [w_])
        if d.textlength(tst, font=FN) > 920 and cur: satirlar.append(cur); cur = [w_]
        else: cur.append(w_)
    satirlar.append(cur)
    y = 1450; i = 0
    for sat in satirlar:
        tw = sum(d.textlength(w_.replace('*', ''), font=FNB if w_.startswith('*') else FN) for w_ in sat) + d.textlength(' ', font=FN) * (len(sat) - 1); x = W / 2 - tw / 2
        for w_ in sat:
            vur = w_.startswith('*'); ww = w_.replace('*', '')
            a = clamp(n_gor - i) * sol; i += 1
            if a > 0:
                c = vurgu if vur else yazi; c = tuple(int(zemin[j] + (c[j] - zemin[j]) * a) for j in range(3))
                d.text((x, y), ww, font=FNB if vur else FN, fill=c)
            x += d.textlength(ww, font=FNB if vur else FN) + d.textlength(' ', font=FN)
        y += 74

# ---------------- 3B sahne (metre; x sağa, y yukarı, z seyirciye doğru; arka perde z=0, sahne ağzı z=5) ----------------
v = lambda *a: np.array(a, float)
class Kamera:
    def __init__(s, ad, poz, hedef, f):
        s.ad, s.C, s.f = ad, v(*poz), f
        s.F = (v(*hedef) - s.C) / np.linalg.norm(v(*hedef) - s.C); s.R = np.cross(s.F, v(0, 1, 0)); s.R /= np.linalg.norm(s.R); s.U = np.cross(s.R, s.F)
    def kam(s, P): d = np.asarray(P, float) - s.C; return np.array([d @ s.R, d @ s.U, d @ s.F])
    def izd(s, P): q = s.kam(P); return (W / 2 + s.f * q[0] / q[2], H / 2 - s.f * q[1] / q[2]), q[2]
GEN, DER = 4.0, 5.0
TAHTA, TAHTA_K, PERDE_K, SACAK, KOLTUK = (120, 84, 54), (80, 56, 38), (34, 26, 28), (128, 34, 42), (92, 30, 34)

def nokta_yolu(t):
    """3B girişte noktanın sahnedeki yeri: sağ kulisten zıplayarak ortaya gelir, spotta durur"""
    u = seg(t, G0 + .2, G0 + 4.4); x = lerp(GEN + .6, 0, ease(u) * .6 + u * .4)
    z = lerp(1.6, 2.6, ease(u)); hop = abs(math.sin(u * math.pi * 6)) * .35 * (1 - ease(seg(u, .7, 1)))
    return v(x, .12 + hop, z), 1

def kalem_cizgi(k, cam, a, b, w, c=INK, n=8):
    pa = [cam.izd(lerp(a, b, i / n)) for i in range(n + 1)]
    pts = [p for p, z in pa if z > .05]
    if len(pts) > 1: k.line(pts, w, c, jit=.6)

def sahne3b(cam, t, isik, perde=0.0, zoom_r=None):
    """boş tiyatro sahnesi. isik: dimmer (0-1). perde: ana perde kapalılık (1 kapalı). Dönüş: (im, noktanın ekran yeri, yarıçapı)"""
    im = Image.new('RGB', (W, H), (16, 13, 12)); d = ImageDraw.Draw(im); k = A.Kalem(d, 5)
    def poly(P, fill, w=5, out=INK):
        Q = [cam.izd(p) for p in P]
        if any(z <= .05 for _, z in Q): return
        k.poly([p for p, _ in Q], fill=fill, outline=out, w=w, jit=.4)
    # arka perde (kadife kıvrımları)
    for i in range(16):
        x0 = -GEN - 1 + i * (2 * GEN + 2) / 16
        poly([v(x0, 0, 0), v(x0 + .55, 0, 0), v(x0 + .55, 6, 0), v(x0, 6, 0)], tuple(int(c * (1.0 if i % 2 else .8)) for c in PERDE_K), 3, (12, 10, 10))
    # sahne döşemesi (tahtalar)
    poly([v(-GEN - 1, 0, 0), v(GEN + 1, 0, 0), v(GEN + 1, 0, DER), v(-GEN - 1, 0, DER)], TAHTA, 6)
    for i in range(1, 14): kalem_cizgi(k, cam, v(-GEN - 1 + i * (2 * GEN + 2) / 14, 0, 0), v(-GEN - 1 + i * (2 * GEN + 2) / 14, 0, DER), 3, TAHTA_K)
    # yan kulis perdeleri (bacaklar)
    for s_ in (-1, 1):
        for z in (1.2, 3.0):
            x = s_ * (GEN + .2); poly([v(x, 0, z), v(x + s_ * 1.2, 0, z), v(x + s_ * 1.2, 6, z), v(x, 6, z)], PERDE_K, 4, (12, 10, 10))
    # salon: koltuk sıraları ve sahne önü
    poly([v(-GEN - 1, -1.0, DER), v(GEN + 1, -1.0, DER), v(GEN + 1, 0, DER), v(-GEN - 1, 0, DER)], TAHTA_K, 6)
    for r in range(8 if 'SALON' in cam.ad else 0):
        z = DER + 1.6 + r * .95; yb = -1.0 + r * .25
        for c in range(-6, 7):
            x = c * .62
            poly([v(x - .26, yb, z), v(x + .26, yb, z), v(x + .26, yb + .85, z + .1), v(x - .26, yb + .85, z + .1)], KOLTUK, 3, (30, 14, 14))
    # sahne ağzı: yan perdeler ve üst saçak (bordo)
    for xa, xb in ((-GEN - 3, -GEN + .3), (GEN - .3, GEN + 3)):
        poly([v(xa, -1, DER + .3), v(xb, -1, DER + .3), v(xb, 6, DER + .3), v(xa, 6, DER + .3)], (112, 28, 36), 6)
    poly([v(-GEN - 3, 3.3, DER + .28), v(GEN + 3, 3.3, DER + .28), v(GEN + 3, 6, DER + .28), v(-GEN - 3, 6, DER + .28)], SACAK, 6)
    if perde > 0:                                                   # ana perde: iki kanat ortadan yana açılır
        for s_ in (-1, 1):
            xi = s_ * GEN * (1 - perde) ; xo = s_ * (GEN + .4)
            poly([v(xi, 0, DER + .1), v(xo, 0, DER + .1), v(xo, 3.4, DER + .1), v(xi, 3.4, DER + .1)], (122, 30, 40), 5)
            for j in range(1, 6): kalem_cizgi(k, cam, v(lerp(xi, xo, j / 6), 0, DER + .1), v(lerp(xi, xo, j / 6), 3.4, DER + .1), 3, (90, 20, 28), 2)
    # nokta (karakter) ve gölgesi
    P, _ = nokta_yolu(t) if t < S0 else (v(0, .12, 2.6), 1)
    (sx, sy), zz = cam.izd(P); r = cam.f * .12 / zz
    (gx, gy), gz = cam.izd(v(P[0], 0, P[2]))
    # ışık: genel dimmer + noktaya spot
    a = np.asarray(im, float)
    yy, xx = np.mgrid[0:H, 0:W]
    spot = np.exp(-(((xx - gx) / (cam.f * 1.0 / gz + 60)) ** 2 + ((yy - gy) / (cam.f * .55 / gz + 40)) ** 2))
    kat = .16 + .84 * isik
    a = a * (kat * (.45 + .55 * isik)) + a * spot[:, :, None] * 1.5 * isik + np.array([60, 44, 20])[None, None, :] * spot[:, :, None] * isik
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    if gz > .05: d.ellipse([gx - r * 1.3, gy - r * .35, gx + r * 1.3, gy + r * .35], fill=(30, 22, 18))
    if zz > .05 and (perde < .3 or abs(P[0]) > GEN * (1 - perde)):
        d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=INK); d.ellipse([sx - r * .55, sy - r * .65, sx - r * .15, sy - r * .25], fill=(70, 62, 56))
    doku = np.asarray(PAPER0.convert('L'), float) / 235
    im = Image.fromarray(np.clip(np.asarray(im, float) * doku[:, :, None], 0, 255).astype(np.uint8))
    return im, (sx, sy), r

def seyirci_basi(im):
    d = ImageDraw.Draw(im)
    for i in range(9):
        x = 40 + i * 128 + (i % 2) * 30; y = 1720 + (i % 3) * 22
        d.ellipse([x - 62, y - 70, x + 62, y + 70], fill=(12, 10, 10)); d.rectangle([x - 110, y + 40, x + 110, H], fill=(12, 10, 10))

KAM2 = Kamera('KAM 2 · KULİS', (GEN + 1.8, 1.5, 1.0), (0, .3, 2.6), 900)
KAM3 = Kamera('KAM 3 · SALON', (-.9, 1.1, .5), (.6, .6, 12), 820)
KAM4 = lambda f=1500: Kamera('KAM 4 · SAHNE', (0, 1.4, 17), (0, .9, 2.6), f)

def yayin(im, t, ad):
    """canlı yayın göstergesi (kulisle aynı, PIL)"""
    d = ImageDraw.Draw(im)
    for x, y, sx, sy in [(60, 140, 1, 1), (1020, 140, -1, 1), (60, 1780, 1, -1), (1020, 1780, -1, -1)]:
        d.line([(x, y + sy * 70), (x, y), (x + sx * 70, y)], fill=(240, 240, 240), width=6)
    f = FNB.font_variant(size=44); aw = d.textlength(ad, font=f)
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); o = ImageDraw.Draw(ov)
    o.rectangle([84, 166, 284, 230], fill=(30, 28, 26, 140)); o.rectangle([996 - aw - 40, 166, 996, 230], fill=(30, 28, 26, 140))
    im.paste(ov, (0, 0), ov); d = ImageDraw.Draw(im)
    s = t - A.P['dalis'][1]
    if int(s * 2) % 2 == 0: d.ellipse([102, 184, 130, 212], fill=(210, 60, 44))
    d.text((142, 172), 'CANLI', font=f, fill='white'); d.text((996 - aw - 20, 172), ad, font=f, fill='white')
    d.text((96, 1722), f"00:00:{int(s):02d}:{int((s % 1) * 24):02d}", font=ImageFont.truetype('DejaVuSansMono-Bold.ttf', 34) if os.path.exists('/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf') else FN, fill=(235, 235, 235))

# ---------------- açılış: kulis (karakter = nokta) ----------------
def kulis_nokta(t):
    """panel koordinatında noktanın yeri, yarıçapı, ezilme (sx, sy); yaklaşma (0-1)"""
    K = A.P['kulis']; R = 30; x = 470; y = A.ZEMIN - R; sx = sy = 1.0
    e = math.sin(math.pi * seg(t, *K['esne'])); sy += .4 * e; sx -= .22 * e; y -= R * .4 * e      # gerinme: yukarı uzar
    b = seg(t, *K['boyun']); x += 22 * math.sin(b * 6.28 * 1.5) * math.sin(math.pi * b)              # sağa sola salınır
    h = seg(t, *K['bere']); x += 150 * ease(h)                                                     # aynaya doğru iki zıplama (hazırlanır)
    zp = abs(math.sin(h * math.pi * 2)) * (0 < h < 1); y -= 70 * zp
    if 0 < h < 1 and zp < .25: sy -= .18 * (1 - zp / .25); sx += .12 * (1 - zp / .25)
    f = seg(t, K['fark'], K['fark'] + .3); y -= 40 * math.sin(math.pi * f)                        # fark eder: yerinde sıçrar
    yak = ease(seg(t, K['yak'][0], K['yak'][1])) * (1 - ease(seg(t, K['geri'][0], K['geri'][1])))
    for ti in A.P['dokun']:
        q = math.exp(-(((t - ti) / .06) ** 2)); sx += .10 * q; sy -= .10 * q
    return (x, y), R, sx, sy, yak

def kulis_kare(t):
    p = A.plan(t); z, cx, cy, aci = A.plan_kamera(p, t)
    im = A.PANEL[p['panel']].copy(); d = ImageDraw.Draw(im)
    (x, y), R, sx, sy, yak = kulis_nokta(t)
    if yak < .02:
        d.ellipse([x - R * 1.2, A.ZEMIN - 8, x + R * 1.2, A.ZEMIN + 8], fill=(150, 130, 116))
        d.ellipse([x - R * sx, y - R * sy + R * (1 - sy), x + R * sx, y + R * sy + R * (1 - sy)], fill=INK)
    im = A.kamera(im, z, cx, cy, aci)
    if yak >= .02:                                                   # ekran uzayında kameraya yaklaşır
        w_, h_ = W / max(z, 1), H / max(z, 1); x0, y0 = clamp(cx - w_ / 2, 0, W - w_), clamp(cy - h_ / 2, 0, H - h_)
        ex, ey = (x - x0) * z, (y - y0) * z; tx, ty = lerp(ex, 560, yak), lerp(ey, 900, yak); rr = lerp(R * z, 250, yak)
        d = ImageDraw.Draw(im)
        if yak < .6: d.ellipse([tx - rr * 1.2, (A.ZEMIN - y0) * z - 8, tx + rr * 1.2, (A.ZEMIN - y0) * z + 8], fill=(150, 130, 116))
        d.ellipse([tx - rr * sx, ty - rr * sy, tx + rr * sx, ty + rr * sy], fill=INK)
        d.ellipse([tx - rr * .55, ty - rr * .62, tx - rr * .2, ty - rr * .3], fill=(66, 60, 56))      # ışık yansıması
        for ti in A.P['dokun']:                                      # cama değme halkaları
            if ti < t < ti + .4:
                u = (t - ti) / .4
                for kk in (0, .25):
                    vv = clamp(u - kk)
                    if vv > 0: d.ellipse([tx - rr - 40 * vv - 200 * vv, ty - rr - 30 * vv - 180 * vv, tx + rr + 240 * vv, ty + rr + 210 * vv], outline=(255, 255, 255), width=max(1, int(8 * (1 - vv) + 1)))
    if t < A.P['dalis'][1] + .12: im = Image.blend(im, Image.new('RGB', (W, H), (250, 247, 238)), 1 - seg(t, A.P['dalis'][1], A.P['dalis'][1] + .12))
    yayin(im, t, p['ad'])
    return im

# ---------------- hikâye sahneleri (Sahne Karası) ----------------
def kara():
    im = KARA0.copy(); return im, ImageDraw.Draw(im)

def ok_ucu(k, p, aci, boy=34, c=TEBESIR, w=6):
    for da in (2.6, -2.6):
        k.line([p, (p[0] + boy * math.cos(aci + da), p[1] + boy * math.sin(aci + da))], w, c, jit=.4)

def kup_noktalari(a, b_, derin, ryaw, rpitch, cx, cy, s):
    """kenar 1 birim küp; derin: z yönünde çıkma (0 düz kare, 1 küp). Dönüş ekran noktaları (8)"""
    P = []
    for z in (0, derin):
        for x, y in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)): P.append((x, y, z - derin / 2))
    out = []
    cy_, sy_ = math.cos(ryaw), math.sin(ryaw); cp, sp = math.cos(rpitch), math.sin(rpitch)
    for x, y, z in P:
        x, z = x * cy_ + z * sy_, -x * sy_ + z * cy_
        y, z = y * cp - z * sp, y * sp + z * cp
        f = 3.2 / (3.2 + z); out.append((cx + x * s * f, cy + y * s * f))
    return out

KUP_KENAR = [(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7)]
def kup_ciz(im, d, k, u_der, yaw, pitch, s, tara=1.0):
    pts = kup_noktalari(None, None, u_der, yaw, pitch, DOT0[0], DOT0[1], s)
    if tara > 0:                                                    # ön yüz taraması (düzlem)
        q = [pts[i] for i in (0, 1, 2, 3)]
        for j in range(1, 14):
            f = j / 14; a = (lerp(q[0][0], q[3][0], f), lerp(q[0][1], q[3][1], f)); b = (lerp(q[1][0], q[2][0], f), lerp(q[1][1], q[2][1], f))
            k.line([a, b], 2, tuple(int(KARA[i] + (TEBESIR[i] - KARA[i]) * .35 * tara) for i in range(3)), jit=.5)
    for i, j in KUP_KENAR:
        if u_der < .02 and i >= 4: continue
        k.line([pts[i], pts[j]], 6, TEBESIR, jit=.5)
    return pts

def oda_tebesir():
    """küpün içi = tek kaçış noktalı oda (Sahne Karası): arka duvar, pencere, kapı; nokta ortada"""
    im, d = kara(); k = Tebesir(d, 41)
    b = (300, 560, 780, 1160)                                       # arka duvar
    for p, q in (((0, 0), (b[0], b[1])), ((W, 0), (b[2], b[1])), ((W, H), (b[2], b[3])), ((0, H), (b[0], b[3]))): k.line([p, q], 6)
    k.line([(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3]), (b[0], b[1])], 6)
    k.line([(560, 660), (720, 660), (720, 820), (560, 820), (560, 660)], 5); k.line([(640, 660), (640, 820)], 4); k.line([(560, 740), (720, 740)], 4)
    k.line([(120, 1330), (120, 870), (230, 960), (230, 1250)], 5)  # sol duvarda kapı (perspektif)
    for i in range(1, 6): k.line([(b[0] - i * 60, b[3] + i * 160 * .75), (b[2] + i * 60, b[3] + i * 160 * .75)], 2, (90, 86, 80), jit=.8)   # zemin tahtaları
    return im

def oda_kare(t):
    im = ODA.copy(); nokta(im, DOT0, 16, parilti=.5 + .2 * math.sin(t * 2.5)); return im

def telefon_rect(u):
    """u=0 tam ekran oda, u=1 küçük telefon ekranı"""
    w_ = lerp(W, 430, u); h_ = w_ * H / W; cx = lerp(W / 2, 540, u); cy = lerp(H / 2, 830, u)
    return cx - w_ / 2, cy - h_ / 2, w_, h_

def telefon(im, d, k, u, t):
    x, y, w_, h_ = telefon_rect(u)
    oda = oda_kare(t).resize((max(1, int(w_)), max(1, int(h_))), Image.BICUBIC); im.paste(oda, (int(x), int(y)))
    if u > .05:
        a = clamp((u - .05) / .4); pad = 26 * a
        c = tuple(int(KARA[i] + (TEBESIR[i] - KARA[i]) * a) for i in range(3))
        k.line([(x - pad + 30, y - pad), (x + w_ + pad - 30, y - pad), (x + w_ + pad, y - pad + 30), (x + w_ + pad, y + h_ + pad - 30), (x + w_ + pad - 30, y + h_ + pad),
                (x - pad + 30, y + h_ + pad), (x - pad, y + h_ + pad - 30), (x - pad, y - pad + 30), (x - pad + 30, y - pad)], 6, c, jit=.5)
        k.line([(x + w_ / 2 - 40, y - pad / 2), (x + w_ / 2 + 40, y - pad / 2)], 4, c, jit=.3)
    return x, y, w_, h_

def el_tebesir(k, uc, aci=-2.2, bas=0.0):
    """tebeşirle işaret eden el: uc = parmak ucu; bas: cama bastırma (parmak ucu yassılır)"""
    ca, sa = math.cos(aci), math.sin(aci)
    Tr = lambda p: (uc[0] + p[0] * ca - p[1] * sa, uc[1] + p[0] * sa + p[1] * ca)
    yas = 6 * bas
    parmak = [(-yas, -14), (60, -16), (110, -20), (120, 22), (60, 16), (-yas, 14)]
    k.line([Tr(p) for p in parmak] + [Tr(parmak[0])], 6, jit=.4)
    k.line([Tr((110, -20)), Tr((150, -60)), Tr((230, -78)), Tr((300, -70)), Tr((360, -60)), Tr((700, -80))], 6, jit=.4)   # elin üstü ve kol
    k.line([Tr((120, 22)), Tr((140, 60)), Tr((200, 92)), Tr((280, 96)), Tr((360, 90)), Tr((700, 110))], 6, jit=.4)       # avuç ve kol
    k.line([Tr((150, -60)), Tr((120, -104)), Tr((150, -120)), Tr((210, -84))], 5, jit=.3)                                  # başparmak
    k.line([Tr((350, -66)), Tr((356, 92))], 4, jit=.3)                                                                    # bilek
    for i in range(3): k.line([Tr((150 + i * 34, 60 + i * 8)), Tr((170 + i * 34, 30))], 4, jit=.3)          # bükük parmaklar

def kum_saati(k, c, s, u, t):
    x, y = c
    k.line([(x - 60 * s, y - 100 * s), (x + 60 * s, y - 100 * s)], 6); k.line([(x - 60 * s, y + 100 * s), (x + 60 * s, y + 100 * s)], 6)
    k.line([(x - 48 * s, y - 100 * s), (x - 6 * s, y), (x - 48 * s, y + 100 * s)], 5); k.line([(x + 48 * s, y - 100 * s), (x + 6 * s, y), (x + 48 * s, y + 100 * s)], 5)
    ust = 1 - u; alt = u
    if ust > .02: k.d.polygon([(x - 40 * s * ust, y - 100 * s + 90 * s * (1 - ust)), (x + 40 * s * ust, y - 100 * s + 90 * s * (1 - ust)), (x, y - 6 * s)], fill=KEHRIBAR)
    if alt > .02: k.d.polygon([(x - 44 * s, y + 98 * s), (x + 44 * s, y + 98 * s), (x, y + 98 * s - 70 * s * alt)], fill=KEHRIBAR)
    if 0 < u < 1: k.d.line([(x, y), (x, y + 96 * s)], fill=KEHRIBAR, width=3)

def hikaye_kara(g, t):
    im, d = kara(); k = Tebesir(d, int(t * 8)); lt = t - T[g]
    if g == 0:
        nokta(im, DOT0, 16, parilti=.4 + .25 * math.sin(lt * 2.4)); sayac(d, 0, ease(seg(lt, 1.2, 2.2)))
    elif g == 1:
        nokta(im, DOT0, 16, parilti=.3)
        u = ease(seg(lt, .4, 2.2)); gri = (150, 144, 134)
        if u > 0:
            k.line([(90, DOT0[1]), (lerp(90, DOT0[0] - 30, u), DOT0[1])], 4, gri); ok_ucu(k, (lerp(90, DOT0[0] - 30, u), DOT0[1]), 0, 24, gri, 4)
            k.line([(990, DOT0[1]), (lerp(990, DOT0[0] + 30, u), DOT0[1])], 4, gri); ok_ucu(k, (lerp(990, DOT0[0] + 30, u), DOT0[1]), math.pi, 24, gri, 4)
            k.line([(DOT0[0], 380), (DOT0[0], lerp(380, DOT0[1] - 30, u))], 4, gri); ok_ucu(k, (DOT0[0], lerp(380, DOT0[1] - 30, u)), math.pi / 2, 24, gri, 4)
        z = seg(lt, 2.2, 2.6) * (1 - seg(lt, 3.6, 4.0))
        if z > 0:
            f = FC.font_variant(size=64); c = tuple(int(KARA[i] + (KEHRIBAR[i] - KARA[i]) * z) for i in range(3))
            d.text((DOT0[0] + 40, DOT0[1] - 110), '0', font=f, fill=c); d.text((DOT0[0] - 90, DOT0[1] - 100), '0', font=f, fill=c)
        if u > 0 and lt < 4.0:
            a = 1 - seg(lt, 3.4, 3.9)
            if a < 1: im = Image.blend(kara()[0], im, a); d = ImageDraw.Draw(im); nokta(im, DOT0, 16, parilti=.3)
        for i, (s, x) in enumerate((('dün', 170), ('yarın', 760))):
            a = seg(lt, PT(1, 1) + .2 + i * .7, PT(1, 1) + .6 + i * .7) * (1 - seg(lt, SURE[1] - 1.1, SURE[1] - .5))
            if a > 0:
                f = FC.font_variant(size=76); c = tuple(int(KARA[j] + (150 - KARA[j]) * a) for j in range(3))
                d.text((x, DOT0[1] - 150), s, font=f, fill=c)
                y_ = DOT0[1] - 96; xe = x + d.textlength(s, font=f)
                if lt > PT(1, 1) + 1.6: k.line([(x - 6, y_), (lerp(x - 6, xe + 6, seg(lt, PT(1, 1) + 1.6, PT(1, 1) + 2.0)), y_ - 4)], 5, tuple(int(KARA[j] + (KIRMIZI[j] - KARA[j]) * a) for j in range(3)))
        sayac(d, 0)
    elif g == 2:
        for j in range(4):
            u = ((lt - j * .7) % 2.8) / 2.8
            if lt - j * .7 > 0:
                a = (1 - u) * .8; r = 30 + 330 * u; c = tuple(int(KARA[i] + (KEHRIBAR[i] - KARA[i]) * a) for i in range(3))
                d.ellipse([DOT0[0] - r, DOT0[1] - r, DOT0[0] + r, DOT0[1] + r], outline=c, width=4)
        nokta(im, DOT0, 16, parilti=.6 + .3 * math.sin(lt * 3)); sayac(d, 0)
    elif g == 3:
        a = ease(seg(lt, .3, 2.0)); x = lerp(DOT0[0], 880, a)                   # nokta sağa kayar, iz bırakır
        b_ = ease(seg(lt, PT(3, 1), PT(3, 1) + 1.6)); x0 = lerp(DOT0[0], 200, b_)                # çizgi geriye de uzar
        if x - x0 > 2: k.line([(x0, DOT0[1]), (x, DOT0[1])], 7)
        o = ease(seg(lt, PT(3, 2) + .5, PT(3, 2) + 1.1))
        if o > 0: ok_ucu(k, (x + 6, DOT0[1]), math.pi, 40 * o, TEBESIR, 7)
        nokta(im, (x + 18 * o, DOT0[1]), 16, parilti=.5)
        sayac(d, 1 if lt > PT(3, 1) else 0, vurgu=float(PT(3, 1) < lt < PT(3, 1) + 1))
    elif g == 4:
        s = 640; L, R_ = DOT0[0] - s / 2, DOT0[0] + s / 2
        sw = ease(seg(lt, .2, 2.2))                                              # çizgi aşağı süpürülür: düzlem
        y0 = DOT0[1] - s / 2 * sw; y1 = DOT0[1] + s / 2 * sw
        c0 = PT(4, 2) - .2
        if lt < c0:
            if sw > .01:
                n = int(4 + 22 * sw)
                for j in range(n + 1):
                    y = lerp(y0, y1, j / n); a = .35 if 0 < j < n else 1
                    k.line([(L, y), (R_, y)], 6 if a == 1 else 2, tuple(int(KARA[i] + (TEBESIR[i] - KARA[i]) * a) for i in range(3)), jit=.5)
                if sw > .98: k.line([(L, y0), (L, y1)], 6); k.line([(R_, y0), (R_, y1)], 6)
            else: k.line([(L, DOT0[1]), (R_, DOT0[1])], 7)
            nokta(im, DOT0, 16, parilti=.4)
            sayac(d, 2 if lt > 1.2 else 1, vurgu=float(1.2 < lt < 2.2))
        else:
            der = ease(seg(lt, c0 + .2, c0 + 2.2)); yaw = .55 * ease(seg(lt, c0 + .4, c0 + 3.8)) + .08 * max(0, lt - c0 - 3.8); pitch = -.35 * ease(seg(lt, c0 + .4, c0 + 2.8))
            kup_ciz(im, d, k, der, yaw, pitch, s, tara=1 - .6 * der)
            nokta(im, DOT0, 16, parilti=.5)
            sayac(d, 3 if lt > c0 + 1.4 else 2, vurgu=float(c0 + 1.4 < lt < c0 + 2.4))
    elif g == 5:                                                     # küpün içine girilir: oda
        u = ease(seg(lt, 0, 2.6))
        if u < 1:
            s = 640 * (1 + 14 * u ** 2.2); yaw = .55 + .08 * max(0, SURE[4] - PT(4, 2) - 3.6) ; yaw *= (1 - u); pitch = -.35 * (1 - u)
            kup_ciz(im, d, k, 1.0, yaw, pitch, s, tara=.4 * (1 - u))
            if u > .5: im = Image.blend(im, ODA, ease((u - .5) / .5)); d = ImageDraw.Draw(im)
            nokta(im, DOT0, 16, parilti=.5)
        else: im = oda_kare(t)
        sayac(ImageDraw.Draw(im), 3, 1 - seg(lt, 2.4, 3.0))
    elif g == 6:                                                     # geri çekilme: oda bir telefon ekranının içinde
        telefon(im, d, k, ease(seg(lt, .3, 3.0)), t)
    elif g == 7:                                                     # parmak cama tıklatır, içeri giremez
        x, y, w_, h_ = telefon(im, d, k, 1.0, t)
        hedef = (x + w_ * .52, y + h_ * .42)
        gir = ease(seg(lt, .3, 1.6)); cik = ease(seg(lt, 5.8, 6.5))
        tik = [1.9, 2.5, 4.2]
        bas = sum(math.exp(-(((lt - ti) / .08) ** 2)) for ti in tik); bas = max(bas, seg(lt, 4.2, 4.4) * (1 - seg(lt, 5.4, 5.7)))
        uc = (lerp(980, hedef[0], gir) + 300 * cik + 28 * (1 - bas) * (gir > .99), lerp(1780, hedef[1], gir) + 400 * cik + 34 * (1 - bas) * (gir > .99))
        for ti in tik:                                               # cam halkaları
            if ti < lt < ti + .45:
                u = (lt - ti) / .45
                for kk in (0, .3):
                    vv = clamp(u - kk)
                    if vv > 0: d.ellipse([hedef[0] - 20 - 110 * vv, hedef[1] - 16 - 90 * vv, hedef[0] + 20 + 110 * vv, hedef[1] + 16 + 90 * vv], outline=tuple(int(KARA[i] + (TEBESIR[i] - KARA[i]) * (1 - vv)) for i in range(3)), width=3)
        if 4.3 < lt < 5.6:                                           # bastırınca cam düz: parlama çizgisi
            a = seg(lt, 4.3, 4.6) * (1 - seg(lt, 5.2, 5.6)); c = tuple(int(KARA[i] + (TEBESIR[i] - KARA[i]) * .7 * a) for i in range(3))
            k.line([(x + 30, y + h_ * .7), (x + w_ - 30, y + h_ * .2)], 3, c, jit=.3); k.line([(x + 60, y + h_ * .78), (x + w_ - 10, y + h_ * .3)], 2, c, jit=.3)
        if cik < 1: el_tebesir(k, uc, aci=math.atan2(1780 - hedef[1], 980 - hedef[0]), bas=bas)
    elif g == 11:                                                    # semboller: nokta → küp → kum saati, sayaç 4
        a1, a2, a3 = (seg(lt, p_, p_ + .8) for p_ in (parcalar(11)[0][0] - T[11], parcalar(11)[1][0] - T[11], parcalar(11)[2][0] - T[11]))
        ys = 820
        if a1 > 0: nokta(im, (220, ys), 16 * ease(a1), parilti=.4 * a1)
        if a2 > 0:
            pts = kup_noktalari(None, None, 1.0, .55 + lt * .25, -.35, 540, ys, 170)
            for i, j in KUP_KENAR: k.line([pts[i], pts[j]], 5, frac=ease(a2))
        if a3 > 0: kum_saati(k, (860, ys), .95, seg(lt, parcalar(11)[2][0] - T[11] + .3, SURE[11] - .2), t)
        for i, (aa, x) in enumerate(((a1, 220), (a2, 540))):
            if aa >= 1: ok_ucu(k, (x + 160, ys), 0, 26, (130, 124, 116), 4) if False else k.line([(x + 110, ys), (x + 210, ys)], 3, (130, 124, 116), frac=seg(lt, (parcalar(11)[i + 1][0] - T[11]) - .5, parcalar(11)[i + 1][0] - T[11]))
        v4 = seg(lt, parcalar(11)[2][0] - T[11] + .6, parcalar(11)[2][0] - T[11] + 1.0)
        sayac(d, 4 if v4 > 0 else 3, vurgu=float(v4 > 0))
    return im

# ---------------- krem dünya (insan; ressam-klasik görünümü) ----------------
def krem_oda(t):
    im = PAPER0.copy().convert('RGB'); d = ImageDraw.Draw(im); k = A.Kalem(d, int(t * 8))
    lt = t - KREM[0]
    k.line([(0, FLOOR), (W, FLOOR)], 7)
    # gün / gece döngüsü (sahne 11): pencere göğü, saat, ışık lekesi
    gun = 1.0
    if t >= T[10]:
        u = (t - T[10]) / SURE[10]; gun = .5 + .5 * math.cos(u * 2 * math.pi * 2.0)
    gok = tuple(int(lerp(52, 172, gun) if i == 0 else lerp(62, 206, gun) if i == 1 else lerp(104, 236, gun)) for i in range(3))
    x0, y0, x1, y1 = PENCERE
    ac = ease(seg(t, *EY['ac']))
    if gun > .3 and t >= T[9]:                                        # pencereden yere düşen ışık
        ov = Image.new('L', (W, H), 0); o = ImageDraw.Draw(ov); a = int(70 * (gun - .3) / .7 * (.6 + .4 * ac))
        kay = 0 if t < T[10] else 120 * math.sin((t - T[10]) / SURE[10] * 2 * math.pi * 2.0)
        o.polygon([(x0 + 40 + kay, FLOOR), (x1 + 160 + kay, FLOOR), (x1 + 340 + kay * 1.6, FLOOR + 140), (x0 + 180 + kay * 1.6, FLOOR + 140)], fill=a)
        im.paste(Image.new('RGB', (W, H), (250, 226, 160)), (0, 0), ov.filter(ImageFilter.GaussianBlur(8))); d = ImageDraw.Draw(im); k = A.Kalem(d, int(t * 8))
    k.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill=gok, outline=INK, w=7)
    if gun < .45:
        a = (.45 - gun) / .45; mc = tuple(int(gok[i] + ((240, 236, 214)[i] - gok[i]) * a) for i in range(3)); d.ellipse([x1 - 90, y0 + 40, x1 - 46, y0 + 84], fill=mc)
    elif t >= T[10]:
        a = (gun - .45) / .55; gc = tuple(int(gok[i] + ((246, 200, 90)[i] - gok[i]) * a) for i in range(3)); d.ellipse([x0 + 40, y0 + 50, x0 + 96, y0 + 106], fill=gc)
    if ac < .02:
        k.line([((x0 + x1) / 2, y0), ((x0 + x1) / 2, y1)], 6); k.line([(x0, (y0 + y1) / 2), (x1, (y0 + y1) / 2)], 6)
    else:                                                             # iki kanat içeri açılır
        mx = (x0 + x1) / 2; w2 = (x1 - x0) / 2 * (1 - .75 * ac)
        for s_, xa in ((-1, x0), (1, x1)):
            q = [(xa, y0), (xa - s_ * w2, y0 + 16 * ac), (xa - s_ * w2, y1 - 16 * ac), (xa, y1)]
            k.poly(q, fill=None, outline=INK, w=6, jit=.4); k.line([(xa, (y0 + y1) / 2), (xa - s_ * w2, (y0 + y1) / 2)], 5, jit=.3)
        if ac > .5:                                                    # açık perde hafifçe dalgalanır
            for s_, xa in ((-1, x0 - 10), (1, x1 + 10)):
                k.line([(xa, y0 - 20), (xa + s_ * 10 * math.sin(t * 2), (y0 + y1) / 2), (xa + s_ * 26, y1 + 30)], 5, (176, 64, 52), jit=.3)
    k.line([(x0 - 20, y1 + 8), (x1 + 20, y1 + 8)], 8)
    # saat (sağ üst): sahne 11'de hızlı akar
    cx, cy = SAAT; a = 0.0 if t < T[10] else (t - T[10]) * 2.2
    if t >= T[9] + 1.0 or t >= T[10]:
        fs = ease(seg(t, T[9] + 1.0, T[9] + 1.6)) if t < T[10] else 1
        k.circle((cx, cy), 62 * (.5 + .5 * fs), fill=(250, 247, 238), outline=INK, w=6)
        if fs > .9:
            k.line([(cx, cy), (cx + 40 * math.sin(a), cy - 40 * math.cos(a))], 6, jit=.2); k.line([(cx, cy), (cx + 26 * math.sin(a / 12 + 1), cy - 26 * math.cos(a / 12 + 1))], 7, jit=.2)
    # eşyalar birer birer çizilir: masa, tabure, bardak, duvar resmi, saksı
    mx0, mx1, my = MASA
    fm = seg(t, T[9] + .4, T[9] + 1.4); fta = seg(t, T[9] + .9, T[9] + 1.7); fb = seg(t, T[9] + 1.6, T[9] + 2.2); fr = seg(t, T[9] + 2.0, T[9] + 2.8); fs_ = seg(t, T[9] + 2.6, T[9] + 3.4)
    if fm > 0:
        k.line([(mx0, my), (mx1, my)], 8, frac=fm); k.line([(mx0 + 18, my), (mx0 + 18, FLOOR)], 7, frac=fm); k.line([(mx1 - 18, my), (mx1 - 18, FLOOR)], 7, frac=fm)
    if fta > 0:
        tx, ty = TABURE; k.line([(tx - 60, ty), (tx + 60, ty)], 8, frac=fta); k.line([(tx - 48, ty), (tx - 58, FLOOR)], 6, frac=fta); k.line([(tx + 48, ty), (tx + 58, FLOOR)], 6, frac=fta)
    if fb > 0:
        bx = 830; k.poly([(bx - 26, my - 4), (bx + 26, my - 4), (bx + 30, my - 66), (bx - 30, my - 66)], fill=(250, 247, 238) if fb > .5 else None, outline=INK, w=5)
        if fb > .5: k.poly([(bx - 22, my - 50), (bx + 22, my - 50), (bx + 23, my - 62), (bx - 23, my - 62)], fill=(176, 64, 52), outline=None)
        if t > EY['otur'][0]:                                          # buhar
            for j in range(2):
                ph = t * 1.4 + j * .5; yy = my - 80 - (ph % 1) * 90; aa = 1 - (ph % 1)
                c = tuple(int(PAPER[i] + (130 - PAPER[i]) * aa) for i in range(3))
                k.line([(bx - 8 + j * 16 + 8 * math.sin(yy / 14), yy), (bx - 8 + j * 16 + 8 * math.sin((yy - 30) / 14), yy - 30)], 4, c, jit=.3)
    if fr > 0:                                                        # duvarda çerçeveli Kafka Çayevi profil resmi
        x0_, y0_, s_ = 500, 420, 230
        if fr > .5:
            a = int(255 * seg(fr, .5, 1.0)); r_ = KAFKA.resize((s_, s_), Image.LANCZOS)
            im.paste(r_, (x0_, y0_), Image.new('L', (s_, s_), a)); d = ImageDraw.Draw(im); k = A.Kalem(d, 1)
        k.line([(x0_ - 12, y0_ - 12), (x0_ + s_ + 12, y0_ - 12), (x0_ + s_ + 12, y0_ + s_ + 12), (x0_ - 12, y0_ + s_ + 12), (x0_ - 12, y0_ - 12)], 9, (120, 84, 56), frac=fr)
        k.line([(x0_ - 18, y0_ - 18), (x0_ + s_ + 18, y0_ - 18), (x0_ + s_ + 18, y0_ + s_ + 18), (x0_ - 18, y0_ + s_ + 18), (x0_ - 18, y0_ - 18)], 4, INK, frac=fr)
        if fr > .9: k.line([(x0_ + s_ / 2 - 40, y0_ - 18), (x0_ + s_ / 2, y0_ - 60), (x0_ + s_ / 2 + 40, y0_ - 18)], 3, INK)   # askı ipi
    if fs_ > 0:
        k.poly([(40, FLOOR), (110, FLOOR), (118, FLOOR - 80), (32, FLOOR - 80)], fill=(176, 104, 70) if fs_ > .5 else None, outline=INK, w=5)
        for a_ in (-.5, 0, .5): k.line([(75, FLOOR - 80), (75 + 70 * math.sin(a_), FLOOR - 80 - 110 * math.cos(a_) * fs_)], 5, (70, 140, 90), jit=.4)
    return im

def gece_karart(im, t):
    """sahne 11: gece odası hafif kararır"""
    if t < T[10]: return im
    u = (t - T[10]) / SURE[10]; gun = .5 + .5 * math.cos(u * 2 * math.pi * 2.0)
    a = .22 * (1 - gun)
    return Image.blend(im, Image.new('RGB', (W, H), (40, 44, 70)), a) if a > .01 else im

# ---------------- kare ----------------
def kare(i):
    t = i / FPS
    if t < PRE:
        if t < A.P['dalis'][1]: return A.kare(i)
        return kulis_kare(t)
    if t < G1:                                                        # 3B sahne girişi
        isik = ease(seg(t, K3, K3 + 1.7))
        if t < K2: im, _, _ = sahne3b(KAM2, t, .35); ad = KAM2.ad
        elif t < K3: im, _, _ = sahne3b(KAM3, t, .45); ad = KAM3.ad
        else: im, _, _ = sahne3b(KAM4(), t, .2 + .8 * isik); seyirci_basi(im); ad = 'KAM 4 · SAHNE'
        yayin(im, t, ad); return im
    if t < S0:                                                        # odak geçişi: noktaya yakınlaşma, nokta ekranı doldurur → Sahne Karası
        u = (t - G1) / GEC
        z = ease(seg(u, .1, .85)); f = 1500 * math.exp(math.log(100) * z ** 1.6)
        cam = KAM4(f)
        P = v(0, .12, 2.6); cam = Kamera('KAM 4', cam.C, P * (z) + v(0, .9, 2.6) * (1 - z), f)
        im, (sx, sy), r = sahne3b(cam, S0 - .01, 1.0)
        if z < .35: seyirci_basi(im)
        b = 7 * math.sin(math.pi * seg(u, .25, .8))
        if b > .3: im = im.filter(ImageFilter.GaussianBlur(b))
        if r > 900: im = KARA0.copy()
        h = seg(u, .78, 1.0)
        if h > 0:
            st, _ = kara(); nokta(st, DOT0, 16, parilti=.4 * h)
            st = st.filter(ImageFilter.GaussianBlur(6 * (1 - h))) if h < 1 else st
            im = Image.blend(im, st, ease(h))
        return im
    g = next((j for j in range(len(SURE)) if T[j] <= t < T[j + 1]), None)
    if g is None:                                                     # son: kararma
        im, _, _ = sahne3b(KAM4(), T[-1] - .01, 1.0); seyirci_basi(im)
        return Image.blend(im, Image.new('RGB', (W, H), (0, 0, 0)), ease(seg(t, T[-1], T[-1] + 1.2)))
    if g in (8, 9, 10):
        im = gece_karart(krem_oda(t), t)
        if g == 8:                                                    # telefona dalış → krem odaya (kâğıt ve renk gelir)
            lt = t - T[8]; u = ease(seg(lt, 0, .9))
            if u < 1:
                st, d = kara(); k = Tebesir(d, 3)
                x, y, w_, h_ = telefon(st, d, k, 1 - u, t)
                im = Image.blend(st, im, ease(seg(lt, .5, 1.0)))
            if lt < .9: nokta(im, DOT0, 16, renk=tuple(int(TEBESIR[j] + (INK[j] - TEBESIR[j]) * seg(lt, .5, .9)) for j in range(3)))
        altyazi(im, t, kara=False)
        return im
    if g == 12:                                                       # final: sahne, perde açılır, spotta nokta
        lt = t - T[12]; isik = ease(seg(lt, 1.2, 3.0)); perde = 1 - ease(seg(lt, .6, 3.2))
        im, _, _ = sahne3b(KAM4(), t, .15 + .85 * isik, perde=perde); seyirci_basi(im)
        if lt < .8: st = hikaye_kara(11, T[12] - .01); im = Image.blend(st, im, ease(lt / .8))
        altyazi(im, t, kara=True)
        return im
    im = hikaye_kara(g, t)
    altyazi(im, t, kara=True)
    return im

def work(i): return kare(i).convert('RGB').tobytes()

def sahne_json(out):
    S = {'DUR': DUR, 'FPS': FPS, 'T': T, 'FLOOR': FLOOR, 'DOT0': DOT0, 'EY': EY, 'KREM': KREM, 'PENCERE': PENCERE, 'MASA': MASA, 'TABURE': TABURE,
         'PRE': PRE, 'G0': G0, 'G1': G1, 'S0': S0, 'K2': K2, 'K3': K3,
         'metin': [[s.replace('*', '') for s in g] for g in METIN], 'parcalar': [[(round(a, 2), s) for a, s in parcalar(g)] for g in range(len(METIN))]}
    json.dump(S, open(os.path.join(HERE, '..', 'sahne.json'), 'w'), ensure_ascii=False, indent=1)

if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); sahne_json(out)
    if len(sys.argv) > 2 and sys.argv[2] == 'still':
        init()
        for ts in sys.argv[3:]: kare(int(float(ts) * FPS)).convert('RGB').save(f'{out}/still_{ts}.png')
        sys.exit()
    n = int(round(DUR * FPS)); bas = int(os.environ.get('BAS', 0))
    with Pool(4, initializer=init) as pool:
        for j, b in enumerate(pool.imap(work, range(bas, n), chunksize=4)):
            Image.frombytes('RGB', (W, H), b).save(f'{out}/{bas + j:05d}.jpg', quality=92)
    print('ok', n, 'kare', round(DUR, 1), 'sn')
