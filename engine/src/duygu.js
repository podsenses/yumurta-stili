// duygu.js — yüz parçaları ve hazır duygular.
// Yüz birbirinden bağımsız sayılardan oluşur (kaş, göz, ağız, yanak). Hazır bir duygu, bu sayılara ve isterse bedene eklenen bir fark setidir.
// Her duygunun 0..1 ağırlığı var (d_mutlu, d_uzgun, …): ağırlıklar karışabilir, anahtar karelerle yumuşakça geçer.
// duyguYogun bütün duyguları birlikte büyütür/küçültür (ileride sesin yüksekliği ya da perdesi bu eğriyi sürebilir).
// Elle verilen yüz değerleri (gulus, kasY, …) taban olarak kalır; duygu bunların üstüne eklenir. Yani tek bir parça her zaman ayrıca değiştirilebilir.

// yüz parametreleri: [anahtar, ad, min, max, adım]
export const YUZ_PARAMS = [
  ['gulus', 'ağız eğrisi (− üzgün, + gülen)', -1, 1, .01], ['agiz', 'ağız açıklığı', 0, 1, .01], ['agizGenis', 'ağız genişliği', -1, 1, .01],
  ['goz', 'göz açıklığı (kırpma)', 0, 1, .01], ['gozBoy', 'göz boyu', .5, 2, .01], ['gozMutlu', 'gülen göz (^ ^)', 0, 1, .01],
  ['kas', 'kaş görünürlüğü', 0, 1, .01], ['kasY', 'kaş yüksekliği', -1, 1, .01], ['kasAci', 'kaş eğimi (− kızgın, + üzgün)', -1, 1, .01],
  ['yanak', 'yanak kızarıklığı', 0, 1, .01], ['bakisX', 'bakış x', -1, 1, .01], ['bakisY', 'bakış y', -1, 1, .01],
];
export const YUZ_DEFAULT = { gulus: .35, agiz: 0, agizGenis: 0, goz: 1, gozBoy: 1, gozMutlu: 0, kas: 0, kasY: 0, kasAci: 0, yanak: 0, bakisX: 0, bakisY: 0 };

// hazır duygular: yüz farkı + beden farkı (beden duyguBeden ile ölçeklenir)
export const DUYGULAR = {
  mutlu:     { ad: 'mutlu',     yuz: { gulus: .6, agiz: .12, kas: .6, kasY: .3 }, beden: { bas: -4 } },
  neseli:    { ad: 'neşeli',    yuz: { gulus: .65, agiz: .7, agizGenis: .3, gozMutlu: 1, kas: .6, kasY: .45 }, beden: { bas: -8, govde: -3, kolSolOmuz: 10, kolSagOmuz: -10 } },
  uzgun:     { ad: 'üzgün',     yuz: { gulus: -1.2, kas: 1, kasAci: 1, kasY: -.1, goz: -.3, bakisY: .7 }, beden: { boyun: 10, bas: 6, govde: 5, kolSolOmuz: -5, kolSagOmuz: 5, kolSolDirsek: 6, kolSagDirsek: -6 } },
  saskin:    { ad: 'şaşkın',    yuz: { gulus: -.35, agiz: .85, agizGenis: -.65, gozBoy: .6, kas: 1, kasY: 1 }, beden: { govde: -5, bas: -3, kolSolOmuz: 16, kolSagOmuz: -16, kolSolDirsek: -30, kolSagDirsek: 30 } },
  kizgin:    { ad: 'kızgın',    yuz: { gulus: -.9, agizGenis: .25, kas: 1, kasAci: -1, kasY: -.45, goz: -.25 }, beden: { govde: 6, boyun: 4, kolSolOmuz: 30, kolSagOmuz: -30, kolSolDirsek: -82, kolSagDirsek: 82 } },   // eller belde
  korkmus:   { ad: 'korkmuş',   yuz: { gulus: -.6, agiz: .45, agizGenis: .35, gozBoy: .45, kas: 1, kasAci: .8, kasY: .6 }, beden: { govde: -7, bas: 4, kolSolOmuz: -20, kolSagOmuz: 20, kolSolDirsek: -110, kolSagDirsek: 110 } },
  dusunceli: { ad: 'düşünceli', yuz: { gulus: -.3, agizGenis: -.45, kas: .8, kasY: .25, kasAci: -.2, bakisX: .7, bakisY: -.7 }, beden: { bas: -8, kolSolOmuz: 26, kolSolDirsek: 168 } },   // sol el çenede (sağ el fırça için boş kalır)
  utangac:   { ad: 'utangaç',   yuz: { gulus: .1, agizGenis: -.3, yanak: 1, kas: .5, kasAci: .45, bakisX: -.6, bakisY: .7 }, beden: { bas: 10, boyun: 4, kolSolOmuz: -8, kolSagOmuz: 8, kolSolDirsek: -50, kolSagDirsek: 50 } },
};
export const DUYGU_ADLARI = Object.keys(DUYGULAR);
export const DUYGU_PARAMS = [
  ...DUYGU_ADLARI.map(k => ['d_' + k, DUYGULAR[k].ad, 0, 1, .01]),
  ['duyguYogun', 'genel yoğunluk', 0, 1.5, .01], ['duyguBeden', 'bedene yansıması', 0, 1, .01],
];
export const DUYGU_DEFAULT = { ...Object.fromEntries(DUYGU_ADLARI.map(k => ['d_' + k, 0])), duyguYogun: 1, duyguBeden: 1 };

