# Açılış efektleri: (kapak sessiz) belirgin yavaş kalem, dalış hışırtısı, kamera kesmeleri, cama tıklama, ayak sesleri, oturma.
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
# kapak sessiz açılır (Mehmet). Kalem: yavaş ve belirgin
def kalem2(dur, seed):
    q = np.random.default_rng(seed); n = int(dur * sr); x = np.diff(q.standard_normal(n), prepend=0); x = yumusat(x, 4)
    t = np.arange(n) / sr; env = (.35 + .65 * np.clip(np.sin(2 * np.pi * 3.2 * t + q.uniform(0, 6)), 0, 1)) * (.7 + .3 * np.sin(2 * np.pi * 1.1 * t))
    return x * env * np.clip(t / .05, 0, 1) * np.clip((dur - t) / .08, 0, 1) * .16
ekle(kalem2(A['tarih'][1] - A['tarih'][0], 2), A['tarih'][0])
ekle(kalem2(A['satir'][1] - A['satir'][0], 3), A['satir'][0])
ekle(kalem2(A['karikatur'][1] - A['karikatur'][0], 4), A['karikatur'][0])
d0, d1 = A['dalis']; ekle(hisirti(d1 - d0 + .2, .35, 80, 1.2), d0)
for p in A['planlar']: ekle(tik(.22, 140), p['t'][0]); ekle(hisirti(.18, .12, 10, 1), p['t'][0])   # kamera kesmesi
def tink(f=2400, guc=.35):
    n = int(.35 * sr); t = np.arange(n) / sr
    x = (np.sin(2 * np.pi * f * t) + .5 * np.sin(2 * np.pi * f * 2.7 * t)) * np.exp(-t * 18) * guc; k = tik(.25, 180); x[:len(k)] += k
    return x
K = A['kulis']
for ti in K['dokun']: ekle(tink(), ti)
def adimlar(a, b, ara=.3, g=.28):
    t = a
    while t < b: ekle(tik(g, 95), t); t += ara
adimlar(*K['yak']); adimlar(*K['geri'])
G = A['giris']                                                                                     # kulisten sonra adım sesi yok (Mehmet)
ekle(tik(.35, 60), G['otur'][1] - .1)
i0, i1 = A['isik']; ekle(hisirti(i1 - i0, .05, 400, 1), i0)                                         # dimmer: çok hafif uğultu
out = np.clip(out, -1, 1)
with wave.open(sys.argv[1], 'wb') as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(sr); f.writeframes((out * 32767).astype(np.int16).tobytes())
