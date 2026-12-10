# sahne_girisi.py — Nokta bölümündeki girişin aynısı, karakter hikâyenin çizgi adamı (Mehmet 2026-12-08):
#   defter "Kafka Çay Evi Notları" (acilis.py) → KAM 1 kulis (karakter cizgi.js'de, kostüm plan.json) → 3B boş tiyatro sahnesi
#   (KAM 2 kulis yanı: adam spota yürür, KAM 3 salon, KAM 4 sahne + seyirci başları, ışık dimmer) → adama yakınlaşan odak geçişi
#   (bulanık → net) → hikâyenin onaylı videosu (elle kurulmuş, değişmez). Titreme yok.
# Hikâye klasöründe gerekenler: plan.json (rol, afis, karikatur, kostum, defter), acilis/acilis.json + acilis/kaynak/acilis.py, out/<ad>.mp4, audio/mix.wav
#   python tools/sahne_girisi.py arka <hikaye>       giris/arka/*.jpg + giris/giris.json (karakterin her karedeki ekran yeri) + giris/audio/mix.wav
#   node engine/cizgi.mjs <ad>/giris                  giris/out/giris.mp4 (karakter katmanı: stories/_sahne_girisi/cizgi.js kopyası)
#   python tools/sahne_girisi.py birlestir <hikaye>   out/<ad>-tam.mp4 (ilk 1 sn kapak resmi, tools/kapak.py; out/kapak.png; KAPAK=0 kapatır)
import os, sys, math, json, subprocess, shutil, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from multiprocessing import Pool
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 24
SD = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else None
sys.path.insert(0, os.path.join(SD, 'acilis', 'kaynak'))
import acilis as A
clamp, seg, ease, lerp = A.clamp, A.seg, A.ease, A.lerp
INK = A.INK

# ---------------- zaman çizelgesi (Nokta ile aynı) ----------------
PRE = A.P['PRE']                               # 12.9: defter + kulis
G0, G1 = PRE, PRE + 5.6                        # 3B sahne girişi
K2, K3 = G0 + 1.7, G0 + 3.6                    # KAM 2 kulis yanı → KAM 3 salon → KAM 4 sahne
GEC = 3.0; GIR = .78                           # odak geçişi; hikâye geçişin %78'inde bulanıktan netleşerek girer
DUR = G1 + GEC
BAS = .3                                       # hikâye videosu kâğıttan belirerek açılıyor: ilk 0,3 sn atlanır (sesi sessiz)
HIK0 = G1 + GIR * GEC - BAS                    # hikâyenin 0. saniyesi tam videoda bu ana düşer
BOY = 1.75                                     # karakterin sahnedeki boyu (m)

# ---------------- 3B sahne (nokta.py'den; metre; x sağa, y yukarı, z seyirciye doğru; arka perde z=0, sahne ağzı z=5) ----------------
v = lambda *a: np.array(a, float)
class Kamera:
    def __init__(s, ad, poz, hedef, f):
        s.ad, s.C, s.f = ad, v(*poz), f
        s.F = (v(*hedef) - s.C) / np.linalg.norm(v(*hedef) - s.C); s.R = np.cross(s.F, v(0, 1, 0)); s.R /= np.linalg.norm(s.R); s.U = np.cross(s.R, s.F)
    def kam(s, P): d = np.asarray(P, float) - s.C; return np.array([d @ s.R, d @ s.U, d @ s.F])
    def izd(s, P): q = s.kam(P); return (W / 2 + s.f * q[0] / q[2], H / 2 - s.f * q[1] / q[2]), q[2]
GEN, DER = 4.0, 5.0
TAHTA, TAHTA_K, PERDE_K, SACAK, KOLTUK = (120, 84, 54), (80, 56, 38), (34, 26, 28), (128, 34, 42), (92, 30, 34)
KAM2 = Kamera('KAM 2 · KULİS', (GEN + 1.8, 1.5, 1.0), (0, .3, 2.6), 900)
KAM3 = Kamera('KAM 3 · SALON', (-.9, 1.1, .5), (.6, .6, 12), 820)
KAM4 = lambda f=1500: Kamera('KAM 4 · SAHNE', (0, 1.4, 17), (0, .9, 2.6), f)

