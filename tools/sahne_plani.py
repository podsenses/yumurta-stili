# sahne_plani.py — işaretli hikâye metninden sahne planı (plan.json): rol, mekân, nesneler, her grubun eylemi/sembolü.
#   python tools/sahne_plani.py <metin.txt> <plan.json>
# Kural tabanlı (sözlük): yeni rol/kavram eklemek için ROLLER ve KAVRAMLAR'a bir satır yeter. Mehmet planı görüp düzeltebilir
# (plan.json elle değiştirilirse sonraki adımlar onu kullanır; --yeniden verilmedikçe üzerine yazılmaz).
import json, re, sys, os
SESLI = 'aeıioöuüâîû'

# rol → mekân, kostüm, odak nesnesi (karakterin çalıştığı yer), elindeki nesne, odadaki eşyalar, defterdeki karikatür
ROLLER = {
    'ressam':   dict(mekan='atölye', kostum='bere', odak='sovale', oturak='tabure', el='firca',
                     esya=['palet', 'duvar_tablolari', 'eskizler', 'yasli_tuvaller', 'firca_kavanozu', 'pencere'], karikatur='sovale'),
    'yazar':    dict(mekan='çalışma odası', kostum=None, odak='masa', oturak='sandalye', el='kalem',
                     esya=['kitaplik', 'lamba', 'kagitlar', 'pencere'], karikatur='masa'),
    'şair':     dict(mekan='çalışma odası', kostum=None, odak='masa', oturak='sandalye', el='kalem',
                     esya=['kitaplik', 'lamba', 'kagitlar', 'pencere'], karikatur='masa'),
    'hükümdar': dict(mekan='taht odası', kostum='tac', odak='taht', oturak='taht', el=None,
                     esya=['sutunlar', 'perde', 'duvar_tablolari'], karikatur='taht'),
    'kral':     dict(mekan='taht odası', kostum='tac', odak='taht', oturak='taht', el=None,
                     esya=['sutunlar', 'perde', 'duvar_tablolari'], karikatur='taht'),
    'müzisyen': dict(mekan='oda', kostum=None, odak='piyano', oturak='tabure', el=None,
                     esya=['nota_sehpasi', 'pencere', 'duvar_tablolari'], karikatur='masa'),
}
VARSAYILAN = dict(mekan='oda', kostum=None, odak='masa', oturak='sandalye', el=None, esya=['pencere', 'duvar_tablolari'], karikatur=None)

# kavram kökü → (tür, ad). tür: eylem (karakter mekânda yapar) | sembol (büyük nesne kartı) | ek (sahneye ekleme)
KAVRAMLAR = [
    (['hayal', 'düş'], 'eylem', 'hayal'),
    (['kusursuz', 'mükemmel', 'en güzel'], 'ek', 'altin_cerceve'),
    (['dokunmad', 'başlamad', 'yapmad', 'cesaret edeme'], 'eylem', 'vazgec'),
    (['ömr', 'ömür', 'yıllar', 'tüket', 'yaşlan', 'zaman geçti'], 'eylem', 'yaslan'),
    (['daha değerli', 'daha iyi', 'değerlidir', 'ağır bas'], 'sembol', 'terazi'),
    (['yalan', 'uydur', 'sahte', 'kırıl', 'yıkıl'], 'sembol', 'kirilan_cerceve'),
    (['mükemmellik'], 'sembol', 'altin_cerceve'),
    (['çizgi', 'darbe', 'hamle', 'attığı', 'yazdığı', 'çizdi'], 'eylem', 'ciz'),
    (['titreyen', 'titrek'], 'ek', 'titreme'),
]
SIRA = {'hayal': 0, 'vazgec': 1, 'yaslan': 2, 'ciz': 3}

def kelimeler(metin): return [w for w in re.findall(r"[\wçğıöşüâîûÇĞİÖŞÜ']+", metin.lower())]
def gruplar(metin):
    toks = re.findall(r'\[[^\]]+\]|/{1,3}|[^\s/\[\]]+', metin)
    G, cur, ch = [], [], []
    for t in toks:
        if t.startswith('['): continue
        if t == '/': ch.append(' '.join(cur)); cur = []
        elif t.startswith('//'): ch.append(' '.join(cur)); cur = []; G.append([c for c in ch if c]); ch = []
        else: cur.append(t)
    if cur: ch.append(' '.join(cur))
    if ch: G.append([c for c in ch if c])
    return G

