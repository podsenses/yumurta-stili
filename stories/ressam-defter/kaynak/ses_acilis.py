# Açılış efektleri: kapak, kalem cızırtısı, defterden çıkış hışırtısı, 360° kamera rüzgârı, ayak sesleri, oturma.
# Kullanım: python3 ses_acilis.py acilis_efekt.wav   (sonra eski miks PRE sn geciktirilip üstüne eklenir, bkz. README)
import numpy as np, wave, json, sys
sr = 44100; A = json.load(open('../acilis.json')); PRE = A['PRE']
out = np.zeros(int((PRE + 1) * sr)); r = np.random.default_rng(1)
def ekle(a, s): i = int(s * sr); out[i:i + len(a)] += a[:len(out) - i]
def yumusat(x, n): return np.convolve(x, np.ones(n) / n, 'same')
def kalem(dur, seed):
    q = np.random.default_rng(seed); n = int(dur * sr); x = np.diff(q.standard_normal(n), prepend=0); x = yumusat(x, 6)
    t = np.arange(n) / sr; env = (.55 + .45 * np.sin(2 * np.pi * 7 * t + q.uniform(0, 6))) * (.6 + .4 * np.sin(2 * np.pi * 2.3 * t))
    return x * env * np.clip(t / .05, 0, 1) * np.clip((dur - t) / .08, 0, 1) * .07
def hisirti(dur, guc, n_=40, sekil=2):
    n = int(dur * sr); t = np.arange(n) / dur / sr; w = yumusat(r.standard_normal(n), n_)
    return w * np.sin(np.pi * t) ** sekil * guc
def tik(guc=.5, f=90):
    n = int(.12 * sr); t = np.arange(n) / sr
    return (np.sin(2 * np.pi * f * t) * np.exp(-t * 40) + yumusat(r.standard_normal(n), 8) * np.exp(-t * 90) * .5) * guc
k0, k1 = A['kapak']; ekle(hisirti(k1 - k0, .5, 25, 1), k0); ekle(tik(.35, 70), k1 - .05)            # kapak açılır, masaya düşer
ekle(kalem(A['tarih'][1] - A['tarih'][0], 2), A['tarih'][0])
ekle(kalem(A['satir'][1] - A['satir'][0], 3), A['satir'][0])
ekle(kalem(A['karikatur'][1] - A['karikatur'][0], 4) * .8, A['karikatur'][0])
c0, c1 = A['cikis']; ekle(hisirti(c1 - c0 + .2, .45, 60, 1.5), c0)                                  # sayfadan çıkış
o0, o1 = A['orbit']; ekle(hisirti(o1 - o0, .22, 200, 1), o0)                                        # kamera dönüşü (yumuşak rüzgâr)
t = o0 + .3
while t < o1 - .3: ekle(tik(.18, 110), t); t += 1 / (1.7 * 2)                                       # yerinde adımlar
y0, y1 = A['yuru']; t = y0
while t < y1: ekle(tik(.28, 100), t); t += .25
ekle(tik(.5, 60), A['otur'][1] - .1)                                                                # tabureye oturma
out = np.clip(out, -1, 1)
with wave.open(sys.argv[1], 'wb') as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(sr); f.writeframes((out * 32767).astype(np.int16).tobytes())
