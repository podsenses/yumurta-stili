# "Nokta" sesi: ses kaydı yok. Açılış efektleri (kalem, noktanın "tık"ı, cama tıklama) + boş sahne tonu + boyutlarla büyüyen özgün piyano
# (noktada tek nota → çizgide tek ses melodi → düzlem/hacimde akorlar → insanla sıcak arpej → finalde çözülen akor) + küçük efektler.
# Piyano: Salamander Grand Piano örnekleri (CC BY 3.0, Alexander Holm). Kullanım (kaynak/ içinde): python3 muzik.py  → ../audio/mix.wav
import os, re, glob, json, subprocess, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(HERE, '..', 'sahne.json'))); AC = json.load(open(os.path.join(HERE, '..', 'acilis', 'acilis.json')))
T, DUR = S['T'], S['DUR']; SR = 48000; N = int((DUR + 1) * SR)
r = np.random.default_rng(7)
muz = np.zeros((N, 2)); efx = np.zeros((N, 2))

def ekle(buf, x, t, g=1.0, pan=0.0):
    i = int(t * SR)
    if i >= N: return
    x = x if x.ndim == 2 else np.stack([x * (1 - pan) ** .5 * 1.0, x * (1 + pan) ** .5 * 1.0], 1) / 1.0
    e = min(N, i + len(x)); buf[i:e] += x[:e - i] * g

# ---------- piyano ----------
NN = {'C': 0, 'D#': 3, 'F#': 6, 'A': 9}
def load(p):
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(b, np.float32).reshape(-1, 2).copy()
SMP = {}
for vv in (4, 8):
    for f in glob.glob(os.path.join(HERE, f'piano/audio-samples-piano-mp3-velocity{vv}-1.0.5/package/audio/*.mp3')):
        m = re.match(r'([A-G]#?)(\d)v', os.path.basename(f)); midi = 12 * (int(m.group(2)) + 1) + NN[m.group(1)]
        if 33 <= midi <= 100: SMP[(vv, midi)] = load(f)
def nota(t, midi, v=4, boy=2.0, g=.5):
    ks = [k for k in SMP if k[0] == v]; k = min(ks, key=lambda k: abs(k[1] - midi)); s = SMP[k]
    oran = 2 ** ((midi - k[1]) / 12); idx = np.arange(0, min(len(s) - 1, (boy + 1.2) * SR * oran), oran)
    x = np.stack([np.interp(idx, np.arange(len(s)), s[:, c]) for c in (0, 1)], 1)
    rel = int(1.0 * SR)
    if len(x) > rel: x[-rel:] *= np.linspace(1, 0, rel)[:, None] ** 2
    ekle(muz, x, t + r.normal(0, .006), g)
AKOR = {'Am': (57, [0, 3, 7]), 'F': (53, [0, 4, 7]), 'C': (48, [0, 4, 7]), 'G': (55, [0, 4, 7]), 'Dm': (50, [0, 3, 7]), 'E': (52, [0, 4, 7]),
        'Fmaj7': (53, [0, 4, 7, 11]), 'Am9': (57, [0, 3, 7, 14]), 'Dsus': (50, [0, 5, 7])}
def akor(t, ad, boy, g=.32, v=4, yay=0.0):
    kok, iv = AKOR[ad]; nota(t, kok - 12, v, boy, g * 1.3)
    for j, i in enumerate(iv): nota(t + yay * j, kok + i, v, boy, g)
def arpej(t, ad, boy, adim=.5, g=.3):
    kok, iv = AKOR[ad]; desen = [kok, kok + iv[2], kok + 12, kok + 12 + iv[1], kok + 12 + iv[2], kok + 12 + iv[1], kok + 12, kok + iv[2]]
    nota(t, kok - 12, 4, boy, g * 1.4); k = 0; x = t
    while x < t + boy - .05: nota(x, desen[k % len(desen)], 4, adim * 3, g * (1 if k % 2 == 0 else .8)); x += adim; k += 1

# sahne 1-3: tek nota (nokta), ihtimalde beşli
for x in np.arange(T[0] + .2, T[3], 2.5): nota(x, 69, 4, 2.4, .42)
for x in np.arange(T[2] + .4, T[3], 1.4): nota(x, 76, 4, 1.6, .18)
# sahne 4: tek ses melodi, çizgi uzadıkça yükselir
mel = [69, 71, 72, 74, 76, 74, 76, 79, 81, 79, 81, 84]
for j, m in enumerate(mel): nota(T[3] + .3 + j * .55, m, 8 if j in (0, 7) else 4, 1.2, .34)
# sahne 5-6: düzlem ve hacim: akorlar
for j, ad in enumerate(['Am', 'F', 'C', 'G']): akor(T[4] + .2 + j * 2.2, ad, 2.4, .26, yay=.05)
akor(T[5] + .1, 'Fmaj7', 4.0, .26, yay=.12); nota(T[5] + .1, 84, 8, 3, .25)
# sahne 7-8: ekran: seyrek, askıda
akor(T[6] + .2, 'Dsus', 4.8, .2, yay=.2); akor(T[7] + .3, 'Dm', 3.4, .2, yay=.2); akor(T[7] + 3.8, 'E', 3.2, .2, yay=.2)
# sahne 9-11: insan: sıcak arpej
seq = ['C', 'Am', 'F', 'G', 'C', 'Am', 'F', 'Fmaj7', 'C', 'G']
x = T[8] + .2
for ad in seq:
    if x >= T[11] - .5: break
    arpej(x, ad, 1.7, .425, .26); x += 1.7
