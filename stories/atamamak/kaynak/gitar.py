# Gitar karakteri: yüzü ana karakterin (bust) çizim diliyle: nokta göz, kalın kaş, çizgi ağız.
import math
AHSAP = (214, 142, 74); AHSAPK = (150, 88, 48); SAP = (110, 70, 46); DELIK = (70, 42, 32)
def gitar(R, d, x, y, s, t, bak=(0, 0), agiz=0., kas=0., yumuk=False, aci=0., elA=None, elB=None, bacak=True, kopuk=True, tit=0., yuz=1., kollar=True, gozac=1.):
    """(x,y) gövdenin alt ortası; aci radyan (sap yatması); elA sağ, elB sol el hedefi (sahne koordinatı)"""
    INK, TEN = R['INK'], R['TEN']; ca, sa = math.cos(aci), math.sin(aci); n = 3 * s * math.sin(t * 1.9)
    q = lambda a, b: (x + (a * ca - b * sa) * s, y + (a * sa + b * ca) * s + (n if b < -40 else 0))
    w = lambda k: int(max(3, k * s)); el = lambda c, rx, ry, **k: d.polygon([q(c[0] + rx * math.cos(u / 20 * math.pi), c[1] + ry * math.sin(u / 20 * math.pi)) for u in range(40)], **k)
    if bacak:
        for k in (-1, 1): a, b = q(62 * k, -20), (x + 74 * k * s, y + 150 * s); R['cizgi'](d, [a, b, (b[0] + k * 40 * s, b[1])], w(13))
    for hedef, k in ((elB, -1), (elA, 1)) if kollar else ():
        om = q(112 * k, -290); h = hedef or q(250 * k, -60); e, h = R['eklem'](om, h, 135 * s, -k); R['cizgi'](d, [om, e, h], w(13)); d.ellipse([h[0] - 24 * s, h[1] - 24 * s, h[0] + 24 * s, h[1] + 24 * s], fill=TEN, outline=INK, width=w(9))
    # sap ve burgu başı
    d.polygon([q(-27, -430), q(27, -430), q(23, -790), q(-23, -790)], fill=SAP, outline=INK, width=w(9))
    for i in range(6): d.line([q(-24, -500 - 48 * i), q(24, -500 - 48 * i)], fill=(206, 190, 160), width=w(4))
    for k in (-1, 1):
        for j in range(3): c = q(62 * k, -830 - 44 * j); d.line([q(36 * k, -830 - 44 * j), c], fill=INK, width=w(8)); d.ellipse([c[0] - 13 * s, c[1] - 13 * s, c[0] + 13 * s, c[1] + 13 * s], fill=R['CREAM'], outline=INK, width=w(6))
    d.polygon([q(-28, -786), q(28, -786), q(46, -950), q(0, -934), q(-46, -950)], fill=AHSAPK, outline=INK, width=w(9))
    # gövde: sekiz biçimi, tek dış çizgi
    P = []
    for i in range(72):
        u = i / 72 * 2 * math.pi; v = math.cos(u); yy = -222 - 228 * v * -1
        b = (1 - (v * .97) ** 2) ** .36; en = (167 + 19 * math.tanh(v * 5)) * b - 34 * math.exp(-((v + .18) / .22) ** 2); P.append(q(en * (1 if math.sin(u) >= 0 else -1), yy))
    d.polygon(P, fill=AHSAP); d.line(P + P[:2], fill=INK, width=w(12), joint='curve')
    # ses deliği üst gövdede, teller sap boyunca; yüz alt gövdede
    el((0, -338), 50, 50, fill=DELIK, outline=INK, width=w(8))
    d.polygon([q(-50, -38), q(50, -38), q(50, -16), q(-50, -16)], fill=SAP, outline=INK, width=w(6))
    for i in range(6):
        X = -17.5 + 7 * i
        if i == 5 and kopuk:
            d.line([q(X, -930 + 110), q(X, -470)], fill=(240, 232, 214), width=w(3)); sal = 16 * math.sin(t * 2.6); d.line([q(X + 100 * v / 16 + sal * (v / 16) ** 2, -470 - 60 * math.sin(v / 16 * 3.6) + 20 * (v / 16) ** 2) for v in range(17)], fill=INK, width=w(5), joint='curve'); continue
        z = tit * 3 * math.sin(t * 60 + i); d.line([q(X, -820), q(X + z, -400), q(X, -292)], fill=(240, 232, 214), width=w(3))
    if yuz <= 0: return
    # yüz
    ex, ey = bak[0] * 26, -182 + bak[1] * 14
    for k in (-1, 1):
        X = ex + k * 52
        if yumuk or (t * .29 + .4) % 1 < .022: d.line([q(X - 20, ey + 4), q(X, ey - 6), q(X + 20, ey + 4)], fill=INK, width=w(9), joint='curve')
        else: el((X, ey), 12, max(2.5, 16 * gozac), fill=INK)
        d.line([q(X - k * 27, ey - 42 - 14 * kas), q(X + k * 29, ey - 42 + 14 * kas)], fill=INK, width=w(11))
    mx, my = bak[0] * 20, -112 + bak[1] * 8
    if agiz > 1.5: el((mx, my + 4), 27, 8 + 14 * (agiz - 1), fill=(120, 40, 40), outline=INK, width=w(8))
    else: d.line([q(mx + 38 * v / 6, my + agiz * 14 * (1 - (v / 6) ** 2) - 2) for v in range(-6, 7)], fill=INK, width=w(9), joint='curve')
