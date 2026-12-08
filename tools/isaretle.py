# isaretle.py — ham hikâye metnini hizala.py biçimine çevirir (Mehmet yalnız düz metin verdiğinde).
#   python tools/isaretle.py metin.txt > isaretli.txt
# Duraklar noktalamadan: ',' → /   ';' ':' → //   '.' '!' '?' → ///  ; 12 heceden uzun parça ortadan / ile bölünür.
# Duygu: cümle başına küçük kök sözlüğü (engine/src/duygu.js adları); hiçbiri tutmazsa 'dusunceli'. Kaba bir tahmindir:
# metinde [duygu] etiketi varsa dokunulmaz, elle düzeltmek için metin.txt'ye etiket yazmak yeter.
import re, sys
SESLI = 'aeıioöuüâîû'
hece = lambda s: max(1, len(re.findall(f'[{SESLI}]', s.lower())))
SOZLUK = {
    'uzgun': ['tüket', 'öl', 'kayb', 'yalnız', 'ağla', 'hüzün', 'dokunmad', 'bitti', 'geç kal', 'pişman'],
    'saskin': ['oysa', 'ama ', 'meğer', 'bile', 'şaşır', 'birden', 'aniden'],
    'mutlu': ['değerli', 'güzel', 'sevgi', 'sev', 'umut', 'iyi'],
    'neseli': ['hakikat', 'ilk', 'gül', 'coş', 'sevin', 'başla'],
    'kizgin': ['yalan', 'öfke', 'kız', 'haksız', 'nefret'],
    'korkmus': ['kork', 'endişe', 'karanlık', 'tehlike'],
    'dusunceli': ['hayal', 'düşün', 'acaba', 'merak', 'zaman'],
}
def duygu(c):
    c = c.lower(); s = {k: sum(c.count(w) for w in v) for k, v in SOZLUK.items()}
    k = max(s, key=s.get); return k if s[k] else 'dusunceli'
def anahtar(satir, en_cok=2):
    """tercih: altyazıda anahtar kelime mavi (*kelime*). Kavram sözlüğündeki köklere uyan ilk kelimeler işaretlenir."""
    try:
        from sahne_plani import KAVRAMLAR
    except Exception: return satir
    kokler = [k for kk, _, _ in KAVRAMLAR for k in kk if ' ' not in k] + ['sıradan', 'hakikat', 'değer']
    ws = satir.split(' '); n = 0
    for i, w in enumerate(ws):
        if n >= en_cok or w.startswith('[') or w.startswith('/') or w.startswith('*'): continue
        if any(k in w.lower() for k in kokler):
            sade = w.rstrip(',.;:!?'); ws[i] = '*' + sade + '*' + w[len(sade):]; n += 1
    return ' '.join(ws)
def bol(p):
    w = p.split()
    if hece(p) <= 12 or len(w) < 3: return [p]
    h, m = 0, 1
    for i, x in enumerate(w):
        h += hece(x)
        if h >= hece(p) / 2: m = max(1, min(len(w) - 1, i + 1)); break
    return bol(' '.join(w[:m])) + bol(' '.join(w[m:]))
def isaretle(t):
    if '/' in t or '[' in t: return t
    out, onceki = [], 'dusunceli'
    for cumle in re.findall(r'[^.!?;:]+[.!?;:]?', t):
        cumle = cumle.strip()
        if not cumle: continue
        son = '///' if cumle[-1] in '.!?' else '//'
        satir = []
        for p in [p.strip() for p in re.split(r'(?<=,)\s+', cumle) if p.strip()]:
            for q in bol(p):
                d = duygu(q) if any(w in q.lower() for v in SOZLUK.values() for w in v) else (satir[-1][0] if satir else 'dusunceli')
                satir.append((d, q))
        txt = ''
        for k, (d, q) in enumerate(satir):
            if d != onceki or k == 0: txt += f'[{d}] '; onceki = d
            txt += q + (' / ' if k < len(satir) - 1 else ' ')
        out.append(anahtar(txt) + son)
    return '\n'.join(out) + '\n'
if __name__ == '__main__': sys.stdout.write(isaretle(open(sys.argv[1], encoding='utf-8').read()))
