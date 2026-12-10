#!/usr/bin/env python3
"""Render sonrası kalite kontrolü (yalnız ffmpeg + numpy).

Kullanım:
    python3 tools/kalite.py video.mp4 [--rapor kalite_v1.md] [--hedef-lufs -14]
                                      [--yoksay 0-21.5,80-82]
  --yoksay: titreme kontrolünde atlanacak saniye aralıkları (ör. onaylı ortak
            açılış; kulis "canlı kamera" ışık dalgalanması kasıtlıdır).

Kontroller:
  1. Ses-görüntü senkronu : iz süreleri ve başlangıç farkı (> 40 ms uyarı)
  2. Titreme / kıpırtı     : aynı bölgede tekrarlayan A-B-A kalıbı (kare bir
                             öncekine geri döner) ve "kaynayan çizgi" (çizgilerin
                             çoğu aynı anda dur-değiş-dur, saniyede birkaç kez).
                             Sert kesme çevresi (kasıtlı efektler) sayılmaz.
                             Hızlı hareket ve kare kare (2'li/3'lü) yerel animasyon
                             yanlış alarm vermesin diye bölgesel tekrar aranır.
     Durgun bölüm          : 4 sn'den uzun hiç kıpırdamayan bölüm (slayt gibi)
  3. Ses düzeyi            : entegre yükseklik (LUFS) ve gerçek tepe (dBTP)
  4. Boş kare              : ilk kare boşsa uyarı (kapak kuralı); 0,5 sn'den
                             uzun siyah/beyaz bölümler bilgi olarak listelenir
Çıkış kodu: 0 = hepsi geçti, 1 = en az bir uyarı.
"""
import argparse, json, re, subprocess, sys
import numpy as np

W, H = 216, 384          # analiz çözünürlüğü (1080x1920'nin 1/5'i)
BLOK = 24                 # yerel değişim için blok boyu (piksel)
SENKRON_MS = 40
TITREME_ESIK = 1.5        # kare farkı (0-255 ortalama mutlak)
DONUS_ORAN = 0.35         # d(i-1,i+1) < oran * min(d(i-1,i), d(i,i+1)) => A-B-A
KESME_ESIK = 12.0         # bu farkın üstü sert kesme sayılır (bilgi)
KAYNAMA_DEG = 0.8         # blokta "değişti" eşiği
KAYNAMA_DUR = 0.15        # blokta "durdu" eşiği
KAYNAMA_ORAN = 0.4        # kesik karede çizgili blokların en az bu oranı değişmeli
KAYNAMA_SAY = 5           # 1 sn'de en az bu kadar kesik değişim => kaynayan çizgi
ABA_TEKRAR = 3            # aynı blokta 1 sn içinde en az bu kadar A-B-A => titreme
BOS_SN = 0.5
DURGUN_SN = 4.0           # bu kadar saniye hiç kıpırtı yoksa "slayt gibi" uyarısı
DURGUN_ESIK = 0.05        # en çok değişen blokta bile fark bunun altındaysa kare durgun


def probe(yol):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "stream=codec_type,start_time,duration,r_frame_rate",
                          "-of", "json", yol], capture_output=True, text=True, check=True)
    izler = {}
    for s in json.loads(out.stdout)["streams"]:
        izler.setdefault(s["codec_type"], s)
    return izler


def kareler(yol):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", yol, "-vf",
                        f"scale={W}:{H}:flags=area,format=gray", "-f", "rawvideo", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.uint8).reshape(-1, H, W).astype(np.float32)


def ses_duzeyi(yol):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-i", yol, "-vn", "-af",
                        "loudnorm=print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p.stderr, re.S)
    if not m:
        return None
    d = json.loads(m.group(0))
    return float(d["input_i"]), float(d["input_tp"])


def araliklar(maske, fps, en_az_sn):
    """True olan ardışık bölümleri (bas_sn, bit_sn) olarak döndürür."""
    out, bas = [], None
    for i, v in enumerate(list(maske) + [False]):
        if v and bas is None:
            bas = i
        elif not v and bas is not None:
            if (i - bas) / fps >= en_az_sn:
                out.append((bas / fps, i / fps))
            bas = None
    return out


