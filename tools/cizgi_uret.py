# cizgi_uret.py — hikâye metni + ses kaydı → çizgi animasyon videosu (tek komut). Ayrıntı: CIZGI_ANIMASYON.md
#
#   python tools/cizgi_uret.py <ad> --ses kayit.mp3 --metin metin.txt      # yeni hikâye: şablondan kur ve baştan sona üret
#   python tools/cizgi_uret.py <ad>                                          # var olan hikâyeyi yeniden üret (sahne/poz düzenledikten sonra)
#   python tools/cizgi_uret.py <ad> --adim ses,arka,video                    # yalnız bazı adımlar
#   python tools/cizgi_uret.py <ad> --adim kontrol --anlar 3,8.5,14          # kontrol kolajı (out/<ad>-kareler.jpg)
#
# Adımlar (sırayla): kur → hizala → ses → arka → kontrol → video
#   kur     stories/_sablon → stories/<ad> (varsa dokunmaz), ses ve metni voice/ altına koyar, font ve piyano örneklerini hazırlar
#   hizala  tools/hizala.py: metnin parçalarını kayda bağlar (voice/words.json); hece hızı tablosu yanlış eşleşmeyi gösterir
#   ses     kaynak/zamanla.py → music.py → mix.py → audio/mix.wav
#   arka    kaynak/render.py arka plan kareleri (arka/) + sahne.json (karakter katmanının zamanları)
#   kontrol engine/cizgi.mjs --stills: birkaç anın kolajı
#   video   engine/cizgi.mjs: out/<ad>.mp4 (audio/mix.wav ile)
# Kişisel kayıtlar repoya girmez (.gitignore: voice/*.mp3, *.wav, arka/, out/).
import argparse, glob, json, os, shutil, subprocess, sys, tarfile, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SABLON = os.path.join(ROOT, 'stories', '_sablon')
TAM = os.path.join(ROOT, 'stories', '_tam')            # --tam: sahne planı + açılış + 3B giriş + geçiş (tercihler.json)
FONTS = {'Nunito.ttf': 'https://raw.githubusercontent.com/google/fonts/main/ofl/nunito/Nunito%5Bwght%5D.ttf',
         'Caveat.ttf': 'https://raw.githubusercontent.com/google/fonts/main/ofl/caveat/Caveat%5Bwght%5D.ttf'}
PIYANO = ['audio-samples-piano-mp3-velocity4-1.0.5', 'audio-samples-piano-mp3-velocity8-1.0.5']
ADIMLAR = ['kur', 'hizala', 'plan', 'ses', 'arka', 'kontrol', 'video', 'acilis', 'giris', 'gecis', 'birlestir']
TAM_ADIM = {'plan', 'acilis', 'giris', 'gecis', 'birlestir'}


def run(cmd, cwd=None, **kw):
    print('  $', ' '.join(map(str, cmd)), flush=True)
    return subprocess.run(list(map(str, cmd)), cwd=cwd, check=True, **kw)


def kayit(sd):
    k = sorted(glob.glob(os.path.join(sd, 'voice', 'kayit.*')))
    if not k: sys.exit('voice/kayit.* yok: --ses ile ses kaydını ver')
    return k[0]


def hazirla_kaynak(kd):
    """Font ve piyano örnekleri: başka bir hikâyede varsa kopyala, yoksa indir (google/fonts SIL OFL, Salamander CC BY 3.0)."""
    os.makedirs(os.path.join(kd, 'fonts'), exist_ok=True); os.makedirs(os.path.join(kd, 'piano'), exist_ok=True)
    for ad, url in FONTS.items():
        hedef = os.path.join(kd, 'fonts', ad)
        if os.path.exists(hedef): continue
        var = [p for p in glob.glob(os.path.join(ROOT, 'stories', '*', 'kaynak', 'fonts', ad)) if os.path.getsize(p) > 0]
        if var: shutil.copy(var[0], hedef)
        else: urllib.request.urlretrieve(url, hedef)
    for pk in PIYANO:
        hedef = os.path.join(kd, 'piano', pk)
        if os.path.isdir(os.path.join(hedef, 'package', 'audio')): continue
        var = glob.glob(os.path.join(ROOT, 'stories', '*', 'kaynak', 'piano', pk, 'package', 'audio'))
        if var: shutil.copytree(os.path.dirname(var[0]), os.path.join(hedef, 'package')); continue
        ad, surum = pk[:-len('-1.0.5')].replace('audio-samples-', '@audio-samples/', 1), '1.0.5'
        run(['npm', 'pack', f'{ad}@{surum}', '--silent'], cwd=os.path.join(kd, 'piano'), stdout=subprocess.DEVNULL)
        os.makedirs(hedef, exist_ok=True)
        with tarfile.open(os.path.join(kd, 'piano', pk + '.tgz')) as tf: tf.extractall(hedef)


