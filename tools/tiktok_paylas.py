#!/usr/bin/env python3
"""Instagram kuyruğundaki sıradaki videoyu resmî TikTok Content Posting API ile paylaşır.

Yalnız standart kütüphane + runner'daki openssl. Instagram akışına dokunmaz: aynı
instagram/kuyruk/ videosunu ve .txt açıklamasını kullanır, dosya taşımaz. Paylaşılanlar
tiktok/paylasildi.txt'ye yazılır, aynı video ikinci kez gönderilmez.

Ortam (GitHub Secrets): TT_CLIENT_KEY, TT_CLIENT_SECRET.
Yenileme anahtarı tiktok/token.enc içinde, TT_CLIENT_SECRET ile şifreli durur ve her
çalışmada yenilenir (TikTok erişim anahtarı 24 saat, yenileme anahtarı 365 gün).
  TT_KOD=<kod>   ilk bağlantı: tarayıcıdan gelen kodu anahtara çevirir
  TT_KONTROL=1   hesabı gösterir, paylaşmaz
  TT_HERKESE=1   herkese açık paylaşır (yalnız TikTok uygulamayı onayladıktan sonra)
"""
import json, os, subprocess, sys, time, urllib.parse, urllib.request
from pathlib import Path

API = "https://open.tiktokapis.com/v2"
YONLENDIR = "https://github.com/podsenses/yumurta-stili"  # TikTok uygulamasındaki Redirect URI ile aynı
KOK = Path(__file__).resolve().parent.parent
KUYRUK, TOKEN, LOG = KOK / "instagram" / "kuyruk", KOK / "tiktok" / "token.enc", KOK / "tiktok" / "paylasildi.txt"


def istek(url, veri=None, json_veri=None, token=None, govde=None, basliklar=None, yontem="POST"):
    b = dict(basliklar or {})
    if veri is not None:
        govde = urllib.parse.urlencode(veri).encode()
        b["Content-Type"] = "application/x-www-form-urlencoded"
    if json_veri is not None:
        govde = json.dumps(json_veri).encode()
        b["Content-Type"] = "application/json; charset=UTF-8"
    if token:
        b["Authorization"] = f"Bearer {token}"
    r = urllib.request.Request(url, data=govde, headers=b, method=yontem)
    try:
        with urllib.request.urlopen(r, timeout=300) as y:
            ham = y.read()
            return json.loads(ham) if ham else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"TikTok API hatası {e.code}: {e.read().decode()[:500]}")


def sifrele(metin, _):
    return subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-salt", "-a", "-A", "-pass", "env:TT_CLIENT_SECRET"],
                          input=metin.encode(), capture_output=True, check=True).stdout


def coz(_):
    return subprocess.run(["openssl", "enc", "-d", "-aes-256-cbc", "-pbkdf2", "-a", "-A", "-pass", "env:TT_CLIENT_SECRET"],
                          input=TOKEN.read_bytes(), capture_output=True, check=True).stdout.decode().strip()