const SINIR = { gulus: [-1, 1], agiz: [0, 1], agizGenis: [-1, 1], goz: [0, 1], gozBoy: [.5, 2], gozMutlu: [0, 1], kas: [0, 1], kasY: [-1, 1], kasAci: [-1, 1], yanak: [0, 1], bakisX: [-1, 1], bakisY: [-1, 1] };
// poz + duygu ağırlıkları → yüz ve beden değerleri eklenmiş poz
export function duyguUygula(P) {
  const o = { ...P }, Y = P.duyguYogun ?? 1, B = P.duyguBeden ?? 1;
  for (const k of DUYGU_ADLARI) {
    const w = (P['d_' + k] || 0) * Y; if (!w) continue;
    for (const [p, v] of Object.entries(DUYGULAR[k].yuz)) o[p] = (o[p] ?? 0) + v * w;
    for (const [p, v] of Object.entries(DUYGULAR[k].beden)) o[p] = (o[p] ?? 0) + v * w * B;
  }
  for (const [p, [a, b]] of Object.entries(SINIR)) if (typeof o[p] === 'number') o[p] = Math.max(a, Math.min(b, o[p]));
  return o;
}

// Metinden gelen duygu listesi → Theatre anahtar kareleri.
//   liste: [[saniye, 'uzgun', yoğunluk=1], [saniye, 'mutlu', .6], [saniye, null]]   (null = nötr)
//   gecis: bir duygudan ötekine geçiş süresi (sn). Dönüş: { d_mutlu: [[t, w], …], … } — bir nesnenin KEYS'ine yayılır.
//   gecis = 'tablo' verilirse her duygunun kendi geçiş süresi (DUYGU_HAREKET) kullanılır.
export function duyguAnahtar(liste, gecis = .35) {
  const K = Object.fromEntries(DUYGU_ADLARI.map(k => ['d_' + k, [[0, 0]]]));
  let once = Object.fromEntries(DUYGU_ADLARI.map(k => [k, 0]));
  for (const [t, ad, y = 1] of liste) {
    const yeni = Object.fromEntries(DUYGU_ADLARI.map(k => [k, k === ad ? y : 0]));
    for (const k of DUYGU_ADLARI) {
      if (once[k] === yeni[k]) continue;
      const g = gecis === 'tablo' ? (DUYGU_HAREKET[ad ?? k]?.gecis ?? .35) : gecis;
      K['d_' + k].push([Math.max(0, t), once[k]], [t + g, yeni[k]]);
    }
    once = yeni;
  }
  for (const k in K) {                                         // aynı saniyede iki anahtar olmasın: sonuncusu kalır
    const s = K[k].sort((a, b) => a[0] - b[0]), o = [];
    for (const x of s) { if (o.length && Math.abs(o[o.length - 1][0] - x[0]) < 1e-6) o[o.length - 1] = x; else o.push(x); }
    K[k] = o;
  }
  return K;
}

