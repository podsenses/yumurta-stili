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
    """Instagram'a uygun kapak (v2, 2026-12-10): defter kareyi doldurur; etiket, bölüm adı ve karakter ortadaki
    güvenli alanda (x 230-800, y 550-1420): 1:1 (y 420-1500), 4:5 ve 3:4 profil kırpmalarında ve Reels yazı/düğmelerinin altında kalmaz."""
    A.init(); im = A.MASA.copy(); d = ImageDraw.Draw(im); k = A.Kalem(d, 1)
    x0, y0, x1, y1 = 140, 170, 940, 1750; lx = 510                         # defter; lx = lastiğin solundaki alanın ortası
    d.rectangle([x0 + 16, y0 + 20, x1 + 16, y1 + 20], fill=(120, 84, 52))
    d.rectangle([x0, y0, x1, y1], fill=A.BORDO); k.line([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], 7, A.INK, jit=0)
    k.line([(x0 + 18, y0), (x0 + 18, y1)], 4, (96, 22, 34), jit=0)                                    # sırt çizgisi
    d.rectangle([230, 550, 790, 880], fill=(250, 245, 232)); k.line([(230, 550), (790, 550), (790, 880), (230, 880), (230, 550)], 5, A.INK, jit=0)
    fe = A.FCB.font_variant(size=88)
    for j, sat in enumerate(A.PLAN.get('defter', ["Çay evi", "notları"])):
        tw = d.textlength(sat, font=fe); d.text((lx - tw / 2, 562 + j * 98), sat, font=fe, fill=A.BORDO)
    bolum = A.BOLUM
    if bolum:
        fb = A.FCB.font_variant(size=150)
        while d.textlength(bolum, font=fb) > 600 and fb.size > 96: fb = fb.font_variant(size=fb.size - 4)
        satirlar = [bolum] if d.textlength(bolum, font=fb) <= 600 else bolum.split(' ', 1)
        y = 960
        for s_ in satirlar:
            tw = d.textlength(s_, font=fb); d.text((lx - tw / 2, y), s_, font=fb, fill=(246, 232, 206)); y += fb.size * 1.02
        k.line([(lx - 250, y + 24), (lx + 250, y + 18)], 5, (222, 190, 150), jit=0)
    k.line([(880, y0 - 6), (880, y1 + 6)], 12, (40, 30, 30), jit=0)                                     # lastik
    if A.PLAN.get('kapak_nokta', A.PLAN.get('karikatur') == 'nokta'):   # karakter nokta ise: kapakta parlayan nokta
        c = (lx, 1340); r = 20
        m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).ellipse([c[0] - r * 4, c[1] - r * 4, c[0] + r * 4, c[1] + r * 4], fill=130)
        im.paste(Image.new('RGB', (W, H), (232, 170, 72)), (0, 0), m.filter(ImageFilter.GaussianBlur(r * 1.6)))
        ImageDraw.Draw(im).ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=(236, 231, 218))
    A.Kalem(ImageDraw.Draw(im), 2).line([(250, 1815), (620, 1860)], 16, A.GOLD, jit=0)                # masada kalem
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
