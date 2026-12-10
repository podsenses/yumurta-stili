# "Dertli Nokta" için özgün keman müziği: hüzünlü, süslemeli solo keman (Farid Farjad havası; onun eseri ya da kaydı kullanılmaz).
# Hicaz (Re): Re Mi♭ Fa# Sol La Si♭ Do. Solo keman portamento (kayarak geçiş) ile çalar; altında yaylı grubu (çello, viyola, keman) ve arp.
# Müzik sahnelere oturur: 3B sahnede keman girer, terazide tepinme, çöküşte inen kayma, telefonda "yazıyor..." üç arp notası
# (iki nokta sönünce susar), dağda tırmanan dizi ve zirvede haykırış (en tiz nota) + yankı, denizde dalga gibi arp, sonda kalemin
# son noktasıyla tek arp notası.
# Örnekler: VSCO-2-CE (CC0, github.com/sgossner/VSCO-2-CE), yol VSCO ortam değişkeniyle (varsayılan ~/vsco).
# Kullanım (kaynak/ içinde): python3 keman.py   → ../audio/keman.wav (48 kHz stereo, -16 LUFS)
import os, re, glob, subprocess, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
VSCO = os.environ.get('VSCO', os.path.expanduser('~/vsco'))
SR = 48000; DUR = 83.7; N = int((DUR + 3) * SR)
NOTA = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'Gb': 6, 'G': 7, 'G#': 8, 'Ab': 8, 'A': 9, 'A#': 10, 'Bb': 10, 'B': 11}
def midi(ad): m = re.match(r'([A-G][#b]?)(-?\d)', ad); return 12 * (int(m.group(2)) + 1) + NOTA[m.group(1)]

def yukle(p):
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(b, np.float32).reshape(-1, 2).copy()

def kutuphane(desen, rx, oktav=0):
    """oktav: VSCO yaylı GRUP örneklerinin adı gerçek sesinden bir oktav pes yazılmış (C2 adlı dosya C3 çalar): +12"""
    K = {}
    for f in glob.glob(os.path.join(VSCO, desen)):
        m = re.search(rx, os.path.basename(f))
        if m: K.setdefault(midi(m.group(1)) + oktav, f)
    return K
SOLO = {'p': kutuphane('Strings/Solo Violin/Arco Vib/*_p.wav', r'ArcoVib_([A-G][#b]?\d)_'), 'f': kutuphane('Strings/Solo Violin/Arco Vib/*_f.wav', r'ArcoVib_([A-G][#b]?\d)_')}
CELLO = kutuphane('Strings/Cello Section/susvib/*_v1_1.wav', r'susvib_([A-G][#b]?\d)_', 12)
VIOLA = kutuphane('Strings/Viola Section/susvib/*_v1_1.wav', r'susvib_([A-G][#b]?\d)_', 12)
VLNENS = kutuphane('Strings/Violin Section/susVib/*_v1.wav', r'susVib_([A-G][#b]?\d)_', 12)
ARP = kutuphane('Strings/Harp/*.wav', r'Harp_([A-G][#b]?\d)_')
_ON = {}
def ornek(f):
    if f not in _ON: x = yukle(f); _ON[f] = x / (np.abs(x).max() + 1e-9)
    return _ON[f]

solo = np.zeros((N, 2)); yay = np.zeros((N, 2)); arp = np.zeros((N, 2))
def ekle(buf, x, t, g=1.0):
    i = int(t * SR)
    if i >= N or i + len(x) <= 0: return
    if i < 0: x = x[-i:]; i = 0
    e = min(N, i + len(x)); buf[i:e] += x[:e - i] * g

def calis(kut, m, sure, oran_egrisi=None, bas=0.0):
    """kütüphaneden en yakın kök sesi, değişken hızla (portamento) okur"""
    kok = min(kut, key=lambda k: abs(k - m)); s = ornek(kut[kok]); n = int(sure * SR)
    if oran_egrisi is None: oran = np.full(n, 2 ** ((m - kok) / 12))
    else: oran = 2 ** ((oran_egrisi(np.arange(n) / SR) - kok) / 12)
    faz = bas * SR + np.cumsum(oran); faz = np.minimum(faz, len(s) - 2)
    return np.stack([np.interp(faz, np.arange(len(s)), s[:, c]) for c in (0, 1)], 1)

# ---------- solo keman ----------
def cumle(t0, notalar, dyn='p', g=.5, kay=.12):
    """legato cümle: notalar [(ad, süre, (isteğe bağlı) kayma sn)], her nota bir öncekinden kayarak gelir"""
    t = t0; once = None
    for j, nt in enumerate(notalar):
        ad, d = nt[0], nt[1]; ky = nt[2] if len(nt) > 2 else kay; m = midi(ad); rel = .28
        if once is not None and ky > 0:
            p0 = once; egri = lambda x, p0=p0, m=m, ky=ky: m + (p0 - m) * np.clip(1 - x / ky, 0, 1) ** 2
        else: egri = None
        x = calis(SOLO[dyn], m, d + rel, egri, bas=0.0 if j == 0 else .3)
        n = len(x); env = np.ones(n)
        a = int((.14 if j == 0 else .05) * SR); env[:a] = np.linspace(0, 1, a) ** 1.5
        r = int(rel * SR); env[-r:] *= np.linspace(1, 0, r)
        u = np.arange(n) / max(1, int(d * SR)); env *= .82 + .18 * np.sin(np.pi * np.clip(u, 0, 1))      # nota içinde kabarma
        ekle(solo, x * env[:, None], t, g); t += d; once = m
    return t