def adam_yolu(t):
    """3B girişte adamın sahnedeki yeri: sağ kulisten yürüyerek ortadaki spota gelir (nokta zıplıyordu). Dönüş: (yer, yürüyor mu, yön)"""
    u = seg(t, G0 + .2, G0 + 4.4); x = lerp(GEN + .6, 0, ease(u) * .6 + u * .4)
    z = lerp(1.6, 2.6, ease(u))
    return v(x, 0, z), 0 < u < 1

def kalem_cizgi(k, cam, a, b, w, c=INK, n=8):
    pa = [cam.izd(lerp(a, b, i / n)) for i in range(n + 1)]
    pts = [p for p, z in pa if z > .05]
    if len(pts) > 1: k.line(pts, w, c, jit=.6)

def sahne3b(cam, t, isik):
    """boş tiyatro sahnesi (nokta.py ile aynı), karakter yok: cizgi.js çizer. Dönüş: im, karakter bilgisi"""
    im = Image.new('RGB', (W, H), (16, 13, 12)); d = ImageDraw.Draw(im); k = A.Kalem(d, 5)
    def poly(P, fill, w=5, out=INK):
        Q = [cam.izd(p) for p in P]
        if any(z <= .05 for _, z in Q): return
        k.poly([p for p, _ in Q], fill=fill, outline=out, w=w, jit=.4)
    for i in range(16):
        x0 = -GEN - 1 + i * (2 * GEN + 2) / 16
        poly([v(x0, 0, 0), v(x0 + .55, 0, 0), v(x0 + .55, 6, 0), v(x0, 6, 0)], tuple(int(c * (1.0 if i % 2 else .8)) for c in PERDE_K), 3, (12, 10, 10))
    poly([v(-GEN - 1, 0, 0), v(GEN + 1, 0, 0), v(GEN + 1, 0, DER), v(-GEN - 1, 0, DER)], TAHTA, 6)
    for i in range(1, 14): kalem_cizgi(k, cam, v(-GEN - 1 + i * (2 * GEN + 2) / 14, 0, 0), v(-GEN - 1 + i * (2 * GEN + 2) / 14, 0, DER), 3, TAHTA_K)
    for s_ in (-1, 1):
        for z in (1.2, 3.0):
            x = s_ * (GEN + .2); poly([v(x, 0, z), v(x + s_ * 1.2, 0, z), v(x + s_ * 1.2, 6, z), v(x, 6, z)], PERDE_K, 4, (12, 10, 10))
    poly([v(-GEN - 1, -1.0, DER), v(GEN + 1, -1.0, DER), v(GEN + 1, 0, DER), v(-GEN - 1, 0, DER)], TAHTA_K, 6)
    for r in range(8 if 'SALON' in cam.ad else 0):
        z = DER + 1.6 + r * .95; yb = -1.0 + r * .25
        for c in range(-6, 7):
            x = c * .62
            poly([v(x - .26, yb, z), v(x + .26, yb, z), v(x + .26, yb + .85, z + .1), v(x - .26, yb + .85, z + .1)], KOLTUK, 3, (30, 14, 14))
    for xa, xb in ((-GEN - 3, -GEN + .3), (GEN - .3, GEN + 3)):
        poly([v(xa, -1, DER + .3), v(xb, -1, DER + .3), v(xb, 6, DER + .3), v(xa, 6, DER + .3)], (112, 28, 36), 6)
    poly([v(-GEN - 3, 3.3, DER + .28), v(GEN + 3, 3.3, DER + .28), v(GEN + 3, 6, DER + .28), v(-GEN - 3, 6, DER + .28)], SACAK, 6)
    P, yurur = adam_yolu(t)
    (gx, gy), gz = cam.izd(P); (hx, hy), hz = cam.izd(P + v(0, BOY, 0))
    a = np.asarray(im, float); yy, xx = np.mgrid[0:H, 0:W]
    spot = np.exp(-(((xx - gx) / (cam.f * 1.0 / gz + 60)) ** 2 + ((yy - gy) / (cam.f * .55 / gz + 40)) ** 2))
    gor = gz > .3 and hz > .3 and -300 < gx < W + 300
    if gor:                                                     # spot adamın arkasındaki perdeye de vurur: koyu çizgi adam ışıkta seçilsin
        h_ = gy - hy; spot = spot + .9 * np.exp(-(((xx - gx) / (.6 * h_ + 30)) ** 2 + ((yy - (gy - .5 * h_)) / (.8 * h_ + 30)) ** 2))
    kat = .16 + .84 * isik
    a = a * (kat * (.45 + .55 * isik)) + a * spot[:, :, None] * 1.5 * isik + np.array([60, 44, 20])[None, None, :] * spot[:, :, None] * isik
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    r = cam.f * .3 / gz
    if gor: d.ellipse([gx - r, gy - r * .22, gx + r, gy + r * .22], fill=(30, 22, 18))           # gölge
    doku = np.asarray(A.PAPER0.convert('L'), float) / 235
    im = Image.fromarray(np.clip(np.asarray(im, float) * doku[:, :, None], 0, 255).astype(np.uint8))
    # karakter: ayak ekran yeri, boy (px), yürüyüş, yön (ekranda x hareketi), ışık (çizgi rengi için)
    (gx2, _), _ = cam.izd(adam_yolu(t + .1)[0]); yon = 1 if gx2 > gx + .01 else -1 if gx2 < gx - .01 else 0
    return im, {'g': bool(gor), 'x': round(gx, 1), 'y': round(gy, 1), 'h': round(gy - hy, 1), 'yur': bool(yurur), 'yon': yon, 'isik': round(isik, 3)}