def main():
    ap = argparse.ArgumentParser(description='hikâye metni + ses kaydı → çizgi animasyon')
    ap.add_argument('ad'); ap.add_argument('--ses'); ap.add_argument('--metin')
    ap.add_argument('--adim', default=','.join(ADIMLAR), help='virgüllü: ' + ','.join(ADIMLAR))
    ap.add_argument('--esik', default='40', help='hizala.py sessizlik eşiği dB (35 ya da 45 dene)')
    ap.add_argument('--anlar', help='kontrol kolajı için saniyeler (varsayılan: her grubun ortası)')
    ap.add_argument('--kopya', help='bitince mp4 ve kolajı bu klasöre de kopyala')
    ap.add_argument('--tam', action='store_true', help='tam video: sahne planı, sabit açılış, 3B giriş, odak geçişi (yalnız metin + ses yeter)')
    a = ap.parse_args()
    adim = [x.strip() for x in a.adim.split(',') if x.strip()]
    if not a.tam: adim = [x for x in adim if x not in TAM_ADIM]
    for x in adim:
        if x not in ADIMLAR: sys.exit(f'bilinmeyen adım: {x}')
    sd = os.path.join(ROOT, 'stories', a.ad); kd = os.path.join(sd, 'kaynak'); ed = os.path.join(ROOT, 'engine')

    if 'kur' in adim:
        print('[kur]')
        if not os.path.isdir(sd):
            shutil.copytree(TAM if a.tam else SABLON, sd, ignore=shutil.ignore_patterns('arka', 'out', '__pycache__', 'fonts', 'piano', '*.wav', 'kayit.*', 'sahne.json', 'timing_rec.json', 'words.json'))
            print('  şablondan kuruldu:', os.path.relpath(sd, ROOT))
        os.makedirs(os.path.join(sd, 'voice'), exist_ok=True); os.makedirs(os.path.join(sd, 'audio'), exist_ok=True)
        if a.ses:
            for k in glob.glob(os.path.join(sd, 'voice', 'kayit.*')): os.remove(k)
            shutil.copy(a.ses, os.path.join(sd, 'voice', 'kayit' + os.path.splitext(a.ses)[1].lower()))
        if a.metin:                                                 # düz metin geldiyse durak ve duygu işaretleri otomatik eklenir
            sys.path.insert(0, os.path.join(ROOT, 'tools')); from isaretle import isaretle
            open(os.path.join(sd, 'voice', 'metin.txt'), 'w', encoding='utf-8').write(isaretle(open(a.metin, encoding='utf-8').read()))
        if not os.path.exists(os.path.join(sd, 'voice', 'metin.txt')): sys.exit('voice/metin.txt yok: --metin ile hikâye metnini ver')
        hazirla_kaynak(kd)
        if not os.path.isdir(os.path.join(ed, 'node_modules')): run(['npm', 'install', '--silent'], cwd=ed)

    if 'hizala' in adim:
        print('[hizala]')
        run([sys.executable, os.path.join(ROOT, 'tools', 'hizala.py'), kayit(sd), os.path.join(sd, 'voice', 'metin.txt'), os.path.join(sd, 'voice', 'words.json'), a.esik])

    if 'plan' in adim:
        print('[plan]')
        run([sys.executable, os.path.join(ROOT, 'tools', 'sahne_plani.py'), os.path.join(sd, 'voice', 'metin.txt'), os.path.join(sd, 'plan.json')])

    if 'ses' in adim:
        print('[ses]')
        r = run([sys.executable, 'zamanla.py', kayit(sd), '../voice/words.json', 'timing_rec.json', 'voice_clean.wav'], cwd=kd, capture_output=True, text=True)
        print(r.stdout, end='')
        dur = json.load(open(os.path.join(kd, 'timing_rec.json')))['DUR']
        run([sys.executable, 'music.py', dur], cwd=kd)
        run([sys.executable, 'mix.py'], cwd=kd)
        shutil.copy(os.path.join(kd, 'mix.wav'), os.path.join(sd, 'audio', 'mix.wav'))

    if 'arka' in adim:
        print('[arka]')
        shutil.rmtree(os.path.join(sd, 'arka'), ignore_errors=True)
        run([sys.executable, 'render.py'], cwd=kd, env={**os.environ, 'SAHNE': '../sahne.json', 'KARELER': '../arka', 'REC': '1', 'KARAKTERSIZ': '1'})

    S = json.load(open(os.path.join(sd, 'sahne.json'))) if os.path.exists(os.path.join(sd, 'sahne.json')) else None
    if 'kontrol' in adim:
        print('[kontrol]')
        anlar = a.anlar or ','.join(f'{(S["T"][g] + (S["T"][g + 1] if g + 1 < len(S["T"]) else S["DUR"])) / 2:.1f}' for g in range(len(S['T'])))
        run(['node', 'cizgi.mjs', a.ad, f'--stills={anlar}', '--scale=0.5', f'--name={a.ad}-kareler.jpg'], cwd=ed)

    if 'video' in adim:
        print('[video]')
        run(['node', 'cizgi.mjs', a.ad], cwd=ed)

    if 'acilis' in adim:                                            # sabit açılış: defter + kulis (rol plan.json'dan)
        print('[acilis]')
        ad_ = os.path.join(sd, 'acilis'); akd = os.path.join(ad_, 'kaynak')
        shutil.rmtree(os.path.join(ad_, 'arka'), ignore_errors=True)
        run([sys.executable, 'acilis.py', '../arka'], cwd=akd)
        run([sys.executable, 'ses_acilis.py', '../efekt.wav'], cwd=akd); os.makedirs(os.path.join(ad_, 'audio'), exist_ok=True)
        run(['ffmpeg', '-y', '-v', 'error', '-i', os.path.join(ad_, 'efekt.wav'), '-ac', '2', '-ar', '44100', os.path.join(ad_, 'audio', 'mix.wav')])
        run(['node', 'cizgi.mjs', f'{a.ad}/acilis'], cwd=ed)

    if 'giris' in adim:                                             # 3B oda: pencere, arka, seyirci kameraları
        print('[giris]')
        gd = os.path.join(sd, 'giris'); shutil.rmtree(os.path.join(gd, 'arka'), ignore_errors=True)
        run([sys.executable, 'oda3b.py', '.'], cwd=gd)
        run([sys.executable, os.path.join(ROOT, 'tools', 'gecis.py'), 'ses', sd])
        run(['node', 'cizgi.mjs', f'{a.ad}/giris'], cwd=ed)
        run(['node', 'cizgi.mjs', f'{a.ad}/giris', '--q=temiz=1', '--from=5.4', '--to=8.0', '--name=temiz'], cwd=ed)

    if 'gecis' in adim:
        print('[gecis]'); run([sys.executable, os.path.join(ROOT, 'tools', 'gecis.py'), 'gecis', sd])
    if 'birlestir' in adim:
        print('[birlestir]'); run([sys.executable, os.path.join(ROOT, 'tools', 'gecis.py'), 'birlestir', sd])

    out = os.path.join(sd, 'out')
    if a.kopya and os.path.isdir(out):
        os.makedirs(a.kopya, exist_ok=True)
        for f in glob.glob(os.path.join(out, '*.mp4')) + glob.glob(os.path.join(out, '*.jpg')): shutil.copy(f, a.kopya)
    if S: print(f'bitti: {a.ad}  süre {S["DUR"]:.1f} sn, {len(S["T"])} grup →', os.path.relpath(out, ROOT))


if __name__ == '__main__':
    main()