def suslu(t0, ad, komsu, sure, dyn='p', g=.5):
    """süslemeli uzun nota: komşu notaya hızlı dokunup döner (tahrir benzeri)"""
    return cumle(t0, [(ad, .22), (komsu, .1, .03), (ad, .12, .03), (komsu, .09, .02), (ad, sure - .53, .03)], dyn, g)

# ---------- yaylı grubu ve arp ----------
def akor(t, sure, notalar, g=.16, giris=.9, cikis=1.4):
    for ad in notalar:
        m = midi(ad); kut = CELLO if m < 55 else VIOLA if m < 64 else VLNENS
        x = calis(kut, m, sure + cikis); n = len(x); env = np.ones(n)
        a = int(giris * SR); env[:a] = np.linspace(0, 1, a) ** 2; r = int(cikis * SR); env[-r:] *= np.linspace(1, 0, r) ** 1.5
        ekle(yay, x * env[:, None], t, g)

def tel(t, ad, g=.35, sure=3.5):
    x = calis(ARP, midi(ad), sure); r = int(.8 * SR); x[-r:] *= np.linspace(1, 0, r)[:, None]; ekle(arp, x, t, g)

def arpej(t, sure, notalar, adim=.36, g=.26):
    k = 0; x = t
    while x < t + sure - .05: tel(x, notalar[k % len(notalar)], g * (1 if k % len(notalar) == 0 else .8)); x += adim; k += 1

S0 = 21.5
D, Gm, Cm, Eb = ['D3', 'A3', 'F#4'], ['G2', 'D3', 'Bb3'], ['C3', 'G3', 'Eb4'], ['Eb3', 'Bb3', 'G4']
# açılış: defter ve kulis sakin, 3B sahnede keman girer
for t, s, c in [(.4, 4.2, D), (4.6, 4.2, Gm), (8.8, 4.2, D), (13.0, 4.2, Eb), (17.2, 4.3, D)]: akor(t, s, c, .12)
arpej(.8, 4.0, ['D4', 'A4', 'D5', 'F#5', 'A5', 'F#5', 'D5', 'A4'], g=.2); arpej(4.8, 4.0, ['G3', 'D4', 'G4', 'Bb4', 'D5', 'Bb4', 'G4', 'D4'], g=.18)
arpej(9.0, 3.8, ['D4', 'A4', 'D5', 'F#5', 'A5', 'F#5', 'D5', 'A4'], g=.16)
cumle(13.0, [('G4', .6), ('A4', 3.6, .2)], 'p', .45)
cumle(17.3, [('Bb4', .5), ('A4', .5), ('G4', .6), ('F#4', 1.0), ('G4', 1.5)], 'p', .45)
# doğum + yağmur, lamba, terazi, çöküş
for t, s, c in [(21.5, 4.5, D), (26.0, 4.5, Gm), (30.5, 4.5, Cm), (35.0, 4.6, D)]: akor(t, s, c, .15)
suslu(21.6, 'D5', 'Eb5', 1.4); cumle(23.0, [('C5', .5), ('Bb4', 1.0), ('A4', 1.9, .2)], 'p', .5)
cumle(27.3, [('G4', .5), ('A4', .5), ('Bb4', .8), ('C5', .5), ('Bb4', .4), ('A4', 2.2, .18)], 'p', .5)
cumle(32.8, [('A4', .4), ('Bb4', .4), ('C5', .4), ('D5', 1.2, .15), ('C5', .5), ('Bb4', .5), ('A4', .6), ('G4', .6), ('F#4', .6), ('D4', 2.4, .5)], 'p', .52)
# telefon: seyrek, askıda; "yazıyor..." üç arp notası, iki nokta sönünce susar
for t, s, c in [(39.5, 6.0, Gm), (45.5, 6.0, Eb)]: akor(t, s, c, .1, giris=1.6)
cumle(42.0, [('G5', .4), ('A5', 2.4, .25)], 'p', .38); cumle(45.0, [('Bb5', 1.2), ('A5', 2.0, .2)], 'p', .36)
for j, ad in enumerate(['A5', 'Bb5', 'A5']):
    son = S0 + (26.8 if j == 1 else 27.3 if j == 2 else 27.4)
    k = 0
    while True:
        x = S0 + (math.pi / 2 + j * 1.1 + 2 * math.pi * k) / (2 * math.pi * 1.3); k += 1
        if x < S0 + 25.9: continue
        if x > son: break
        tel(x, ad, .2, 1.5)
