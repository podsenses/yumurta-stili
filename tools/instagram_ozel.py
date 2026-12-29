#!/usr/bin/env python3
"""Seri dışı özel videoyu @kafka_cayevi_sakinleri hesabına Reels olarak paylaşır. Günlük kuyruğa dokunmaz.

Girdi: youtube/ozel/{ig.mp4, ig-hafif.mp4, ig-aciklama.txt, ig-kapak.jpg}. Sonuç: youtube/ozel/ig-sonuc.txt
IG_KONTROL=1: yalnız hesabı ve paylaşım iznini doğrular (ig-kontrol-sonuc.txt), paylaşmaz.
"""
import os
import sys
import time
from pathlib import Path

import instagram_paylas as ip

API = "https://graph.facebook.com/v21.0"
HESAP, HESAP_ID = "kafka_cayevi_sakinleri", "17841480845576778"
OZEL = Path(__file__).resolve().parent.parent / "youtube" / "ozel"
KONTROL = os.environ.get("IG_KONTROL") == "1"
SONUC = OZEL / ("ig-kontrol-sonuc.txt" if KONTROL else "ig-sonuc.txt")
HAM = f"https://raw.githubusercontent.com/podsenses/yumurta-stili/{os.environ.get('GITHUB_SHA', '')}/youtube/ozel/"


def kaydet(satir):
    print(satir)
    with SONUC.open("a", encoding="utf-8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M UTC ", time.gmtime()) + satir + "\n")


def kap_ac(token, ad, metin):
    """Reels kabını açar ve Instagram işleyene kadar bekler; kap yayımlanmaz."""
    kap = ip.istek(f"{API}/{HESAP_ID}/media", {"media_type": "REELS", "video_url": HAM + ad, "cover_url": HAM + "ig-kapak.jpg",
                                               "share_to_feed": "true", "caption": metin, "access_token": token})["id"]
    for _ in range(80):
        d = ip.istek(f"{API}/{kap}?fields=status_code,status&access_token={token}")
        if d.get("status_code") == "FINISHED":
            return kap
        if d.get("status_code") == "ERROR":
            sys.exit(f"Instagram videoyu işleyemedi: {d.get('status')}")
        time.sleep(8)
    sys.exit("Zaman aşımı: video işlenmedi")


def main():
    if not KONTROL and SONUC.exists():
        sys.exit("ig-sonuc.txt var: daha önce deneme yapılmış, ikinci kez paylaşılmadı")
    token = os.environ["IG_TOKEN"].strip()
    ad = ip.istek(f"{API}/{HESAP_ID}?fields=username&access_token={token}").get("username")
    if ad != HESAP:
        kaydet(f"YANLIŞ HESAP: {ad}, paylaşılmadı")
        sys.exit(1)
    izin = [x["permission"] for x in ip.istek(f"{API}/me/permissions?access_token={token}").get("data", [])
            if x.get("status") == "granted"]
    if KONTROL:
        kaydet(f"KONTROL tamam: hesap {ad}, paylaşım izni {'instagram_content_publish' in izin}, paylaşım yapılmadı")
        return
    metin = (OZEL / "ig-aciklama.txt").read_text(encoding="utf-8").strip()
    kap = None
    for dosya in ("ig.mp4", "ig-hafif.mp4"):  # büyük dosya işlenemezse hafif kopya denenir; ikisi de henüz yayında değil
        try:
            kap = kap_ac(token, dosya, metin)
            break
        except SystemExit as e:
            kaydet(f"{dosya} işlenemedi: {e}".replace(token, "***"))
    if not kap:
        sys.exit(1)
    kaydet(f"HAZIR {dosya}, yayımlanıyor")
    medya = ip.istek(f"{API}/{HESAP_ID}/media_publish", {"creation_id": kap, "access_token": token})["id"]
    kaydet(f"PAYLASILDI {medya}")
    kaydet("BAGLANTI " + str(ip.istek(f"{API}/{medya}?fields=permalink&access_token={token}").get("permalink")))


if __name__ == "__main__":
    main()
