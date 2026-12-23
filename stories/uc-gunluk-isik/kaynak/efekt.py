# sentez efektler: telefon titreşimi ve zili (kapak, g3-g4), giriş kesmelerinde yumuşak vuruş, sinyal tıkı → efekt.wav
import numpy as np, json, os, subprocess
os.environ.pop('TAHMINI', None)
import render as R
SR = 48000; N = int(R.DUR * SR); y = np.zeros(N); r = np.random.default_rng(5); O = R.OLAY
def koy(t, s, g):
    o = int(t * SR); s = s[:max(0, N - o)]; y[o:o + len(s)] += s * g
def zar(n, a=.004, b=.03):
    e = np.ones(n); A, B = int(a * SR), int(b * SR); e[:A] = np.linspace(0, 1, A); e[-B:] = np.linspace(1, 0, B); return e
def titres(L):
    t = np.arange(int(L * SR)) / SR; return (np.sign(np.sin(2 * np.pi * 152 * t)) * .35 + np.sin(2 * np.pi * 152 * t) + .3 * np.sin(2 * np.pi * 456 * t)) * (.75 + .25 * np.sin(2 * np.pi * 24 * t)) * zar(len(t))
def zil(L):
    t = np.arange(int(L * SR)) / SR; f = np.where((t * 12).astype(int) % 2 == 0, 1046.5, 1318.5); ph = 2 * np.pi * np.cumsum(f) / SR; return (np.sin(ph) + .25 * np.sin(2 * ph)) * zar(len(t))
koy(.12, titres(.5), .10); koy(.12, zil(.5), .07); koy(.86, titres(.5), .10); koy(.86, zil(.5), .07)      # kapak: telefon çalıyor
t = O['zil']; son = O['kes']
while t < son:
    L = min(.62, son - t)
    if L > .08: koy(t, titres(L), .07); koy(t, zil(L), .05)
    t += .86
for ad, b in R.SC:
    if .5 < b < R.GIRIS: n = int(.16 * SR); q = np.arange(n) / SR; koy(b, np.sin(2 * np.pi * (70 * q + 60 * np.exp(-q * 40) / 40)) * np.exp(-q * 26), .28)
n = int(.10 * SR); q = np.arange(n) / SR; koy(O['kes'] - .03, (np.sin(2 * np.pi * 95 * q) + .5 * r.normal(0, 1, n) * np.exp(-q * 160)) * np.exp(-q * 45), .5)      # telefon koltuğa kapanır
t = O['sinyal'] + .02; k = 0
while t < R.DUR - 1.6: n = int(.03 * SR); q = np.arange(n) / SR; koy(t, np.sin(2 * np.pi * (1500 if k % 2 == 0 else 1150) * q) * np.exp(-q * 190), .13); t += .38 if k % 2 == 0 else .34; k += 1
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', 'efekt.wav'], input=y.astype(np.float32).tobytes(), check=True)
