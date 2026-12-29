#!/usr/bin/env python3
"""Instagram kuyruğundaki sıradaki videoyu resmî YouTube Data API v3 ile Shorts olarak yükler.

Yalnız standart kütüphane + runner'daki openssl. Instagram akışına dokunmaz: aynı
instagram/kuyruk/NNN_ad.{mp4,txt,jpg} paketini kullanır, dosya taşımaz. Yüklenenler
youtube/paylasildi.txt'ye "dosya video_id" olarak yazılır, aynı video ikinci kez gitmez.

Ortam (GitHub Secrets): YT_CLIENT_ID, YT_CLIENT_SECRET (Google Cloud > OAuth istemcisi, tür: Masaüstü).
Yenileme anahtarı youtube/token.enc içinde, YT_CLIENT_SECRET ile şifreli durur (Google'da dönmez).
  YT_LINK=1      onay bağlantısını youtube/baglan_linki.txt'ye yazar
  YT_KOD=<kod>   ilk bağlantı: tarayıcı adres çubuğundaki code'u anahtara çevirir
  YT_KONTROL=1   kanalı gösterir, yüklemez
  YT_DOSYA=yol   kuyruk yerine belirli dosyayı yükler (yanında aynı adlı .txt/.jpg)
  YT_KAPAK=1     video yüklemez; youtube/kapak.txt'de olmayan yayındaki Shorts'ların kapağını koyar
                 (bir ad verilirse, ör. 010_babamin-meslegi, yalnız onu, kayıtlı olsa da yeniden)
  YT_GIZLILIK    public (varsayılan) | unlisted | private
Kapak yüklemeden hemen sonra değil, YouTube videoyu işleyince konur: erken gönderilen kapağı YouTube
hatasız kabul edip Shorts'a uygulamıyor. Bu yüzden ayrı adımdır (YT_KAPAK), Instagram'ı bekletmez.
Not: Google denetiminden (audit) geçmemiş API projelerinden yüklenen videolar YouTube
tarafından "özel" kilitlenir; denetim onaylanınca herkese açık yükleme çalışır.
"""
import json, os, re, subprocess, sys, time, urllib.parse, urllib.request
from pathlib import Path

YONLENDIR = "http://127.0.0.1"  # Masaüstü istemci: tarayıcı buraya döner, code adres çubuğunda görünür
KAPSAM = "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly"
KOK = Path(__file__).resolve().parent.parent
KUYRUK, YT = KOK / "instagram" / "kuyruk", KOK / "youtube"
TOKEN, LOG, SON = YT / "token.enc", YT / "paylasildi.txt", YT / "son.txt"
KAPAK_LOG = YT / "kapak.txt"
KAPAK_BEKLE = 600  # sn: bütün kapaklar için toplam işlenme bekleme sınırı


def istek(url, veri=None, json_veri=None, token=None, govde=None, basliklar=None, yontem="POST", ham=False):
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
        y = urllib.request.urlopen(r, timeout=600)
    except urllib.error.HTTPError as e:
        kaydet(f"HATA {e.code}: {e.read().decode()[:600]}")
        sys.exit(1)
    if ham:
        return y
    with y:
        icerik = y.read()
        return json.loads(icerik) if icerik else {}


def kaydet(satir):  # durum hem loga hem youtube/son.txt'ye (dal üzerinden okunabilsin)
    print(satir)
    YT.mkdir(exist_ok=True)
    with SON.open("a", encoding="utf-8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M UTC ", time.gmtime()) + satir + "\n")


def ssl(arg, girdi):
    return subprocess.run(["openssl", "enc", *arg, "-aes-256-cbc", "-pbkdf2", "-a", "-A", "-pass", "env:YT_CLIENT_SECRET"],
                          input=girdi, capture_output=True, check=True).stdout