def sn(t):
    return f"{int(t // 60)}:{t % 60:05.2f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--rapor")
    ap.add_argument("--hedef-lufs", type=float, default=-14.0)
    ap.add_argument("--plan", help="tools/cekim_listesi.py çıktısı cekim.json: planlı kesmeler videoda var mı")
    ap.add_argument("--yoksay", default="", help="ör. 0-21.5,80-82 (saniye)")
    a = ap.parse_args()

    satir, uyari = [f"# Kalite raporu: `{a.video.rsplit('/', 1)[-1]}`", ""], 0

    def ekle(ad, ok, metin):
        nonlocal uyari
        uyari += 0 if ok else 1
        satir.append(f"- **{ad}:** {'geçti' if ok else 'UYARI'}. {metin}")

    iz = probe(a.video)
    v, s = iz.get("video"), iz.get("audio")
    num, den = map(int, v["r_frame_rate"].split("/"))
    fps = num / den

    # 1. Senkron
    if s is None:
        ekle("Ses-görüntü senkronu", True, "Ses izi yok (sessiz video).")
    else:
        bas = abs(float(v.get("start_time", 0)) - float(s.get("start_time", 0))) * 1000
        sure = abs(float(v["duration"]) - float(s["duration"])) * 1000
        ok = bas <= SENKRON_MS and sure <= SENKRON_MS + 1000 / fps
        ekle("Ses-görüntü senkronu", ok,
             f"Başlangıç farkı {bas:.0f} ms, süre farkı {sure:.0f} ms "
             f"(görüntü {float(v['duration']):.2f} sn, ses {float(s['duration']):.2f} sn).")

    # 2. Titreme
    k = kareler(a.video)
    n, by, bx = len(k), H // BLOK, W // BLOK
    bl = k[:, :by * BLOK, :bx * BLOK].reshape(n, by, BLOK, bx, BLOK)
    d1 = np.abs(np.diff(bl, axis=0)).mean(axis=(2, 4))           # (n-1, by, bx) blok farkı d(i,i+1)
    d2 = np.abs(bl[2:] - bl[:-2]).mean(axis=(2, 4))              # d(i-1,i+1)
    genel = d1.mean(axis=(1, 2))
    # sert kesme: büyük fark ya da (karanlık sahnede) komşu karelerin 6 katından büyük ani fark
    komsu = np.array([np.r_[genel[max(0, i - 12):max(0, i - 1)], genel[i + 2:i + 13], 0].max()
                      for i in range(len(genel))])       # ±0,5 sn'deki en büyük diğer fark
    kesmeler = np.where((genel > KESME_ESIK) | ((genel > 2.5) & (genel > 6 * komsu)))[0] + 1
    kesme_yakin = np.zeros(n, bool)                              # kesmenin ±3 karesi + yoksay
    for ar in filter(None, a.yoksay.split(",")):
        b0, b1 = map(float, ar.split("-"))
        kesme_yakin[int(b0 * fps):int(b1 * fps) + 1] = True
    for i in kesmeler:
        kesme_yakin[max(0, i - 3):i + 4] = True
    pencere = int(round(fps))
    def kayan(m):                                                # 1 sn'lik kayan toplam (ilk eksen)
        return np.apply_along_axis(lambda v: np.convolve(v, np.ones(pencere), "same"), 0, m.astype(float))
    # A-B-A: kare i bir öncekinden ayrılıp i+1'de geri döner; aynı blokta tekrar ederse titreme
    mn = np.minimum(d1[:-1], d1[1:])
    aba = (mn > TITREME_ESIK) & (d2 < DONUS_ORAN * mn) & ~kesme_yakin[1:-1, None, None]
    titreme = np.where((kayan(aba) >= ABA_TEKRAR).any(axis=(1, 2)) & aba.any(axis=(1, 2)))[0] + 1
    # kaynama: çizgili blokların çoğu aynı karede değişip komşu geçişlerde durur
    cizgili = bl[1:-1].std(axis=(2, 4)) > 6
    kesik = (d1[1:] > KAYNAMA_DEG) & (d1[:-1] < KAYNAMA_DUR)
    kesik = kesik[:-1] & (d1[2:] < KAYNAMA_DUR) & cizgili[:-1]
    oran = kesik.sum(axis=(1, 2)) / np.maximum(cizgili[:-1].sum(axis=(1, 2)), 1)
    yaygin = (oran >= KAYNAMA_ORAN) & ~kesme_yakin[1:-2]
    kaynama = araliklar(kayan(yaygin) >= KAYNAMA_SAY, fps, 1.0)
    parlak = k.mean(axis=(1, 2))
    durgun = araliklar(np.r_[d1.max(axis=(1, 2)) < DURGUN_ESIK, False], fps, DURGUN_SN)
    m = np.zeros(n, bool); m[titreme] = True
    ab = araliklar(np.convolve(m, np.ones(pencere // 2), "same") > 0, fps, 0)
    zamanlar = list(titreme)
    metin = f"{len(titreme)} A-B-A karesi"
    if ab:
        metin += " (" + ", ".join(f"{sn(b)}–{sn(e)}" for b, e in ab[:8]) + (" ..." if len(ab) > 8 else "") + ")"
    metin += f"; kaynayan çizgi {len(kaynama)} bölüm"
    if kaynama:
        metin += " (" + ", ".join(f"{sn(b)}–{sn(e)}" for b, e in kaynama[:8]) + ")"
    if a.yoksay:
        metin += f"; atlanan aralık: {a.yoksay} sn"
    ekle("Titreme / kıpırtı", not zamanlar and not kaynama, metin + ".")
    ekle("Durgun bölüm", not durgun,
         (f"{DURGUN_SN:g} sn'den uzun hiç kıpırdamayan bölüm: " + ", ".join(f"{sn(b)}–{sn(e)}" for b, e in durgun))
         if durgun else f"{DURGUN_SN:g} sn'den uzun donuk bölüm yok.")
    km = np.zeros(n, bool); km[kesmeler] = True
    ka = araliklar(np.convolve(km, np.ones(3), "same") > 0, fps, 0)
    satir.append(f"- Bilgi: {len(ka)} sert kesme / kesme efekti: "
                 + (", ".join(sn(b) for b, e in ka[:20]) + (" ..." if len(ka) > 20 else "") if ka else "yok") + ".")

    # 2b. Plan ↔ video: planlı her kesme ±0,25 sn içinde videoda bulunmalı
    if a.plan:
        P = json.load(open(a.plan, encoding="utf-8"))
        bulunan = [b for b, e in ka]
        eksik = [c for c in P["cekimler"] if c["giris"] == "kesme" and c["bas"] > 0
                 and not any(abs(c["bas"] - b) <= .25 for b in bulunan)]
        plansiz = [b for b in bulunan if not any(abs(c["bas"] - b) <= .25 for c in P["cekimler"])]
        sure = abs(P["sure"] - float(v["duration"])) if P.get("sure") else 0
        ekle("Plan ↔ video", not eksik and sure <= .1,
             f"{sum(c['giris'] == 'kesme' for c in P['cekimler'])} planlı kesme; "
             + (f"bulunamayan: " + ", ".join(f"#{c['no']} {c['ad']} ({sn(c['bas'])}"
                                             + "".join(f", en yakın kesme {sn(b)}" for b in bulunan if abs(b - c['bas']) <= 1)
                                             + ")" for c in eksik) if eksik else "hepsi yerinde")
             + (f"; plan süresi {P['sure']:.2f} sn, video {float(v['duration']):.2f} sn." if P.get("sure") else ".")
             + (f" Plansız kesme: {', '.join(sn(b) for b in plansiz)}." if plansiz else ""))

    # 3. Ses düzeyi
    if s is not None:
        r = ses_duzeyi(a.video)
        if r is None:
            ekle("Ses düzeyi", False, "Ölçülemedi.")
        else:
            lufs, tp = r
            if lufs < -60:
                ekle("Ses düzeyi", True, f"Ses izi sessiz ({lufs:.1f} LUFS).")
            else:
                ok = abs(lufs - a.hedef_lufs) <= 1.5 and tp <= -0.5
                ekle("Ses düzeyi", ok, f"{lufs:.1f} LUFS (hedef {a.hedef_lufs:.0f} ±1,5), "
                                       f"tepe {tp:.1f} dBTP (sınır -0,5).")

    # 4. Boş kare
    ilk = parlak[0]
    ekle("İlk kare (kapak)", 8 <= ilk <= 247,
         "İlk kare boş (siyah/beyaz)." if not 8 <= ilk <= 247 else "İlk karede görüntü var.")
    metin = []
    for ad, ar in (("siyah", araliklar(parlak < 8, fps, BOS_SN)), ("beyaz", araliklar(parlak > 247, fps, BOS_SN))):
        metin += [f"{ad} {sn(b)}–{sn(e)}" for b, e in ar]
    satir.append("- Bilgi: boş bölümler: " + (", ".join(metin) if metin else "yok") + ".")

    satir += ["", f"Kare sayısı {len(k)}, {fps:g} fps. Uyarı: {uyari}."]
    rapor = "\n".join(satir) + "\n"
    print(rapor)
    if a.rapor:
        open(a.rapor, "w", encoding="utf-8").write(rapor)
    sys.exit(1 if uyari else 0)


if __name__ == "__main__":
    main()
