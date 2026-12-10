#!/usr/bin/env python3
"""Tükenmez ve karakalem çizgi (PIL + numpy). Mevcut Kalem sınıfıyla aynı arayüz: line, poly, circle.

    from kalem_stil import StilKalem
    k = StilKalem(im, stil='tukenmez')     # ya da 'karakalem'
    k.line([(100, 100), (400, 180)], w=6)

TİTREME YOK: her çizginin dokusu yalnız kendi koordinatlarından türetilir (zamana bağlı rastgele yok),
aynı çizgi her karede birebir aynı çıkar. Kusur bilinçli ve sabittir (Mehmet kararı 2026-12-08).

tukenmez : mürekkep basıncı çizgi boyunca yavaşça değişir, başta küçük mürekkep birikmesi,
           sonda kalem kalkarken incelme, uzun çizgide arada çok kısa mürekkep atlaması.
karakalem: yarı saydam grafit, iki üst üste geçiş, kâğıt dokusunda tanecik, iki uçta incelme.

Deneme: python3 tools/kalem_stil.py cikti.png   (mevcut / tükenmez / karakalem yan yana)
"""
import math, zlib
import numpy as np
from PIL import Image, ImageDraw

TUKENMEZ_MAVI = (32, 44, 110)
GRAFIT = (52, 52, 50)
_DOKU = {}


def _tohum(pts, ek=0):
    return zlib.crc32(np.round(np.asarray(pts, float), 1).tobytes()) + ek


def _ornekle(pts, adim=2.5):
    """çoklu çizgiyi eşit aralıklı noktalara böler; (noktalar, birikimli uzunluk)"""
    P = np.asarray(pts, float)
    seg = np.hypot(*np.diff(P, axis=0).T)
    L = np.r_[0, np.cumsum(seg)]
    if L[-1] < 1e-6:
        return P[:1], np.zeros(1)
    s = np.linspace(0, L[-1], max(2, int(L[-1] / adim) + 1))
    return np.c_[np.interp(s, L, P[:, 0]), np.interp(s, L, P[:, 1])], s