def anahtar_al():
    alan = {"client_id": os.environ["YT_CLIENT_ID"].strip(), "client_secret": os.environ["YT_CLIENT_SECRET"].strip()}
    kod = os.environ.get("YT_KOD", "").strip()
    if kod:
        if "code=" in kod:  # adresin tamamı yapıştırıldıysa
            kod = urllib.parse.parse_qs(urllib.parse.urlparse(kod).query)["code"][0]
        alan.update(grant_type="authorization_code", redirect_uri=YONLENDIR, code=urllib.parse.unquote(kod))
    elif TOKEN.exists():
        alan.update(grant_type="refresh_token", refresh_token=ssl(["-d"], TOKEN.read_bytes()).decode().strip())
    else:
        kaydet("YouTube bağlı değil: önce 'YouTube bağlan' işini kodla çalıştır"); sys.exit(1)
    d = istek("https://oauth2.googleapis.com/token", alan)
    if "refresh_token" in d:
        TOKEN.write_bytes(ssl(["-salt"], d["refresh_token"].encode()))
    return d["access_token"]


def paket(video):
    metin = video.with_suffix(".txt").read_text(encoding="utf-8").strip()
    satirlar = [s.strip() for s in metin.splitlines() if s.strip()]
    bolum = next((s.split("·", 1)[1].strip() for s in satirlar if s.startswith("Kafka Çay Evi Notları")), "")
    baslik = satirlar[0].replace("<", "").replace(">", "")
    if bolum and bolum not in baslik:
        baslik = f"{bolum} · {baslik}"
    if len(baslik) > 100:
        baslik = baslik[:99].rsplit(" ", 1)[0] + "…"
    etiket = [h.lstrip("#") for h in re.findall(r"#\w+", metin)]
    return baslik, metin.replace("<", "‹").replace(">", "›")[:5000], etiket


def kapaklar(token, secim):
    """Yayındaki videoların kapağını işlenme bitince koyar. Konamayan kayda geçmez, sonraki çalışmada yeniden denenir."""
    konan = KAPAK_LOG.read_text().split() if KAPAK_LOG.exists() else []
    bekleyen = {}
    for satir in LOG.read_text().splitlines() if LOG.exists() else []:
        if not satir.strip():
            continue
        ad, vid = satir.split()[:2]
        if Path(ad).stem != secim if secim != "1" else vid in konan:
            continue
        jpg = next((k for k in (KOK / "instagram" / d / f"{Path(ad).stem}.jpg" for d in ("paylasildi", "kuyruk"))
                    if k.exists()), None)
        if jpg:
            bekleyen[vid] = jpg
        else:
            kaydet(f"Kapak dosyası yok: {ad}")
    if not bekleyen:
        print("Konacak kapak yok"); return
    hata, son = False, time.time() + KAPAK_BEKLE
    while bekleyen:
        d = istek("https://www.googleapis.com/youtube/v3/videos?part=processingDetails&id=" + ",".join(bekleyen),
                  token=token, yontem="GET")
        durum = {v["id"]: v.get("processingDetails", {}).get("processingStatus") for v in d.get("items", [])}
        doldu = time.time() > son
        for vid in [v for v in bekleyen if doldu or durum.get(v) != "processing"]:
            jpg, erken = bekleyen.pop(vid), durum.get(vid) == "processing"
            if durum.get(vid) != "succeeded" and not erken:
                kaydet(f"Kapak konamadı: {jpg.stem} {vid} video durumu={durum.get(vid)}"); hata = True; continue
            r = urllib.request.Request(f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={vid}",
                                       data=jpg.read_bytes(), method="POST",
                                       headers={"Authorization": f"Bearer {token}", "Content-Type": "image/jpeg"})
            try:
                with urllib.request.urlopen(r, timeout=120) as y:
                    print(y.read().decode())
            except urllib.error.HTTPError as e:
                kaydet(f"Kapak konamadı: {jpg.stem} {vid} HATA {e.code}: {e.read().decode()[:600]}"); hata = True; continue
            if erken:  # süre doldu, yine de denendi; kayda geçmez ki sonraki çalışma yeniden koysun
                kaydet(f"Kapak işlenme bitmeden gönderildi, yeniden denenecek: {jpg.stem} {vid}"); hata = True; continue
            if vid not in konan:
                konan.append(vid)
                with KAPAK_LOG.open("a") as f:
                    f.write(vid + "\n")
            kaydet(f"Kapak kondu: {jpg.stem} https://youtube.com/shorts/{vid}")
        if bekleyen:
            time.sleep(20)
    if hata:
        sys.exit(1)


