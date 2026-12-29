# sentez efektler: yavaşlayan kalp atışı, motor, kalem tiki, fren, kapı, saat → efekt.wav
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
def kalp(g, t0):
    for dt, f, k in ((0, 62, 1.), (.17 + .05 * R.seg(t0, 0, O['dur']), 50, .7)): q = zaman(.2); koy(t0 + dt, np.sin(2 * np.pi * (f * q + 38 * (1 - np.exp(-q * 30)) / 30)) * np.exp(-q * 20), g * k)
v = 0
while Q.an(v) < O['cek']: a = Q.an(v); kalp(.27 * (1 - .3 * R.seg(a, 0, O['dur'])) if a < O['dur'] else .17, a); v += 1          # kalp: eller direksiyondan çekilince susar
def motor(a, b, g):          # motor uğultusu: araba yavaşladıkça pesleşir
    q = zaman(b - a); f = 92 * np.array([1.]) * (1 - .55 * np.clip((q + a) / O['dur'], 0, 1)); s = np.sin(2 * np.pi * np.cumsum(f) / SR); s = s + .5 * np.sin(4 * np.pi * np.cumsum(f) / SR) + .25 * np.convolve(r.normal(0, 1, len(q)), np.ones(40) / 6, 'same'); koy(a, s * zar(len(q), .1, .3), g)
motor(0, T[3] - .1, .02); motor(T[4], T[6], .014); motor(T[11] - .3, O['dur'], .025)
q = zaman(.35); koy(O['dur'] - .35, np.sin(2 * np.pi * (1500 * q - 500 * q ** 2)) * zar(len(q), .05, .12), .035); koy(O['dur'], vurus(70), .25)
for a in (C[6][0] + .15, C[6][1] + .15, C[6][2] + .1, C[6][2] + .32): koy(a, kalemses(.16), .16); koy(a, tik(1500), .12)
koy(T[7] - .05, vurus(80), .4)
koy(T[12] + .1, tik(700), .25); koy(T[12] + .14, vurus(110), .22)
s_ = O['sahne']; t = s_['bekler']
while t < T[18] - .1: koy(t, tik(2100), .07); t += .5          # sessizlikte saat
koy(O['cek'] + .1, hisirti(.5), .05); koy(O['gazete'] - .05, hisirti(.45), .10); koy(O['gazete'] + .38, vurus(85), .4); koy(O['gazete'] + .5, bip(1180, .35, .3), .05); koy(O['kapanis'] + 1.2, bip(880, .3, .25), .04); koy(O['kapanis'] + 1.32, bip(1320, .4, .3), .04)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', 'efekt.wav'], input=y.astype(np.float32).tobytes(), check=True)