def seyirci_basi(im):
    d = ImageDraw.Draw(im)
    for i in range(9):
        x = 40 + i * 128 + (i % 2) * 30; y = 1720 + (i % 3) * 22
        d.ellipse([x - 62, y - 70, x + 62, y + 70], fill=(12, 10, 10)); d.rectangle([x - 110, y + 40, x + 110, H], fill=(12, 10, 10))

def kare(i):
    """arka plan karesi + karakter bilgisi. Kulis ve yayın göstergesi cizgi.js'de (ressam-tam ile aynı)."""
    t = i / FPS
    if t < PRE: return A.kare(i), None
    if t < K2: im, c = sahne3b(KAM2, t, .35); c['kam'] = KAM2.ad
    elif t < K3: im, c = sahne3b(KAM3, t, .45); c['kam'] = KAM3.ad
    else:
        isik = ease(seg(t, K3, K3 + 1.7)); im, c = sahne3b(KAM4(), t, .2 + .8 * isik); c['kam'] = 'KAM 4 · SAHNE'; c['seyirci'] = 1
    c['yayin'] = t < G1
    return im, c

def work(i):
    im, c = kare(i); return im.convert('RGB').tobytes(), c

# ---------------- ses: Nokta açılışının efektleri (nokta zıplamaları yerine kostüm hışırtısı; adım sesi yok) ----------------
def ses(gd):
    SR = 48000; N = int((DUR + 1) * SR); r = np.random.default_rng(7); efx = np.zeros(N)
    def ekle(x, t, g=1.0):
        i = int(t * SR); e = min(N, i + len(x)); efx[i:e] += x[:e - i] * g
    yum = lambda x, n: np.convolve(x, np.ones(n) / n, 'same')
    def kalem(dur, seed, g=.16):
        q = np.random.default_rng(seed); n = int(dur * SR); x = yum(np.diff(q.standard_normal(n), prepend=0), 4); t = np.arange(n) / SR
        env = (.35 + .65 * np.clip(np.sin(2 * np.pi * 3.2 * t + q.uniform(0, 6)), 0, 1)) * (.7 + .3 * np.sin(2 * np.pi * 1.1 * t))
        return x * env * np.clip(t / .05, 0, 1) * np.clip((dur - t) / .08, 0, 1) * g
    def tik(g=.5, f=90):
        n = int(.12 * SR); t = np.arange(n) / SR
        return (np.sin(2 * np.pi * f * t) * np.exp(-t * 40) + yum(r.standard_normal(n), 8) * np.exp(-t * 90) * .5) * g
    def hisirti(dur, g, n_=40, sekil=2):
        n = int(dur * SR); t = np.arange(n) / n; return yum(r.standard_normal(n), n_) * np.sin(np.pi * t) ** sekil * g
    def tink(f=2400, g=.32):
        n = int(.35 * SR); t = np.arange(n) / SR; x = (np.sin(2 * np.pi * f * t) + .5 * np.sin(2 * np.pi * f * 2.7 * t)) * np.exp(-t * 18) * g
        k = tik(.25, 180); x[:len(k)] += k; return x
    def ugultu(dur, g):
        n = int(dur * SR); t = np.arange(n) / SR
        return (yum(r.standard_normal(n), 300) * 6 + np.sin(2 * np.pi * 60 * t) * .3 + np.sin(2 * np.pi * 120 * t) * .15) * g
    def bum(g=.5):
        n = int(1.2 * SR); t = np.arange(n) / SR; return np.sin(2 * np.pi * (55 + 30 * np.exp(-t * 6)) * t) * np.exp(-t * 3.5) * g
    AC = A.P
    ekle(kalem(AC['tarih'][1] - AC['tarih'][0], 2), AC['tarih'][0]); ekle(kalem(AC['satir'][1] - AC['satir'][0], 3), AC['satir'][0])
    k0, k1 = AC['karikatur']; ekle(kalem(k1 - k0, 5, .12), k0)
    ekle(hisirti(AC['dalis'][1] - AC['dalis'][0] + .2, .3, 80, 1.2), AC['dalis'][0])
    ekle(tik(.22, 140), AC['dalis'][1]); ekle(hisirti(.18, .1, 10, 1), AC['dalis'][1])
    K = AC['kulis']
    if A.PLAN.get('kostum'): ekle(hisirti(K['bere'][1] - K['bere'][0], .12, 30, 1.5), K['bere'][0])
    for ti in AC['dokun']: ekle(tink(), ti)
    ekle(ugultu(G1 - G0, .02), G0)
    for tc in (G0, K2, K3): ekle(tik(.2, 140), tc); ekle(hisirti(.18, .1, 10, 1), tc)
    dn = int((G1 - K3) * SR); ekle(ugultu(G1 - K3, .03) * np.linspace(0, 1, dn), K3)
    ekle(hisirti(GEC, .25, 120, 1.5), G1); ekle(bum(.3), G1 + GIR * GEC)
    y = np.stack([efx, efx], 1)[:int(DUR * SR)]; y /= np.abs(y).max() * 1.1
    os.makedirs(os.path.join(gd, 'audio'), exist_ok=True); ham = os.path.join(gd, 'audio', 'ham.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', ham], input=y.astype(np.float32).tobytes(), check=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', ham, '-af', 'loudnorm=I=-20:TP=-1.5:LRA=11', '-ar', '44100', os.path.join(gd, 'audio', 'mix.wav')], check=True)
    os.remove(ham)

