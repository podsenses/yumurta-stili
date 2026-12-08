# gecis.py — tam videonun ara parçaları: 3B giriş odası sesi ve seyirci açısından hikâyeye odak geçişi (tercih: yavaş yakınlaşma, bulanık→net).
#   python tools/gecis.py ses <hikaye_klasoru>      giris/audio/mix.wav (oda tonu, oturma gıcırtısı; adım ve geçiş sesi yok)
#   python tools/gecis.py gecis <hikaye_klasoru>    out/gecis.mp4 (5,6 sn): seyirci → hikâyenin ilk karesi; hedefler kamera.json ve sahne.json'dan
#   python tools/gecis.py birlestir <hikaye_klasoru> out/<ad>-tam.mp4: açılış (0–12,9) + giriş (0–5,4) + geçiş + hikâye (3,4 sn sonrası)
import sys, os, json, math, subprocess, tempfile, glob, shutil, wave
import numpy as np
from PIL import Image, ImageFilter
F, W, H = 24, 1080, 1920
OTUR_AN, GIRIS_KES, GECIS, HIKAYE_GIR = 5.4, 5.4, 5.6, 2.2          # giriş: oturunca seyirci; geçişte hikâye 2,2 sn'de girer
ease = lambda x: (lambda y: y * y * (3 - 2 * y))(min(1, max(0, x)))
def ff(*a): subprocess.run(['ffmpeg', '-y', '-v', 'error', *map(str, a)], check=True)

def wav_yaz(p, y, sr=44100):
    st = np.stack([y, y], 1); os.makedirs(os.path.dirname(p), exist_ok=True)
    with wave.open(p, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(st, -1, 1) * 32767).astype(np.int16).tobytes())

def ses(sd):
    sr = 44100; D = 8.0; t = np.arange(int(sr * D)) / sr; r = np.random.default_rng(3)
    y = np.convolve(r.normal(0, 1, len(t)), np.ones(200) / 200, 'same') * .05 * np.clip(t, 0, 1)
    y += (np.sin(2 * np.pi * 100 * t) * .5 + np.sin(2 * np.pi * 150 * t) * .25) * .006 * (1 - np.clip(t / OTUR_AN, 0, 1))   # dimmer uğultusu
    y *= 2.3                                                                       # oda tonu (hikâyeden ~14 dB kısık)
    s = int((OTUR_AN - .15) * sr); n = int(.35 * sr); tt = np.arange(n) / sr
    y[s:s + n] += np.sin(2 * np.pi * (380 + 120 * np.sin(2 * np.pi * 7 * tt)) * tt) * np.exp(-tt * 9) * .05       # oturak gıcırtısı
    n2 = int(.12 * sr); tt = np.arange(n2) / sr; y[int(OTUR_AN * sr):int(OTUR_AN * sr) + n2] += np.sin(2 * np.pi * 90 * tt) * np.exp(-tt * 35) * .25
    wav_yaz(os.path.join(sd, 'giris', 'audio', 'mix.wav'), y * 3.0)              # ~-30 LUFS: duyulur ama hikâyeden sessiz

def kareler(video, ss, t, d):
    os.makedirs(d, exist_ok=True); ff('-ss', ss, '-t', t, '-i', video, f'{d}/%04d.png'); return sorted(glob.glob(f'{d}/*.png'))

