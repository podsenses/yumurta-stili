# hizala.py — Whisper'sız hizalama: kendi ses kaydını metne bağlar (sessizlikler + hece sayısı).
#   python hizala.py <voice.wav> <metin.txt> <out.json> [esik_dB=40]
# Metin biçimi (Ressam denemesindeki gibi):
#   [dusunceli] Ressam, / dünyanın en kusursuz tablosunu / yapma hayaliyle //
#   /  kısa durak (aynı nefes)   //  orta durak   ///  uzun durak (bölüm sonu)
#   [duygu] etiketi sonraki parçalardan itibaren geçerlidir ([notr] ile kapanır). Etiket adları engine/src/duygu.js'deki adlar.
# Çıktı kelime_saat.py ile aynı biçimde 'words' (+ 'chunks': parça, zaman, duygu, durak) verir; hikâye ikisini de okuyabilir.
# Yöntem: ffmpeg silencedetect konuşma bölümlerini bulur; dinamik programlama parçaları bölümlere eşler.
# Maliyet: parçanın hece hızı kaydın ortalama hızına ne kadar yakın + uzun durak (//, ///) sonrası gerçekten boşluk var mı.
import sys, json, re, subprocess, functools
import numpy as np

wav, metin, out = sys.argv[1], sys.argv[2], sys.argv[3]
esik = sys.argv[4] if len(sys.argv) > 4 else '40'
SESLI = 'aeıioöuüâîû'
hece = lambda s: max(1, len(re.findall(f'[{SESLI}]', s.lower().replace('İ', 'i').replace('I', 'ı'))))

# ---- metni parçala
toks = re.findall(r'\[[^\]]+\]|/{1,3}|[^\s/\[\]]+', open(metin, encoding='utf-8').read())
CH, duygu, cur = [], None, []
def bitir(durak):
    global cur
    if cur: CH.append({'text': ' '.join(cur), 'duygu': duygu, 'durak': durak}); cur = []
for t in toks:
    if t.startswith('['): bitir(1); d = t[1:-1].strip(); duygu = None if d in ('notr', 'nötr') else d
    elif t.startswith('/'): bitir(len(t))
    else: cur.append(t)
bitir(3)
syl = [hece(c['text']) for c in CH]

# ---- konuşma bölümleri
err = subprocess.run(['ffmpeg', '-i', wav, '-af', f'silencedetect=n=-{esik}dB:d=0.18', '-f', 'null', '-'], capture_output=True, text=True).stderr
st = [float(x) for x in re.findall(r'silence_start: ([\d.e-]+)', err)]; en = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', err)]
dur = float(re.search(r'Duration: (\d+):(\d+):([\d.]+)', err).groups()[2]) + 60 * float(re.search(r'Duration: (\d+):(\d+)', err).group(2))
SIL = list(zip(st, en + [dur] * (len(st) - len(en))))       # (sessizlik başı, sonu); son sessizlik kayıt sonuna kadar sürebilir
SEG, u = [], 0.0
for s0, e0 in SIL:
    if s0 - u > .08: SEG.append((u, s0))
    u = e0
if dur - u > .08: SEG.append((u, dur))
rate = sum(syl) / sum(b - a for a, b in SEG)
print(len(CH), 'parça,', len(SEG), 'konuşma bölümü, ortalama', round(rate, 2), 'hece/sn')

nP, nS, INF = len(CH), len(SEG), 1e9
@functools.lru_cache(None)
def f(i, j):
    if i == nP and j == nS: return (0, ())
    if i == nP or j == nS: return (INF, ())
    best = (INF, ())
    for a in range(1, 4):
        for b in range(1, 6):
            if i + a > nP or j + b > nS or (a > 1 and b > 1): continue
            if a > 1 and any(CH[k]['durak'] >= 2 for k in range(i, i + a - 1)): continue   # uzun durak bölüm içinde olmasın
            s = sum(syl[i:i + a]); d = SEG[j + b - 1][1] - SEG[j][0]
            c = np.log((s / d) / rate) ** 2 + .05 * (a - 1) + .03 * (b - 1)
            if i + a < nP and j + b < nS and CH[i + a - 1]['durak'] >= 2:                     # // ve /// sonrası boşluk beklenir
                gap = SEG[j + b][0] - SEG[j + b - 1][1]; c += .6 * max(0, .6 - gap)
            r = f(i + a, j + b)
            if r[0] + c < best[0]: best = (r[0] + c, ((i, a, j, b),) + r[1])
    return best
cost, path = f(0, 0)
if cost >= INF: sys.exit('hizalanamadı: eşik değerini (ör. 35 ya da 45) değiştirip deneyin')
print('maliyet', round(cost, 3))

# bir bölümde birden çok parça varsa sınırı hece oranındaki noktanın ±0.35 sn çevresindeki en sessiz ana kaydır (nefes / ünsüz arası)
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', wav, '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True, check=True).stdout
x = np.frombuffer(raw, np.float32); HOP = 160
rms = np.sqrt(np.convolve(np.square(x[:len(x) // HOP * HOP]).reshape(-1, HOP).mean(1), np.ones(5) / 5, mode='same')) + 1e-6
def sessiz_an(t, a, b):
    lo, hi = int(max(a + .15, t - .35) * 100), int(min(b - .15, t + .35) * 100)
    if hi <= lo: return t
    k = lo + int(np.argmin(rms[lo:hi] * (1 + 2 * np.abs(np.arange(lo, hi) / 100 - t))))   # sessiz ve tahmine yakın
    return k / 100
chunks, words = [], []
for i, a, j, b in path:
    t0, t1 = SEG[j][0], SEG[j + b - 1][1]; tot = sum(syl[i:i + a])
    sinir = [t0]
    for k in range(1, a): sinir.append(sessiz_an(t0 + (t1 - t0) * sum(syl[i:i + k]) / tot, sinir[-1], t1))
    sinir.append(t1); t = t0
    for k in range(a):
        c = CH[i + k]; d = sinir[k + 1] - sinir[k]
        chunks.append({**c, 'start': round(t, 3), 'end': round(t + d, 3)})
        ws = c['text'].split(); hs = [hece(w) for w in ws]; u = t
        for w, h in zip(ws, hs):
            e = u + d * h / sum(hs); words.append({'word': w, 'start': round(u, 3), 'end': round(e, 3)}); u = e
        t += d
for c in chunks: print(f"{c['start']:6.2f}-{c['end']:6.2f} {hece(c['text']) / (c['end'] - c['start']):4.1f} h/sn  [{c['duygu'] or 'nötr'}] {c['text']}")
json.dump({'words': words, 'chunks': chunks, 'duration': round(dur, 3), 'kaynak': 'hizala.py (sessizlik + hece)'},
          open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('OK', out)