def arka(sd):
    gd = os.path.join(sd, 'giris'); out = os.path.join(gd, 'arka'); os.makedirs(out, exist_ok=True)
    shutil.copy(os.path.join(ROOT, 'stories', '_sahne_girisi', 'cizgi.js'), os.path.join(gd, 'cizgi.js'))
    n = int(round(DUR * FPS)); kar = []
    if len(sys.argv) > 3 and sys.argv[3] == 'still':
        A.init()
        for ts in sys.argv[4:]: kare(int(float(ts) * FPS))[0].convert('RGB').save(f'{gd}/still_{ts}.png')
        return
    with Pool(4, initializer=A.init) as pool:
        for i, (b, c) in enumerate(pool.imap(work, range(n), chunksize=4)):
            Image.frombytes('RGB', (W, H), b).save(f'{out}/{i:05d}.jpg', quality=92); kar.append(c)
    json.dump({'DUR': DUR, 'FPS': FPS, 'PRE': PRE, 'G0': G0, 'G1': G1, 'K2': K2, 'K3': K3, 'GEC': GEC, 'kar': kar}, open(os.path.join(gd, 'giris.json'), 'w'))
    ses(gd); print('ok giris', n, 'kare', DUR, 'sn')

# ---------------- birleştir: giriş + odak geçişi (yakınlaşma, bulanık → net) + hikâye ----------------
def oku(video, ss, n):
    b = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(ss), '-i', video, '-frames:v', str(n), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    return [Image.frombytes('RGB', (W, H), b[i * W * H * 3:(i + 1) * W * H * 3]) for i in range(len(b) // (W * H * 3))]

def birlestir(sd):
    ad = os.path.basename(sd); gd = os.path.join(sd, 'giris'); G = json.load(open(os.path.join(gd, 'giris.json')))
    gv = os.path.join(gd, 'out', 'giris.mp4'); hv = os.path.join(sd, 'out', ad + '.mp4')
    i0 = int(round(G1 * FPS)); ng = int(round(GEC * FPS)); nh = int(round((1 - GIR) * GEC * FPS))
    gk = oku(gv, G1, ng); hk = oku(hv, BAS, nh + 2)
    c = G['kar'][i0]; Ps = (c['x'], c['y'] - .55 * c['h'])                   # adamın göğsü
    tmp = tempfile.mkdtemp()
    for j in range(ng):
        u = j / ng; z = 1 + 3.2 * ease(seg(u, .1, .85)) ** 1.6
        a = 1 / z; tx, ty = lerp(Ps[0], W / 2, ease(seg(u, .1, .85))), lerp(Ps[1], H * .45, ease(seg(u, .1, .85)))
        im = gk[min(j, len(gk) - 1)].transform((W, H), Image.AFFINE, (a, 0, Ps[0] - tx * a, 0, a, Ps[1] - ty * a), Image.BICUBIC)
        b = 7 * math.sin(math.pi * seg(u, .25, .8)) + 7 * seg(u, .8, 1)
        if b > .3: im = im.filter(ImageFilter.GaussianBlur(b))
        h = seg(u, GIR, 1.0)
        if h > 0:
            st = hk[min(j - int(GIR * ng), len(hk) - 1)]; bb = 8 * (1 - h)
            if bb > .3: st = st.filter(ImageFilter.GaussianBlur(bb))
            im = Image.blend(im, st, ease(seg(h, 0, .7)))
        im.save(f'{tmp}/{j:04d}.png')
    enc = ['-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '-r', str(FPS)]
    ff = lambda *a: subprocess.run(['ffmpeg', '-y', '-v', 'error', *map(str, a)], check=True)
    ff('-i', gv, '-t', G1, '-an', *enc, f'{tmp}/A.mp4')
    ff('-framerate', FPS, '-i', f'{tmp}/%04d.png', *enc, f'{tmp}/B.mp4')
    ff('-ss', BAS + (1 - GIR) * GEC, '-i', hv, '-an', *enc, f'{tmp}/C.mp4')
    ff('-i', f'{tmp}/A.mp4', '-i', f'{tmp}/B.mp4', '-i', f'{tmp}/C.mp4', '-filter_complex', '[0:v][1:v][2:v]concat=n=3:v=1:a=0[v]', '-map', '[v]', *enc, f'{tmp}/V.mp4')
    # ses: giriş efektleri + hikâyenin kendi sesi (HIK0'da başlar)
    son = os.path.join(sd, 'out', ad + '-tam.mp4')
    ff('-i', f'{tmp}/V.mp4', '-i', os.path.join(gd, 'audio', 'mix.wav'), '-i', os.path.join(sd, 'audio', 'mix.wav'), '-filter_complex',
       f'[1:a]aresample=44100,aformat=channel_layouts=stereo[g];[2:a]aresample=44100,aformat=channel_layouts=stereo,atrim=start={BAS},asetpts=PTS-STARTPTS,adelay={int((HIK0 + BAS) * 1000)}|{int((HIK0 + BAS) * 1000)}[h];'
       f'[g][h]amix=inputs=2:duration=longest:normalize=0[a]', '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', son)
    shutil.rmtree(tmp)
    if os.environ.get('KAPAK', '1') != '0':                                   # Instagram: ilk saniye kapak resmi (Mehmet 2026-12-09); KAPAK=0 kapatır
        k = son[:-4] + '-kapakli.mp4'
        subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'kapak.py'), sd, son, k], check=True); os.replace(k, son)
    print('->', son)

if __name__ == '__main__':
    {'arka': arka, 'birlestir': birlestir}[sys.argv[1]](SD)
