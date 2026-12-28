# sentez efektler: klavye, kurşun kalem, kapı, bilgisayar kapağı, gece uğultusu → efekt.wav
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
klavye(T[0] - .1, T[2] - .3, .035); klavye(T[4], E[4] + .4, .045); klavye(C[11][0], C[11][1], .03); klavye(T[14] + .2, C[15][1] + .15, .035)
koy(T[6], kalemses(E[6] + 1.1 - T[6]), .035); koy(T[8] - .1, kapi(), .3)
for k in range(4): koy(T[8] + .25 + .42 * k, ayak(), .13)
koy(O['kapa'], vurus(105), .35); koy(O['kapa'], tik(900), .12)
koy(C[18][1] + .4, tik(1100), .10); koy(O['yaz'], kalemses(E[20] + 1.2 - O['yaz']), .05); koy(O['gazete'] - .05, hisirti(.45), .10); koy(O['gazete'] + .38, vurus(85), .4); koy(O['gazete'] + .5, bip(1180, .35, .3), .05)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', 'efekt.wav'], input=y.astype(np.float32).tobytes(), check=True)