// duyguyu poza "pişirir" ve ağırlıkları sıfırlar: gecikmeli takipten önce kullanılırsa duygunun beden hareketi de yay gibi izlenir
export function duyguyuIsle(P) {
  const o = duyguUygula(P); for (const k of DUYGU_ADLARI) o['d_' + k] = 0; return o;
}

// ---------------- duygu → hareket tablosu (2026-12-10) ----------------
// Duygu yalnız yüzü ve pozu değil, hareketin ZAMANLAMASINI da değiştirir (animasyonun "zamanlama ve yumuşatma" ilkesi):
//   gecis : bu duyguya geçiş süresi (sn). Şaşkınlık/korku ani, üzüntü/düşünce yavaş gelir.
//   nefes, nefesHiz : nefes genliği ve hızı (hareket.js nefesUygula). Heyecanda hızlı ve derin, üzüntüde yavaş ve sığ.
//   tempo : gecikmeli takip frekanslarının çarpanı (>1 çevik, <1 ağır).
//   sonum : sönüm çarpanı (<1 durunca taşar/sallanır, >1 yumuşak oturur, taşmaz).
// Değerler başlangıç önerisidir; tek satırla değiştirilebilir.
export const DUYGU_HAREKET = {
  notr:      { gecis: .35, nefes: .5,  nefesHiz: .28, tempo: 1,    sonum: 1 },
  mutlu:     { gecis: .3,  nefes: .5,  nefesHiz: .3,  tempo: 1.15, sonum: .85 },
  neseli:    { gecis: .2,  nefes: .6,  nefesHiz: .38, tempo: 1.35, sonum: .7 },
  uzgun:     { gecis: .8,  nefes: .35, nefesHiz: .18, tempo: .6,   sonum: 1.3 },
  saskin:    { gecis: .12, nefes: .7,  nefesHiz: .45, tempo: 1.6,  sonum: .6 },
  kizgin:    { gecis: .15, nefes: .8,  nefesHiz: .42, tempo: 1.5,  sonum: 1.1 },
  korkmus:   { gecis: .15, nefes: .75, nefesHiz: .5,  tempo: 1.4,  sonum: .75 },
  dusunceli: { gecis: .7,  nefes: .3,  nefesHiz: .2,  tempo: .7,   sonum: 1.1 },
  utangac:   { gecis: .5,  nefes: .4,  nefesHiz: .3,  tempo: .85,  sonum: 1 },
};
const TAKIP_TABAN = { tGovdeF: 4, tGovdeS: .8, tBasF: 2.2, tBasS: .35, tOmuzF: 3.4, tOmuzS: .6, tDirsekF: 2.2, tDirsekS: .35, tBacakF: 5, tBacakS: .85 };   // = hareket.js TAKIP_DEFAULT
// pozdaki duygu ağırlıklarına (d_*) göre karışık hareket ayarı: { nefes, nefesHiz, takip: {tGovdeF, …} }.
// Kullanım (isteğe bağlı, mevcut hikâyeler etkilenmez):
//   const H = duyguHareket(P); P = nefesUygula({ ...P, nefes: H.nefes, nefesHiz: H.nefesHiz }, t); takip(sample, t, H.takip)
export function duyguHareket(P, taban = TAKIP_TABAN) {
  const w = {}; let top = 0;
  for (const k of DUYGU_ADLARI) { const v = Math.max(0, (P['d_' + k] || 0) * (P.duyguYogun ?? 1)); if (v) { w[k] = v; top += v; } }
  if (top < 1) w.notr = 1 - top;                                   // ağırlık 1'e tamamlanmazsa kalan nötr
  const S = Object.values(w).reduce((a, b) => a + b, 0) || 1, o = { gecis: 0, nefes: 0, nefesHiz: 0, tempo: 0, sonum: 0 };
  for (const [k, v] of Object.entries(w)) for (const p in o) o[p] += DUYGU_HAREKET[k][p] * v / S;
  const takip = {};
  for (const [p, v] of Object.entries(taban)) takip[p] = p.endsWith('F') ? v * o.tempo : Math.max(.15, v * o.sonum);
  return { ...o, takip };
}
