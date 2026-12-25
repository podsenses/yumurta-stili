# sentez efektler: giriş vuruşları, motor tıkırtısı (hikâyenin sesi), kâğıt, torpido kapağı, radyo düğmesi, dörtlü flaşör → efekt.wav
import numpy as np, os, subprocess
os.environ.pop('TAHMINI', None)
import render as R
SR = 48000; N = int(R.DUR * SR); y = np.zeros(N); r = np.random.default_rng(5); C, T, E, O = R.C, R.T, R.E, R.OLAY
def koy(t, s, g):
    o = int(t * SR); s = s[:max(0, N - o)]; y[o:o + len(s)] += s * g
def zaman(L): return np.arange(int(L * SR)) / SR
def zar(n, a=.004, b=.03):
    e = np.ones(n); A, B = int(a * SR), int(b * SR); e[:A] = np.linspace(0, 1, A); e[-B:] = np.linspace(1, 0, B); return e
def tik(f=1300): q = zaman(.03); return np.sin(2 * np.pi * f * q) * np.exp(-q * 190)
def vurus(f=70): q = zaman(.16); return np.sin(2 * np.pi * (f * q + 60 * np.exp(-q * 40) / 40)) * np.exp(-q * 26)
def motor(f=1.): q = zaman(.09); return (np.sin(2 * np.pi * 410 * f * q) + .6 * np.sin(2 * np.pi * 1130 * f * q) + .25 * r.normal(0, 1, len(q))) * np.exp(-q * 62) * zar(len(q))
def tikirti(a, b, g, hiz=4.8, g2=None):
    t, k = a, 0
    while t < b: koy(t, motor(1 if k % 2 else .86), (g if g2 is None else R.lerp(g, g2, (t - a) / (b - a))) * (1 if k % 2 == 0 else .6)); t += 1 / hiz * (1 + r.normal(0, .02)); k += 1
def kagit(L=.35): q = zaman(L); n = r.normal(0, 1, len(q)); n = np.diff(n, prepend=0); return n * np.abs(np.sin(q * 38)) * zar(len(q), .02, .12)
def kapi(): q = zaman(.2); return vurus(95)[:len(q)].copy() * 1.
koy(.15, motor(), .10); koy(.36, motor(.86), .06); koy(.95, motor(), .10)
for ad, b in R.SC:
    if .5 < b < R.GIRIS: koy(b, vurus(), .26)
tikirti(C[2][1], T[3] - .1, .05); tikirti(T[3], E[3], .05); tikirti(E[3] + .1, T[4] - .5, .16)          # müzik susunca yalnız motor
koy(C[4][1], kagit(), .05); koy(C[8][0] + .3, kagit(.5), .06); koy(O['torpido'] + .32, kapi(), .5); koy(O['torpido'] + .33, tik(700), .16)
koy(C[16][0] + .7, kagit(), .04); koy(C[18][1] + .1, vurus(55), .3)
tikirti(C[21][1], O['radyo1'], .10); tikirti(O['radyo1'], O['radyo2'], .10, g2=.05); tikirti(O['radyo2'], T[24], .035)      # radyo açıldıkça altta kalır
for t in (O['radyo1'], O['radyo2']): koy(t, tik(900), .16)
t = T[24]; k = 0
while t < O['dur']: u = (t - T[24]) / (O['dur'] - T[24]); koy(t, motor(1 - .25 * u), .10); t += (.21 + .3 * u); k += 1            # yavaşlar, ölür
koy(O['dur'], vurus(50), .35)
t = O['dur'] + .3
while t < T[25] - .2: koy(t, tik(1500), .07); koy(t + .31, tik(1100), .06); t += .625
koy(T[25] + .1, tik(700), .14); koy(T[25] + .12, kapi(), .3); koy(C[25][1], kagit(), .06); koy(T[26] - .1, kagit(.45), .06); koy(C[26][1] + .05, kagit(.5), .02)
koy(O['kapat'], tik(800), .22); koy(O['kapat'] + .02, vurus(80), .12)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', 'efekt.wav'], input=y.astype(np.float32).tobytes(), check=True)
