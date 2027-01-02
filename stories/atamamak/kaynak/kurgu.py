# Diyalog kaydını satırlara böler, gitarın sesine gövde ekler, zaman çizelgesini kurar.
#   python kurgu.py <kayıt klasörü>  → voice_clean.wav, timing_rec.json, agiz.npy (kare başına ağız açıklığı)
import json, subprocess, sys, numpy as np
SR = 48000; FPS = 24; KIM = 'AGAAGAGAGGGGAGAGAGAGGAGGGAGKA'
# grup → parçalar: (kayıt, başlangıç, bitiş); aynı sesin en iyi okumaları seçildi
S = [[('f2', 0, .52), ('f2', .52, 1.69)], [('e1', 2.57, 3.03)], [('f2', 2.13, 2.9), ('f2', 2.9, 4.21)], [('f2', 4.56, 6.28), ('f2', 6.56, 7.47)], [('e1', 9.2, 10.43)], [('f2', 8.01, 8.65)], [('f1', 0, .5)], [('e1', 13.57, 14.29)],
     [('f1', 1.12, 1.94), ('f1', 2.67, 4.33)], [('f1', 5.01, 6.55)], [('f1', 7.54, 7.88), ('f1', 8.16, 8.68)], [('f1', 9.67, 11.23)], [('d1', 14.32, 14.90)], [('f1', 12.47, 13.26), ('f1', 14.13, 16.17), ('f1', 16.81, 17.76)], [('d1', 19.76, 20.16)], [('e2', 36.86, 37.75)], [('d1', 22.17, 22.90)],
     [('e1', 35.59, 36.40)], [('d1', 24.89, 25.78)], [('e1', 38.54, 39.15), ('e1', 39.70, 40.94)], [('e1', 41.48, 42.99)], [('d1', 31.46, 32.24)], [('e1', 45.11, 47.72)], [('e1', 48.52, 49.16), ('e1', 50.05, 51.40)], [('e1', 52.01, 52.35), ('e1', 52.35, 52.80)], [('d1', 35.73, 36.22)], [('d1', 36.95, 37.43), ('d1', 38.13, 38.67)], [('k1', 0, .95)], [('d1', 39.16, 39.66), ('d1', 40.24, 41.0)]]
ARA = [.14, .14, .14, .2, .14, .72, .35, .25, .2, .35, 1.0, .3, .25, .35, .3, .3, .35, .45, .3, .25, .45, .4, .7, .4, 3.5, .45, 2.9, .5]      # gruplar arası boşluk
HIZLI, HIZ = 6, 1.35                       # gitar inene kadarki gruplar %35 hızlı; perde değişmez
BAS, KUYRUK, IC = 1.0, 10.2, .25
ADAM = 'atempo=1.04,highpass=f=70,bass=g=2:f=140:w=.8,acompressor=threshold=-22dB:ratio=2.2:attack=15:release=180'
GITAR = f'asetrate={int(SR * .87)},aresample={SR},atempo=1.17,highpass=f=55,equalizer=f=105:t=q:w=1.2:g=4,equalizer=f=215:t=q:w=3:g=5,equalizer=f=2600:t=q:w=1:g=3,aecho=.9:.6:11|23:.28|.16,acompressor=threshold=-22dB:ratio=2.4:attack=12:release=160'
KARI = 'lowpass=f=2600,highpass=f=180,aecho=.8:.5:38|71:.3|.18'
def yukle(p): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32)
def suz(x, f): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', f, '-ar', str(SR), '-f', 'f32le', '-'], input=x.astype(np.float32).tobytes(), capture_output=True, check=True).stdout, np.float32)
D = {k: yukle(f'{sys.argv[1]}/{k}.wav') for k in ('d1', 'e1', 'e2', 'f1', 'f2', 'k1')}; T, C, E, yer = [], [], [], []; t = BAS
for g, ps in enumerate(S):
    T.append(t); cs = []
    for i, (ka, a, b) in enumerate(ps):
        onc = i and ps[i - 1][0] == ka and ps[i - 1][2] == a; son = i < len(ps) - 1 and ps[i + 1][1] == b        # aynı nefes: araya boşluk girmez
        x = D[ka][int(max(0, a - (0 if onc else .05)) * SR):int((b + (0 if son else .09)) * SR)].copy(); f = int((.003 if onc or son else .02) * SR); x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f)
        h_ = HIZ if g < HIZLI else 1; x = suz(x, {'A': ADAM, 'G': GITAR, 'K': KARI}[KIM[g]] + (f',equalizer=f=2800:t=q:w=1:g=4,rubberband=tempo={HIZ}:pitchq=quality:formant=preserved' if h_ > 1 else '')); x = x * ({'A': .11, 'G': .12, 'K': .06}[KIM[g]] / np.sqrt((x[np.abs(x) > .01] ** 2).mean()))
        cs.append(t); yer.append((t - (0 if onc else .04), x)); t += len(x) / SR - (.0 if son else .1) + (0 if son else IC / h_ if i < len(ps) - 1 else 0)
    C.append(cs); E.append(t); t += ARA[g] if g < len(ARA) else 0
DUR = E[-1] + KUYRUK; y = np.zeros(int(DUR * SR) + SR)
for o, x in yer: o = int(o * SR); y[o:o + len(x)] += x
y = y[:int(DUR * SR)]; h = SR // FPS; e = np.array([np.sqrt((y[i:i + h] ** 2).mean()) for i in range(0, len(y) - h, h)]); np.save('agiz.npy', np.clip(e / .16, 0, 1))
json.dump(dict(T=T, C=C, E=E, DUR=DUR), open('timing_rec.json', 'w'), indent=1); print([round(v, 2) for v in T], round(E[-1], 2), 'DUR', round(DUR, 2))
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', 'voice_clean.wav'], input=y.astype(np.float32).tobytes(), check=True)
