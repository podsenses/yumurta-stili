# ses_ozellik.py — ses kaydından kare başına özellikler (yalnız numpy + ffmpeg).
#   python ses_ozellik.py <voice.wav> <out.json> [fps=30]
# Çıktı (her biri kare başına bir sayı):
#   env    0..1  ses zarfı (zarf.py ile aynı fikir): ağız açıklığı
#   vurgu  0..1  ses yüksekliğinin ani artışı (hece/vurgu başı): baş ve el vuruşları
#   perde  yarım ton, konuşmanın ortanca perdesine göre (sessizde 0)
#   yogun  0..1  yükseklik + perde sapması, ~0.4 sn yumuşatılmış: duygunun şiddeti (duyguYogun)
import sys, json, subprocess
import numpy as np
wav, out = sys.argv[1], sys.argv[2]
fps = int(sys.argv[3]) if len(sys.argv) > 3 else 30
SR = 16000
x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', wav, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                                 capture_output=True, check=True).stdout, np.float32)
hop = SR // fps; n = len(x) // hop
win = int(.04 * SR)
def frame(i):
    c = i * hop + hop // 2; return x[max(0, c - win // 2): c + win // 2]

rms = np.array([np.sqrt(np.mean(frame(i) ** 2) + 1e-12) for i in range(n)])
db = 20 * np.log10(rms + 1e-9)
konusma = db > np.percentile(db, 95) - 30                     # en yüksek seslerin 30 dB altı: konuşma sayılır
ref = np.percentile(rms[konusma], 95) if konusma.any() else 1
env = np.clip(rms / ref, 0, 1); env = np.convolve(env, [.25, .5, .25], mode='same')

# perde: özilinti, 75–400 Hz
def f0(s):
    s = s - s.mean()
    if len(s) < win or np.sqrt(np.mean(s ** 2)) < 1e-4: return 0.0
    r = np.correlate(s, s, 'full')[len(s) - 1:]; r /= r[0] + 1e-12
    lo, hi = SR // 400, SR // 75
    k = lo + int(np.argmax(r[lo:hi]))
    return SR / k if r[k] > .45 else 0.0
F = np.array([f0(frame(i)) if konusma[i] else 0.0 for i in range(n)])
ses = F > 0
med = np.median(F[ses]) if ses.any() else 1
perde = np.where(ses, 12 * np.log2(np.maximum(F, 1) / med), 0.0)
perde = np.clip(perde, -12, 12)

# vurgu: dB'deki pozitif sıçrama
d = np.diff(np.convolve(db, np.ones(3) / 3, mode='same'), prepend=db[0])
vurgu = np.clip(d / 6, 0, 1) * konusma

# yoğunluk: konuşmanın ortalamasına göre yükseklik + perdenin mutlak sapması
dbz = (db - np.median(db[konusma])) / (np.std(db[konusma]) + 1e-6) if konusma.any() else db * 0
pz = np.abs(perde) / 4
ham = np.where(konusma, .5 + .18 * dbz + .2 * pz, 0)
k = int(.4 * fps); ker = np.hanning(2 * k + 1); ker /= ker.sum()
yogun = np.clip(np.convolve(ham, ker, mode='same'), 0, 1)

r3 = lambda a: [round(float(v), 3) for v in a]
json.dump({'fps': fps, 'env': r3(env), 'vurgu': r3(vurgu), 'perde': r3(perde), 'yogun': r3(yogun)}, open(out, 'w'))
print('OK', n, 'kare; konuşma', round(konusma.mean() * 100), '%; ortanca perde', round(float(med)), 'Hz')
