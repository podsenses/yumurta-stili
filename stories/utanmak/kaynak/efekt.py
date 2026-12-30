# sentez efektler: tuş sesleri, mesaj, kalp atışı, saat, çay bardağı, kuş, balonlar → efekt.wav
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
def kalemses(L): q = zaman(L); return hisirti(L) * np.clip(np.sin(q * 21), 0, 1) ** .6
def klavye(a, b, g):
    t = a
    while t < b: koy(t, tik(1700 + 500 * r.random()), g * (.6 + .4 * r.random())); koy(t, vurus(120)[:2400] * np.linspace(1, 0, 2400), g * .5); t += .11 + .13 * r.random()
import tempo as Q
def cam(f=2300, L=.5): q = zaman(L); return (np.sin(2 * np.pi * f * q) + .5 * np.sin(2 * np.pi * f * 1.48 * q)) * np.exp(-q * 11)
def pop(f=420): q = zaman(.09); return np.sin(2 * np.pi * (f * q + 1800 * q ** 2)) * zar(len(q), .004, .05)
v = 0
while Q.an(v) < T[9] - .5:          # kalp atışı: girişte hızlı, gece boyunca yavaş, sabah susar
    a = Q.an(v); g = .24 if a < O['dur'] else .15; v += 1
    for dt, f, k in ((0, 62, 1.), (.17, 50, .7)): q = zaman(.2); koy(a + dt, np.sin(2 * np.pi * (f * q + 38 * (1 - np.exp(-q * 30)) / 30)) * np.exp(-q * 20), g * k)
klavye(T[1], E[2] - .2, .10)
koy(T[3] + .02, tik(1500), .2); q = zaman(.32); koy(T[3] + .14, np.sin(2 * np.pi * (500 * q + 1500 * q ** 2)) * zar(len(q), .02, .2), .07)          # gönder
koy(C[4][1], vurus(60), .55); koy(T[5] + .05, tik(1100), .22); koy(T[6] - .02, pop(300), .10)
t = T[7]
while t < T[9] - .5: koy(t, tik(2100 if int((t - T[7]) * 2) % 2 else 1800), .06); t += .5
for a in (T[8] - .05, C[8][1] - .2): koy(a, tik(1600), .16)
for a in (C[10][2] + .4, C[10][2] + .55): koy(a, cam(), .05)
koy(C[17][1] + .33, np.sign(np.sin(2 * np.pi * np.cumsum(105 + 45 * np.sin(zaman(.28) * 17)) / SR)) * zar(len(zaman(.28)), .02, .12), .055)          # kısa, kısık
def otus(t0, g):
    for i, (f, L) in enumerate(((3100, .09), (3600, .07), (3300, .12), (3900, .10))): q = zaman(L); koy(t0 + .13 * i, np.sin(2 * np.pi * (f * q + 260 * np.sin(q * 70) / 70 * 6)) * zar(len(q), .01, .04), g)
otus(T[22] + .05, .05); otus(T[22] + 1.0, .045); otus(T[15] + .5, .02)
q = zaman(2.4); koy(T[23] + 2.6, np.convolve(r.normal(0, 1, len(q)), np.ones(60) / 9, 'same') * zar(len(q), .8, .9), .02)          # kış rüzgârı
koy(E[25] + .65, cam(2100), .06)
for i in range(7): koy(R.lerp(T[28] - .1, E[28] + .5, (i + .3) / 7), pop(360 + 40 * (i % 3)), .10)
for i in (0, 1): koy(C[29][1] + .45 * i, pop(380), .10)
koy(T[32] + .15, pop(300), .12); koy(T[32] + .2, vurus(58), .45)
for i in range(6): koy(C[33][1] - .1 + .24 * i, ayak(), .12 * (1 - i / 8))
koy(C[36][1] - .25, gicir(.75), .05); koy(E[36] + .5, pop(420), .10)
koy(O['kapanis'] + 1.2, bip(880, .3, .25), .04); koy(O['kapanis'] + 1.32, bip(1320, .4, .3), .04)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', 'efekt.wav'], input=y.astype(np.float32).tobytes(), check=True)
