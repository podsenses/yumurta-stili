# Yayın masası kamera denemesi (B): 2x2 monitör → kameraman açılar arasında tıklayarak geçer (sert kesme + kısa parazit + tık sesi).
# Dünya kareleri cizgi.js'ten (node cizgi.mjs kamera-deneme), kareleri ayıklayıp: python3 kamera.py <dunya_klasoru> <cikti_klasoru> <fontlar>
import sys, os, numpy as np, wave
from PIL import Image, ImageDraw, ImageFont
DN, OUT, FD = sys.argv[1:4]; W, H, FPS = 1080, 1920, 24
KAM = {"KAM 01": (1.0, 540, 960), "KAM 02": (2.8, 965, 760), "KAM 03": (2.4, 420, 1100), "KAM 04": (1.8, 250, 1050)}
IZGARA = ["KAM 01", "KAM 02", "KAM 03", "KAM 04"]
AKIS = [(1.4, "KAM 04"), (2.5, "KAM 02"), (3.2, "KAM 03")]           # (başlangıç, kamera): ressam girişte, tablolar, palet ve tabure
SECIM = [(.5, 0), (.85, 2), (1.15, 3)]                                # ızgarada imlecin gezdiği monitörler (tık sesli)
F = ImageFont.truetype(f'{FD}/Nunito.ttf', 46); F.set_variation_by_axes([800])
FM = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf', 40)
def kirp(im, z, cx, cy):
    w, h = W / z, H / z; x0, y0 = min(max(cx - w / 2, 0), W - w), min(max(cy - h / 2, 0), H - h)
    return im if z == 1 else im.crop((int(x0), int(y0), int(x0 + w), int(y0 + h))).resize((W, H), Image.BICUBIC)
def cctv(im, ad, t, tarama=True):
    a = np.asarray(im, float) * .92 + 8
    if tarama: a[::4] *= .9
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    d.text((60, 70), ad, font=F, fill=(255, 255, 255))
    if int(t * 2) % 2 == 0: d.ellipse([W - 300, 84, W - 270, 114], fill=(220, 50, 40))
    d.text((W - 250, 74), "REC", font=F, fill=(255, 255, 255))
    d.text((60, H - 110), f"08.12.2026  20:00:{int(t):02d}", font=FM, fill=(255, 255, 255))
    return im
def parazit(seed):
    n = np.random.default_rng(seed).integers(60, 200, (H // 6, W // 6), dtype=np.uint8)
    return Image.fromarray(n).resize((W, H), Image.NEAREST).convert('RGB')
os.makedirs(OUT, exist_ok=True)
for i in range(5 * FPS):
    t = i / FPS; dn = Image.open(f'{DN}/{i + 1:04d}.jpg').convert('RGB')
    if t < AKIS[0][0]:
        im = Image.new('RGB', (W, H), (12, 12, 14)); d = ImageDraw.Draw(im); sec = max([j for s, j in SECIM if t >= s], default=None)
        for j, ad in enumerate(IZGARA):
            x, y = (j % 2) * 540, 360 + (j // 2) * 600
            im.paste(cctv(kirp(dn, *KAM[ad]), ad, t, False).resize((540, 960)).crop((0, 180, 540, 780)), (x, y))
            d.rectangle([x, y, x + 539, y + 599], outline=(240, 200, 60) if j == sec else (40, 40, 44), width=8 if j == sec else 6)
    else:
        k = max(j for j, (s, _) in enumerate(AKIS) if t >= s); s, ad = AKIS[k]
        im = parazit(i) if t - s < .08 else cctv(kirp(dn, *KAM[ad]), ad, t)
    im.save(f'{OUT}/{i:04d}.jpg', quality=90)
# ses: kameraman düğmesi (kuru tık), ızgarada imleç tıkları
sr = 44100; out = np.zeros(5 * sr); r = np.random.default_rng(3)
def tik(at, g):
    n = int(.05 * sr); tt = np.arange(n) / sr; x = (r.standard_normal(n) * np.exp(-tt * 300) + np.sin(2 * np.pi * 1800 * tt) * np.exp(-tt * 120)) * g
    i0 = int(at * sr); out[i0:i0 + n] += x[:len(out) - i0]
for s, _ in SECIM: tik(s, .35)
for s, _ in AKIS: tik(s, .6); tik(s + .025, .3)
pz = r.standard_normal(int(.08 * sr)) * .08
for s, _ in AKIS: i0 = int(s * sr); out[i0:i0 + len(pz)] += pz
with wave.open(f'{OUT}/ses.wav', 'wb') as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(sr); f.writeframes((np.clip(out, -1, 1) * 32767).astype(np.int16).tobytes())
