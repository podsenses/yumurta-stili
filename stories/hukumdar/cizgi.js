// Hükümdar — karakter katmanı (eklemli iskelet). Arka plan ve altyazı: kaynak/render.py (arka/%05d.jpg).
// Karakterler anlatıcı değil, hikâyeyi yaşar; ağızlar kapalı, ses iç ses gibi akar.
//   salon  (grup 1-2)  şövalye hakaret eder, hükümdar tahttan kalkıp bağırır; her bağırışta eli kılıcın ucuna biraz daha yaklaşır, sonunda dokunur
//   bilge  (grup 3)    bilge taşta sakin oturur; şövalyenin öfke balonları karşılık bulamaz, ona döner, karalama öfke onu boynuna kadar boğar
//   ev     (grup 4)    hükümdar başkasının ateşinden yanan bir dal alır, evine taşır, ısınır; ateş evi yakar, geriye kül kalır
//   zincir (grup 5-6)  şövalye zinciri her çektiğinde hükümdar sarsılır (tepki); sonra durur, ayaklarını basar, zinciri koparır (tavır)
// Bütün pozlar zamanın saf fonksiyonu; gecikmeli takip (hareket.js) bu fonksiyonların geçmişine bakar.
import { drawIskelet as _cizIskelet, inkLine, DEFAULT, INK } from '/engine/src/iskelet.js';
import { takip, yuru } from '/engine/src/hareket.js';
import { duyguyuIsle as _dI } from '/engine/src/duygu.js';
// Titreme yok (Mehmet 2026-12-08): iskelet çizgisi sabit (titreme 0), tohum sabit; ?kaynama=1 eski kaynayan çizgi
const KAYNAMA = new URLSearchParams(location.search).get('kaynama') === '1';
const drawIskelet = (g, p, o) => _cizIskelet(g, KAYNAMA ? p : { ...p, titreme: 0 }, o);
const duyguyuIsle = P => ({ ..._dI(P), agiz: 0 });          // ağız hep kapalı (iç ses)
const DIR = new URL('.', import.meta.url).pathname;
const S = await (await fetch(DIR + 'sahne.json')).json();
export const NAME = 'hukumdar', FPS = S.FPS, DUR = S.DUR;
const { T, C, E, OY, FLOOR, EV, KOPMA } = S;
const GOLD = '#cda037', BLUE = '#2f6db5', WOOD = '#78543a', STEEL = '#8d99a5', FIREC = '#e26c34', FIREL = '#eed280', PAPER = '#f4eddd';
const cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), seg = (t, a, b) => b > a ? cl((t - a) / (b - a)) : +(t >= a);
const ease = x => (x = cl(x), x * x * (3 - 2 * x)), lerp = (a, b, x) => a + (b - a) * x;
const an = (L, t) => { if (t <= L[0][0]) return L[0][1]; for (let i = 1; i < L.length; i++) if (t <= L[i][0]) return lerp(L[i - 1][1], L[i][1], ease((t - L[i - 1][0]) / (L[i][0] - L[i - 1][0]))); return L[L.length - 1][1]; };
const rng = seed => { let s = (Math.abs(Math.floor(seed)) * 7919 + 13) % 2147483647 || 1; return () => (s = (s * 16807) % 2147483647) / 2147483647 - .5; };
// darbe: s anında hızla yükselir, sönerek iner (bağırış, sarsılma)
const darbe = (t, s, k = .35) => t < s ? 0 : (1 - Math.exp(-(t - s) / .05)) * Math.exp(-(t - s) / k);
const darbeler = (t, L, k) => L.reduce((a, s) => a + darbe(t, s, k), 0);
const R = Math.PI / 180, yon = a => [Math.sin(a * R), -Math.cos(a * R)];
// sahne görünürlüğü: render.py sahneleri 0.5 sn karıştırır, karakterler de aynı anda solar
const gorun = (t, a, b) => (a <= 0 ? 1 : ease(seg(t, a, a + .5))) * (b == null ? 1 : 1 - ease(seg(t, b, b + .5)));

// ---------------- oturma ↔ ayakta ----------------
const OTUR = { bacakSolKalca: -90, bacakSagKalca: -86, bacakSolDiz: 90, bacakSagDiz: 86, ayakSol: -180, ayakSag: 0 };
const AYAK = { bacakSolKalca: 10, bacakSagKalca: -10, bacakSolDiz: 0, bacakSagDiz: 0, ayakSol: 0, ayakSag: 0 };
const bacak = k => Object.fromEntries(Object.keys(OTUR).map(p => [p, lerp(OTUR[p], AYAK[p], k)]));

