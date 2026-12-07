# Çizgi animasyon rehberi (Ressam hattı)

Bu belge, onaylanan **Ressam** videosunu (`stories/ressam-klasik`, 2026-12-06) üreten tekniğin tamamını anlatır.
Amaç şu: bir sonraki çizgi animasyonda yalnızca **hikâye metni** ve **ses kaydı** verilir, gerisini Claude bu belgeye bakarak üretir.

---

## 1. Kullanıcının vereceği iki şey

### 1.1 Hikâye metni (`voice/metin.txt`)

Kaydı okuduğunuz metnin aynısı olmalı. Duraklar ve duygular işaretlenir:

```
[dusunceli] Ressam, / dünyanın en kusursuz tablosunu / yapma hayaliyle //
[uzgun] fırçasına dokunmadı / ve ömrünü tüketti. ///
[saskin] Oysa sıradan bir / fırça darbesi bile, //
```

| İşaret | Anlamı | Videoya etkisi |
|---|---|---|
| `/` | kısa durak, aynı nefes | altyazı parçası biter, sahne değişmez |
| `//` | orta durak | grup biter. Sonraki gruba en az **1 sn** boşluk konur |
| `///` | uzun durak, bölüm sonu | grup biter. En az **2 sn** boşluk konur |
| `[duygu]` | o andan sonraki parçaların duygusu | karakterin yüzü ve duruşu. `[notr]` kapatır |

Geçerli duygu adları: `mutlu`, `neseli`, `uzgun`, `saskin`, `kizgin`, `korkmus`, `dusunceli`, `utangac` (bkz. §4.5).

Bunlar isteğe bağlı ama işe yarar:
- Altyazıda **mavi** görünecek anahtar kelimeler: metinde `*kelime*` diye yazılır. Verilmezse Claude seçer.
- Sahne fikri. Verilmezse Claude metinden bir sahne planı çıkarır ve önce onaya sunar.

### 1.2 Ses kaydı

Her biçim olur (wav, mp3, m4a). Tek konuşmacı olmalı ve metni olduğu gibi okumalı. Kayıt kısık ya da gürültülü ise `zamanla.py`'deki filtre zinciri güçlendirilir (bkz. §5.2).

---

## 2. Genel yapı

```
metin.txt + kayıt
   │  tools/hizala.py          → voice/words.json   (parça ve kelime zamanları, duygular)
   │  kaynak/zamanla.py        → timing_rec.json + voice_clean.wav   (grupları sahne sürelerine yerleştirir)
   │  kaynak/music.py + mix.py → audio/mix.wav      (piyano, ducking, ses seviyesi)
   │  kaynak/render.py         → arka/00000.jpg …   (sahne ve nesneler, PIL; karaktersiz)
   │  cizgi.js + engine        → karakter katmanı   (eklemli iskelet, Canvas 2D)
   └  engine/cizgi.mjs         → out/<ad>.mp4       (kare kare yakalama + ses)
```

| Dosya | Görevi |
|---|---|
| `engine/src/iskelet.js` | eklemli çöp adam: kemik verisi, ileri kinematik, kol IK karışımı, titreyen kalem, yüz çizimi |
| `engine/src/hareket.js` | nefes, gecikmeli takip (yay), iki kemikli IK (`ik2`), yürüme (`yuru`) |
| `engine/src/duygu.js` | yüz parametreleri, 8 hazır duygu, metin etiketinden anahtar kare (`duyguAnahtar`) |
| `engine/iskelet.html` | poz, duygu, IK ve takip için kaydırıcılı ayar sayfası |
| `engine/cizgi.html`, `engine/cizgi.mjs` | hikâyeyi tarayıcıda kare kare çizer, Playwright ile yakalar, ffmpeg'e verir |
| `tools/hizala.py` | Whisper'sız hizalama (sessizlik + hece) |
| `tools/ses_ozellik.py` | kare başına ses zarfı, vurgu, perde, yoğunluk |
| `stories/ressam-klasik/kaynak/render.py` | sahne çizimi (PIL): kâğıt, kalem, nesneler, altyazı |
| `stories/ressam-klasik/kaynak/zamanla.py` | kayıttaki grupları sahne zaman çizelgesine yerleştirir |
| `stories/ressam-klasik/kaynak/music.py`, `mix.py` | özgün piyano ve miks |
| `stories/ressam-klasik/cizgi.js` | karakterler: ressam, sıradan biri, ufuktaki küçük ressam |

