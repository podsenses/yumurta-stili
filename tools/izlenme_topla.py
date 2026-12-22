#!/usr/bin/env python3
"""Instagram ve YouTube izlenme sayılarını resmî API'lerden okur (yalnız okuma, paylaşım yok).

Repo herkese açık olduğu için sayılar loga yazılmaz; sonuç rapor/acik.pem ile şifrelenip
rapor/veri/<zaman>.json.cms olarak kaydedilir. Bir platform hata verirse öteki yine yazılır.
TikTok burada yok: anahtarı her kullanımda döndüğü için paylaşım işini bozmamalı,
ayrıca izlenme için video.list izni gerekir.
"""
import base64, json, os, subprocess, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
IG = os.environ.get("IG_API", "https://graph.instagram.com/v24.0")
YT = "https://www.googleapis.com/youtube/v3"
# Tek tek istenir: biri desteklenmezse ötekiler kaybolmasın
IG_OLCUM = ["views", "reach", "saved", "shares", "total_interactions", "ig_reels_avg_watch_time",
            "ig_reels_video_view_total_time", "reels_skip_rate", "reposts"]


class ApiHatasi(Exception):
    pass


def al(url, veri=None, token=None):
    r = urllib.request.Request(url, data=urllib.parse.urlencode(veri).encode() if veri else None,
                               headers={"Authorization": f"Bearer {token}"} if token else {})
    try:
        with urllib.request.urlopen(r, timeout=60) as y:
            return json.loads(y.read())
    except urllib.error.HTTPError as e:
        try:
            h = json.loads(e.read()).get("error", {})
        except ValueError:
            h = {}
        mesaj = h.get("message", "") if isinstance(h, dict) else str(h)
        raise ApiHatasi(f"{e.code} {mesaj[:200]}") from None


def kucuk_resim(url):
    try:
        with urllib.request.urlopen(url, timeout=30) as y:
            return base64.b64encode(y.read()).decode()
    except OSError:
        return None


def instagram():
    token, kim = os.environ["IG_TOKEN"].strip(), os.environ["IG_USER_ID"]
    print("Token türü:", "EAA" if token.startswith("EAA") else "IG" if token.startswith("IG") else "?")
    api = "https://graph.facebook.com/v24.0" if token.startswith("EAA") and "IG_API" not in os.environ else IG
    q = lambda yol, **p: al(f"{api}/{yol}?" + urllib.parse.urlencode({**p, "access_token": token}))
    try:
        hesap = q(kim, fields="username,followers_count,media_count")
    except ApiHatasi:  # Unified login: EAA anahtarı Instagram adresinde de çalışabilir
        api = IG
        hesap = q(kim, fields="username,followers_count,media_count")
    videolar, hatalar = [], {}
    for m in q(f"{kim}/media", fields="id,caption,media_type,media_product_type,permalink,thumbnail_url,timestamp,"
                                      "like_count,comments_count", limit=50).get("data", []):
        for ad in IG_OLCUM:
            try:
                d = q(f"{m['id']}/insights", metric=ad).get("data", [])
                if d:
                    m[ad] = d[0].get("total_value", {}).get("value", (d[0].get("values") or [{}])[0].get("value"))
            except ApiHatasi as e:
                hatalar[ad] = str(e)
        adres = m.pop("thumbnail_url", None)
        if os.environ.get("RESIM") == "1" and adres:  # yalnız videoyu tanımak için, elle açılır
            m["resim"] = kucuk_resim(adres)
        videolar.append(m)
    try:
        izin = [i["permission"] for i in al("https://graph.facebook.com/v24.0/me/permissions?" + urllib.parse.urlencode(
            {"access_token": token})).get("data", []) if i.get("status") == "granted"]
    except ApiHatasi as e:
        izin = f"okunamadı: {e}"
    return {"hesap": hesap, "videolar": videolar, "hatalar": hatalar, "izinler": izin}


def youtube():
    yenile = subprocess.run(["openssl", "enc", "-d", "-aes-256-cbc", "-pbkdf2", "-a", "-A", "-pass", "env:YT_CLIENT_SECRET"],
                            input=(KOK / "youtube" / "token.enc").read_bytes(), capture_output=True, check=True).stdout.decode().strip()
    token = al("https://oauth2.googleapis.com/token", {
        "client_id": os.environ["YT_CLIENT_ID"].strip(), "client_secret": os.environ["YT_CLIENT_SECRET"].strip(),
        "grant_type": "refresh_token", "refresh_token": yenile})["access_token"]
    k = al(f"{YT}/channels?part=statistics,contentDetails&mine=true", token=token)["items"][0]
    liste = k["contentDetails"]["relatedPlaylists"]["uploads"]
    idler = [i["contentDetails"]["videoId"] for i in
             al(f"{YT}/playlistItems?part=contentDetails&maxResults=50&playlistId={liste}", token=token)["items"]]
    v = al(f"{YT}/videos?part=snippet,statistics,contentDetails,status&id={','.join(idler)}", token=token)["items"] if idler else []
    return {"hesap": k["statistics"], "videolar": [
        {"id": x["id"], "baslik": x["snippet"]["title"], "timestamp": x["snippet"]["publishedAt"],
         "sure": x["contentDetails"]["duration"], "gizlilik": x["status"]["privacyStatus"], **x["statistics"]} for x in v]}


def main():
    zaman = time.strftime("%Y-%m-%dT%H%MZ", time.gmtime())
    sonuc = {"zaman": zaman}
    for ad, f in (("instagram", instagram), ("youtube", youtube)):
        try:
            sonuc[ad] = f()
            print(ad, "tamam, video:", len(sonuc[ad]["videolar"]), "| okunamayan ölçüm:", sonuc[ad].get("hatalar") or "-")
        except (ApiHatasi, KeyError, IndexError, OSError, subprocess.CalledProcessError) as e:
            sonuc[ad] = {"hata": f"{type(e).__name__}: {e}"}
            print(ad, "HATA", type(e).__name__, e if isinstance(e, ApiHatasi) else "")
    cikti = KOK / "rapor" / "veri" / f"{zaman}.json.cms"
    cikti.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["openssl", "cms", "-encrypt", "-aes-256-cbc", "-binary", "-outform", "DER", "-out", str(cikti),
                    str(KOK / "rapor" / "acik.pem")], input=json.dumps(sonuc, ensure_ascii=False).encode(), check=True)
    if all("hata" in sonuc[a] for a in ("instagram", "youtube")):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
