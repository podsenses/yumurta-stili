# sentez efektler: koli bandı, çividen iniş, çay, tel kopması, akorlar, kapanış gitarı → efekt.wav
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
def tel(f, L=2.6, parlak=.5):
    """çekilmiş tel (Karplus-Strong)"""
    n = int(L * SR); p = SR / f; N_ = int(p); b = r.uniform(-1, 1, N_); k = np.ones(3) / 3; b = np.convolve(b, k, 'same') * (1 - parlak) + b * parlak; o = np.zeros(n); o[:N_] = b; c = .9965
    for i in range(N_, n, N_): a = o[i - N_:i]; z = np.roll(a, 1); z[0] = o[i - N_ - 1] if i > N_ else 0; w = c * (.5 * a + .5 * z); o[i:i + N_] = w[:min(N_, n - i)]
    return o * zar(n, .001, .3)
def govde(x):          # gitar gövdesi: 105 ve 210 Hz çınlaması
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(X * (1 + .8 * np.exp(-((f - 108) / 30) ** 2) + 1.2 * np.exp(-((f - 215) / 45) ** 2)) / (1 + (f / 6500) ** 2), len(x))
def akor(t, fs, g, ara=.045, L=2.6): [koy(t + ara * i, govde(tel(f, L, .9)) * (.7 if f < 120 else 1.1), g) for i, f in enumerate(fs)]
M = lambda m, cent=0: 440 * 2 ** ((m - 69 + cent / 100) / 12)
koy(T[0] - .45, vurus(70), .14); koy(T[0] + .1, hisirti(.2), .06)
for i in range(3): koy(T[2] + .12 + .22 * i, tahta(), .2)
koy(C[3][1] - .05, pop(520), .1); koy(E[4] - .3, tel(M(52, -20), .6, .9), .05); koy(E[4] - .25, pop(300), .06)
a = O['atla']; akor(a, [M(64, -30), M(59, 20), M(52, -15)], .06, .02, 1.2); koy(a + .02, suzul(300, 700, .35), .03); koy(a + .42, vurus(64), .7); koy(a + .42, tahta(), .35); akor(a + .43, [M(40, 15), M(46, -20), M(52, 10), M(59, 30)], .1, .006, 1.)
koy(C[8][1] - .1, vurus(58), .35); [koy(T[9] + (E[9] - T[9]) * .33 * i, tahta(), .28) for i in range(3)]
q = zaman(1.1); koy(T[10] + .4, hisirti(1.1) * .5 + .35 * np.sin(2 * np.pi * np.cumsum(520 + 240 * q + 60 * np.sin(q * 90)) / SR) * zar(len(q), .05, .08), .045); koy(T[10] + 1.75, cam(2100, .3), .06); koy(T[10] - .05, vurus(80), .3); koy(T[23] + .3, vurus(95), .12)
koy(C[13][1] + .3, tel(M(76), .5, 1.), .22); koy(C[13][1] + .31, suzul(1900, 500, .18), .06); koy(T[14] - .15, tahta(), .12); koy(C[15][0] + .35, tel(M(71, 35), .7), .08); koy(T[18] - .1, vurus(60), .22); koy(T[20] - .15, ding(660), .03); koy(T[22] + .5, gurultu(E[22] - T[22] + .6, 300), .03)
koy(O['al'] - .05, hisirti(.3), .05); akor(O['al'] + .05, [M(45, 20), M(50, -15)], .03, .01, 1.2)
for i in range(4): koy(O['al'] + .4 + .28 * i, hisirti(.22), .05)
akor(O['akor'][0], [M(40, -45), M(45, 38), M(50, -30), M(55, 55), M(59, -60)], .15)          # bozuk ilk akor: beş tel
akor(O['akor'][1], [M(40, -12), M(45, 10), M(52, -8), M(55, 14), M(59, -10)], .14)          # biraz daha iyi
koy(T[27] - .25, gicir(.3), .03)
k0 = E[28] + .25; say = 0          # kapanış: artık çalıyor
for bar, (b, n) in enumerate([(48, (55, 60, 64, 60, 67, 64)), (43, (55, 59, 62, 59, 67, 62)), (45, (57, 60, 64, 60, 69, 64)), (48, (55, 60, 64, 60, 67, 64)), (41, (53, 57, 60, 57, 65, 60)), (43, (55, 59, 62, 59, 67, 62)), (48, (55, 60, 64, 67, 72))]):
    for i, m in enumerate((b,) + n[:5]):
        t_ = k0 + 1.62 * bar + .27 * i
        if t_ < R.DUR - .9: koy(t_, govde(tel(M(m, r.uniform(-4, 4)), 2.2, .35)), .10 if i else .13)
K = O['kapanis']; koy(K + 1.9, pop(380), .07); koy(K + 3.48, vurus(70), .55); koy(K + 3.48, tahta(), .3)
for i in range(6): koy(K + 4.38 + .3 * i, cam(1900 + 130 * i, .35), .07)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', 'efekt.wav'], input=(y * np.interp(np.arange(N) / SR, [0, R.DUR - .6, R.DUR], [1, 1, 0])).astype(np.float32).tobytes(), check=True)