// ---------------- eşyalar ----------------
function tac(g, J, boil, a = 1) {                       // başın üstünde, başla birlikte döner
  g.save(); g.translate(...J.bas); g.rotate(J.basAci * R); g.scale(J.olcek, J.olcek);
  const r = rng(boil + 5), j = () => r() * 2.2;
  const P = [[-44, -52], [-50, -104], [-24, -76], [0, -112], [24, -76], [50, -104], [44, -52]].map(([x, y]) => [x + j(), y + j()]);
  g.beginPath(); P.forEach((p, i) => i ? g.lineTo(...p) : g.moveTo(...p)); g.closePath();
  g.fillStyle = GOLD; g.globalAlpha *= a; g.fill(); g.strokeStyle = INK; g.lineWidth = 6; g.lineJoin = 'round'; g.stroke();
  for (const [x, y] of [[-50, -104], [0, -112], [50, -104]]) { g.beginPath(); g.arc(x, y - 6, 7, 0, 6.29); g.fillStyle = '#f3dc90'; g.fill(); g.lineWidth = 3.5; g.stroke(); }
  g.restore();
}
function migfer(g, J, boil, yuz) {                      // gözleri açıkta bırakan yuvarlak miğfer, arkaya kıvrılan sorguç
  g.save(); g.translate(...J.bas); g.rotate(J.basAci * R); g.scale(J.olcek, J.olcek);
  const r = rng(boil + 9);
  g.beginPath(); g.moveTo(-66, -24); g.arc(0, 0, 70, Math.PI + .35, -.35); g.closePath();
  g.fillStyle = '#c3cad1'; g.fill(); g.strokeStyle = INK; g.lineWidth = 7; g.lineJoin = 'round'; g.stroke();
  inkLine(g, [[-62 + r() * 2, -32], [62 + r() * 2, -32]], 4, .8, r);
  inkLine(g, [[0 + yuz * 20, -70], [0 + yuz * 22, -30]], 3.5, .6, r);
  const s = -Math.sign(yuz || -1);                        // sorguç: yüzün tersine kıvrılır
  g.strokeStyle = '#b5483c'; g.lineWidth = 13; g.lineCap = 'round'; g.beginPath(); g.moveTo(0, -72);
  g.quadraticCurveTo(s * 40 + r() * 3, -132, s * 92, -92 + r() * 3); g.stroke();
  g.restore();
}
function sakal(g, J, boil, yuz, col = '#99948c') {
  const h = J.bas, s = J.olcek, rr = rng(boil + 3);
  for (let k = 0; k < 6; k++) inkLine(g, [[h[0] + (-20 + yuz * 18 + k * 8) * s, h[1] + 44 * s], [h[0] + (-16 + yuz * 26 + k * 7) * s, h[1] + 112 * s]], 4, .7, rr, col);
}
function kilic(g, J, sol, L, boil, parilti = 0) {         // eldeki kılıç: ön kol doğrultusunda
  const a = (sol ? J.kolSolAltAci : J.kolSagAltAci) * R, d = [Math.sin(a), -Math.cos(a)], n = [-d[1], d[0]], h = sol ? J.elSol : J.elSag, s = J.olcek;
  const uc = [h[0] + d[0] * L * s, h[1] + d[1] * L * s], kab = [h[0] - d[0] * 26 * s, h[1] - d[1] * 26 * s], k0 = [h[0] + d[0] * 14 * s, h[1] + d[1] * 14 * s];
  if (parilti > 0) { const gr = g.createRadialGradient(...uc, 0, ...uc, 70 * parilti); gr.addColorStop(0, `rgba(47,109,181,${.55 * parilti})`); gr.addColorStop(1, 'rgba(47,109,181,0)'); g.fillStyle = gr; g.beginPath(); g.arc(...uc, 70 * parilti, 0, 6.29); g.fill(); }
  g.lineCap = 'round';
  g.strokeStyle = INK; g.lineWidth = 12; g.beginPath(); g.moveTo(...k0); g.lineTo(...uc); g.stroke();
  g.strokeStyle = parilti > .3 ? '#7fa6d6' : STEEL; g.lineWidth = 6; g.beginPath(); g.moveTo(...k0); g.lineTo(uc[0] - d[0] * 4, uc[1] - d[1] * 4); g.stroke();
  g.strokeStyle = WOOD; g.lineWidth = 9; g.beginPath(); g.moveTo(...kab); g.lineTo(...k0); g.stroke();
  g.strokeStyle = INK; g.lineWidth = 8; g.beginPath(); g.moveTo(k0[0] + n[0] * 26 * s, k0[1] + n[1] * 26 * s); g.lineTo(k0[0] - n[0] * 26 * s, k0[1] - n[1] * 26 * s); g.stroke();
  return uc;
}
function alev(g, x, y, h, t, seed) {                     // render.py'deki alevin JS hâli (meşale)
  for (const [col, k] of [[FIREC, 1], [FIREL, .55]]) {
    const hh = h * k, ww = hh * .42, sw = Math.sin(t * 9 + seed) * ww * .35 + Math.sin(t * 15.3 + seed * 2) * ww * .15;
    g.beginPath();
    for (let i = 0; i <= 18; i++) {
      const u = i / 18 * Math.PI * 2, px = Math.sin(u) * ww * (1 - .25 * Math.cos(u)), py = -hh * .5 * (1 - Math.cos(u)), lean = Math.pow(-py / hh, 1.6) * sw;
      const p = [x + px * (1 + py / hh * .55) + lean, y + py * .9]; i ? g.lineTo(...p) : g.moveTo(...p);
    }
    g.closePath(); g.fillStyle = col; g.fill(); if (k === 1) { g.strokeStyle = 'rgba(43,38,34,.8)'; g.lineWidth = 4; g.stroke(); }
  }
}
function mesale(g, el, t, ang = 0) {                     // yanan dal: el ortasından tutulur
  const d = yon(ang), a = [el[0] - d[0] * 30, el[1] - d[1] * 30], b = [el[0] + d[0] * 95, el[1] + d[1] * 95];
  g.strokeStyle = WOOD; g.lineWidth = 8; g.lineCap = 'round'; g.beginPath(); g.moveTo(...a); g.lineTo(...b); g.stroke();
  alev(g, b[0] + 2, b[1] + 2, 54 + 6 * Math.sin(t * 8), t, 77);
}
// öfke balonu: tırtıklı balon, içinde #@%! (ağız kapalı: söz değil, öfkenin kendisi)
function balon(g, c, r, kaynak, a, seed, yazi, dolu = 0) {
  if (a <= 0 || r < 4) return;
  const rr = rng(seed), n = 16, P = [];
  for (let i = 0; i < n; i++) { const u = i / n * Math.PI * 2, k = i % 2 ? .74 : 1; P.push([c[0] + Math.cos(u) * r * k * (1 + .06 * rr()), c[1] + Math.sin(u) * r * .8 * k * (1 + .06 * rr())]); }
  g.save(); g.globalAlpha *= a;
  if (kaynak) {                                           // kuyruk: konuşana doğru üç küçük çizgi
    const v = [kaynak[0] - c[0], kaynak[1] - c[1]], L = Math.hypot(...v), u = [v[0] / L, v[1] / L];
    for (let i = 0; i < 3; i++) { const q = [c[0] + u[0] * (r + 14 + i * 22), c[1] + u[1] * (r * .8 + 10 + i * 20)]; inkLine(g, [[q[0] - 7, q[1] - 7], [q[0] + 7, q[1] + 7]], 4, .5, rr); }
  }
  g.beginPath(); P.forEach((p, i) => i ? g.lineTo(...p) : g.moveTo(...p)); g.closePath();
  g.fillStyle = dolu > 0 ? `rgb(${Math.round(lerp(246, 60, dolu))},${Math.round(lerp(240, 54, dolu))},${Math.round(lerp(227, 50, dolu))})` : '#f6f0e3';
  g.fill(); g.strokeStyle = INK; g.lineWidth = 6; g.lineJoin = 'round'; g.stroke();
  g.fillStyle = dolu > .5 ? '#f6f0e3' : INK; g.font = `${Math.round(r * .62)}px "Patrick Hand"`; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.fillText(yazi, c[0], c[1] + r * .04);
  g.restore();
}
// zincir: p'den q'ya sarkan halkalar; gergin = 0 sarkık, 1 dümdüz (ve titrer)
function zincir(g, p, q, sark, boil, tit = 0) {
  const L = Math.hypot(q[0] - p[0], q[1] - p[1]), n = Math.max(3, Math.round(L / 22)), rr = rng(boil + 17), pts = [];
  for (let i = 0; i <= n; i++) { const u = i / n; pts.push([lerp(p[0], q[0], u), lerp(p[1], q[1], u) + sark * 4 * u * (1 - u) + tit * Math.sin(u * Math.PI) * rr() * 6]); }
  halkalar(g, pts);
}
function halkalar(g, pts) {
  g.strokeStyle = INK; g.lineCap = 'round';
  for (let i = 0; i < pts.length - 1; i++) {
    const a = pts[i], b = pts[i + 1], m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], ang = Math.atan2(b[1] - a[1], b[0] - a[0]);
    g.save(); g.translate(...m); g.rotate(ang);
    if (i % 2) { g.lineWidth = 5; g.beginPath(); g.ellipse(0, 0, 15, 8, 0, 0, 6.29); g.stroke(); }
    else { g.lineWidth = 6; g.beginPath(); g.moveTo(-14, 0); g.lineTo(14, 0); g.stroke(); }
    g.restore();
  }
}
// karalama öfke: yerden yükselen, dalgalı üst kenarlı mürekkep karalaması (şövalyeyi boğar)
function karalama(g, x, w, ust, t, boil) {
  if (ust >= FLOOR - 4) return;
  const rr = rng(boil + 23), top = u => ust + 12 * Math.sin(u * .045 + t * 5) + 6 * Math.sin(u * .11 - t * 7);
  g.save(); g.beginPath(); g.moveTo(x - w, FLOOR + 4);
  for (let u = x - w; u <= x + w; u += 10) g.lineTo(u, top(u) + Math.max(0, Math.abs(u - x) - w + 60) * .8);
  g.lineTo(x + w, FLOOR + 4); g.closePath();
  g.fillStyle = 'rgba(43,38,34,.30)'; g.fill(); g.clip();
  g.strokeStyle = 'rgba(43,38,34,.82)'; g.lineWidth = 5; g.lineJoin = 'round';
  for (let y = FLOOR; y > ust - 30; y -= 16) {             // zikzak satırlar
    g.beginPath(); g.moveTo(x - w, y);
    for (let u = x - w; u <= x + w; u += 26) g.lineTo(u + rr() * 8, y + (((u / 26) | 0) % 2 ? -22 : 0) + rr() * 6);
    g.stroke();
  }
  g.restore();
  g.strokeStyle = INK; g.lineWidth = 7; g.beginPath();
  for (let u = x - w + 30; u <= x + w - 30; u += 10) u === x - w + 30 ? g.moveTo(u, top(u)) : g.lineTo(u, top(u));
  g.stroke();
}
function kivilcim(g, c, t, t0, n = 16, col = GOLD) {
  const k = t - t0; if (k < 0 || k > 1.1) return; const rr = rng(91);
  for (let i = 0; i < n; i++) {
    const a = i / n * Math.PI * 2 + rr(), v = 260 + 260 * (rr() + .5), p = [c[0] + Math.cos(a) * v * k, c[1] + Math.sin(a) * v * k + 520 * k * k];
    g.strokeStyle = col; g.globalAlpha = 1 - k / 1.1; g.lineWidth = 6; g.lineCap = 'round';
    g.beginPath(); g.moveTo(...p); g.lineTo(p[0] - Math.cos(a) * 18, p[1] - Math.sin(a) * 18 - 520 * k * .06); g.stroke();
  }
  g.globalAlpha = 1;
}

