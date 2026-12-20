# Boy Çizgisi (Kafka Çay Evi Notları)

Kıssa motorunun ikinci hikâyesi (Mehmet'in verdiği "Ev yıkılıp da…" metni + Jung'un Bollingen'deki taş evi), Ressam hattıyla (`CIZGI_ANIMASYON.md`). Tel Anne'nin ayarlarıyla kuruldu.
Ses: ElevenLabs, "Oğuz Yıldızcan" (eleven_v4). Kayıt repoya girmez. Sayılar yazıyla okutuldu ("Bin dokuz yüz yirmi üç").
`voice/words.json` kelime zamanları ElevenLabs Scribe transkriptinden alındı (metne birebir uydu).
Çizgi titremesi kapalı (Mehmet'in isteği): `KAYNAMA(t) = 0`, `boil = 0`, `titreme: .8`.

| Gruplar | Sahne | Ne oluyor |
|---|---|---|
| 1-2 | ofis | masadaki telefon titrer; adam alır, eski komşunun mesajı: yıkılan bina |
| 3-5 | foto | telefon ekranında kentsel dönüşüm: kepçe ikinci katta, açıkta mavi fayanslar; odaya yakınlaşma |
| 6-8 | pervaz | kapı kasasında kurşun kalem boy çizgileri (3, 5, 7, 9, 12 yaş); 12'nin üstü boş |
| 9-11 | ofis | akşam, başı önde; düşünce balonunda küs bir çocuk |
| 12-19 | gol | Bollingen 1923: Jung taş taşır, kule yükselir; kuyu, odun; ikinci kule, kanat, avlu; 1955 Emma, Jung eğilir; alçak orta bölüm, mavi ışık, üstüne yeni kat |
| 20-24 | pervaz | güneşte pervaz; kimsenin çizmediği silik, adsız 22 yılın çizgileri |
| 25 | gol | akşam, yeni katın penceresi yanar |
| 26-29 | ev | kiradaki evin kapısı; adam gelir, sırtını yaslar, başının üstüne mavi bir çizgi çeker: 34 |

Süre kısaltılmadı: // = 1 sn, /// = 2 sn, `ayar.json` yalnız `bas`.
Üretim: `python tools/cizgi_uret.py boy-cizgisi --adim ses,arka,video`
Piyano: Salamander Grand Piano, Alexander Holm, CC BY 3.0.
