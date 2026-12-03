# Çizgi yumurta

Yumurta stiliyle çöp adam çizgisinin arasında bir karakter stili.

| | Yumurta stili | **Çizgi yumurta** | Çizgi (çöp adam) |
|---|---|---|---|
| Kafa | büyük beyaz yumurta, kapaklı gözler, yumuşak gölge | **aynısı** (`toon.js` yüz ve saç kodu) | dolu daire |
| Gövde | kafadan dar bir hap | **ince renkli kapsül** (hapın üçte biri), kısa kollu | tek çizgi |
| Kol / bacak | düz çubuk, dirsek yok | **dirsekli, dizli çizgi**, yürüyüş döngüsü | dirsekli çizgi |
| Çizgi | temiz mor | **mor, saniyede 10 kez "kaynayan"** el çizimi | titrek mürekkep |
| Dünya | three.js 3B | **kâğıt dokulu 2B set**, dolgular çizgiden hafif kaymış | kâğıt |
| Hareket | kod içi eğriler | **Theatre.js anahtar kareleri** (`@theatre/core`) | kod |

Örnekler: `ornek/cizgi-aile.jpg` (aile, ifadeler, pozlar), `ornek/cizgi-trend-oldu.mp4` (12,5 sn deneme, sessiz).

## Dosyalar

- `engine/src/cizgi.js`: `drawCizgi(g, look, pose)` karakter; `drawKedi`; `bubble` (konuşma balonu); `FAMILY` (dede, babaanne, baba, anne, oğul, kız, bebek görünümleri).
- `engine/src/kagit.js`: kâğıt dokusu ve titrek çizgiyle set parçaları (`pen().line/rect/blob/hatch`).
- `engine/src/sekans.js`: hikâyedeki düz anahtar kare listelerini Theatre.js proje durumuna çevirir; her kare `sequence.position = t` ile tam olarak bulunur. Aynı durum ileride `@theatre/studio` ile elle düzenlenebilir.
- `engine/cizgi.html` + `engine/cizgi.mjs`: sahne sayfası ve kare yakalayıcı (Playwright Chromium; yoksa puppeteer-core + Chrome).
- `stories/trend-oldu/cizgi.js`: örnek sahne. `OBJECTS` varsayılanlar, `KEYS` anahtar kareler (`[saniye, değer, geçiş]`; geçiş `io`, `lin`, `in`, `out`, `hold`), `BUBBLES` konuşmalar (ağız bunlardan oynar).

## Poz parametreleri

`look` (-1 sol … 1 sağ), `expr` (neutral, smile, smug, surprised, worried, angry, laugh, grin, focused), `mouth`, `blink`, `tilt`, `lean`, `bob`,
`aLa/aLb`, `aRa/aRb` (kol: omuzdan açı, dirsek bükümü), `lLa/lLb`, `lRa/lRb` (bacak: kalçadan açı, diz bükümü), `walk` (adım evresi) + `walkAmp`, `propL/propR` (tea, phone, needles…), `laughMarks`, `sweat`.

## Çalıştırma

```bash
cd engine && npm install
node cizgi.mjs cizgi-aile --stills=0.5,1.5,2.5 --name=aile.jpg   # karakter sayfaları
node cizgi.mjs trend-oldu --stills=3.5,7.5,11.5                  # kontrol kareleri
node cizgi.mjs trend-oldu                                        # video: stories/trend-oldu/out/trend-oldu.mp4 (~30 sn render)
```
`stories/<ad>/audio/mix.wav` varsa video ile birleştirilir.

## Tiyatro sahnesi: `stories/perde`

Aynı karakterler bir sahnede, sessiz pandomim (17 sn). Örnek: `ornek/perde-kareler.jpg`.

- **Sahne katmanları** (arkadan öne): boyalı fon bezi (gündüz/gece iki kopya, `gece` ile geçer), ipte karton güneş/ay/yıldızlar, iki karton dalga şeridi (ters yönde sallanır), oyuncular, kadife perde (`drape`, 9 kıvrım, açılınca bağlanır), "SON" kartı, salon cephesi (altın çerçeve, saçak, tabela, ayak ışıkları), seyirci siluetleri.
- **Işık**: her karede bir ışık haritası (salon ışığı `ev`, sahne genel ışığı `sahne`, ayak ışıkları, iki takip spotu) çizilip dünyanın üstüne `multiply` edilir; spot huzmeleri ve toz `screen` ile eklenir.
- **Theatre.js nesneleri**: `salon` (ev, sahne, perde, gece, gunes, ay, gul, alkis, son), `spotA`/`spotB` (x, y, r, on), `baba`, `defne`, `kaan` (cek: ip çekme), `kedi`, `kamera`.

```bash
cd engine && node cizgi.mjs perde      # stories/perde/out/perde.mp4 (~100 sn render)
```
