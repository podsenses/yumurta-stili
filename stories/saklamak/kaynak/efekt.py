# sentez efektler: asansör, dosya, adım, gülüş, karın gurultusu, pano, koridor, kapı, balonlar → efekt.wav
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
def ding(f=988): return cam(f, .8) * .6 + cam(f * 1.5, .8) * .3
def sur(L=.6): q = zaman(L); return np.convolve(r.normal(0, 1, len(q)), np.ones(14) / 14 ** .5, 'same') * np.sin(np.pi * q / L) ** 1.5
def adimlar(a, b, hz=2.4, g=.14):
    t = a
    while t < b: koy(t, ayak(), g); t += 1 / hz
def gurul(L=.9): q = zaman(L); f = 62 + 22 * np.sin(q * 17) + 12 * np.sin(q * 41); return np.sin(2 * np.pi * np.cumsum(f) / SR) * (.55 + .45 * np.sin(q * 29)) * zar(len(q), .08, .25) + .15 * gurultu(L, 120)
def hah(): q = zaman(.13); return (np.sin(2 * np.pi * 250 * q) + .5 * np.sin(2 * np.pi * 510 * q) + .25 * r.normal(0, 1, len(q))) * np.exp(-q * 24) * zar(len(q), .01, .04)
koy(.05, ding(), .05); koy(C[0][1] - .25, sur(.6), .09); koy(E[0], vurus(70), .18); koy(T[2] - .05, pop(240), .16); koy(C[2][1], vurus(56), .3)
koy(T[3] - .1, ding(), .06); koy(T[3] - .05, sur(.6), .09); koy(T[3] + .2, gurultu(E[3] - T[3] + .1, 60), .025); koy(C[4][1] - .05, hisirti(.25), .08); koy(C[4][1] + .22, vurus(72), .3)
for i in range(8): koy(T[5] + .125 * i, pop(300 + 30 * i), .06)
koy(T[5], vurus(50), .35); adimlar(T[6] - .1, E[6] + .5, 4.6, .09); klavye(T[6], E[6], .04)
for i in range(6): koy(T[7] + .45 + .17 * i, hah(), .07)
adimlar(C[9][1], E[9] + .6, 5.5, .07); koy(T[10] - .05, pop(320), .10); koy(C[10][2] - .05, gurul(), .16); koy(T[12], vurus(58), .28); koy(C[13][1], hisirti(.15), .05); koy(T[14] - .05, vurus(48), .4); koy(T[14] + .6, vurus(48), .25)
for i in range(3): koy(T[15] - .3 + .55 * i, cam(660, .9), .05)
koy(C[16][1], hisirti(.5), .07); koy(C[17][1], pop(260), .14); koy(C[18][1] - .1, gicir(.4), .04); koy(C[18][1] + .4, vurus(80), .2); koy(T[19] - .1, gicir(.35), .035); koy(T[20] - .05, pop(340), .12)
for i in range(6): koy(R.lerp(T[21], E[21], i / 5), pop(300 + 35 * i), .07)
for i in range(10): koy(C[22][1] - .6 + .09 * i, tik(900 + 90 * i), .12)
for i in range(6): koy(T[24] + .12 * i, tik(1300 - 110 * i), .13)
koy(C[24][0] + .35, vurus(60), .3); koy(C[25][1], pop(420), .12)
koy(T[26] - .3, ding(784), .05); koy(T[27] - .1, sur(.7), .08); koy(C[27][1] - .15, tahta(), .14); koy(C[27][1] - .05, sur(.4), .08); adimlar(C[27][1], C[27][1] + .8, 4, .1); koy(E[27] + .35, sur(.6), .08); koy(E[27] + .95, vurus(66), .2)
q = zaman(T[38] - T[28]); koy(T[28], np.convolve(r.normal(0, 1, len(q)), np.ones(300) / 300 ** .5, 'same') * zar(len(q), .5, .6), .022)          # asansör uğultusu
koy(C[28][1], hisirti(.25), .07); koy(T[29] - .05, pop(300), .12); koy(T[31] - .05, pop(360), .08); koy(C[31][2] - .1, pop(360), .08); koy(T[32] - .05, pop(460), .14); koy(C[33][1], hisirti(.2), .05)
koy(C[34][0] + .5, tahta(), .2); koy(C[34][1] - .05, tahta(), .24); koy(C[34][1] - .05, pop(420), .12); koy(C[35][1], hisirti(.5), .06); koy(T[37] - .05, pop(380), .12)
koy(T[38] - .15, ding(), .06); koy(C[38][1] - .1, sur(.7), .09); koy(C[38][1] + .3, gurultu(E[41] - C[38][1] + 1.5, 90), .018); koy(C[39][1], hisirti(.3), .07); adimlar(T[40] - .1, E[41] + 2.2, 3.2, .10)
koy(O['kapanis'] + 1.2, bip(880, .3, .25), .04); koy(O['kapanis'] + 1.32, bip(1320, .4, .3), .04)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', 'efekt.wav'], input=y.astype(np.float32).tobytes(), check=True)