Başka örnekler:
- `stories/ressam-yasar`: sahnenin tamamı JS ile çizilmiş (pencere, hayal çerçevesi, güneş), iki karakterli.
- `stories/duygular`: duygu geçişleri.
- `stories/iskelet-dogal`: nefes, takip ve IK'nın açık/kapalı karşılaştırması.

---

## 3. Adım adım üretim (yeni hikâye)

### 3.0 Tek komut (şablon)

```bash
python tools/cizgi_uret.py <ad> --ses kayit.mp3 --metin metin.txt --kopya /mnt/project-files/<ad>
```

Bu komut `stories/_sablon` şablonunu `stories/<ad>` olarak kopyalar. Ardından sırasıyla şu adımları çalıştırır: `kur → hizala → ses → arka → kontrol → video`. Çıktı `out/<ad>.mp4` ve `out/<ad>-kareler.jpg` olur. Ressam kaydıyla 34 sn'lik video bulutta yaklaşık 2 dakikada çıktı.

Şablonun hazır hâli çalışan, sade bir videodur:
- Kağıt zemin, yer çizgisi ve altyazı. Mavi kelimeler `*kelime*` ile gelir.
- Ortada tek bir eklemli karakter. Nefes alır, etrafa bakar, ağzı kapalıdır.
- `[duygu]` etiketleri, ilgili parça başlarında karakterin yüzüne ve duruşuna geçer.

Gruplar ve duraklar doğrudan `metin.txt`'den okunur, `GROUPS` elle yazılmaz.

Hikâyeye özel sahne ve hareket, bu çalışan temelin üstüne eklenir. Akış şöyledir:
1. Sahne planı kullanıcıya sunulur ve onay alınır.
2. Sahne çizimleri `kaynak/render.py` içine yazılır: `scene_*` fonksiyonları ve `SAHNELER` listesi (grup sırasıyla sahne adı).
3. Sahneler belli bir süre gerektiriyorsa `kaynak/ayar.json` dosyasına `{"minsahne": [...]}` yazılır.
4. Karakterlerin pozları `cizgi.js` içine yazılır: `kahramanPoz(t)` ya da yeni karakterler.
5. Sadece gereken adımlar yeniden çalıştırılır:

```bash
python tools/cizgi_uret.py <ad> --adim ses,arka,kontrol   # sahne/süre değiştiyse
python tools/cizgi_uret.py <ad> --adim kontrol            # yalnız poz değiştiyse
python tools/cizgi_uret.py <ad> --adim video --kopya /mnt/project-files/<ad>
```

Hizalama tablosunda hece hızı (`h/sn`) tuhaf çıkarsa eşik değiştirilir: `--adim hizala,ses,arka --esik 35` (ya da 45).

### 3.1 Elle akış (Ressam klasik nasıl yapıldı)

Hikâyenin adı `<ad>` olsun. Ressam klasörü şablon olarak kullanılır.

```bash
cp -r stories/ressam-klasik stories/<ad>     # arka/, out/, voice/*.mp3 kopyalanmaz (gitignore)
cp kayit.mp3 stories/<ad>/voice/kayit.mp3
#   metni stories/<ad>/voice/metin.txt dosyasına yaz (§1.1)
```

