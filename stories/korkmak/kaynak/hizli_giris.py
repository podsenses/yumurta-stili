# Hızlı ve gergin giriş: ilk gruplar hızlanır, araba okulun önünde durana kadar tempo kademeli olarak normale iner.
#   python hizli_giris.py <kayit_ham.wav> <words_ham.json> <kayit.wav> <words.json>
import json, subprocess, sys, numpy as np
HIZ = [1.22, 1.21, 1.19, 1.17, 1.15, 1.12, 1.10, 1.08, 1.06, 1.04, 1.02]      # ilk 11 grup; sonrası 1.0
kay, wj, ok, ow = sys.argv[1:5]; SR = 48000
x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', kay, '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-'], capture_output=True, check=True).stdout, np.float32)
J = json.load(open(wj)); G = [[]]
for c in J['chunks']:
    G[-1].append(c)
    if c['durak'] >= 2: G.append([])
G = [g for g in G if g]
kes = [0] + [(G[i][-1]['end'] + G[i + 1][0]['start']) / 2 for i in range(len(HIZ))]
out, off = [], 0.
for i, h in enumerate(HIZ):
    a, b = kes[i], kes[i + 1]; s = x[int(a * SR):int(b * SR)]
    y = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', f'atempo={h}', '-f', 'f32le', '-'], input=s.tobytes(), capture_output=True, check=True).stdout, np.float32)
    for c in G[i]: c['start'], c['end'] = (off + (c[k] - a) / h for k in ('start', 'end'))
    out.append(y); off += len(y) / SR
d = off - kes[-1]; out.append(x[int(kes[-1] * SR):])
for g in G[len(HIZ):]:
    for c in g: c['start'] += d; c['end'] += d
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', ok], input=np.concatenate(out).tobytes(), check=True)
json.dump(J, open(ow, 'w'), ensure_ascii=False, indent=1); print('giriş kısaldı', round(-d, 2), 'sn')
