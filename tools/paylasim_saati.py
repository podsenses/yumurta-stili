#!/usr/bin/env python3
"""Günlük paylaşımın saat bekçisi: hedef 20:00, en geç 20:30 (İstanbul), günde en fazla bir paylaşım.

GitHub zamanlanmış işleri saatlerce geç başlatabiliyor (ölçülen: 2 sa 48 dk - 19,5 sa)
ve saatlik işlerin çoğunu hiç başlatmıyor (23 Aralık 2026: 20 işten 3'ü, 6-8 saat arayla;
28 Aralık: 09:24'ten sonra 10 saat hiç iş başlamadı).
Bu yüzden iş her saat kurulur. 06:00-20:00 arasında başlayabilen iş 20:00'yi bekler ve
paylaşır; diğerleri hiçbir şey yapmadan biter.

  bekle    zamanlanmış iş paylaşmalı mı? Gerekirse 20:00'ye kadar bekler (karar=paylas|atla|devam)
           devam: 20:00'ye yetmeden süre doldu, sıradaki nöbet işi beklemeyi sürdürür
  isaretle paylaşımdan hemen önce günü instagram/son_gun.txt'ye yazar (devam=1|0).
           Kayıt paylaşımdan ÖNCE main'e itilir: yarıda kalan iş ikinci kez paylaşamaz.

Elle başlatma (workflow_dispatch) saate ve kayda bakmaz, ama günü işaretler.

Başka hesap için ortam değişkenleri (yoksa kafkacayevi ayarları geçerli):
  PAYLASIM_KOK=matruska  PAYLASIM_IS=matruska.yml  PAYLASIM_HEDEF=20:30  PAYLASIM_SON=21:00
"""
import json, os, subprocess, sys, time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

BOLGE = ZoneInfo("Europe/Istanbul")


def saat_oku(ad, yoksa):
    return tuple(int(x) for x in os.environ.get(ad, yoksa).split(":"))


KAYIT = Path(__file__).resolve().parent.parent / os.environ.get("PAYLASIM_KOK", "instagram") / "son_gun.txt"
IS = os.environ.get("PAYLASIM_IS", "instagram.yml")
NOBET = (6, 0)     # bundan önce başlayan iş beklemez; üç nöbet işi art arda hedefe yetişir (en çok 17 saat)
NOBET_SURESI = 340 * 60  # tek nöbet işinin en uzun beklemesi (GitHub bir işi en çok 6 saat çalıştırır)
HEDEF = saat_oku("PAYLASIM_HEDEF", "20:00")
SON = saat_oku("PAYLASIM_SON", "20:25")     # bundan sonra başlatılmaz; yükleme birkaç dakika sürer, 20:30 aşılmasın
NOBETCI = 2        # aynı anda bekleyen en çok iş: biri düşerse diğeri paylaşır


def paylasim_gunu(an):
    """Gece 06:00'dan önceki elle paylaşım bir önceki güne sayılır."""
    return (an - timedelta(hours=6)).date().isoformat()


def karar(an, son_gun, bekleyen=0):
    """(sonuç, neden); sonuç: paylas | bekle | atla"""
    saat = (an.hour, an.minute)
    if son_gun == paylasim_gunu(an):
        return "atla", "bugünün paylaşımı zaten yapıldı"
    if saat < NOBET:
        return "atla", "nöbet saati değil"
    if saat >= SON:
        return "atla", f"son başlama saati {SON[0]:02}:{SON[1]:02} geçti, video kuyrukta kalıyor"
    if saat >= HEDEF:
        return "paylas", "saat geldi"
    if bekleyen >= NOBETCI:
        return "atla", f"{bekleyen} iş zaten paylaşım saatini bekliyor"
    return "bekle", f"{HEDEF[0]:02}:{HEDEF[1]:02} bekleniyor"


def simdi():
    return datetime.now(BOLGE)


def son_gun():
    return KAYIT.read_text().strip() if KAYIT.exists() else ""


def cikti(ad, deger):
    print(f"{ad}={deger}")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"{ad}={deger}\n")


def bekleyen_isler():
    """Bizden önce başlamış, hâlâ süren zamanlanmış işler. Sorgu olmazsa 0 (beklemek daha güvenli)."""
    try:
        d = json.loads(subprocess.run(
            ["gh", "api", f"repos/{os.environ['GITHUB_REPOSITORY']}/actions/workflows/{IS}/runs"
                          "?event=schedule&status=in_progress&per_page=50"],
            capture_output=True, check=True, timeout=60).stdout)
        return sum(r["id"] < int(os.environ["GITHUB_RUN_ID"]) for r in d["workflow_runs"])
    except Exception as e:
        print("Bekleyen işler okunamadı:", e)
        return 0


def bekle():
    an = simdi()
    sonuc, neden = karar(an, son_gun(), bekleyen_isler())
    print(f"{an:%d.%m %H:%M} {sonuc}: {neden}", flush=True)
    if sonuc == "bekle":
        hedef = an.replace(hour=HEDEF[0], minute=HEDEF[1], second=0, microsecond=0)
        bitis = min(hedef, an + timedelta(seconds=NOBET_SURESI))
        while (kalan := (bitis - simdi()).total_seconds()) > 0:
            time.sleep(min(kalan, 300))
        sonuc = "paylas" if bitis == hedef else "devam"
    cikti("karar", sonuc)


def isaretle(zorla):
    an = simdi()
    sonuc, neden = karar(an, son_gun())
    if not zorla and sonuc != "paylas":
        print(f"{an:%d.%m %H:%M} paylaşılmadı: {neden}")
        cikti("devam", "0")
        return
    KAYIT.write_text(paylasim_gunu(an) + "\n")
    cikti("devam", "1")


if __name__ == "__main__":
    if sys.argv[1:] == ["bekle"]:
        bekle()
    elif sys.argv[1:] == ["isaretle"]:
        isaretle(os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch")
    else:
        sys.exit(__doc__)