def anahtar_al():
    key, sec = os.environ["TT_CLIENT_KEY"].strip(), os.environ["TT_CLIENT_SECRET"].strip()
    alan = {"client_key": key, "client_secret": sec}
    if os.environ.get("TT_KOD"):
        alan.update(grant_type="authorization_code", redirect_uri=YONLENDIR,
                    code=urllib.parse.unquote(os.environ["TT_KOD"].strip()))
    elif TOKEN.exists():
        alan.update(grant_type="refresh_token", refresh_token=coz(sec))
    else:
        sys.exit("TikTok bağlı değil: önce 'TikTok bağlan' işini kodla çalıştır")
    d = istek(f"{API}/oauth/token/", alan)
    if "access_token" not in d:
        sys.exit(f"Anahtar alınamadı: {d.get('error')} {d.get('error_description')}")
    TOKEN.parent.mkdir(exist_ok=True)
    TOKEN.write_bytes(sifrele(d["refresh_token"], sec))  # yenisini sakla (dönebilir)
    print("İzinler:", d.get("scope"), "| yenileme anahtarı gün:", int(d.get("refresh_expires_in", 0)) // 86400)
    return d["access_token"]


def main():
    if os.environ.get("TT_LINK") == "1":  # onay bağlantısı (client key gizli değildir, adreste görünür)
        q = urllib.parse.urlencode({"client_key": os.environ["TT_CLIENT_KEY"].strip(), "response_type": "code",
                                    "scope": "user.info.basic,video.upload,video.publish", "redirect_uri": YONLENDIR, "state": "kafka"})
        (KOK / "tiktok").mkdir(exist_ok=True)
        (KOK / "tiktok" / "baglan_linki.txt").write_text(f"https://www.tiktok.com/v2/auth/authorize/?{q}\n")
        print("Bağlantı tiktok/baglan_linki.txt"); return
    biten = LOG.read_text().split() if LOG.exists() else []
    videolar = sorted(KUYRUK.glob("*.mp4"))[:1]  # yalnız sıradaki: günde bir video, üç platformda aynı
    if not any(os.environ.get(k) for k in ("TT_KOD", "TT_DOSYA")) and os.environ.get("TT_KONTROL") != "1":
        # anahtar her kullanımda döner; gönderecek bir şey yoksa hiç dokunma
        if not videolar:
            sys.exit("TikTok: kuyrukta yeni video yok")
        if videolar[0].name in biten:
            print("TikTok'a zaten gönderilmiş:", videolar[0].name); return
    token = anahtar_al()
    bilgi = istek(f"{API}/post/publish/creator_info/query/", json_veri={}, token=token).get("data", {})
    print("Hesap:", bilgi.get("creator_username"), "| gizlilik seçenekleri:", bilgi.get("privacy_level_options"))
    if os.environ.get("TT_KOD") or os.environ.get("TT_KONTROL") == "1":
        print("Kontrol tamam, paylaşım yapılmadı"); return
    if os.environ.get("TT_DOSYA"):  # elle test: belirli dosya
        videolar = [KOK / os.environ["TT_DOSYA"].strip()]
    video = videolar[0]
    txt = video.with_suffix(".txt")
    if not txt.exists():
        sys.exit(f"PAKET EKSİK: {txt.name} yok, TikTok'a paylaşılmadı")
    gizlilik = "PUBLIC_TO_EVERYONE" if os.environ.get("TT_HERKESE") == "1" else "SELF_ONLY"
    boy = video.stat().st_size
    parca = boy if boy <= 64 * 2**20 else 10 * 2**20
    adet = max(1, boy // parca)
    kaynak = {"source": "FILE_UPLOAD", "video_size": boy, "chunk_size": parca, "total_chunk_count": adet}
    dogrudan = os.environ.get("TT_MOD") == "dogrudan"  # varsayılan: taslak (TikTok gelen kutusu, onaysız çalışır)
    if dogrudan:
        d = istek(f"{API}/post/publish/video/init/", token=token, json_veri={
            "post_info": {"title": txt.read_text(encoding="utf-8").strip()[:2200], "privacy_level": gizlilik,
                          "disable_duet": False, "disable_comment": False, "disable_stitch": False,
                          "video_cover_timestamp_ms": 0},  # ilk kare kapak kuralı
            "source_info": kaynak})["data"]
    else:
        d = istek(f"{API}/post/publish/inbox/video/init/", token=token, json_veri={"source_info": kaynak})["data"]
        metin = txt.read_text(encoding="utf-8").strip()
        print("AÇIKLAMA (TikTok'ta yapıştır):\n" + metin)
        (KOK / "tiktok" / "bugun.txt").write_text(metin + "\n", encoding="utf-8")  # telefondan sabit adres
    with video.open("rb") as f:
        for i in range(adet):
            bas = i * parca
            son = boy - 1 if i == adet - 1 else bas + parca - 1
            f.seek(bas)
            istek(d["upload_url"], govde=f.read(son - bas + 1), yontem="PUT", basliklar={
                "Content-Type": "video/mp4", "Content-Range": f"bytes {bas}-{son}/{boy}"})
    for _ in range(60):
        s = istek(f"{API}/post/publish/status/fetch/", json_veri={"publish_id": d["publish_id"]}, token=token)["data"]
        if s.get("status") in ("PUBLISH_COMPLETE", "SEND_TO_USER_INBOX"):
            break
        if s.get("status") == "FAILED":
            sys.exit(f"TikTok paylaşamadı: {s.get('fail_reason')}")
        time.sleep(10)
    else:
        sys.exit("Zaman aşımı: TikTok işlemeyi bitirmedi")
    LOG.write_text("\n".join(biten + [video.name]) + "\n")
    print("TikTok'a", "paylaşıldı" if dogrudan else "taslak gönderildi", video.name, d["publish_id"])
    if os.environ.get("GITHUB_STEP_SUMMARY") and not dogrudan:
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(f"### TikTok taslağı: {video.name}\nAçıklama:\n\n```\n{txt.read_text(encoding='utf-8').strip()}\n```\n")


if __name__ == "__main__":
    main()
