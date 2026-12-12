#!/usr/bin/env python3
"""Instagram paketinden (ressam-instagram_v2.md gibi) kuyruk dosyalarını hazırlar.

Kullanım: python3 tools/instagram_paket.py <paket.md> <video.mp4> <kapak.png> <NNN_ad>
Üretir: instagram/kuyruk/NNN_ad.mp4, .txt (açıklama + hashtag + kredi), .jpg (kapak, JPEG).
Paketten okunur: '## 3. Açıklama' kod bloğu, '## 4. Hashtag' satırı, varsa müzik kredisi.
"""
import re, shutil, subprocess, sys
from pathlib import Path

KUYRUK = Path(__file__).resolve().parent.parent / "instagram" / "kuyruk"


def bolum(md, baslik):
    m = re.search(rf"^## \d+\. {baslik}.*?$(.*?)(?=^## |\Z)", md, re.M | re.S)
    return m.group(1) if m else ""


def main(paket, video, kapak, ad):
    md = Path(paket).read_text(encoding="utf-8")
    acik = bolum(md, "Açıklama")
    govde = re.search(r"```\n(.*?)```", acik, re.S)
    if not govde:
        sys.exit("Paket: açıklama kod bloğu bulunamadı")
    etiket = re.findall(r"#[^\s`]+", bolum(md, "Hashtag"))
    if not 3 <= len(etiket) <= 5:
        sys.exit(f"Paket: {len(etiket)} hashtag bulundu, 3-5 olmalı")
    kredi = re.search(r"`(Piyano[^`]*|Müzik[^`]*)`", acik)
    metin = govde.group(1).strip() + "\n\n" + " ".join(etiket)
    if kredi:
        metin += "\n\n" + kredi.group(1)
    KUYRUK.mkdir(parents=True, exist_ok=True)
    (KUYRUK / f"{ad}.txt").write_text(metin + "\n", encoding="utf-8")
    shutil.copy(video, KUYRUK / f"{ad}.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", kapak, "-q:v", "2",
                    str(KUYRUK / f"{ad}.jpg")], check=True)
    print(metin)


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    main(*sys.argv[1:])