cumle(49.3, [('G5', .8), ('F#5', .8), ('Eb5', 2.2, .3)], 'p', .38)
# dağ: tırmanış, zirvede haykırış, yankı
for t, s, c in [(51.5, 2.5, Cm), (54.0, 2.5, Gm), (56.5, 1.5, Eb), (58.0, 3.5, D + ['D2'])]: akor(t, s, c, .14 + .06 * (t > 55), giris=.5)
cumle(53.0, [('D4', .4), ('F#4', .35), ('G4', .35), ('A4', .45), ('Bb4', .4), ('C5', .45), ('D5', .6), ('Eb5', .4), ('F#5', .45), ('G5', .45), ('A5', .6)], 'f', .42, kay=.08)
suslu(57.9, 'D6', 'Eb6', 1.9, 'f', .5)
yk = np.zeros((N, 2)); _s = solo.copy(); solo[:] = 0
cumle(59.8, [('A5', .5), ('G5', .5), ('F#5', .6), ('D5', 1.2, .25)], 'p', .45)
yk = solo.copy(); solo[:] = _s + yk
for gec, g in ((.45, .35), (.9, .18)): solo[int(gec * SR):] += yk[:-int(gec * SR)] * g          # yankı
tel(57.9, 'D3', .4, 5); tel(57.9, 'D2', .4, 5)
# deniz: dalga gibi arp, keman sıcak ve alçak
for t, s, c in [(61.5, 4.0, D), (65.5, 4.0, Gm), (69.5, 4.0, D)]: akor(t, s, c, .13)
arpej(61.6, 3.9, ['D3', 'A3', 'D4', 'F#4', 'A4', 'F#4'], .42, .2); arpej(65.6, 3.9, ['G2', 'D3', 'G3', 'Bb3', 'D4', 'Bb3'], .42, .2)
arpej(69.6, 3.9, ['D3', 'A3', 'D4', 'F#4', 'A4', 'F#4'], .42, .18)
cumle(63.0, [('D4', .8), ('Eb4', .4, .1), ('F#4', .8), ('G4', .6), ('A4', 1.6, .2)], 'p', .5)
cumle(67.6, [('Bb4', .6), ('A4', .5), ('G4', .5), ('F#4', .6), ('Eb4', .6), ('D4', 2.4, .35)], 'p', .5)
for j, ad in enumerate(['D6', 'F#6', 'A6']): tel(S0 + 47.9 + j * .3, ad, .14, 3)            # nefes: kor parlar, duman yükselir
# yıldız ve defter: yükselen, sonra çözülen
for t, s, c in [(73.5, 3.0, Eb), (76.5, 7.0, D + ['D2'])]: akor(t, s, c, .12, giris=1.2, cikis=2.5)
cumle(73.6, [('A4', .6), ('D5', .8, .2), ('F#5', .8, .2), ('A5', 3.0, .25)], 'p', .4)
cumle(79.0, [('G5', .6), ('F#5', .6), ('D5', 3.4, .3)], 'p', .38)
tel(S0 + 59.05, 'D5', .4, 4); tel(S0 + 59.05, 'D4', .25, 4)

# ---------- yankı odası (sentetik), karışım ----------
def oda(x, sure=2.6, islak=.3):
    r = np.random.default_rng(3); n = int(sure * SR); tt = np.arange(n) / SR
    ir = r.normal(0, 1, (n, 2)) * np.exp(-tt / (sure / 6.9))[:, None]
    k = 10; c_ = np.cumsum(ir, 0); ir[k:] = (c_[k:] - c_[:-k]) / k                              # hafif yumuşat (~4 kHz üstü kısılır)
    ir[:int(.012 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum(0, keepdims=True))
    L = len(x) + n; F = 1 << (L - 1).bit_length()
    y = np.stack([np.fft.irfft(np.fft.rfft(x[:, c], F) * np.fft.rfft(ir[:, c], F), F)[:len(x)] for c in (0, 1)], 1)
    return x * (1 - islak) + y * islak * 3.0

mix = oda(solo, 2.4, .28) * 1.0 + oda(yay, 3.0, .4) * .9 + oda(arp, 2.6, .35) * .8
n_son = int(DUR * SR); mix = mix[:n_son]; f = int(1.5 * SR); mix[-f:] *= np.linspace(1, 0, f)[:, None] ** 2
mix /= np.abs(mix).max() + 1e-9; mix *= .8
os.makedirs(os.path.join(HERE, '..', 'audio'), exist_ok=True); ham = os.path.join(HERE, '..', 'audio', 'keman_ham.wav'); out = os.path.join(HERE, '..', 'audio', 'keman.wav')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', ham], input=mix.astype(np.float32).tobytes(), check=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', ham, '-af', 'highpass=f=45,loudnorm=I=-16:TP=-1.5:LRA=11', '-ar', str(SR), out], check=True)
os.remove(ham); print('ok', out)
