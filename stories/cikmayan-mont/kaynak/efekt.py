# sentez efektler: giriş kesmelerinde yumuşak vuruş, saat tıkı, kaşık, mesaj sesi, damla, telefon zili, tabak → efekt.wav
import numpy as np, os, subprocess
os.environ.pop('TAHMINI', None)
import render as R
SR = 48000; N = int(R.DUR * SR); y = np.zeros(N); r = np.random.default_rng(5); C, T, E = R.C, R.T, R.E
def koy(t, s, g):
    o = int(t * SR); s = s[:max(0, N - o)]; y[o:o + len(s)] += s * g
def zaman(L): return np.arange(int(L * SR)) / SR
def zar(n, a=.004, b=.03):
    e = np.ones(n); A, B = int(a * SR), int(b * SR); e[:A] = np.linspace(0, 1, A); e[-B:] = np.linspace(1, 0, B); return e
def tik(f=1300): q = zaman(.03); return np.sin(2 * np.pi * f * q) * np.exp(-q * 190)
def cin(f, k=9, L=.5): q = zaman(L); return (np.sin(2 * np.pi * f * q) + .5 * np.sin(2 * np.pi * f * 2.76 * q) * np.exp(-q * 12)) * np.exp(-q * k) * zar(len(q))
def vurus(): q = zaman(.16); return np.sin(2 * np.pi * (70 * q + 60 * np.exp(-q * 40) / 40)) * np.exp(-q * 26)
def zil(L): t = zaman(L); f = np.where((t * 12).astype(int) % 2 == 0, 1046.5, 1318.5); ph = 2 * np.pi * np.cumsum(f) / SR; return (np.sin(ph) + .25 * np.sin(2 * ph)) * zar(len(t))
def damla(): q = zaman(.12); return np.sin(2 * np.pi * (520 * q + 900 * q * q * 4)) * np.exp(-q * 34) * zar(len(q))
koy(.15, cin(1900, 16, .3), .05); koy(.95, cin(1750, 16, .3), .05)                      # kapak: kaşık tencereye değer
for k in range(4): koy(T[0] + .1 + .22 * k, tik(1500 if k % 2 else 1150), .10)
for ad, b in R.SC:
    if .5 < b < R.GIRIS: koy(b, vurus(), .28)
koy(C[1][1] + .35, cin(1800, 14, .3), .05)
for k in range(4): koy(E[3] + .45 + .5 * k, tik(1500 if k % 2 else 1150), .035)           # sessizlikte yalnız saat
for f, d in ((880, 0), (1174, .13)): koy(T[8] - .05 + d, cin(f, 9), .07)
koy(C[9][0], tik(900), .12); koy(C[9][1], tik(900), .12)
for i in range(5): koy(T[13] + .3 + .45 * i, damla(), .10)
koy(C[25][1] - .1, zil(.6), .05); koy(C[25][1] + .75, zil(.35), .05)
koy(C[28][1] + .4, cin(1500, 10, .4), .06); koy(T[29] + .1, vurus(), .12)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', 'efekt.wav'], input=y.astype(np.float32).tobytes(), check=True)