for j, m in enumerate([76, 79, 77, 76, 74, 72]): nota(T[8] + .2 + j * 3.4 + 1.0, m, 8, 2.4, .28)
# sahne 12: semboller, 4'e yükseliş
ps = S['parcalar'][11]
for (a, _), ad in zip(ps, ['Am', 'F', 'C']): akor(a, ad, 2.6, .27, v=4, yay=.06)
a4 = ps[2][0] + .6; akor(a4, 'G', 1.6, .3, v=8, yay=.04); nota(a4, 91, 8, 2.5, .3); nota(a4 + .25, 88, 8, 2.2, .22)
# sahne 13: final, çözülen akor
akor(T[12] + 1.0, 'Am9', 5.2, .3, yay=.25); nota(T[12] + 2.6, 81, 8, 3.5, .25)

# yankı
L = int(2.6 * SR); tt = np.arange(L) / SR; ir = r.normal(0, 1, (L, 2)) * np.exp(-tt / .6)[:, None]; ir[:int(.02 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum())
F = 1 << int(np.ceil(np.log2(N + L)))
muz = muz * .8 + np.stack([np.fft.irfft(np.fft.rfft(muz[:, c], F) * np.fft.rfft(ir[:, c], F), F)[:N] for c in (0, 1)], 1) * .9

# ---------- efektler ----------
def yumusat(x, n): return np.convolve(x, np.ones(n) / n, 'same')
def kalem(dur, seed, g=.16):
    q = np.random.default_rng(seed); n = int(dur * SR); x = yumusat(np.diff(q.standard_normal(n), prepend=0), 4); t = np.arange(n) / SR
    env = (.35 + .65 * np.clip(np.sin(2 * np.pi * 3.2 * t + q.uniform(0, 6)), 0, 1)) * (.7 + .3 * np.sin(2 * np.pi * 1.1 * t))
    return x * env * np.clip(t / .05, 0, 1) * np.clip((dur - t) / .08, 0, 1) * g
def tebesir(dur, seed, g=.08):                                         # tebeşir sürtünmesi: daha kuru, tizce
    q = np.random.default_rng(seed); n = int(dur * SR); x = np.diff(np.diff(q.standard_normal(n), prepend=0), prepend=0); x = yumusat(x, 3); t = np.arange(n) / SR
    return x * (.6 + .4 * np.sin(2 * np.pi * 5 * t)) * np.clip(t / .05, 0, 1) * np.clip((dur - t) / .1, 0, 1) * g
def tik(g=.5, f=90):
    n = int(.12 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) * np.exp(-t * 40) + yumusat(r.standard_normal(n), 8) * np.exp(-t * 90) * .5) * g
def hisirti(dur, g, n_=40, sekil=2):
    n = int(dur * SR); t = np.arange(n) / n; return yumusat(r.standard_normal(n), n_) * np.sin(np.pi * t) ** sekil * g
def tink(f=2400, g=.32):
    n = int(.35 * SR); t = np.arange(n) / SR; x = (np.sin(2 * np.pi * f * t) + .5 * np.sin(2 * np.pi * f * 2.7 * t)) * np.exp(-t * 18) * g
    k = tik(.25, 180); x[:len(k)] += k; return x
def pop(g=.25, f0=320):                                                # noktanın zıplaması: yumuşak, kısa
    n = int(.14 * SR); t = np.arange(n) / SR; f = f0 * (1 + 1.2 * np.exp(-t * 40)); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 30) * g
def ugultu(dur, g):
    n = int(dur * SR); t = np.arange(n) / SR
    return (yumusat(r.standard_normal(n), 300) * 6 + np.sin(2 * np.pi * 60 * t) * .3 + np.sin(2 * np.pi * 120 * t) * .15) * g
def bum(g=.5):
    n = int(1.2 * SR); t = np.arange(n) / SR; return np.sin(2 * np.pi * (55 + 30 * np.exp(-t * 6)) * t) * np.exp(-t * 3.5) * g