def gecis(sd):
    ad = os.path.basename(os.path.abspath(sd)); tmp = tempfile.mkdtemp()
    s = kareler(os.path.join(sd, 'giris', 'out', 'temiz.mp4'), 0, 2.6, f'{tmp}/s')
    o = kareler(os.path.join(sd, 'giris', 'out', 'giris.mp4'), GIRIS_KES, 1.0, f'{tmp}/o')
    S = json.load(open(os.path.join(sd, 'sahne.json'))); B0 = S.get('BASLA', 0)   # BASLA: hazır (elle kurulmuş) hikâye videosu kâğıttan belirerek açılıyorsa atlanacak süre
    c = kareler(os.path.join(sd, 'out', ad + '.mp4'), B0, GECIS - HIKAYE_GIR + .2, f'{tmp}/c')
    K = json.load(open(os.path.join(sd, 'giris', 'kamera.json')))[-1]
    Ps = (K['kalca'][0] + 10, K['kalca'][1] - .45 * K['pxm'])                    # seyircide oturan karakterin gövde ortası
    Pc = (S['OTURAK'][0] + 30, S['FLOOR'] - 300)                                  # hikâyenin ilk karesinde aynı nokta
    Z = min(2.2, max(1.15, 300 / (1.2 * K['pxm'])))
    def zoom(im, u):
        z = 1 + (Z - 1) * u; tx = Ps[0] + (Pc[0] - Ps[0]) * u; ty = Ps[1] + (Pc[1] - Ps[1]) * u; a = 1 / z
        return im.transform((W, H), Image.AFFINE, (a, 0, Ps[0] - tx * a, 0, a, Ps[1] - ty * a), Image.BICUBIC)
    L = lambda arr, i: Image.open(arr[min(len(arr) - 1, i)]).convert('RGB')
    os.makedirs(f'{tmp}/out'); im = None
    for i in range(int(GECIS * F)):
        t = i / F
        if t < HIKAYE_GIR + .6:
            a = zoom(L(s, i), ease((t - .8) / 1.8)); b = 6 * ease((t - 1.8) / .7)
            if b > .2: a = a.filter(ImageFilter.GaussianBlur(b))
            if t < 1.0: a = Image.blend(L(o, i), a, ease((t - .6) / .4))
            im = a
        if t >= HIKAYE_GIR:
            cc = L(c, int((t - HIKAYE_GIR) * F)); b = 8 * (1 - ease((t - HIKAYE_GIR) / .8))
            if b > .2: cc = cc.filter(ImageFilter.GaussianBlur(b))
            im = cc if t >= HIKAYE_GIR + .6 else Image.blend(im, cc, ease((t - HIKAYE_GIR) / .6))
        im.save(f'{tmp}/out/{i:04d}.png')
    gm = os.path.join(sd, 'giris', 'audio', 'mix.wav'); hm = os.path.join(sd, 'audio', 'mix.wav')
    ff('-i', gm, '-i', hm, '-filter_complex', f'[0:a]atrim={GIRIS_KES}:{GIRIS_KES + HIKAYE_GIR},asetpts=PTS-STARTPTS,aresample=44100,aformat=channel_layouts=stereo,afade=t=out:st={HIKAYE_GIR - .4}:d=0.4[x];'
       f'[1:a]atrim={B0}:{B0 + GECIS - HIKAYE_GIR},asetpts=PTS-STARTPTS,aresample=44100,aformat=channel_layouts=stereo[y];[x][y]concat=n=2:v=0:a=1[a]', '-map', '[a]', f'{tmp}/a.wav')
    ff('-framerate', F, '-i', f'{tmp}/out/%04d.png', '-i', f'{tmp}/a.wav', '-c:v', 'libx264', '-crf', 18, '-pix_fmt', 'yuv420p', '-r', F, '-c:a', 'aac', '-ar', 44100, '-ac', 2, '-shortest', os.path.join(sd, 'out', 'gecis.mp4'))
    shutil.rmtree(tmp); print('gecis ok', 'Z', round(Z, 2), 'Ps', [round(x) for x in Ps], 'Pc', Pc)

def birlestir(sd):
    ad = os.path.basename(os.path.abspath(sd)); tmp = tempfile.mkdtemp(); enc = ['-c:v', 'libx264', '-crf', 18, '-pix_fmt', 'yuv420p', '-r', F, '-c:a', 'aac', '-ar', 44100, '-ac', 2]
    pre = json.load(open(os.path.join(sd, 'acilis', 'acilis.json')))['PRE']
    # ses düzeyi: açılış efektleri hikâyeden biraz kısık (-20 LUFS); hikâye -16 civarı
    ff('-i', os.path.join(sd, 'acilis', 'out', 'acilis.mp4'), '-t', pre, '-af', 'loudnorm=I=-20:TP=-1.5:LRA=11', *enc, f'{tmp}/A.mp4')
    ff('-i', os.path.join(sd, 'giris', 'out', 'giris.mp4'), '-t', GIRIS_KES, *enc, f'{tmp}/B.mp4')
    ff('-i', os.path.join(sd, 'out', 'gecis.mp4'), *enc, f'{tmp}/C.mp4')
    B0 = json.load(open(os.path.join(sd, 'sahne.json'))).get('BASLA', 0)
    ff('-ss', B0 + GECIS - HIKAYE_GIR, '-i', os.path.join(sd, 'out', ad + '.mp4'), *enc, f'{tmp}/D.mp4')
    son = os.path.join(sd, 'out', ad + '-tam.mp4')
    ff(*sum([['-i', f'{tmp}/{x}.mp4'] for x in 'ABCD'], []), '-filter_complex', ''.join(f'[{i}:v][{i}:a]' for i in range(4)) + 'concat=n=4:v=1:a=1[v][a]',
       '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-crf', 18, '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-movflags', '+faststart', son)
    shutil.rmtree(tmp); print('->', son)

if __name__ == '__main__':
    {'ses': ses, 'gecis': gecis, 'birlestir': birlestir}[sys.argv[1]](sys.argv[2])
