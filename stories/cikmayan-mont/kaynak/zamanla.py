# zamanla.py (şablon) — kayıttaki grupları sahnelerin zaman çizelgesine yerleştirir (ilk sesli sürümdeki retime.py'nin genel hâli).
#   python zamanla.py <kayit> <words.json (hizala.py)> <timing_rec.json> <voice_clean.wav>
# Grup içi zamanlama kayıttaki gibi kalır; gruplar arasına en az // = 1 sn, /// = 2 sn ve sahnenin gerektirdiği süre konur.
import json, sys, subprocess, numpy as np
import os
os.environ['TAHMINI'] = '1'; AYAR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ayar.json')
import render as R
kayit, wj, out, wav = sys.argv[1:5]
ch = json.load(open(wj))['chunks']
groups = []; k = 0
for chunks, _ in R.GROUPS:
    assert [c['text'] for c in ch[k:k + len(chunks)]] == chunks, 'metin render.py GROUPS ile aynı olmalı'
    groups.append(ch[k:k + len(chunks)]); k += len(chunks)
_A = json.load(open(AYAR)) if os.path.exists(AYAR) else {}
_D = _A.get('durak', [1.0, 2.0])                 # // ve /// için en az boşluk; ayar.json ile kısaltılabilir
PAUSE = [{1.0: _D[0], 2.0: _D[1]}.get(p, p) for _, p in R.GROUPS]
# grup başından sonraki grup başına en az süre (sahne gereği); hikâye isterse ayar.json: {"minsahne": [..]}
MINSCENE = json.load(open(AYAR)).get('minsahne', []) if os.path.exists(AYAR) else []
MINSCENE = (MINSCENE + [0] * len(groups))[:len(groups)]
OZEL = {int(k): v for k, v in _A.get('durak_grup', {}).items()}      # hızlı giriş: bu gruplardan sonra tam bu kadar boşluk
LEAD = _A.get('bas', 1.6); PRE, POST = .12, .25
T, C, E, place = [], [], [], []
t = LEAD
for g, gr in enumerate(groups):
    a, b = gr[0]['start'], gr[-1]['end']; off = t - a
    T.append(t); C.append([c['start'] + off for c in gr]); E.append(b + off); place.append((a, b, off))
    if g < len(groups) - 1:
        gap = groups[g + 1][0]['start'] - b
        t = E[-1] + OZEL[g] if g in OZEL else max(E[-1] + max(gap, PAUSE[g]), T[-1] + MINSCENE[g])
DUR = E[-1] + _A.get('kuyruk', 6.5)
json.dump(dict(T=T, C=C, E=E, DUR=DUR), open(out, 'w'), indent=1)
print('T', [round(x, 2) for x in T]); print('E', [round(x, 2) for x in E]); print('DUR', round(DUR, 2))
SR = 48000
x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', kayit, '-af', 'highpass=f=70', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                                 capture_output=True, check=True).stdout, np.float32).copy()
y = np.zeros(int((DUR + 1) * SR), np.float32)
# kesim noktaları: iki grup arasındaki boşluğun en sessiz anı (kelime sonu tahmini erken olsa bile konuşma kesilmez)
def sessiz(a, b):
    if b - a < .05: return (a + b) / 2
    w = int(.02 * SR); i0, i1 = int(a * SR), int(b * SR)
    e = np.convolve(x[i0:i1] ** 2, np.ones(w) / w, 'same'); return (i0 + int(np.argmin(e))) / SR
KES = [sessiz(place[g][1], place[g + 1][0]) for g in range(len(place) - 1)]
for g, (a, b, off) in enumerate(place):
    a0 = max(0, a - PRE) if g == 0 else KES[g - 1]; b0 = min(len(x) / SR, b + POST) if g == len(place) - 1 else KES[g]
    s = x[int(a0 * SR):int(b0 * SR)].copy(); f = int(.03 * SR)
    s[:f] *= np.linspace(0, 1, f); s[-f:] *= np.linspace(1, 0, f)
    o = int((a0 + off) * SR); y[o:o + len(s)] += s
y = y[:int(DUR * SR)]
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', wav], input=y.tobytes(), check=True)
