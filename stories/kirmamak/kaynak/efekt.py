# sentez efektler: telefon, baş sallama, yağmur, saat, cırcır böceği, domino, araba, sinek, bağcık, çay bardağı, balonlar → efekt.wav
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
def zil(L=.45): q = zaman(L); return (np.sin(2 * np.pi * 880 * q) * (np.sin(2 * np.pi * 12 * q) > 0) + np.sin(2 * np.pi * 1108 * q) * (np.sin(2 * np.pi * 12 * q) <= 0)) * zar(len(q), .01, .08)
def cirp(): q = zaman(.05); return np.sin(2 * np.pi * 4300 * q) * zar(len(q), .008, .02)
def gurultu(L, k): q = zaman(L); return np.convolve(r.normal(0, 1, len(q)), np.ones(k) / k ** .5, 'same') * zar(len(q), .3, .4)
def tahta(): q = zaman(.07); return (np.sin(2 * np.pi * 760 * q) + .5 * np.sin(2 * np.pi * 1240 * q)) * np.exp(-q * 70)
def suzul(f0, f1, L): q = zaman(L); return np.sin(2 * np.pi * (f0 * q + (f1 - f0) * q ** 2 / 2 / L)) * zar(len(q), .02, .06)
for a in (.05, .75): koy(a, zil(), .035); koy(a, titresim(.45), .05)
koy(T[0] + .1, zil(), .05); koy(T[0] + .1, titresim(.5), .10); koy(T[0] + .85, zil(), .05); koy(T[0] + .85, titresim(.5), .10); koy(T[1] - .12, tik(1500), .14)
for a, b in ((T[2], E[2]), (T[30], E[30])):          # baş sallama
    t = a
    while t < b: koy(t, hisirti(.12), .035); t += 1 / 3.4
koy(C[3][1] - .06, pop(300), .20); koy(C[3][1] - .04, vurus(60), .35); koy(T[4] - .05, tik(1000), .12); koy(C[6][2], vurus(58), .22)
q = zaman(E[7] - T[7] + .2); koy(T[7] - .1, np.convolve(r.normal(0, 1, len(q)), np.ones(4) / 3, 'same') * zar(len(q), .1, .2), .022); koy(T[7] - .1, gurultu(len(q) / SR, 220), .05)
koy(T[8] - .05, gicir(.5), .05); koy(T[8] + .45, vurus(95), .2)
for i in range(6): koy(R.lerp(C[9][1] - .25, E[9] - .2, i / 5), cam(1900 + 130 * i, .3), .035)
t = C[10][1]
while t < E[12] + 1.4: koy(t, tik(2100 if int((t - C[10][1]) * 2 + .1) % 2 else 1800), .10); t += .5
koy(T[12] - .05, pop(260), .14); koy(E[12] + .3, vurus(58), .35)
for a, b in ((T[13], T[16]), (T[18], T[22])):          # cırcır böceği
    t = a
    while t < b: [koy(t + .07 * k, cirp(), .012) for k in range(4)]; t += .9
for i in range(5): koy(R.lerp(T[14] + .1, E[14], i / 4), tahta(), .12)
for i in (1, 3, 5): koy(C[16][i] - .06, pop(300 + 40 * i), .14)
koy(T[17] - .2, gurultu(C[17][2] - T[17] + .2, 260), .07); koy(C[17][2] - .1, cam(700, .3), .08); q = zaman(E[17] - C[17][2] + .6); koy(C[17][2], np.sign(np.sin(2 * np.pi * np.cumsum(190 + 25 * np.sin(q * 11)) / SR)) * zar(len(q), .1, .3), .010)
q = zaman(E[19] - T[19] + .7); koy(T[19], np.sign(np.sin(2 * np.pi * np.cumsum(190 + 25 * np.sin(q * 9)) / SR)) * zar(len(q), .1, .3), .010)
for a in (C[20][1], C[21][0] + .35, C[21][1] - .05): koy(a - .05, pop(340), .08)
koy(C[22][1] - .1, suzul(520, 210, .4), .05)
koy(C[24][1], hisirti(.25), .05); koy(E[24] - .25, hisirti(.18), .06)
koy(T[31] - .05, pop(300), .18); koy(T[31] - .03, vurus(60), .3); koy(T[33] + .35, cam(2100), .06); koy(T[35] - .05, pop(420), .16)
koy(C[36][1] + .15, hisirti(.3), .07); koy(E[36] + .32, vurus(80), .3)
for a in (E[36] + .75, E[36] + 1.6): koy(a, cam(2200), .05)
koy(O['kapanis'] + 1.2, bip(880, .3, .25), .04); koy(O['kapanis'] + 1.32, bip(1320, .4, .3), .04)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', 'efekt.wav'], input=y.astype(np.float32).tobytes(), check=True)