// ======================= SAHNE 1: SALON (grup 1-2) =======================
const KX = 790, TIP = [562, 1000];                        // şövalye ve kılıcının ucu
const HAK = [C[0][1] + .15, C[0][1] + .85, C[0][1] + 1.55];          // şövalyenin hakaretleri
const BAG = [C[0][2], C[0][2] + .6, C[0][2] + 1.2];                  // hükümdarın bağırışları
const KALK = [C[0][2] - .7, C[0][2] + .05], YURU1 = [C[0][2] + .1, C[0][2] + 1.5];
const DOKUN = C[1][1] + .35;                              // "kendi elini" → el kılıcın ucuna değer
const hkX1 = t => lerp(S.THRONE_X, 412, ease(seg(t, ...YURU1)));
function hukumdar1Poz(t) {
  const x = hkX1(t), v = (hkX1(t + .05) - hkX1(t - .05)) / .1, kalk = ease(seg(t, ...KALK)), j = darbeler(t, BAG, .3);
  // el: her bağırışta kılıca biraz daha uzanır; ikinci grupta yavaşça uca değer, sonra geri çekilir
  const k = BAG.filter(s => t > s).length, hx = [x + 70, 470, 506, 532][k], hy = [1000, 965, 978, 988][k];
  const deg = ease(seg(t, T[1] + .2, DOKUN)), geri = ease(seg(t, E[1] + .5, E[1] + 1.8));
  let HX = lerp(hx, TIP[0] - 12, deg), HY = lerp(hy, TIP[1] + 2, deg);
  HX = lerp(HX, x + 55, geri); HY = lerp(HY, 965, geri);
  const P = { ...DEFAULT, x, y: FLOOR, yereBas: 1, olcek: .66, kalinlik: 13, ...bacak(kalk),
    govde: 10 * j + 4 * kalk, boyun: 6 * j, yuzYon: .65, bakisX: .6, bakisY: lerp(0, .45, Math.max(deg * seg(t, DOKUN, DOKUN + .3), geri)),
    bas: 10 * geri, nefes: .6, nefesHiz: .3,
    kolSagIK: ease(seg(t, BAG[0] - .3, BAG[0])), kolSagHX: HX, kolSagHY: HY, kolSagBukum: 1,
    d_kizgin: an([[0, 0], [1.4, .45], [C[0][2], 1], [T[1] + .3, 1], [DOKUN, .1]], t),
    d_saskin: an([[DOKUN - .25, 0], [DOKUN + .1, 1], [E[1] + .6, 1], [E[1] + 1.4, .2]], t),
    d_uzgun: an([[E[1] + .6, 0], [E[1] + 1.6, .6]], t) };
  return yuru(P, (x - S.THRONE_X) / 92, cl(Math.abs(v) / 260), 1);
}
function sovalye1Poz(t) {
  const j = darbeler(t, HAK, .3), kalk = ease(seg(t, C[0][1] - .1, C[0][1] + .4));
  return { ...DEFAULT, x: KX, y: FLOOR, yereBas: 1, olcek: .66, kalinlik: 13, yuzYon: -.65, bakisX: -.6, nefes: .55,
    govde: -9 * j, boyun: -5 * j,
    kolSolIK: 1, kolSolHX: lerp(650, TIP[0], kalk), kolSolHY: lerp(1190, TIP[1], kalk), kolSolBukum: -1, kolSolUzanti: 190,
    kolSagOmuz: -30 - 70 * kalk * (1 - ease(seg(t, BAG[0], BAG[0] + .6))) - 25 * j, kolSagDirsek: 30 + 90 * kalk * (1 - ease(seg(t, BAG[0], BAG[0] + .6))),
    d_kizgin: an([[0, .3], [C[0][1], 1], [BAG[0], 1], [BAG[0] + .6, .35]], t),
    d_mutlu: an([[BAG[0] + .2, 0], [BAG[0] + .8, .45], [DOKUN, .7]], t) };
}
function salon(g, t, boil) {
  const al = gorun(t, 0, T[2]); if (al <= 0) return;
  g.save(); g.globalAlpha = al * ease(seg(t, .3, 1.1));
  const kp = takip(s => duyguyuIsle(sovalye1Poz(Math.max(0, s))), t), now = sovalye1Poz(t); kp.kolSolHX = now.kolSolHX; kp.kolSolHY = now.kolSolHY;
  const KJ = drawIskelet(g, kp, { seed: boil + 20, t });
  migfer(g, KJ, boil, -.65);
  const temas = ease(seg(t, DOKUN - .15, DOKUN + .1)) * (1 - ease(seg(t, E[1] + 1.2, E[1] + 2.2)));
  const parilti = Math.max(.35 * ease(seg(t, T[1], T[1] + .8)) * (1 - temas), temas) * (1 - ease(seg(t, E[1] + 1.2, E[1] + 2.2)));
  kilic(g, KJ, true, 190, boil, parilti);
  const hp = takip(s => duyguyuIsle(hukumdar1Poz(Math.max(0, s))), t);
  const HJ = drawIskelet(g, hp, { seed: boil + 1, t });
  tac(g, HJ, boil);
  if (temas > 0 && t < DOKUN + .7) kivilcim(g, TIP, t, DOKUN, 9, BLUE);
  // balonlar: şövalyeninkiler sola yukarı, hükümdarınkiler sağa yukarı; hükümdarınki her seferinde büyür
  const ust = J => [J.bas[0], J.bas[1] - 60];
  HAK.forEach((s, i) => { const k = t - s; if (k < 0 || k > 1.7) return;
    const c = [[640, 620], [700, 520], [610, 700]][i]; balon(g, [c[0], c[1] - 20 * k], 72 * ease(k / .2), ust(KJ), 1 - seg(k, 1.3, 1.7), 40 + i, ['#@!', '%&!', '×#?'][i]); });
  BAG.forEach((s, i) => { const k = t - s; if (k < 0 || k > 1.9) return;
    const c = [[470, 640], [430, 520], [520, 410]][i]; balon(g, [c[0], c[1] - 16 * k], [82, 104, 130][i] * ease(k / .18), ust(HJ), 1 - seg(k, 1.4, 1.9), 50 + i, ['!!!', '#@!!', '%&#!!'][i]); });
  g.restore();
}