1. **Hizalama**
   ```bash
   python tools/hizala.py stories/<ad>/voice/kayit.mp3 stories/<ad>/voice/metin.txt stories/<ad>/voice/words.json
   ```
   Çıktıdaki `h/sn` sütunu, her parçanın hece hızını gösterir. Konuşma için 4–7 normaldir. 2'nin altı ya da 9'un üstü yanlış eşleşme belirtisidir. O zaman eşik değeri değiştirilir (`... words.json 35` ya da `45`). `maliyet` ne kadar küçükse eşleşme o kadar güvenilirdir: 0,5 iyi, 1,2'nin üstü kontrol ister.

2. **Sahne planı**: Claude, her grup için ne olacağını kısa bir listeyle kullanıcıya sunar ve **onay alır**.

3. **Sahne kodu** (`kaynak/render.py`):
   - `GROUPS` listesine metnin parçaları yazılır. Metin `metin.txt` ile birebir aynı olmalıdır, `zamanla.py` bunu kontrol eder.
   - `KEY` kümesine mavi kelimeler yazılır.
   - `frame()` içindeki sahne listesi ve `scene_*` fonksiyonları hikâyeye göre yazılır (bkz. §6).

4. **Zamanlama ve ses**
   ```bash
   cd stories/<ad>/kaynak
   python zamanla.py ../voice/kayit.mp3 ../voice/words.json timing_rec.json voice_clean.wav
   python music.py <DUR>            # DUR, zamanla.py çıktısının son satırı
   python mix.py && cp mix.wav ../audio/mix.wav
   ```
   `zamanla.py` içindeki `MINSCENE` değerleri, her sahnenin gerektirdiği en kısa süredir. Sahne sayısı değişirse bu liste güncellenir.

5. **Arka plan kareleri**
   ```bash
   REC=1 KARAKTERSIZ=1 SAHNE=../sahne.json KARELER=../arka python render.py
   ```
   Karakter katmanı `sahne.json` dosyasından zamanları (`T`, `C`, `E`, `DUR`) ve yolları (`STROKE3`, `LINE6`) okur.

6. **Karakterler** (`cizgi.js`): Her karakter için `xxxPoz(t)` adında, zamanı alıp poz döndüren bir fonksiyon yazılır (bkz. §4). Kontrol kolajı:
   ```bash
   cd engine && node cizgi.mjs <ad> --stills=2.6,4.9,7.5,12.5 --scale=0.5
   ```

7. **Video**
   ```bash
   node cizgi.mjs <ad>                       # → stories/<ad>/out/<ad>.mp4 (audio/mix.wav ile)
   ```
   Bulutta 36 saniyelik video yaklaşık 2 dakikada çıkar: arka plan 12 sn, karakter katmanı 113 sn.

> **Kurulum** (yeni makinede bir kez):
> - `cd engine && npm install`. Playwright Chromium bulut ortamında hazır, yerel makinede Chrome yolu `CHROME_PATH` ile verilir.
> - Python tarafı için `pip install numpy pillow`.
> - Fontlar: google/fonts deposundan `Nunito[wght].ttf` ve `Caveat[wght].ttf`, `kaynak/fonts/` altına `Nunito.ttf` ve `Caveat.ttf` adıyla konur.
> - Piyano: `npm pack @audio-samples/piano-mp3-velocity4@1.0.5` ve `velocity8`, `kaynak/piano/<paket-adı>/` altına açılır.

---

## 4. Karakter tekniği

### 4.1 İskelet (`iskelet.js`)

- **Kemikler veri olarak tanımlı** (`BONES`). Her kemiğin bir ebeveyni, uzunluğu, dinlenme açısı ve poz anahtarı var:
  - gövde → boyun → baş
  - omuz → üst kol → ön kol (sol, sağ)
  - kalça → uyluk → baldır → ayak (sol, sağ)
- **İleri kinematik:** `mutlak açı = ebeveynin mutlak açısı + dinlenme + poz değeri`.
  - 0° yukarı, 180° aşağıdır, saat yönü artıdır.
  - "Sol" ve "sağ" ekrandaki taraftır.
  - Bütün açılar 0 iken adam dik durur ve kolları yanındadır.
