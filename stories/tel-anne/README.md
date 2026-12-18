# Tel Anne (Kafka Çay Evi Notları)

Kıssa motorunun ilk hikâyesi (Tülay Kök, "Çocuğum Ders Çalışmıyor" + Harlow'un tel anne / bez anne deneyi), Ressam hattıyla (`CIZGI_ANIMASYON.md`).
Ses: ElevenLabs, "Oğuz Yıldızcan" (eleven_v4). Kayıt repoya girmez. Metin `voice/metin.txt` ("1950'lerin" → "Bin dokuz yüz ellilerin" diye okutuldu).
Hizalama 50–75 sn arasında kaydığı için `voice/words.json` o aralıkta sessizliklere göre elle düzeltildi (`words_otomatik.json` otomatik hâli).

| Gruplar | Sahne | Ne oluyor |
|---|---|---|
| 1-3 | kapı | gece 1:40, kapının altından mavi ışık; anne bakar, saydıkça hediyeler (laptop, telefon, test, özel ders) yığılır |
| 4 | oda | çocuk yatağın kenarında parlayan tableti göğsüne bastırmış |
| 5-11 | kafes | Wisconsin notu, Harlow; tel anne (süt şişesi) ve bez anne; yavru emer, bez anneye sarılır, oyuncak korkutunca beze koşar |
| 12-13 | punch | telefon ekranında peluşa sarılı Punch, izlenme sayacı; ağlayan seyirci, üstü çizilen "bırak şu oyuncağı" |
| 14 | oda | ekranın ışığı bez gibi yumuşar |
| 15-16 | kapı | balondaki küçük kıza kimse sarılmıyor; balon silinir |
| 17-20 | oda | kapı açılır, annenin gölgesi çocuğa uzanır; dönen kalp; emir; anne yanına oturup sarılır, kalp durur |

Süre ayarı `kaynak/ayar.json`: `durak` (// ve /// için en az boşluk), `bas`, `kuyruk` (zamanla.py bunları okur).
Üretim: `python tools/cizgi_uret.py tel-anne --adim ses,arka,video`
Piyano: Salamander Grand Piano, Alexander Holm, CC BY 3.0.