// ======================= SAHNE 2: BİLGE (grup 3) =======================
const BX = S.STONE_X, KX2 = 770, T2 = T[2];
const HAK2 = [T2 + .05, T2 + .65, T2 + 1.25, T2 + 1.85];
const DON = C[2][1], BOG = [C[2][1] + .1, E[2] + .5];      // balonlar geri döner; karalama yükselir
const BALON2 = [[560, 600], [600, 470], [540, 720], [650, 560]];
function bilgePoz(t, x = BX, otur = 1) {
  const izle = ease(seg(t, C[2][2] - .2, C[2][2] + .4));
  return { ...DEFAULT, x, y: FLOOR, yereBas: 1, olcek: .62, kalinlik: 12, ...bacak(1 - otur), titreme: 2,
    govde: 4 * otur, yuzYon: .55, bakisX: .55, bakisY: .1, nefes: 1, nefesHiz: .17,
    goz: lerp(.22, .85, izle), gulus: .25,
    kolSagIK: 1, kolSagHX: x + 112, kolSagHY: 1010, kolSagBukum: 1,
    kolSolIK: 1 - izle, kolSolHX: x + 92, kolSolHY: 1150, kolSolBukum: 1,
    d_dusunceli: .7 * izle };
}
function sovalye2Poz(t) {
  const j = darbeler(t, HAK2, .3), kork = ease(seg(t, C[2][2] - .1, C[2][2] + .5)), cir = Math.sin(t * 13) * kork;
  return { ...DEFAULT, x: KX2, y: FLOOR, yereBas: 1, olcek: .66, kalinlik: 13, yuzYon: -.6 * (1 - .6 * kork), bakisX: -.6 * (1 - kork), bakisY: -.3 * kork, nefes: .6,
    govde: -9 * j + 3 * cir, boyun: -5 * j, bas: 4 * cir,
    kolSolIK: 1 - kork, kolSolHX: 640, kolSolHY: 1180, kolSolBukum: -1, kolSolUzanti: 190,
    kolSolOmuz: 150 + 20 * cir, kolSolDirsek: -20,
    kolSagOmuz: -40 - 70 * (1 - kork) - 25 * j - 110 * kork - 15 * cir, kolSagDirsek: 110 * (1 - kork) + 20,
    d_kizgin: 1 - kork, d_korkmus: kork };
}
function sopa(g, el, s, yuk = 520) {                       // bilgenin asası
  const rr = rng(7); inkLine(g, [[el[0] + 4, FLOOR], [el[0], el[1]], [el[0] - 6, el[1] - yuk * s * .55]], 9, .8, rr, WOOD);
  g.strokeStyle = WOOD; g.lineWidth = 9; g.beginPath(); g.arc(el[0] - 6 - 16, el[1] - yuk * s * .55, 16, 0, Math.PI, true); g.stroke();
}
function bilgeSahne(g, t, boil) {
  const al = gorun(t, T2, T[3]); if (al <= 0) return;
  g.save(); g.globalAlpha = al;
  const bp = takip(s => duyguyuIsle(bilgePoz(Math.max(T2, s))), t);
  const BJ = drawIskelet(g, bp, { seed: boil + 30, t, col: '#4a4540' });
  sakal(g, BJ, boil, .55); sopa(g, BJ.elSag, BJ.olcek);
  const kp = takip(s => duyguyuIsle(sovalye2Poz(Math.max(T2, s))), t);
  const KJ = drawIskelet(g, kp, { seed: boil + 20, t });
  migfer(g, KJ, boil, kp.yuzYon);
  kilic(g, KJ, true, 190, boil, 0);
  // balonlar bilgeye doğru gider ama yarı yolda durur (karşılık yok); sonra şövalyeye döner, etrafında döner, kararır ve batar
  const merkez = [KX2, KJ.bas[1] - 40];
  HAK2.forEach((s, i) => {
    const k = t - s; if (k < 0) return;
    let c = [lerp(merkez[0] - 80, BALON2[i][0], ease(k / .6)), lerp(merkez[1] - 60, BALON2[i][1], ease(k / .6))];
    const d = ease(seg(t, DON + .15 * i, DON + .15 * i + .9)), bat = ease(seg(t, BOG[0] + .9 + .2 * i, BOG[1] - .3 + .15 * i));
    const aci = t * 2.4 + i * Math.PI / 2, rad = lerp(150, 70, bat);
    const yor = [merkez[0] + Math.cos(aci) * rad, merkez[1] + Math.sin(aci) * rad * .55 + 330 * bat];
    c = [lerp(c[0], yor[0], d), lerp(c[1], yor[1], d)];
    balon(g, c, lerp(70, 42, d) * ease(k / .2), d < .3 ? [KJ.bas[0], KJ.bas[1] - 60] : null, 1 - bat, 60 + i, ['#@!', '%&!', '#?!', '@%!'][i], d * .9);
  });
  const ust = lerp(FLOOR, 905, ease(seg(t, ...BOG)) ** 1.2);
  karalama(g, KX2, 150, ust, t, boil);
  g.restore();
}

