# Diyalog kaydını satırlara böler, gitarın sesine gövde ekler, zaman çizelgesini kurar.
#   python kurgu.py <diyalog.wav> <karisi.wav>  → voice_clean.wav, timing_rec.json, agiz.npy (kare başına ağız açıklığı)
import json, subprocess, sys, numpy as np
SR = 48000; FPS = 24; KIM = 'AAGGAGAGAGAGAGGAGAGKA'
# grup → parçaların kayıttaki yeri (sn); parça birden çok nefesse tek aralık
S = [[(2.77, 4.03)], [(4.84, 6.72), (7.21, 8.09)], [(0, .72)], [(8.66, 10.03)], [(10.75, 11.48)], [(12.12, 13.67)], [(14.32, 14.90)], [(15.36, 17.29), (18.10, 19.15)], [(19.76, 20.16)], [(20.57, 21.53)], [(22.17, 22.90)], [(23.42, 24.24)], [(24.89, 25.78)], [(26.35, 27.08), (27.66, 28.92)], [(29.51, 31.0)], [(31.46, 32.24)], [(32.78, 35.09)], [(35.73, 36.22)], [(36.95, 37.43), (38.13, 38.67)], [(0, .95)], [(39.16, 39.66), (40.24, 41.0)]]
ARA = [.28, 2.3, .22, .3, .3, .4, .35, .55, .3, .35, .35, .45, .4, .3, .6, .55, 5.6, .5, 3.4, .55]      # gruplar arası boşluk
BAS, KUYRUK, IC = 1.15, 7.0, .3
ADAM = 'atempo=1.04,highpass=f=70,bass=g=2:f=140:w=.8,acompressor=threshold=-22dB:ratio=2.2:attack=15:release=180'
GITAR = f'asetrate={int(SR * .87)},aresample={SR},atempo=1.17,highpass=f=55,equalizer=f=105:t=q:w=1.2:g=4,equalizer=f=215:t=q:w=3:g=5,equalizer=f=2600:t=q:w=1:g=3,aecho=.9:.6:11|23:.28|.16,acompressor=threshold=-22dB:ratio=2.4:attack=12:release=160'
KARI = 'lowpass=f=2600,highpass=f=180,aecho=.8:.5:38|71:.3|.18'
def yukle(p): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32)
def suz(x, f): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', f, '-ar', str(SR), '-f', 'f32le', '-'], input=x.astype(np.float32).tobytes(), capture_output=True, check=True).stdout, np.float32)
D, K = yukle(sys.argv[1]), yukle(sys.argv[2]); T, C, E, yer = [], [], [], []; t = BAS
for g, ps in enumerate(S):
    T.append(t); cs = []
    for i, (a, b) in enumerate(ps):
        x = (K if KIM[g] == 'K' else D)[int(max(0, a - .05) * SR):int((b + .09) * SR)].copy(); f = int(.02 * SR); x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f)
        x = suz(x, {'A': ADAM, 'G': GITAR, 'K': KARI}[KIM[g]]); x = x * ({'A': .11, 'G': .12, 'K': .06}[KIM[g]] / np.sqrt((x[np.abs(x) > .01] ** 2).mean()))
        cs.append(t); yer.append((t - .04, x)); t += len(x) / SR - .1 + (IC if i < len(ps) - 1 else 0)
    C.append(cs); E.append(t); t += ARA[g] if g < len(ARA) else 0
DUR = E[-1] + KUYRUK; y = np.zeros(int(DUR * SR) + SR)
for o, x in yer: o = int(o * SR); y[o:o + len(x)] += x
y = y[:int(DUR * SR)]; h = SR // FPS; e = np.array([np.sqrt((y[i:i + h] ** 2).mean()) for i in range(0, len(y) - h, h)]); np.save('agiz.npy', np.clip(e / .16, 0, 1))
json.dump(dict(T=T, C=C, E=E, DUR=DUR), open('timing_rec.json', 'w'), indent=1); print([round(v, 2) for v in T], round(E[-1], 2), 'DUR', round(DUR, 2))
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', 'voice_clean.wav'], input=y.astype(np.float32).tobytes(), check=True)
