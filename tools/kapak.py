# kapak.py — Instagram kapak resmi (Mehmet 2026-12-09: paylaşımlarda ilk saniye kapak resmi olmalı).
# Kapak: masadaki kapalı bordo "Kafka Çay Evi Notları" defteri; etiketin altında büyük bölüm adı (plan.json "bolum"),
# altında hikâyenin karakteri (plan.json "kapak_nokta": true ise parlayan nokta). Önemli kısım ortadaki 3:4 alanda kalır (profil ızgarası).
# Video yeniden işlenmez: kapak 1 sn'lik klip olarak başa eklenir, ses 1 sn kaydırılır.
#   python tools/kapak.py stories/<ad>                                  → stories/<ad>/out/kapak.png
#   python tools/kapak.py stories/<ad> giris.mp4 cikis.mp4 [g2 c2 ...]  → ayrıca her videonun başına 1 sn kapak
import os, sys, subprocess, tempfile, math
from PIL import Image, ImageDraw, ImageFilter
W, H, FPS, SURE = 1080, 1920, 24, 1.0
SD = os.path.abspath(sys.argv[1]); sys.path.insert(0, os.path.join(SD, 'acilis', 'kaynak'))
import acilis as A

def kapak():
    A.init(); bolum = A.BOLUM; A.BOLUM = ''
    im, _ = A.defter(0.0); A.BOLUM = bolum                       # kapalı defter (etiket: Kafka Çay Evi Notları)
    d = ImageDraw.Draw(im); lx = (A.ORTA + A.SAG) / 2
    if bolum:
        fb = A.FCB.font_variant(size=150)
        while d.textlength(bolum, font=fb) > 540 and fb.size > 90: fb = fb.font_variant(size=fb.size - 6)
        satirlar = [bolum] if d.textlength(bolum, font=fb) <= 540 else bolum.split(' ', 1)
        y = 1100
        for s in satirlar:
            tw = d.textlength(s, font=fb); d.text((lx - tw / 2, y), s, font=fb, fill=(246, 232, 206)); y += fb.size * 1.02
        A.Kalem(d, 1).line([(lx - 230, y + 20), (lx + 230, y + 14)], 5, (222, 190, 150), jit=0)
    if A.PLAN.get('kapak_nokta', A.PLAN.get('karikatur') == 'nokta'):   # karakter nokta ise: kapağa düşmüş parlayan nokta
        c = (lx, 1480); r = 18
        m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).ellipse([c[0] - r * 4, c[1] - r * 4, c[0] + r * 4, c[1] + r * 4], fill=120)
        im.paste(Image.new('RGB', (W, H), (232, 170, 72)), (0, 0), m.filter(ImageFilter.GaussianBlur(r * 1.6)))
        ImageDraw.Draw(im).ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=(236, 231, 218))
    return im

def basa_ekle(png, gv, cv):
    t = tempfile.mkdtemp(); enc = ['-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '-r', str(FPS)]
    ff = lambda *a: subprocess.run(['ffmpeg', '-y', '-v', 'error', *map(str, a)], check=True)
    ff('-loop', 1, '-i', png, '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo', '-t', SURE, *enc, '-c:a', 'aac', '-ar', 48000, '-ac', 2, f'{t}/k.mp4')
    ff('-i', gv, *enc, '-c:a', 'aac', '-ar', 48000, '-ac', 2, '-b:a', '192k', f'{t}/v.mp4')
    ff('-i', f'{t}/k.mp4', '-i', f'{t}/v.mp4', '-filter_complex', '[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]', '-map', '[v]', '-map', '[a]',
       *enc, '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', cv)

if __name__ == '__main__':
    os.makedirs(os.path.join(SD, 'out'), exist_ok=True); png = os.path.join(SD, 'out', 'kapak.png')
    kapak().save(png); print('kapak', png)
    for gv, cv in zip(sys.argv[2::2], sys.argv[3::2]): basa_ekle(png, gv, cv); print('ok', cv)