// ======================= SAHNE 3: EV (grup 4) =======================
const T3 = T[3], EVX = [318, 672], GERI = [C[3][2] + .2, C[3][2] + 1.0], HX = S.HEARTH[0], DAL = S.STICK[1];
function evX(t) {
  if (t < EV.yuru1 + .1) return lerp(EVX[0], EVX[1], ease(seg(t, EV.yuru0, EV.yuru1)));
  return lerp(EVX[1], 470, ease(seg(t, ...GERI)));
}
function hukumdar3Poz(t) {
  const x = evX(t), v = (evX(t + .05) - evX(t - .05)) / .1, don = ease(seg(t, EV.yuru0 - .25, EV.yuru0 + .1));
  const uzan = ease(seg(t, EV.al - .45, EV.al)) * (1 - ease(seg(t, EV.al + .05, EV.al + .45)));
  const at = ease(seg(t, EV.birak - .4, EV.birak - .05)) * (1 - ease(seg(t, EV.birak + .1, EV.birak + .5)));
  const isin = ease(seg(t, EV.birak + .25, EV.birak + .6)) * (1 - ease(seg(t, EV.yan - .05, EV.yan + .25)));
  const kork = ease(seg(t, EV.yan - .05, EV.yan + .3)) * (1 - ease(seg(t, EV.coz, EV.coz + .6)));
  const uzg = ease(seg(t, EV.coz - .1, EV.coz + .8));
  const ov = Math.sin(t * 9) * 10 * isin;                 // eller ateşin üstünde ovuşturur
  // sol el: dalı alır, taşır, ocağa atar; sonra iki el ateşte ısınır
  let LX = lerp(x - 70, DAL[0], uzan), LY = lerp(1000, DAL[1] + 4, uzan);
  if (t > EV.al) { LX = lerp(x - 40, x + 60, don); LY = lerp(985, 1000, don); }
  LX = lerp(LX, HX - 40, at); LY = lerp(LY, 1080, at);
  LX = lerp(LX, HX - 40 + ov, isin); LY = lerp(LY, 1078, isin);
  const P = { ...DEFAULT, x, y: FLOOR, yereBas: 1, olcek: .66, kalinlik: 13,
    yuzYon: lerp(-.6, .62, don), bakisX: lerp(-.6, .6, don), bakisY: lerp(.3 * uzan, .5, isin) + .5 * uzg,
    govde: -18 * uzan + 16 * at + 22 * isin - 8 * kork + 6 * uzg, boyun: 8 * isin + 10 * uzg, bas: 8 * uzg, nefes: .6,
    kolSolIK: t < EV.birak + .6 ? 1 : isin, kolSolHX: LX, kolSolHY: LY, kolSolBukum: 1,
    kolSagIK: isin, kolSagHX: HX - 14 + ov, kolSagHY: 1074, kolSagBukum: 1,
    gozMutlu: .7 * isin, goz: 1 - .35 * uzg,
    d_mutlu: .2 + .6 * isin - .2 * uzg, d_korkmus: kork, d_uzgun: uzg };
  if (v < -30) { P.yuzYon = .62; }                          // geri geri kaçarken ateşe bakmaya devam eder
  return yuru(P, (x - EVX[0]) / 92, cl(Math.abs(v) / 260), v < 0 ? -1 : 1);
}
function evSahne(g, t, boil) {
  const al = gorun(t, T3, T[4]); if (al <= 0) return;
  g.save(); g.globalAlpha = al;
  const hp = takip(s => duyguyuIsle(hukumdar3Poz(Math.max(T3, s))), t), now = hukumdar3Poz(t);
  if (now.kolSolIK >= 1) { hp.kolSolHX = now.kolSolHX; hp.kolSolHY = now.kolSolHY; }
  const HJ = drawIskelet(g, hp, { seed: boil + 1, t });
  tac(g, HJ, boil);
  if (t >= EV.al && t < EV.birak - .1) mesale(g, HJ.elSol, t, lerp(20, 8, seg(t, EV.yuru0, EV.yuru1)));
  else if (t >= EV.birak - .1 && t < EV.birak) {            // ocağa düşen dal
    const k = seg(t, EV.birak - .1, EV.birak), p = [lerp(HJ.elSol[0], HX, k), lerp(HJ.elSol[1], S.HEARTH[1] - 60, k)];
    mesale(g, p, t, lerp(10, 70, k));
  }
  g.restore();
}

