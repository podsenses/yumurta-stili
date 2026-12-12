#!/usr/bin/env python3
"""Kuyruktaki sıradaki videoyu resmî Instagram Graph API ile Reels olarak paylaşır.

Yalnız standart kütüphane. Ortam değişkenleri:
  IG_TOKEN    uzun ömürlü erişim anahtarı (GitHub Secrets)
  IG_USER_ID  (isteğe bağlı) hesap id; yoksa token'dan /me ile bulunur
  IG_DENEME=1 hiçbir şey göndermeden yalnız sıradaki videoyu yazar

Kuyruk: instagram/kuyruk/<sira>_<ad>.mp4 (+ aynı adlı .txt açıklama, yoksa
instagram/aciklama_sablon.txt). Paylaşılan dosyalar instagram/paylasildi/ altına taşınır.
Kapak: thumb_offset=0 -> ilk kare (ilk saniye kapak kuralı).
"""
import json, os, shutil, sys, time, urllib.parse, urllib.request
from pathlib import Path

# Instagram Login yolu (Facebook sayfası gerekmez); Facebook Login için IG_API ile değiştirilebilir
API = os.environ.get("IG_API", "https://graph.instagram.com/v21.0")
KOK = Path(__file__).resolve().parent.parent / "instagram"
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


def paylas(video, token, kullanici):
    # 1) yüklenebilir Reels kabı aç
    kap = istek(f"{API}/{kullanici}/media", {
        "media_type": "REELS", "upload_type": "resumable", "share_to_feed": "true",
        "caption": aciklama(video), "thumb_offset": "0", "access_token": token})
    # 2) dosyayı doğrudan yükle (herkese açık adres gerekmez)
    veri = video.read_bytes()
    istek(kap["uri"], govde=veri, basliklar={
        "Authorization": f"OAuth {token}", "offset": "0", "file_size": str(len(veri))})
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
    if os.environ.get("IG_DENEME") == "1" and video:
        print("Açıklama:", aciklama(video)[:200]); return
    global API
    token = os.environ["IG_TOKEN"].strip()
    if token.startswith("EAA") and "IG_API" not in os.environ:  # Facebook login token'ı
        API = "https://graph.facebook.com/v21.0"
        if not os.environ.get("IG_USER_ID"):
            sys.exit("Facebook login token'ı için IG_USER_ID sırrı gerekli")
    if os.environ.get("IG_KONTROL") == "1":  # yalnız token'ı dene, paylaşım yok
        tur = "Facebook (EAA)" if token.startswith("EAA") else "Instagram (IG)"
        alan = "name" if token.startswith("EAA") else "user_id,username"
        print("Token türü:", tur, "| hesap:", istek(f"{API}/me?fields={alan}&access_token={token}"))
        return
    kullanici = os.environ.get("IG_USER_ID") or istek(f"{API}/me?fields=user_id&access_token={token}")["user_id"]
    medya = paylas(video, token, kullanici)
    print("Paylaşıldı, medya id:", medya)
    BITEN.mkdir(exist_ok=True)
    for f in (video, video.with_suffix(".txt")):
        if f.exists():
            shutil.move(str(f), BITEN / f.name)


if __name__ == "__main__":
    main()
