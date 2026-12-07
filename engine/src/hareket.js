// hareket.js — pozu doğallaştıran matematik: nefes, gecikmeli takip (yay), iki kemikli IK.
// Hepsi saf fonksiyon ve zamana bağlı; aynı t her zaman aynı kareyi verir (kare kare render ve ileri/geri sarma için şart).

const R = Math.PI / 180;
const wrap = a => ((a + 180) % 360 + 360) % 360 - 180;
export const yon = a => [Math.sin(a * R), -Math.cos(a * R)];          // 0° yukarı, saat yönü +
export const aci = v => Math.atan2(v[0], -v[1]) / R;

// ---------------- nefes ----------------
// nefes: genlik (0..1), nefesHiz: saniyede nefes. Gövde biraz uzar, omuzlar dışa açılır, baş hafifçe kalkar.
export const NEFES_PARAMS = [['nefes', 'nefes genliği', 0, 1, .01], ['nefesHiz', 'nefes hızı (Hz)', .1, 1, .01]];
export const NEFES_DEFAULT = { nefes: .5, nefesHiz: .28 };
export function nefesUygula(P, t) {
  const n = P.nefes ?? 0; if (!n || t == null) return P;
  const s = Math.sin(2 * Math.PI * (P.nefesHiz ?? .28) * t), s2 = Math.sin(2 * Math.PI * (P.nefesHiz ?? .28) * t - .6);   // omuz ve baş biraz geriden gelir
  return { ...P, govdeBoy: (P.govdeBoy ?? 1) * (1 + .022 * n * s), kolSolOmuz: P.kolSolOmuz + 2.2 * n * s2, kolSagOmuz: P.kolSagOmuz - 2.2 * n * s2,
    bas: P.bas - 1.6 * n * s2 };
}

// ---------------- gecikmeli takip ----------------
// Her eklem grubu, anahtar karelerle verilen eğrisini ikinci dereceden bir yay gibi izler: biraz gecikir, durunca hafifçe taşar ve oturur.
// y(t) = Σ h(τ) · x(t − τ),  h = yayın dürtü yanıtı (frekans f Hz, sönüm ζ), toplamı 1 olacak şekilde normalize.
// Geçmişe bakarak hesaplandığı için sonuç t'ye bağlı tek bir sayı; simülasyon durumu tutulmaz.
export const TAKIP_GRUP = {
  Govde: ['govde', 'boyun'], Bas: ['bas'], Omuz: ['kolSolOmuz', 'kolSagOmuz'], Dirsek: ['kolSolDirsek', 'kolSagDirsek', 'kolSagHX', 'kolSagHY', 'kolSolHX', 'kolSolHY'],   // IK hedefleri de el gibi izler
  Bacak: ['bacakSolKalca', 'bacakSolDiz', 'bacakSagKalca', 'bacakSagDiz', 'ayakSol', 'ayakSag'],
};
export const TAKIP_PARAMS = [
  ['takip', 'takip (0 = kapalı, 1 = tam)', 0, 1, .01],
  ['tGovdeF', 'gövde frekansı (Hz)', .5, 8, .1], ['tGovdeS', 'gövde sönümü', .15, 1.5, .01],
  ['tBasF', 'baş frekansı', .5, 8, .1], ['tBasS', 'baş sönümü', .15, 1.5, .01],
  ['tOmuzF', 'omuz frekansı', .5, 8, .1], ['tOmuzS', 'omuz sönümü', .15, 1.5, .01],
  ['tDirsekF', 'dirsek frekansı', .5, 8, .1], ['tDirsekS', 'dirsek sönümü', .15, 1.5, .01],
  ['tBacakF', 'bacak frekansı', .5, 8, .1], ['tBacakS', 'bacak sönümü', .15, 1.5, .01],
];
// uçlara doğru frekans düşer, sönüm azalır: baş ve ön kol gövdeden sonra gelir ve biraz sallanır (örtüşen hareket)
export const TAKIP_DEFAULT = { takip: 1, tGovdeF: 4, tGovdeS: .8, tBasF: 2.2, tBasS: .35, tOmuzF: 3.4, tOmuzS: .6, tDirsekF: 2.2, tDirsekS: .35, tBacakF: 5, tBacakS: .85 };
const ZINCIR = { boyun: ['govde', 'boyun'], bas: ['govde', 'boyun', 'bas'],
  kolSolOmuz: ['govde', 'kolSolOmuz'], kolSagOmuz: ['govde', 'kolSagOmuz'],
  kolSolDirsek: ['govde', 'kolSolOmuz', 'kolSolDirsek'], kolSagDirsek: ['govde', 'kolSagOmuz', 'kolSagDirsek'] };