// ======================= SAHNE 4: ZİNCİR (grup 5-6) =======================
const T4 = T[4], T5 = T[5], ZX = 300, SX = 818;
const CEK = [T4 + .2, T4 + .9, C[4][1] + .45, C[4][1] + 1.15];        // tepki: her çekişte sarsılır
const CEK2 = [C[4][2] + .35, C[4][2] + 1.05];                          // tavır: çeker ama hükümdar kıpırdamaz
const GER = [T5 + .05, KOPMA], DUZ = C[5][1] + .1, BIRAK = C[5][1] + .55, TAC = [C[5][1] + .7, C[5][1] + 1.6];
const zX = t => ZX + 26 * CEK.reduce((a, s) => a + ease(seg(t, s + .02, s + .3)), 0);
const sovX = t => SX + 70 * ease(seg(t, KOPMA, KOPMA + .45));
function hukumdar4Poz(t) {
  const x = zX(t), v = (zX(t + .05) - zX(t - .05)) / .1, j = darbeler(t, CEK, .32), dur = ease(seg(t, C[4][2] - .1, C[4][2] + .3));
  const ger = ease(seg(t, GER[0], GER[0] + .5)) * (1 - ease(seg(t, KOPMA, KOPMA + .5))), kop = darbe(t, KOPMA, .35);
  const duz = ease(seg(t, DUZ, DUZ + .6)), tacK = Math.sin(Math.PI * seg(t, ...TAC)), donus = ease(seg(t, E[5] + 1.4, E[5] + 2.6));
  const tir = Math.sin(t * 31) * ger;
  const P = { ...DEFAULT, x, y: FLOOR, yereBas: 1, olcek: .66, kalinlik: 13,
    bacakSolKalca: 10 + 18 * ger, bacakSagKalca: -10 - 16 * ger, bacakSolDiz: 0, bacakSagDiz: 12 * ger,
    yuzYon: lerp(.62, .15, donus), bakisX: lerp(.6, .1, donus), bakisY: -.1 * duz,
    govde: 16 * j - 16 * ger - 14 * kop + 1.5 * tir, boyun: 8 * j - 4 * ger, bas: -5 * duz, nefes: .6 + .3 * duz, nefesHiz: .3,
    kolSagIK: 1 - ease(seg(t, BIRAK, BIRAK + .5)), kolSagHX: x + 135 + 34 * j - 45 * ger + 3 * tir, kolSagHY: 995 + 30 * kop, kolSagBukum: 1,
    kolSolIK: tacK, kolSolHX: x - 10, kolSolHY: 812, kolSolBukum: -1,
    goz: 1 - .9 * Math.sin(Math.PI * seg(t, C[4][2] + .05, C[4][2] + .75)),
    d_korkmus: an([[T4 - .1, .2], [T4 + .3, .85], [C[4][2] - .1, .85], [C[4][2] + .4, 0]], t),
    d_kizgin: .35 * dur * (1 - duz), d_mutlu: .25 * dur + .6 * duz };
  return yuru(P, (x - ZX) / 92, cl(Math.abs(v) / 200), 1);
}
function sovalye4Poz(t) {
  const j = darbeler(t, [...CEK, ...CEK2], .28), kop = ease(seg(t, KOPMA, KOPMA + .45)), sas = ease(seg(t, KOPMA, KOPMA + .3));
  const ger = ease(seg(t, GER[0], GER[0] + .5)) * (1 - kop), x = sovX(t);
  return { ...DEFAULT, x, y: FLOOR, yereBas: 1, olcek: .66, kalinlik: 13, yuzYon: -.6, bakisX: -.6, nefes: .55,
    govde: 12 * j + 14 * ger + 22 * darbe(t, KOPMA, .5) - 4 * kop, bacakSolKalca: 10 + 14 * ger, bacakSagKalca: -10 - 18 * ger,
    kolSolIK: 1 - ease(seg(t, KOPMA + .9, KOPMA + 1.6)), kolSolHX: 690 + 60 * j + 30 * ger + 50 * kop, kolSolHY: 1000, kolSolBukum: -1,
    kolSagOmuz: -14, kolSagDirsek: 4,
    d_kizgin: an([[T4, .7], [C[4][2] + .4, .9], [KOPMA, .9], [KOPMA + .2, 0]], t), d_saskin: an([[KOPMA, 0], [KOPMA + .25, 1], [E[5] + .5, .8], [E[5] + 1.4, 0]], t),
    d_uzgun: an([[E[5] + .5, 0], [E[5] + 1.4, .7]], t) };
}
function bilge4Poz(t) {
  const P = { ...bilgePoz(t, 132, 0), goz: .85, gulus: .3, kolSolIK: 0, d_dusunceli: 0, yuzYon: .5,
    kolSagHX: 132 + 92, kolSagHY: 1000, d_mutlu: an([[C[5][1] + .4, 0], [C[5][1] + 1.2, .8]], t) };
  P.bas += 12 * Math.sin(Math.PI * seg(t, C[5][1] + .9, C[5][1] + 1.5)) + 10 * Math.sin(Math.PI * seg(t, C[5][1] + 1.6, C[5][1] + 2.2));   // iki kez başını eğer
  return P;
}
function sarkanZincir(g, el, t, t0, n, yonX, boil) {         // kopan yarı: elden sallanarak sarkar
  const k = t - t0, th = 1.2 * yonX * Math.exp(-k * 2.2) * Math.cos(k * 7) * 1 + .05 * yonX, pts = [];
  for (let i = 0; i <= n; i++) pts.push([el[0] + Math.sin(th) * 22 * i, el[1] + Math.cos(th) * 22 * i]);
  halkalar(g, pts);
}
function zincirSahne(g, t, boil) {
  const al = gorun(t, T4, null); if (al <= 0) return;
  const son = 1 - .85 * seg(t, DUR - 1, DUR - .2);
  g.save(); g.globalAlpha = al * son;
  const ba = ease(seg(t, T5 + .2, T5 + 1.2));
  if (ba > 0) {
    g.save(); g.globalAlpha *= ba;
    const bp = takip(s => duyguyuIsle(bilge4Poz(Math.max(T5, s))), t);
    const BJ = drawIskelet(g, bp, { seed: boil + 30, t, col: '#4a4540' });
    sakal(g, BJ, boil, .5); sopa(g, BJ.elSag, BJ.olcek, 470);
    g.restore();
  }
  const kp = takip(s => duyguyuIsle(sovalye4Poz(Math.max(T4, s))), t);
  const KJ = drawIskelet(g, kp, { seed: boil + 20, t });
  migfer(g, KJ, boil, -.6);
  kilic(g, KJ, false, 170, boil, 0);
  const hp = takip(s => duyguyuIsle(hukumdar4Poz(Math.max(T4, s))), t);
  const HJ = drawIskelet(g, hp, { seed: boil + 1, t });
  tac(g, HJ, boil);
  // zincir: bilekten şövalyenin eline. Çekişte gerilir, tavırda gergin titrer, KOPMA'da ortadan kopar
  const p = HJ.elSag, q = KJ.elSol;
  if (t < KOPMA) {
    const ger = Math.max(cl(darbeler(t, [...CEK, ...CEK2], .3) * 1.6), ease(seg(t, GER[0], GER[0] + .5)));
    zincir(g, p, q, lerp(70, 4, ger), boil, ease(seg(t, GER[0] + .3, KOPMA)));
  } else {
    const L = Math.hypot(q[0] - p[0], q[1] - p[1]), n = Math.max(2, Math.round(L / 44));
    if (t < BIRAK) sarkanZincir(g, p, t, KOPMA, n, 1, boil);
    else {                                                    // bırakılan yarı düşer ve yerde kalır
      const k = t - BIRAK, y0 = Math.min(FLOOR - 6, 1000 + 900 * k * k), x0 = ZX + 140;
      const yer = seg(y0, FLOOR - 120, FLOOR - 6), pts = [];
      for (let i = 0; i <= n; i++) pts.push([x0 + 22 * i * yer, y0 - 22 * (n - i) * (1 - yer)]);
      halkalar(g, pts);
    }
    if (t < KOPMA + 1.6) sarkanZincir(g, q, t, KOPMA, n, -1, boil);
    else { const pts = []; for (let i = 0; i <= n; i++) pts.push([sovX(t) - 150 + 22 * i, FLOOR - 6]); halkalar(g, pts); }
    kivilcim(g, [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2], t, KOPMA, 18, GOLD);
  }
  g.restore();
}

// ---------------- kare ----------------
const ARKA = new Map();
async function arka(i) {
  if (!ARKA.has(i)) { const im = new Image(); im.src = `${DIR}arka/${String(i).padStart(5, '0')}.jpg`; await im.decode(); ARKA.set(i, im); }
  const im = ARKA.get(i); ARKA.delete(i - 2); return im;
}
export async function frame(g, t) {
  const i = Math.min(Math.round(t * FPS), Math.floor(DUR * FPS) - 1), boil = KAYNAMA ? Math.floor(t * 8) : 0;   // titreme yok: çizgiler her karede aynı
  g.drawImage(await arka(i), 0, 0);
  g.save(); g.translate(0, OY);
  salon(g, t, boil); bilgeSahne(g, t, boil); evSahne(g, t, boil); zincirSahne(g, t, boil);
  g.restore();
}
