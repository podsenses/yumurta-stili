#!/usr/bin/env python3
"""Kuyruktaki sıradaki videoyu resmî Instagram Graph API ile Reels olarak paylaşır.

Yalnız standart kütüphane. Ortam değişkenleri:
  IG_TOKEN    uzun ömürlü erişim anahtarı (GitHub Secrets)
  IG_USER_ID  (isteğe bağlı) hesap id; yoksa token'dan /me ile bulunur
  IG_HESAP    (isteğe bağlı) beklenen kullanıcı adı; token başka hesaba aitse paylaşmadan durur
  PAYLASIM_KOK (isteğe bağlı) kuyruğun ana klasörü, yoksa instagram
  IG_DENEME=1 hiçbir şey göndermeden yalnız sıradaki videoyu yazar

Kuyruk: instagram/kuyruk/<sira>_<ad>.mp4 (+ aynı adlı .txt açıklama, yoksa
instagram/aciklama_sablon.txt). Paylaşılan dosyalar instagram/paylasildi/ altına taşınır.
Kapak: thumb_offset=0 -> ilk kare (ilk saniye kapak kuralı).
"""
import json, os, shutil, sys, time, urllib.parse, urllib.request
from pathlib import Path

# Instagram Login yolu (Facebook sayfası gerekmez); Facebook Login için IG_API ile değiştirilebilir
API = os.environ.get("IG_API", "https://graph.instagram.com/v21.0")
KLASOR = os.environ.get("PAYLASIM_KOK", "instagram")
KOK = Path(__file__).resolve().parent.parent / KLASOR
KUYRUK, BITEN = KOK / "kuyruk", KOK / "paylasildi"


def istek(url, veri=None, basliklar=None, govde=None):
    if veri is not None:
        govde = urllib.parse.urlencode(veri).encode()
    r = urllib.request.Request(url, data=govde, headers=basliklar or {},
                               method="POST" if govde is not None else "GET")
    try:
        with urllib.request.urlopen(r, timeout=300) as y:
            return json.loads(y.read())
    except urllib.error.HTTPError as e:
        sys.exit(f"API hatası {e.code}: {e.read().decode()[:500]}")


def siradaki():
    videolar = sorted(KUYRUK.glob("*.mp4"))
    return videolar[0] if videolar else None


def aciklama(video):
    txt = video.with_suffix(".txt")
    if not txt.exists():
        txt = KOK / "aciklama_sablon.txt"
    return txt.read_text(encoding="utf-8").strip() if txt.exists() else ""


RAW = f"https://raw.githubusercontent.com/podsenses/yumurta-stili/main/{KLASOR}/kuyruk/"


def paket_kontrol(video):
    """Paket eksikse paylaşmadan durur (açıklama + 3-5 hashtag + kapak)."""
    metin, eksik = aciklama(video), []
    if not video.with_suffix(".txt").exists():
        eksik.append(f"{video.stem}.txt açıklama dosyası yok")
    etiket = [k for k in metin.split() if k.startswith("#")]
    if not 3 <= len(etiket) <= 5:
        eksik.append(f"hashtag sayısı {len(etiket)} (3-5 olmalı)")
    if len(metin.splitlines()[0]) > 125 if metin else True:
        eksik.append("ilk satır boş ya da 125 karakterden uzun")
    if not video.with_suffix(".jpg").exists():
        eksik.append(f"{video.stem}.jpg kapak yok")
    if eksik:
        sys.exit("PAKET EKSİK, paylaşılmadı: " + "; ".join(eksik))


def paylas(video, token, kullanici):
    # 1) Reels kabı aç: video ve kapak repo'daki herkese açık raw adresten alınır
    alanlar = {"media_type": "REELS", "video_url": RAW + urllib.parse.quote(video.name), "share_to_feed": "true",
               "caption": aciklama(video), "access_token": token}
    kapak = video.with_suffix(".jpg")
    if kapak.exists():
        alanlar["cover_url"] = RAW + urllib.parse.quote(kapak.name)
    else:
        alanlar["thumb_offset"] = "0"
    kap = istek(f"{API}/{kullanici}/media", alanlar)
    # 2) Instagram videoyu video_url adresinden kendisi indirir (resumable yükleme 109 sn'lik Tel Anne'de ProcessingFailedError verdi)
    # 3) Instagram işlemeyi bitirene kadar bekle (en çok ~10 dk)
    for _ in range(60):
        d = istek(f"{API}/{kap['id']}?fields=status_code,status&access_token={token}")
        if d.get("status_code") == "FINISHED":
            break
        if d.get("status_code") == "ERROR":
            sys.exit(f"Instagram videoyu işleyemedi: {d}")
        time.sleep(10)
    else:
        sys.exit("Zaman aşımı: video işlenmedi")
    # 4) yayımla
    return istek(f"{API}/{kullanici}/media_publish",
                 {"creation_id": kap["id"], "access_token": token})["id"]