const DT = 1 / 60;
function cekirdek(f, z) {
  const w = 2 * Math.PI * f, n = Math.min(150, Math.ceil(6 / (Math.min(z, 1) * w) / DT)), h = [];
  const wd = w * Math.sqrt(Math.max(1e-6, 1 - z * z));
  for (let k = 0; k <= n; k++) { const tau = k * DT; h.push(z < 1 ? Math.exp(-z * w * tau) * Math.sin(wd * tau) : tau * Math.exp(-w * tau)); }
  const s = h.reduce((a, b) => a + b, 0); return h.map(v => v / s);
}
const KCACHE = new Map();
// sample(zaman) → o andaki ham poz (ör. Theatre sekansı). ayar: TAKIP_DEFAULT biçiminde. Dönüş: takip uygulanmış poz.
export function takip(sample, t, ayar = {}) {
  const A = { ...TAKIP_DEFAULT, ...ayar }, cur = { ...sample(t) };
  if (!A.takip) return cur;
  const kers = {}; let n = 0;
  for (const g in TAKIP_GRUP) {
    const key = `${A['t' + g + 'F']}|${A['t' + g + 'S']}`;
    if (!KCACHE.has(key)) KCACHE.set(key, cekirdek(A['t' + g + 'F'], A['t' + g + 'S']));
    kers[g] = KCACHE.get(key); n = Math.max(n, kers[g].length);
  }
  const past = []; for (let k = 0; k < n; k++) past.push(k ? sample(Math.max(0, t - k * DT)) : cur);
  // açılar zincir boyunca toplanmış (mutlak) hâlleriyle süzülür: gövde dönünce baş ve kol hemen dönmez, geriden gelip oturur
  const absF = {}, raw = { ...cur };
  for (const g in TAKIP_GRUP) for (const p of TAKIP_GRUP[g]) {
    if (typeof raw[p] !== 'number') continue;
    const ch = ZINCIR[p] || [p], h = kers[g]; let y = 0;
    for (let k = 0; k < h.length; k++) { let x = 0; for (const c of ch) x += past[k][c] ?? 0; y += h[k] * x; }
    absF[p] = y;
    const ust = ch.length > 1 ? absF[ch[ch.length - 2]] : 0;
    cur[p] = raw[p] + ((y - ust) - raw[p]) * A.takip;
  }
  return cur;
}

// ---------------- IK ----------------
// İki kemikli zincir (omuz → dirsek → el). Hedef noktaya ulaşmak için üst kolun ve ön kolun mutlak açılarını verir.
// bukum: +1 dirsek omuz→hedef çizgisinin saat yönü tarafına, −1 öbür tarafa kırılır. Hedef erişilmezse kol hedefe doğru uzanır.
export function ik2(omuz, hedef, l1, l2, bukum = 1) {
  const v = [hedef[0] - omuz[0], hedef[1] - omuz[1]];
  const d = Math.max(Math.abs(l1 - l2) + 1e-3, Math.min(l1 + l2 - 1e-3, Math.hypot(...v)));
  const a = Math.acos(Math.max(-1, Math.min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)))) / R;
  const ust = aci(v) + bukum * a, e = yon(ust), dirsek = [omuz[0] + e[0] * l1, omuz[1] + e[1] * l1];
  return { ust, alt: aci([hedef[0] - dirsek[0], hedef[1] - dirsek[1]]) };
}
export { wrap };

// ---------------- yürüme ----------------
// faz: adım döngüsü (1 = iki adım), genlik 0..1, yon: −1 sola, +1 sağa. Kalça ve kollar zıt salınır, arkadaki bacağın dizi bükülür.
// Ayağı yere bastırma (yereBas) açıkken beden kendiliğinden hafifçe iner kalkar.
export function yuru(P, faz, genlik = 1, yon = 1) {
  if (!genlik) return P;
  const s = Math.sin(2 * Math.PI * faz), c = Math.cos(2 * Math.PI * faz), g = genlik;
  return { ...P,
    bacakSolKalca: P.bacakSolKalca + 24 * g * s, bacakSagKalca: P.bacakSagKalca - 24 * g * s,
    bacakSolDiz: P.bacakSolDiz - 34 * g * Math.max(0, c) * yon, bacakSagDiz: P.bacakSagDiz - 34 * g * Math.max(0, -c) * yon,
    kolSolOmuz: P.kolSolOmuz - 16 * g * s, kolSagOmuz: P.kolSagOmuz + 16 * g * s,
    govde: P.govde + 4 * g * yon };
}