def main():
    if os.environ.get("YT_LINK") == "1":
        q = urllib.parse.urlencode({"client_id": os.environ["YT_CLIENT_ID"].strip(), "redirect_uri": YONLENDIR,
                                    "response_type": "code", "scope": KAPSAM, "access_type": "offline", "prompt": "consent"})
        YT.mkdir(exist_ok=True)
        (YT / "baglan_linki.txt").write_text(f"https://accounts.google.com/o/oauth2/v2/auth?{q}\n")
        print("Bağlantı youtube/baglan_linki.txt"); return
    token = anahtar_al()
    k = istek("https://www.googleapis.com/youtube/v3/channels?part=snippet,status&mine=true", token=token, yontem="GET")
    kanal = (k.get("items") or [{}])[0]
    kaydet(f"Kanal: {kanal.get('snippet', {}).get('title')} ({kanal.get('id')})")
    if os.environ.get("YT_KOD") or os.environ.get("YT_KONTROL") == "1":
        kaydet("Kontrol tamam, yükleme yapılmadı"); return
    if os.environ.get("YT_KAPAK", "").strip():
        kapaklar(token, os.environ["YT_KAPAK"].strip()); return
    biten = [s.split()[0] for s in LOG.read_text().splitlines() if s.strip()] if LOG.exists() else []
    videolar = sorted(KUYRUK.glob("*.mp4"))[:1]  # yalnız sıradaki: günde bir video, üç platformda aynı
    if os.environ.get("YT_DOSYA"):
        videolar = [KOK / os.environ["YT_DOSYA"].strip()]
    elif videolar and videolar[0].name in biten:
        kaydet(f"YouTube'a zaten yüklenmiş: {videolar[0].name}"); return
    if not videolar:
        kaydet("YouTube: kuyrukta yeni video yok"); sys.exit(1)
    video = videolar[0]
    if not video.with_suffix(".txt").exists():
        kaydet(f"PAKET EKSİK: {video.with_suffix('.txt').name} yok, YouTube'a yüklenmedi"); sys.exit(1)
    baslik, aciklama, etiket = paket(video)
    ust = {"snippet": {"title": baslik, "description": aciklama, "tags": etiket, "categoryId": "22",
                       "defaultLanguage": "tr", "defaultAudioLanguage": "tr"},
           "status": {"privacyStatus": os.environ.get("YT_GIZLILIK", "public"), "selfDeclaredMadeForKids": False}}
    boy = video.stat().st_size
    y = istek("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
              json_veri=ust, token=token, ham=True, basliklar={
                  "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(boy)})
    adres = y.headers["Location"]; y.close()
    with video.open("rb") as f:
        v = istek(adres, govde=f.read(), yontem="PUT", token=token, basliklar={"Content-Type": "video/mp4"})
    vid = v["id"]
    LOG.write_text("\n".join([s for s in (LOG.read_text().splitlines() if LOG.exists() else []) if s.strip()]
                             + [f"{video.name} {vid}"]) + "\n")
    kaydet(f"YouTube'a yüklendi: {video.name} https://youtube.com/shorts/{vid} "
           f"gizlilik={v.get('status', {}).get('privacyStatus')} başlık={baslik}")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(f"### YouTube: {video.name}\nhttps://youtube.com/shorts/{vid}\n")


if __name__ == "__main__":
    main()