def _doku(h, w):
    """sabit kâğıt tanesi (karakalem için), boyuta göre bir kez üretilir"""
    if (h, w) not in _DOKU:
        r = np.random.default_rng(7)
        n = r.random((h // 2 + 1, w // 2 + 1))
        n = np.kron(n, np.ones((2, 2)))[:h, :w]
        _DOKU[(h, w)] = .55 + .45 * n
    return _DOKU[(h, w)]


class StilKalem:
    def __init__(s, im, stil='tukenmez', renk=None):
        s.im, s.stil = im, stil
        s.renk = renk

    # ---- ortak arayüz (Kalem ile aynı) ----
    def line(s, pts, w=6, c=None, jit=0, frac=1.0):
        pts = [tuple(p) for p in pts]
        if frac < 1:
            P, L = _ornekle(pts, 1.0)
            pts = [tuple(p) for p in P[:max(2, int(len(P) * frac))]]
        if len(pts) < 2:
            return
        c = c or s.renk or (TUKENMEZ_MAVI if s.stil == 'tukenmez' else GRAFIT)
        (s._tukenmez if s.stil == 'tukenmez' else s._karakalem)(pts, w, c)

    def poly(s, pts, fill=None, outline=None, w=6, jit=0):
        pts = [tuple(p) for p in pts]
        if fill:
            ImageDraw.Draw(s.im).polygon(pts, fill=fill)
        if outline is not False:
            s.line(pts + [pts[0]], w=w, c=outline)

    def circle(s, c, r, fill=None, outline=None, w=5):
        a0 = (_tohum([c, (r, 0)]) % 628) / 100              # çizgi her dairede başka yerden başlar, sabit
        pts = [(c[0] + r * math.cos(a0 + a), c[1] + r * math.sin(a0 + a)) for a in np.linspace(0, 2 * math.pi * 1.04, 48)]
        if fill:
            ImageDraw.Draw(s.im).ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=fill)
        s.line(pts, w=w, c=outline)

    # ---- çizim ----
    def _bas(s, P, gen, c, alfa, doku=False):
        """noktalar boyunca gen (yarıçap dizisi) kalınlıkta maske çizip rengi alfa ile basar"""
        x0, y0 = np.floor(P.min(0) - gen.max() - 2).astype(int)
        x1, y1 = np.ceil(P.max(0) + gen.max() + 2).astype(int)
        W, H = s.im.size
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
        if x1 <= x0 or y1 <= y0:
            return
        m = Image.new('L', (x1 - x0, y1 - y0), 0)
        d = ImageDraw.Draw(m)
        for (x, y), r in zip(P, gen):
            if r > .15:
                d.ellipse([x - x0 - r, y - y0 - r, x - x0 + r, y - y0 + r], fill=255)
        a = np.asarray(m, float) / 255 * alfa
        if doku:
            a *= _doku(H, W)[y0:y1, x0:x1]
        bolge = np.asarray(s.im.crop((x0, y0, x1, y1)).convert('RGB'), float)
        bolge = bolge * (1 - a[..., None]) + np.array(c, float) * a[..., None]
        s.im.paste(Image.fromarray(bolge.astype(np.uint8)), (x0, y0))

    def _tukenmez(s, pts, w, c):
        P, L = _ornekle(pts)
        r = np.random.default_rng(_tohum(pts))
        u = L / max(L[-1], 1)
        f1, f2, ph = r.uniform(.004, .012), r.uniform(.02, .04), r.uniform(0, 6.3, 2)
        basinc = .85 + .1 * np.sin(L * f1 * 6.3 + ph[0]) + .05 * np.sin(L * f2 * 6.3 + ph[1])
        uc = np.clip(u / .04, 0, 1) ** .5 * np.clip((1 - u) / .12, 0, 1) ** .7     # başta hızlı iniş, sonda kalkış
        gen = w / 2 * basinc * (.35 + .65 * uc)
        if L[-1] > 160:                                     # uzun çizgide 1-2 kısa mürekkep atlaması
            for _ in range(r.integers(1, 3)):
                m = r.uniform(.25, .8) * L[-1]
                gen[np.abs(L - m) < r.uniform(1.5, 3.5)] *= .15
        s._bas(P, gen, c, .93)
        b = P[0]                                            # başta mürekkep birikmesi
        s._bas(np.array([b]), np.array([w * .62]), tuple(int(v * .8) for v in c), .9)

    def _karakalem(s, pts, w, c):
        r = np.random.default_rng(_tohum(pts, 1))
        for gecis in range(2):
            Q = np.asarray(pts, float) + r.normal(0, w * .18, (len(pts), 2)) * gecis    # ikinci geçiş biraz kayık
            P, L = _ornekle([tuple(q) for q in Q])
            u = L / max(L[-1], 1)
            uc = np.clip(u / .1, 0, 1) ** .8 * np.clip((1 - u) / .1, 0, 1) ** .8
            gen = w / 2 * (.8 - .15 * gecis) * (.3 + .7 * uc) * (.9 + .1 * np.sin(L * .05 + r.uniform(0, 6.3)))
            s._bas(P, gen, c, .62 if gecis == 0 else .38, doku=True)


def _deneme(yol):
    import sys, os
    KAGIT = (236, 231, 218)
    W, H = 1080, 640
    out = Image.new('RGB', (W * 3, H + 70), KAGIT)

    def sahne(k):
        k.circle((540, 170), 62, w=7)                                         # baş
        k.line([(540, 232), (548, 420)], w=8)                                 # gövde
        k.line([(546, 270), (470, 345), (430, 300)], w=7)                     # sol kol
        k.line([(546, 270), (640, 330), (700, 290)], w=7)                     # sağ kol
        k.line([(548, 420), (500, 560)], w=7); k.line([(548, 420), (600, 560)], w=7)
        k.line([(150, 580), (930, 580)], w=6)                                 # zemin
        k.poly([(720, 300), (900, 300), (900, 420), (720, 420)], w=6)        # tablo
        k.line([(750, 380), (790, 330), (830, 365), (870, 320)], w=5)

    class Eski:                                                               # bugünkü Kalem (titreme 0)
        def __init__(s, d): s.d = d
        def line(s, pts, w=7, c=(30, 30, 30), **_):
            s.d.line(pts, fill=c, width=int(w), joint='curve')
            for p in (pts[0], pts[-1]): s.d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=c)
        def poly(s, pts, w=6, **_): s.line(list(pts) + [pts[0]], w=w)
        def circle(s, c, r, w=5, **_):
            s.poly([(c[0] + r * math.cos(a), c[1] + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 40)], w=w)

    for i, ad in enumerate(['mevcut', 'tukenmez', 'karakalem']):
        im = Image.new('RGB', (W, H), KAGIT)
        sahne(Eski(ImageDraw.Draw(im)) if ad == 'mevcut' else StilKalem(im, ad))
        out.paste(im, (W * i, 0))
        ImageDraw.Draw(out).text((W * i + 40, H + 20), {'mevcut': 'mevcut kalem', 'tukenmez': 'tükenmez',
                                                       'karakalem': 'karakalem'}[ad], fill=(60, 60, 60),
                                 font=_font())
    out.save(yol)


def _font():
    from PIL import ImageFont
    import os
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'stories', 'nokta', 'kaynak', 'fonts', 'Caveat.ttf')
    for y in (f, '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'):
        if os.path.exists(y):
            return ImageFont.truetype(y, 40)
    return ImageFont.load_default()


if __name__ == '__main__':
    import sys
    _deneme(sys.argv[1] if len(sys.argv) > 1 else 'kalem_stil.png')
