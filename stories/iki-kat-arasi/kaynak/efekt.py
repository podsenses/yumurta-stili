# sentez efektler: buzdolabı kayması, telefon titreşimi, telsiz tıkı, radar, merdiven ışığı, kapı, zil, ayak sesi → efekt.wav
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
def gicir(L=.5): q = zaman(L); f = 170 + 60 * np.sin(q * 9); return (np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * .3 + .5 * r.normal(0, 1, len(q))) * np.abs(np.sin(q * 33)) * zar(len(q), .03, .15)
def titresim(L=.75): q = zaman(L); return np.sin(2 * np.pi * 155 * q) * (.6 + .4 * np.sign(np.sin(2 * np.pi * 27 * q))) * zar(len(q), .02, .05)
def bip(f, L, b=.05): q = zaman(L); return np.sin(2 * np.pi * f * q) * zar(len(q), .006, b)
def hisirti(L): q = zaman(L); n = np.convolve(r.normal(0, 1, len(q)), np.ones(5) / 5, 'same'); return n * zar(len(q), .02, .05)
def ayak(): q = zaman(.12); return (np.sin(2 * np.pi * 88 * q) + .3 * r.normal(0, 1, len(q))) * np.exp(-q * 42)
def kapi(): q = zaman(.2); return vurus(95)[:len(q)].copy() * 1.
koy(C[2][2], vurus(60), .3); koy(O['kay'], gicir(), .10); koy(O['kay'] + .16, vurus(52), .4)
t = T[4] - .25
while t < T[5] - .5: koy(t, titresim(), .13); t += 1.25
koy(O['kapat'], bip(520, .09), .10); koy(C[8][1] + .05, kapi(), .22)
for g in (14, 18, 19): koy(T[g] - .16, tik(1500), .16); koy(T[g] - .14, hisirti(E[g] - T[g] + .3), .010); koy(E[g] + .2, tik(1200), .14)          # telsiz mandalı ve hışırtısı
t = T[20]
while t < O['sus']: koy(t, bip(980, .5, .45), .06); t += .8
koy(O['isik'], tik(620), .3); koy(O['isik'] + .02, vurus(80), .16)
koy(O['isik'] + .1, bip(100, T[29] - O['isik'] - .3, 1.), .010)          # karanlıkta apartmanın uğultusu
koy(O['kapi1'], tik(700), .18); koy(O['kapi1'] + .03, gicir(.35), .03); koy(O['kapi2'] + .3, kapi(), .5)
koy(O['bas'], bip(760, .07), .12); koy(O['bas'] + .3, bip(425, max(.3, min(1., T[30] - O['bas'] - .35))), .06)
koy(O['yanar'], tik(620), .3); koy(O['yanar'] + .02, vurus(80), .14)
for k in range(5): koy(O['yanar'] + .5 + .36 * k, ayak(), .10 + .035 * k)          # aşağıdan gelen ayak sesi
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', 'efekt.wav'], input=y.astype(np.float32).tobytes(), check=True)