def main():
    video = siradaki()
    if not video and os.environ.get("IG_KONTROL") != "1":
        sys.exit("KUYRUK BOŞ: paylaşılacak video yok")  # iş kırmızı olur -> GitHub e-posta atar
    print("Sıradaki:", video.name if video else "-")
    if video:
        paket_kontrol(video)
    if os.environ.get("IG_DENEME") == "1" and video:
        print("Açıklama:", aciklama(video)[:200]); return
    global API
    token = os.environ["IG_TOKEN"].strip()
    kullanici = os.environ.get("IG_USER_ID")
    if token.startswith("EAA") and "IG_API" not in os.environ:  # Facebook/Unified login token'ı
        API = "https://graph.facebook.com/v21.0"
        if not kullanici:
            # token'a bağlı sayfalardan Instagram hesabını bul
            d = istek(f"{API}/me/accounts?fields=name,instagram_business_account{{id,username}}&access_token={token}")
            ig = [a["instagram_business_account"] for a in d.get("data", []) if a.get("instagram_business_account")]
            if os.environ.get("IG_KONTROL") == "1":
                print("Token türü: EAA | me:", istek(f"{API}/me?fields=id,name&access_token={token}"))
                izin = istek(f"{API}/me/permissions?access_token={token}").get("data", [])
                print("İzinler:", [i["permission"] for i in izin if i.get("status") == "granted"])
                print("Sayfalar:", [a.get("name") for a in d.get("data", [])], "| Instagram:", ig)
            beklenen = os.environ.get("IG_HESAP")
            if beklenen and not ig:  # Unified login: sayfa yok, hesap id'leri token'ın izin kapsamında yazar
                kapsam = istek(f"{API}/debug_token?input_token={token}&access_token={token}")["data"].get("granular_scopes", [])
                idler = {i for k in kapsam if k["scope"].startswith("instagram_") for i in k.get("target_ids", [])}
                ig = [istek(f"{API}/{i}?fields=id,username&access_token={token}") for i in sorted(idler)]
                print("Token kapsamındaki hesaplar:", ig)
            if beklenen:
                ig = [h for h in ig if h.get("username") == beklenen]
            if ig:
                kullanici = ig[0]["id"]
            else:  # Unified login: EAA token Instagram adresinde de çalışabilir
                API = "https://graph.instagram.com/v21.0"
                me = istek(f"{API}/me?fields=user_id,username&access_token={token}")
                print("Instagram adresi ile hesap:", me.get("username"))
                kullanici = me["user_id"]
    elif not kullanici:
        me = istek(f"{API}/me?fields=user_id,username&access_token={token}")
        if os.environ.get("IG_KONTROL") == "1":
            print("Token türü: IG | hesap:", me)
        kullanici = me["user_id"]
    beklenen = os.environ.get("IG_HESAP")
    if beklenen:
        hesap = istek(f"{API}/{kullanici}?fields=username&access_token={token}").get("username")
        if hesap != beklenen:
            sys.exit(f"YANLIŞ HESAP: token {hesap} hesabına ait, beklenen {beklenen}. Paylaşılmadı.")
    if os.environ.get("IG_KONTROL") == "1":
        print("Hesap:", istek(f"{API}/{kullanici}?fields=username&access_token={token}"))
        son = istek(f"{API}/{kullanici}/media?fields=id,caption,thumbnail_url,permalink,timestamp&limit=1&access_token={token}")
        print("Son gönderi:", json.dumps(son.get("data", [])[:1], ensure_ascii=False))
        print("Paylaşım hesabı id:", kullanici, "-> kontrol tamam, paylaşım yapılmadı"); return
    medya = paylas(video, token, kullanici)
    print("Paylaşıldı, medya id:", medya)
    BITEN.mkdir(exist_ok=True)
    for f in (video, video.with_suffix(".txt"), video.with_suffix(".jpg")):
        if f.exists():
            shutil.move(str(f), BITEN / f.name)


if __name__ == "__main__":
    main()
