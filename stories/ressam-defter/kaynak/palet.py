# Yeni palet (2026-12-08): Kağıt #E9E5DB, Grafit #343431, Soluk yeşil #78817A, Oksit #A65D48.
# paletle(img): eski renkli kareyi palete çevirir. Açıklık grafit→kağıt rampasına, doygun renkler tona göre yeşile;
# mavi (eski anahtar renk) ve kırmızı/bordo oksite gider (tek vurgu). Gürültü eklemez, kâğıt dokusunu düzler.
import numpy as np
from PIL import Image
KAGIT, GRAFIT, YESIL, OKSIT = (np.array(c, float) for c in ((233, 229, 219), (52, 52, 49), (120, 129, 122), (166, 93, 72)))
HEX = dict(kagit='#e9e5db', grafit='#343431', yesil='#78817a', oksit='#a65d48')
def paletle(img):
    mode = img.mode; a = np.asarray(img.convert('RGB'), float) / 255
    mx, mn = a.max(2), a.min(2); s = (mx - mn) / (mx + 1e-6)
    L = (.30 * a[..., 0] + .59 * a[..., 1] + .11 * a[..., 2])
    k = np.clip((L - .16) / (.86 - .16), 0, 1) ** 1.15                       # açıklık rampası (kâğıt beyazları düzleşir)
    base = GRAFIT + (KAGIT - GRAFIT) * k[..., None]
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    h = np.degrees(np.arctan2(np.sqrt(3) * (g - b), 2 * r - g - b)) % 360
    oks = ((h > 195) & (h < 255)) | (h < 18) | (h > 330)                    # mavi ve kırmızı → oksit
    hedef = np.where(oks[..., None], OKSIT, YESIL)
    # hedef rengin açıklığı kaynağa uysun: açıklarda kağıda doğru açılır
    tk = np.clip((L - .45) / .5, 0, 1)[..., None] * .55
    hedef = hedef + (KAGIT - hedef) * tk
    m = np.where(oks, np.clip((s - .16) * 2.4, 0, 1), np.clip((s - .07) * 2.6, 0, 1) * .9)
    out = base + (hedef - base) * m[..., None]
    o = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    if mode == 'RGBA': o = o.convert('RGBA'); o.putalpha(img.getchannel('A'))
    return o