# açılış (kapak sessiz)
ekle(efx, kalem(AC['tarih'][1] - AC['tarih'][0], 2), AC['tarih'][0]); ekle(efx, kalem(AC['satir'][1] - AC['satir'][0], 3), AC['satir'][0])
k0, k1 = AC['karikatur']; ekle(efx, tik(.55, 150), k0 + .35 * (k1 - k0)); ekle(efx, kalem(.25, 5, .1), k0 + .35 * (k1 - k0))
ekle(efx, hisirti(AC['dalis'][1] - AC['dalis'][0] + .2, .3, 80, 1.2), AC['dalis'][0])
ekle(efx, tik(.22, 140), AC['dalis'][1]); ekle(efx, hisirti(.18, .1, 10, 1), AC['dalis'][1])
K = AC['kulis']
ekle(efx, pop(.12, 220), K['esne'][0] + .4)
for h in (.5, 1.0): ekle(efx, pop(.22), K['bere'][0] + h * (K['bere'][1] - K['bere'][0]))
ekle(efx, pop(.25, 420), K['fark'] + .3)
for ti in AC['dokun']: ekle(efx, tink(), ti)
# 3B sahne girişi: oda tonu, kamera kesmeleri, zıplamalar, dimmer uğultusu (adım sesi yok)
G0, G1, K2, K3, S0 = S['G0'], S['G1'], S['K2'], S['K3'], S['S0']
ekle(efx, ugultu(G1 - G0, .02), G0)
for tc in (G0, K2, K3): ekle(efx, tik(.2, 140), tc); ekle(efx, hisirti(.18, .1, 10, 1), tc)
for kk in range(1, 6):
    u = kk / 6; tt_ = G0 + .2 + u * 4.2
    if u < .9: ekle(efx, pop(.18 * (1 - u * .6), 300 + 20 * kk), tt_, pan=.3 if tt_ < K2 else 0)
dn = int((G1 - K3) * SR); ekle(efx, ugultu(G1 - K3, .03) * np.linspace(0, 1, dn), K3)
# geçiş: noktaya dalış
ekle(efx, hisirti(GEC := S0 - G1, .25, 120, 1.5), G1); ekle(efx, bum(.45), G1 + .78 * GEC * 1.0)
# hikâye efektleri
ekle(efx, tik(.25, 600), T[0] + .1)                                      # nokta belirir
ekle(efx, tebesir(1.7, 11), T[3] + .3); ekle(efx, tebesir(1.8, 12), T[3] + 2.4); ekle(efx, tebesir(2.0, 13, .06), T[4] + .2); ekle(efx, tebesir(2.0, 14, .06), T[4] + 4.4)
for ti in (1.9, 2.5, 4.2): ekle(efx, tink(1900, .3), T[7] + ti)          # parmak cama
ekle(efx, tebesir(.6, 15, .05), T[9] + .4); ekle(efx, tebesir(.6, 16, .05), T[9] + .9)
ekle(efx, kalem(.5, 17, .08), T[8] + 1.4); ekle(efx, kalem(1.5, 18, .07), T[8] + 1.6)  # insan çizilir
ekle(efx, tik(.25, 180), S['EY']['ac'][0] + .3)                          # pencere
for x in np.arange(T[10], T[11], .5): ekle(efx, tik(.05, 1400), x)        # saat tik tak
ekle(efx, ugultu(T[12 + 1] - T[12] + 1.6 if len(T) > 13 else 6, .02), T[12])
ekle(efx, hisirti(2.6, .14, 200, 1), T[12] + .6)                         # perde açılır

# ses kaydı (varsa): her grubun sesi sahnesi başladıktan LEAD sn sonra; müzik konuşmanın altında kısılır (ducking)
ses = np.zeros((N, 2)); HZ = os.path.join(HERE, '..', 'voice', 'hizalama.json'); VW = os.path.join(HERE, '..', 'voice', 'voice.wav')
if os.path.exists(HZ) and os.path.exists(VW):
    gr = json.load(open(HZ))['gruplar']; LEAD = .4
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', VW, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    vx = np.frombuffer(b, np.float32).astype(float)
    for g, pr in enumerate(gr):
        a, e = max(0, pr[0][0] - .06), min(len(vx) / SR, pr[-1][1] + .3)
        x = vx[int(a * SR):int(e * SR)].copy(); f = int(.03 * SR); x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f)
        ekle(ses, x, T[g] + LEAD - .06)
    zarf = np.convolve(np.abs(ses[:, 0]), np.ones(int(.05 * SR)) / int(.05 * SR), 'same')
    aktif = (zarf > zarf.max() * .04).astype(float)
    k = int(.35 * SR); aktif = np.convolve(aktif, np.ones(k) / k, 'same'); aktif = np.clip(aktif * 3, 0, 1)
    duck = 1 - .6 * aktif                                              # konuşurken müzik ~ -8 dB
    muz *= duck[:, None]; efx *= (1 - .3 * aktif)[:, None]
    ses *= .9 / max(1e-6, np.abs(ses).max())
y = muz * .55 * (.55 if ses.any() else 1) + efx + ses
y[int((DUR - 1.4) * SR):] *= np.linspace(1, 0, len(y) - int((DUR - 1.4) * SR))[:, None] ** 1.5
y = y[:int(DUR * SR)]; y /= np.abs(y).max() * 1.1
os.makedirs(os.path.join(HERE, '..', 'audio'), exist_ok=True)
ham = os.path.join(HERE, 'ham.wav')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', ham], input=y.astype(np.float32).tobytes(), check=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', ham, '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11', '-ar', '44100', os.path.join(HERE, '..', 'audio', 'mix.wav')], check=True)
print('ok ses', round(DUR, 1))