- **Poz yalnızca sayılardan oluşur:** `x, y, olcek, govde, boyun, bas, kolSolOmuz, kolSolDirsek, …, bacakSagDiz, ayakSag`.
- **Oran çarpanları:** `govdeBoy`, `uylukBoy`, `baldirBoy`. Oturan ressamda baldır 1,76 alındı, böylece ayaklar ilk klipteki taburenin yüksekliğinde yere değiyor.
- **Yere bastırma:** `yereBas: 1` iken `y` zemin çizgisidir. En alttaki ayak zemine oturur, yürürken beden kendiliğinden iner kalkar. `yereBas: 0` iken `y` kalçanın yeridir (oturma için).
- **Çizim:**
  - `inkLine`, eklem noktalarına küçük bir gürültü ekleyip quadratic eğrilerle çizer.
  - Tohum saniyede 8 kez değişir (`boil = floor(t*8)`). Bu, çizgide "kaynama" etkisi verir.
  - `kalinlik` ve `titreme` ayarlanabilir. Yaşlı ressamda titreme 1,6'dan 2,6'ya çıkar.
- **Dönüş değeri:** `drawIskelet` eklemlerin sahnedeki konumlarını döndürür (`J.elSag`, `J.bas`, `J.kolSagAltAci`, …). Fırça, sakal gibi eşyalar bu noktalara takılır.

### 4.2 Yüz ve yüz yönü

- **Yüz:** nokta gözler, ağız eğrisi, üç saç teli (kullanıcının "çöpadam_duygu" örneği).
- **Yüz yönü** (`yuzYon`, −1 sola, +1 sağa): yüz parçaları o yana kayar, aralar daralır. Bu bir yarım profil hissi verir. Karakter bir şeye bakarken 0,6–0,75 alınır.

### 4.3 IK (`ik2`, kollarda karışım)

- **Hedef:** `kolSagIK` (0..1) açıkken el, `kolSagHX/HY` sahne noktasına gider.
- **Hesap:** Omuz ve dirsek açıları, kosinüs kuralıyla iki kemikli çözümden çıkar.
  - `kolSagBukum` (±1): dirseğin hangi yana kırılacağı.
  - `kolSagUzanti`: eldeki aracın boyu. Fırça ucunun tam hedefe gelmesi için ön kola eklenir.
- **Karışım:** IK sonucu, elle verilen FK açılarıyla 0..1 arasında karıştırılır. Bu, "uzanıp vazgeçme" hareketini tek sayıyla yapmayı sağlar.
- **Fırça ucu yolu izlerken:** Önce takip uygulanır, sonra hedef o anki değerine geri yazılır. Böylece fırça ucu çizginin tam üstünde kalır (`poz.kolSagHX = simdi.kolSagHX`).

### 4.4 Doğal hareket (`hareket.js`)

