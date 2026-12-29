#!/usr/bin/env python3
"""Seri dışı özel videoyu YouTube'a herkese açık yükler. Günlük kuyruğa ve paylaşım kaydına dokunmaz.

Girdi: youtube/ozel/{video.mp4, baslik.txt, aciklama.txt, kapak.jpg}. Sonuç: youtube/ozel/sonuc.txt
YT_KONTROL=1: yalnız kanalı doğrular, yüklemez (kontrol-sonuc.txt).
"""
import os
import sys
import urllib.error
import urllib.request

import youtube_paylas as yp

BOLUM = yp.YT / "ozel"
KANAL = "UCcsaM7-2eJS1YyRFX5kYgAg"  # Kafka Çayevi
KONTROL = os.environ.get("YT_KONTROL") == "1"
yp.SON = BOLUM / ("kontrol-sonuc.txt" if KONTROL else "sonuc.txt")


def kanal_dogrula(token):
    k = yp.istek("https://www.googleapis.com/youtube/v3/channels?part=id&mine=true", token=token, yontem="GET")
    if [x["id"] for x in k.get("items", [])] != [KANAL]:
        yp.kaydet("HATA: beklenen kanal bağlı değil, yüklenmedi")
        sys.exit(1)


def main():
    if KONTROL:
        kanal_dogrula(yp.anahtar_al())
        yp.kaydet("KONTROL tamam: doğru kanal bağlı, yükleme yapılmadı")
        return
    if yp.SON.exists():
        sys.exit("sonuc.txt var: bu bölüm için daha önce deneme yapılmış, ikinci kez yüklenmedi")
    video = BOLUM / "video.mp4"
    baslik = (BOLUM / "baslik.txt").read_text(encoding="utf-8").strip()
    aciklama = (BOLUM / "aciklama.txt").read_text(encoding="utf-8").strip()
    token = yp.anahtar_al()
    kanal_dogrula(token)
    ust = {"snippet": {"title": baslik, "description": aciklama, "tags": ["KafkaÇayevi", "animasyon", "mizah"],
                       "categoryId": "1", "defaultLanguage": "tr", "defaultAudioLanguage": "tr"},
           "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False}}
    y = yp.istek("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                 json_veri=ust, token=token, ham=True, basliklar={
                     "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(video.stat().st_size)})
    adres = y.headers["Location"]
    y.close()
    v = yp.istek(adres, govde=video.read_bytes(), yontem="PUT", token=token, basliklar={"Content-Type": "video/mp4"})
    yp.kaydet(f"YUKLENDI {v['id']} gizlilik={v.get('status', {}).get('privacyStatus')} baslik={v['snippet']['title']}")
    try:
        r = urllib.request.Request(f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={v['id']}",
                                   data=(BOLUM / "kapak.jpg").read_bytes(), method="POST",
                                   headers={"Authorization": f"Bearer {token}", "Content-Type": "image/jpeg"})
        urllib.request.urlopen(r, timeout=120).close()
        yp.kaydet("KAPAK tamam")
    except urllib.error.HTTPError as e:
        yp.kaydet(f"KAPAK olmadı {e.code}: {e.read().decode()[:200]}")


if __name__ == "__main__":
    main()
