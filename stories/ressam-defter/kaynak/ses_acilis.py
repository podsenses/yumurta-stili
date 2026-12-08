# Açılış efektleri: kapak, kalem cızırtısı, dalış hışırtısı + canlanma arpeji, kamera kesmeleri, cama tıklama, ayak sesleri, oturma.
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
def tink(f=2400, guc=.35):                                                                         # cama parmak: tiz, kısa
    n = int(.35 * sr); t = np.arange(n) / sr
    x = (np.sin(2 * np.pi * f * t) + .5 * np.sin(2 * np.pi * f * 2.7 * t)) * np.exp(-t * 18) * guc; k = tik(.25, 180); x[:len(k)] += k
    return x
def nota(f, dur, guc):
    n = int(dur * sr); t = np.arange(n) / sr
    return (np.sin(2 * np.pi * f * t) + .3 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 3) * np.clip(t / .01, 0, 1) * guc
d0, d1 = A['dalis']; ekle(hisirti(d1 - d0 + .3, .35, 80, 1.2), d0)                                   # karikatüre yavaş dalış
for k, f in enumerate([523.3, 659.3, 784.0, 1046.5]): ekle(nota(f, 1.2, .12), d1 + .3 + k * .12)     # eskiz canlanır: kısa arpej
for p in A['planlar'][:5]: ekle(tik(.22, 140), p['t'][0]); ekle(hisirti(.18, .12, 10, 1), p['t'][0])   # kamera kesmesi
for ti in A['dokun']: ekle(tink(), ti)
p4 = A['planlar'][4]['t'][0]; t = p4 + .7
while t < A['dokun'][0] - .45: ekle(tik(.3, 95), t); t += .3                                         # kameraya doğru adımlar
t = A['dokun'][1] + .45
while t < A['yuru'][0] - .15: ekle(tik(.25, 95), t); t += .3
y0, y1 = A['yuru']; t = y0
while t < y1: ekle(tik(.28, 100), t); t += .25
ekle(tik(.5, 60), A['otur'][1] - .1)                                                                # tabureye oturma
out = np.clip(out, -1, 1)
with wave.open(sys.argv[1], 'wb') as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(sr); f.writeframes((out * 32767).astype(np.int16).tobytes())