def bul(parca):
    p = parca.lower(); out = []
    for kokler, tur, ad in KAVRAMLAR:
        if any(k in p for k in kokler): out.append((tur, ad))
    return out

def plan_cikar(metin):
    duz = re.sub(r'\[[^\]]+\]|/', ' ', metin)
    rol, R = None, VARSAYILAN
    for w in kelimeler(duz):
        for r in ROLLER:
            if w.startswith(r): rol, R = r, ROLLER[r]; break
        if rol: break
    P = dict(rol=rol or 'kahraman', **R, gruplar=[])
    for gi, ch in enumerate(gruplar(metin)):
        g = dict(metin=' '.join(ch), eylemler=[], sembol=None, ekler=[])
        for pi, parca in enumerate(ch):
            for tur, ad in bul(parca):
                if tur == 'eylem' and ad not in [e['ad'] for e in g['eylemler']]: g['eylemler'].append(dict(ad=ad, parca=pi))
                elif tur == 'sembol' and not g['sembol']: g['sembol'] = dict(ad=ad, parca=pi)
                elif tur == 'sembol' and g['sembol']['ad'] == ad and ad == 'kirilan_cerceve': g['sembol']['parca'] = pi   # kırılma son söze
                elif tur == 'sembol' and g['sembol']['ad'] != ad:
                    var = [e for e in g['ekler'] if e['ad'] == ad]
                    if var: var[0]['parca'] = pi                                    # aynı kavram tekrar: son söz geçerli
                    else: g['ekler'].append(dict(ad=ad, parca=pi))
                elif tur == 'ek' and ad not in [e['ad'] for e in g['ekler']]: g['ekler'].append(dict(ad=ad, parca=pi))
        # karşılaştırma (terazi) grubun ana fikridir: içindeki 'darbe/hamle' eylemi değil, sembol kartı olur
        if g['sembol'] and g['sembol']['ad'] == 'terazi': g['eylemler'] = []
        g['ekler'] = [e for i, e in enumerate(g['ekler']) if e['ad'] not in [x['ad'] for x in g['ekler'][:i]]]
        # karar: eylem varsa karakter mekânda oynar; yalnız sembol varsa sembol kartı
        g['sahne'] = 'mekan' if g['eylemler'] or not g['sembol'] or gi == 0 else 'sembol'
        if g['sahne'] == 'sembol' and g['sembol']['ad'] == 'altin_cerceve' and any(e['ad'] == 'kirilan_cerceve' for e in g['ekler']):
            g['sembol'] = dict(ad='kirilan_cerceve', parca=[e for e in g['ekler'] if e['ad'] == 'kirilan_cerceve'][0]['parca'], once=g['sembol']['parca'])
        if g['sahne'] == 'mekan' and not g['eylemler']: g['eylemler'] = [dict(ad='dusun', parca=0)]
        g['eylemler'].sort(key=lambda e: (e['parca'], SIRA.get(e['ad'], 9)))
        P['gruplar'].append(g)
    # sembol kartında karşılaştırma tarafları (terazi): olumsuz/boş taraf ve olumlu taraf
    for g in P['gruplar']:
        if g['sembol'] and g['sembol']['ad'] == 'terazi':
            g['sembol']['sol'] = 'bos_tuval' if P['odak'] == 'sovale' else 'bos_sayfa'
            g['sembol']['sag'] = 'darbe' if P['odak'] == 'sovale' else 'yazili_sayfa'
    # yaşlanma varsa sahneye takvim girer, hayalde kusursuz nesne varsa balonda altın çerçeve
    P['takvim'] = any(e['ad'] == 'yaslan' for g in P['gruplar'] for e in g['eylemler'])
    return P

if __name__ == '__main__':
    src, out = sys.argv[1], sys.argv[2]
    if os.path.exists(out) and '--yeniden' not in sys.argv:
        print('plan var (elle düzeltilmiş olabilir), dokunulmadı:', out); sys.exit()
    P = plan_cikar(open(src, encoding='utf-8').read())
    json.dump(P, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('rol:', P['rol'], '| mekân:', P['mekan'], '| odak:', P['odak'])
    for i, g in enumerate(P['gruplar']):
        print(f"  {i + 1}. {g['sahne']:6s} eylem={[e['ad'] for e in g['eylemler']]} sembol={g['sembol'] and g['sembol']['ad']} ek={[e['ad'] for e in g['ekler']]}")
