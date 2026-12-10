#!/usr/bin/env python3
"""Hikâyenin dağınık zaman verisini TEK çekim listesinde toplar (salt okur, hiçbir şeyi değiştirmez).

Kaynaklar (hangisi varsa): acilis/acilis.json (defter + kulis), sahne.json (3B giriş, kamera
kesmeleri, hikâye sahneleri, metin parçaları, eylemler), audio/cues.json (ses olayları),
plan.json (rol, bölüm adı).

Kullanım:
    python3 tools/cekim_listesi.py stories/nokta            # stories/nokta/cekim.json + cekim.md
    python3 tools/kalite.py video.mp4 --plan stories/nokta/cekim.json   # plan ↔ video kesme kontrolü

cekim.json:
  {"bolum", "sure", "cekimler": [{"no", "ad", "bas", "bit", "giris": "kesme"|"gecis",
                                  "metin": [[sn, "..."]], "eylem": {"ad": [bas, bit]}}],
   "ses": [[sn, "olay"]]}
"giris": "kesme" olan çekimin başında videoda sert kesme beklenir (kalite.py bunu doğrular).
"""
import json, os, sys


def oku(yol):
    return json.load(open(yol, encoding="utf-8")) if os.path.exists(yol) else {}


def r(x):
    return round(float(x), 2)


def topla(d):
    plan, ac, sa, cu = (oku(os.path.join(d, p)) for p in
                        ("plan.json", "acilis/acilis.json", "sahne.json", "audio/cues.json"))
    C = []

    def ekle(ad, bas, bit, giris="kesme", **k):
        if bit is not None and bit > bas:
            C.append(dict(ad=ad, bas=r(bas), bit=r(bit), giris=giris, **{a: b for a, b in k.items() if b}))

    # 1. açılış: defter + kulis
    if ac:
        dal = (ac.get("dalis") or [None])[0]
        ekle("Defter (kapak, tarih, satır, karikatür)", 0, dal, giris="kesme",
             eylem={k: ac[k] for k in ("kapak", "tarih", "satir", "karikatur") if k in ac})
        ekle("Defter → dalış (beyaz parlama)", dal, (ac.get("dalis") or [0, 0])[1], giris="gecis")
        for p in ac.get("planlar", []):
            ekle(p.get("ad", "plan"), p["t"][0], p["t"][1], eylem=ac.get("kulis") if p.get("panel") == "kulis" else None)
    # 2. 3B giriş: KAM 2 / KAM 3 / KAM 4, odak geçişi
    if "G0" in sa:
        g0, k2, k3, g1, s0 = (sa.get(k) for k in ("G0", "K2", "K3", "G1", "S0"))
        if k2 and k3:
            ekle("KAM 2 · kulis yanı (3B)", g0, k2); ekle("KAM 3 · salon (3B)", k2, k3); ekle("KAM 4 · sahne (3B)", k3, g1)
        else:
            ekle("3B sahne", g0, g1)
        ekle("Odak geçişi (bulanık → net)", g1, s0, giris="gecis")
    # 3. hikâye sahneleri
    # hikâye sahneleri arası geçiş hikâyeye özel (karartma, çapraz geçiş); kesme sayılmaz
    T, par = sa.get("T", []), sa.get("parcalar", [])
    ey = sa.get("EY", {})
    for i in range(len(T) - 1):
        a, b = T[i], T[i + 1]
        ekle(f"Sahne {i + 1}", a, b, giris="gecis",
             metin=[[r(t), s.replace("*", "")] for t, s in (par[i] if i < len(par) else [])],
             eylem={k: v for k, v in ey.items() if a <= v[0] < b})
    if T and sa.get("DUR", T[-1]) > T[-1]:
        ekle("Son", T[-1], sa["DUR"], giris="gecis")
    for i, c in enumerate(C, 1):
        c["no"] = i
    ses = [[r(c.get("t", c.get("bas", 0))), c.get("ad", c.get("tur", "olay"))] for c in cu.get("cues", [])]
    return dict(bolum=plan.get("bolum") or os.path.basename(os.path.normpath(d)),
                sure=r(sa["DUR"]) if "DUR" in sa else None, cekimler=C, ses=ses)


def tablo(P):
    def sn(t): return f"{int(t // 60)}:{t % 60:05.2f}"
    L = [f"# Çekim listesi: {P['bolum']} ({sn(P['sure']) if P['sure'] else 'süre yok: sahne.json bulunamadı, yalnız açılış'})", "",
         "| # | Çekim | Başlangıç | Bitiş | Giriş | Metin / eylem |", "|---|---|---|---|---|---|"]
    for c in P["cekimler"]:
        m = " / ".join(s for _, s in c.get("metin", [])) or ", ".join(c.get("eylem", {}))
        L.append(f"| {c['no']} | {c['ad']} | {sn(c['bas'])} | {sn(c['bit'])} | {c['giris']} | {m} |")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    d = sys.argv[1]
    P = topla(d)
    json.dump(P, open(os.path.join(d, "cekim.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(os.path.join(d, "cekim.md"), "w", encoding="utf-8").write(tablo(P))
    print(tablo(P))