- **Nefes:** `sin(2π·nefesHiz·t)` ile gövde %2,2 uzar, omuzlar dışa açılır, baş hafifçe kalkar. Omuz ve baş biraz gecikmeli (faz −0,6). Yaşlanınca genlik ve hız düşürülür.
- **Gecikmeli takip:**
  - Her eklem grubu (gövde, baş, omuz, dirsek, bacak), kendi eğrisini ikinci dereceden bir yay gibi izler: `y(t) = Σ h(τ)·x(t−τ)`. Burada `h`, frekans `f` ve sönüm `ζ` olan yayın dürtü yanıtıdır (1/60 sn adım, toplam 1'e normalize).
  - Açılar zincir boyunca toplanmış (mutlak) hâlleriyle süzülür. Bu yüzden gövde dönünce baş ve kol geriden gelip hafif taşar (örtüşen hareket).
  - Geçmişe bakan bir hesap olduğu için aynı `t` her zaman aynı kareyi verir. Render sırası önemsizdir, ileri ve geri sarma mümkündür.
  - Varsayılanlar: gövde 4 Hz / 0,8; baş 2,2 / 0,35; omuz 3,4 / 0,6; dirsek 2,2 / 0,35; bacak 5 / 0,85.
- **Yürüme** (`yuru(P, faz, genlik, yon)`):
  - Kalçalar ±24° ve kollar ±16° zıt salınır, arkadaki dizin dizi bükülür.
  - Faz, alınan yoldan hesaplanır (`(x − başlangıç) / adım boyu`). Böylece ayak kayması olmaz.

### 4.5 Duygular (`duygu.js`)

- **Yüz parametreleri** (hepsi bağımsız):
  - ağız: eğri, açıklık, genişlik
  - göz: açıklık (kırpma), boy, gülen göz (^ ^)
  - kaş: görünürlük, yükseklik, eğim
  - yanak kızarması, bakış x/y
- **Hazır duygu = yüz farkı + beden farkı.** Her duygunun 0..1 ağırlığı var (`d_mutlu`, …), duygular karışabilir.
  - `duyguYogun` hepsini büyütüp küçültür.
  - `duyguBeden` duruşun ne kadar değişeceğini ayarlar.
- **Metin etiketlerinden anahtar kare:** `duyguAnahtar([[t, 'uzgun', yoğunluk], …], geçiş)`. Etiket listesi, hizalamanın `chunks[].duygu` alanından gelir.
- **Takipten önce uygulama:** `duyguyuIsle(P)` duyguyu poza işler ve ağırlıkları sıfırlar. Takipten önce kullanılırsa duygunun beden değişimi de yay gibi yumuşar.
- **Ressam (klasik) videosunda duygular sahne olaylarına bağlıdır:**
  - düşünceli → (uzanırken) korkmuş → yaşlanırken üzgün, gözler kapanır.
  - Sıradan biri neşeli, darbeden sonra mutlu.
- **Karakter anlatıcı değildir** (Mehmet'in kararı):
  - Ağız kapalıdır, kameraya jest yapmaz. Ses iç ses gibi akar.
  - Ses yalnızca duygu şiddetini (`ses_ozellik.py` → `yogun`) ve küçük beden tepkilerini sürebilir.

### 4.6 Poz yazma kalıbı

```js
function ressamPoz(t) {                       // zamanın saf fonksiyonu
  const a = yas(t), uz = uzanma(t);           // sahne olaylarından türeyen 0..1 eğriler
  return { ...DEFAULT, x: 300, y: 1062, yereBas: 0, olcek: .72,
    govde: 3 + 17 * a + 4 * uz, kolSagIK: 1, kolSagHX: lerp(diz[0], 452, uz), …,
    d_dusunceli: (1 - a) * (1 - .6 * uz), d_uzgun: a };
}
const poz = takip(s => duyguyuIsle(ressamPoz(s)), t);   // doğallık
drawIskelet(g, poz, { seed: boil, t });                    // t → nefes
```

Pozlar `engine/iskelet.html` sayfasında kaydırıcılarla denenir. "Poz (JSON)" alanından kopyalanıp koda yapıştırılır.

---

## 5. Ses tekniği

### 5.1 Hizalama (`tools/hizala.py`, Whisper gerekmez)

1. Metin `/ // ///` ve `[duygu]` etiketleriyle parçalara ayrılır. Her parçanın hece sayısı, sesli harf sayısından hesaplanır.
2. `ffmpeg silencedetect` (−40 dB, 0,18 sn) konuşma bölümlerini bulur.
3. Dinamik programlama, parçaları bölümlere eşler. Maliyetin iki kaynağı var:
   - parçanın hece hızının kaydın ortalama hızından ne kadar saptığı, `log(hız/ortalama)²`
   - `//` ve `///` sonrasında gerçekten boşluk olup olmadığı
4. Bir bölümde birden çok parça varsa sınır, hece oranındaki noktanın ±0,35 sn çevresindeki en sessiz ana kaydırılır.
5. Çıktı, `tools/kelime_saat.py` (Whisper) ile aynı `words` biçimindedir, artı `chunks` (metin, başlangıç, bitiş, duygu, durak). Whisper kullanılabilen bir makinede ikisi birbirinin yerine geçer.

### 5.2 Zamanlama (`kaynak/zamanla.py`)

- Grup içi konuşma kayıttaki gibi kalır.
- **Grup başlangıcı:** `max(önceki bitiş + max(kayıttaki boşluk, //=1 sn ya da ///=2 sn), önceki başlangıç + MINSCENE)`.
- **Başta ve sonda boşluk:** baş 1,6 sn, son 6,5 sn kuyruk (ufuk ve güneş).
- Ses parçaları yeni yerlerine 30 ms yumuşak geçişle konur.
- **Filtre:** Hazır kayıtta yalnızca 70 Hz yüksek geçiren filtre var. Kısık telefon kaydı için ilk sesli sürümdeki zincir kullanılır: `afftdn`, eşitleyici, `acompressor makeup=8`, `deesser`.

### 5.3 Ses özellikleri (`tools/ses_ozellik.py`)

Her video karesi için:
- `env`: ağız ya da ritim
- `vurgu`: ses yüksekliğinin ani artışı
- `perde`: özilinti ile, yarım ton
- `yogun`: yükseklik + perde sapması, 0,4 sn yumuşatılmış

Yalnızca numpy kullanır, 1 saniyenin altında biter.

### 5.4 Müzik ve miks

- **`music.py`:** 60 bpm özgün piyano.
  - Akorlar: Am F Dm E F C Dm E F G C C. Arpej, melodi, yapay yankı.
  - Salamander Grand Piano örnekleri, velocity 4 ve 8.
  - Süre parametre olarak verilir, son 3 sn kısılarak biter.
- **`mix.py`:** Konuşma algılanınca müzik kısılır (ducking).
  - Saldırı 60 ms, bırakma 400 ms, 150 ms önden. Konuşma altında −10 dB.
  - Son adım `loudnorm` (−14 LUFS hedef, tek geçiş; sonuç yaklaşık −16,6).

---

## 6. Sahne tekniği (`render.py`) ve yeni nesne ekleme

- **Görünüm:**
  - Kâğıt: 3 gürültü dokusu, saniyede 8 kez değişir, köşelerde hafif kararma.
  - Mürekkep (43, 38, 34), mavi (47, 109, 181), altın (205, 160, 55), güneş (232, 150, 84).
  - `Pen` sınıfı her noktayı biraz kaydırır. `frac` parametresi çizginin "çizilerek belirmesini" sağlar.
  - Bütün çizim `OY = 70` piksel aşağı kaydırılır. Karakter katmanı da `translate(0, OY)` yapar.
- **Sahneler:**
  - `scene_studio`: pencerede gün/gece (2,4 gün/sn), takvim 1 → 59, uçuşan takvim yaprakları, düşünce balonunda altın çerçeve, sehpada palet ve fırça, örümcek ağı ve toz.
  - `scene_scale`: terazi. Kefeler sönümlü salınımla oturur, tek darbe ağır basar.
  - `scene_mirage`: boş tabureden yükselen düşünce. Altın çerçeve çatlar, parçalanıp düşer, altın toz kalır.
  - `scene_line`: titreyen yaşlı el. Titreme 7,3/11,7/3,1 Hz sinüslerin toplamı. Çizgi bir rastgele yürüyüşle çiziliyor ve ufka dönüşüyor. Güneş doğar, toprak dolar, kuşlar uçar.
- **Sahne geçişleri:** 0,5 sn karıştırma. Sonda 1 sn kâğıda solma.
- **Altyazı:**
  - Nunito 800, 62 px, 940 px'te satır kırılır.
  - Her parça kendi başlangıcında 0,35 sn'de belirir. `KEY` kümesindeki kelimeler mavi.
- **Karakter seçenekleri:** `KARAKTERSIZ=1` eski çöp adamları çizmez. `SAHNE=` zaman ve yolları dışa yazar. `KARELER=` kareleri jpg olarak kaydeder.

**Yeni nesne ekleme:**
1. Nesne, `Pen` ile çizen ve zamana bağlı tek bir fonksiyon olarak yazılır. Belirmesi `ease(seg(t, a, b))` ile verilir. Örnek: `def lamba(pen, t, x, y, a): …`.
2. İlgili `scene_*` içinde, grubun zamanına bağlanarak çağrılır (`T[g]`, `C[g][i]`).
3. Karakterin dokunacağı noktalar varsa (fırça çizgisi gibi), `SAHNE` json'una eklenir. `cizgi.js` aynı noktaları IK hedefi olarak kullanır.
4. JS'de çizilecekse, `stories/ressam-yasar/cizgi.js` dosyasındaki `pencere`, `hayal`, `sovale` örnekleri kalıp olarak kullanılabilir.

---

## 7. Render hattı

- `engine/cizgi.html?story=<ad>` hikâye modülünü yükler.
  - Theatre.js nesneleri (`OBJECTS`, `KEYS`, isteğe bağlı) bir sekansa çevrilir.
  - `window.render(t)` her kareyi çizer. Hikâyenin `frame` fonksiyonu async olabilir.
  - `ctx.at(s)` herhangi bir anın Theatre değerlerini verir. Takip bunu kullanır.
- `engine/cizgi.mjs <ad>` sırasıyla şunları yapar:
  - Playwright Chromium'u açar (yoksa puppeteer-core + Chrome).
  - Her kareyi PNG olarak ffmpeg'e (x264, crf 18) verir.
  - `audio/mix.wav` varsa onu ekler.
  - Seçenekler: `--stills=…`, `--scale=0.5`, `--from/--to`, `--name=`, `--q=` (sayfaya ek sorgu).
- **Belirlenimcilik:** Her şey `t`'nin fonksiyonudur. Rastgelelik sabit tohumludur, kalem saniyede 8 kez kaynar. Aynı komut aynı videoyu verir.

---

## 8. Bilinen sınırlar

- **Hizalama sesi duymaz.** Parça içindeki kelime sınırları birkaç onda bir saniye kayabilir. Kayan yer söylenirse elle düzeltilir: `words.json` içindeki `start`/`end` değerleri değiştirilip `zamanla.py`'den sonrası yeniden çalıştırılır.
- **Metin kayıtla birebir aynı olmalı.** Kayıtta fazladan ya da eksik cümle varsa hizalama bozulur.
- **Sahne kodu her hikâye için yazılır.** Hangi nesnenin ne yapacağı yaratıcı karardır. Claude bunu metinden önerir, kullanıcı onaylar.
- **Karakterler hep önden çizilir.** Gerçek yan profil yok, `yuzYon` yarım profil hissi verir. Çok yakın duran iki karakter üst üste binebilir.
- **Karakter katmanı en üstte çizilir.** Bir nesnenin arkasına geçen karakter için sahne kodu iki katmana ayrılmalıdır.
- **Ses seviyesi:** `loudnorm` tek geçiş olduğu için sonuç hedeften 1–3 dB sapabilir.
- **Lisanslar:**
  - Piyano örnekleri CC BY 3.0. Yayın açıklamasına şu yazılır: "Piano samples: Salamander Grand Piano by Alexander Holm (CC BY 3.0)".
  - Fontlar SIL OFL.
- **Kişisel kayıtlar** (`voice/*.mp3`, `*.wav`) ve büyük ara dosyalar (`arka/`, `out/`) repoya girmez.
