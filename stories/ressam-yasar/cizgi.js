// Ressam — hikâyeyi yaşayan sürüm (ikinci kayıt, 30.7 sn). Ses iç ses gibi akar; ressam kameraya konuşmaz, sahnede oynar.
// 1 tereddüt (fırça tuvale yaklaşır, geri çekilir) · 2 zaman akar, fırça rafta ağ bağlar, ressam yaşlanır · 3–4 sıradan bir genç tek mavi darbe vurur
// 5 hayaldeki altın çerçeve çatlar, dağılır · 6 titreyen elle ilk çizgi · 7 çizgi ufuk olur, güneş doğar.
// Zamanlar ressam-ses2/voice (hizala.py), duygu şiddeti ses yoğunluğundan (ses_ozellik.py).
import { drawIskelet, inkLine, DEFAULT, INK } from '/engine/src/iskelet.js';
import { takip, yuru } from '/engine/src/hareket.js';
import { duyguAnahtar, duyguyuIsle } from '/engine/src/duygu.js';
import { paper } from '/engine/src/kagit.js';
const yukle = async f => (await fetch(`/stories/ressam-ses2/voice/${f}`)).json();
const W = await yukle('words.json'), OZ = await yukle('ozellik.json');
export const NAME = 'ressam-yasar', FPS = 30, DUR = W.duration;
const BLUE = '#2f6db5', GOLD = '#cda037', GOLDL = '#eed280', SUN = '#e8964f';
const ZEMIN = 1520, TUVAL = [600, 820, 300, 400], RAF = 1222, FIRCA_RAF = [570, 665];
const ease = x => x * x * (3 - 2 * x), cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const ilerle = (t, a, b) => ease(cl((t - a) / (b - a)));
const oz = (k, t) => { const a = OZ[k], i = cl(Math.round(t * OZ.fps), 0, a.length - 1); return a[i]; };
const rng = seed => { let s = seed * 7919 + 13; return () => (s = (s * 16807) % 2147483647) / 2147483647 - .5; };

// ---- olay zamanları (sn)
const MAVI = [12.35, 13.2];                    // gencin tek darbesi
const CIZGI = [22.0, 25.6];                    // ressamın ilk çizgisi
const ELDE = t => t < 6.65 ? 'ressam' : t < 11.15 ? 'raf' : t < 13.75 ? 'genc' : t < 21.4 ? 'raf' : 'ressam';
const yolMavi = s => [645 + 145 * s, 1010 - 55 * s + 16 * Math.sin(s * 4)];
const yolCizgi = (s, t) => [630 + 250 * s, 1112 - 6 * s + 4 * Math.sin(t * 11) + 2.5 * Math.sin(t * 17.3 + 1)];

// ---- anahtar kareler: [saniye, değer, geçiş]
const goz = [[0, 1]]; for (let t = 2.1; t < DUR - .5; t += 3.1 + (t * 7 % 1.1)) goz.push([t, 1], [t + .05, 0, 'lin'], [t + .16, 1]);
export const OBJECTS = {
  ressam: { ...DEFAULT, x: 330, y: ZEMIN, yuzYon: .6, bakisX: .8, nefes: .6, kolSagUzanti: 95, kolSagHX: 548, kolSagHY: 1000, titreme: 1.6 },
  genc: { ...DEFAULT, x: 1250, y: ZEMIN, olcek: .88, kalinlik: 9, yuzYon: -.7, bakisX: -.6, nefes: .5, kolSagUzanti: 95, kolSagHX: 665, kolSagHY: RAF, yuruG: 0 },
};
export const KEYS = {
  ressam: {
    ...duyguAnahtar([[.3, 'dusunceli', .9], [1.6, 'korkmus', .5], [2.6, 'dusunceli', .9], [3.5, 'korkmus', .6], [4.6, 'uzgun', .5], [6.0, 'uzgun', 1],
      [9.6, 'saskin', .6], [12.3, 'saskin', 1], [15.2, 'dusunceli', .6], [16.0, 'saskin', .9], [18.3, 'uzgun', .7], [19.6, 'mutlu', .6],
      [21.2, 'dusunceli', .7], [25.8, 'mutlu', 1], [26.9, 'neseli', .9]], .4),
    goz,
    x: [[0, 330], [26.4, 330], [27.4, 285, 'out']], yuruG: [[0, 0], [26.4, 0], [26.55, .7], [27.25, .7], [27.4, 0]],
    kolSagIK: [[0, 0], [1.1, 0], [1.8, .95], [2.2, .95], [2.7, 0], [3.0, 0], [3.6, .97], [4.0, .97], [4.5, 0], [5.9, 0], [6.5, 1], [6.8, 1], [7.2, 0],
      [20.9, 0], [21.45, 1], [25.6, 1], [26.3, 0]],
    kolSagHX: [[0, 548], [3.0, 548], [3.6, 566], [4.5, 566], [5.9, 660], [20.9, 660], [21.45, 665], [22.0, 630]],
    kolSagHY: [[0, 1000], [3.0, 1000], [3.6, 990], [4.5, 990], [5.9, 1215], [20.9, 1215], [21.45, 1220], [22.0, 1112]],
    govde: [[0, 0], [1.1, 0], [1.8, 6], [2.2, 6], [2.7, 0], [3.0, 0], [3.6, 7], [4.0, 7], [4.5, 0], [5.9, 0], [6.5, 20], [7.2, 8], [9.2, 14],
      [15.7, 14], [16.2, 9, 'out'], [18.0, 15], [19.6, 10], [20.9, 10], [21.45, 21], [22.0, 10], [25.6, 10], [26.4, 4], [27.5, 2]],
    boyun: [[0, 0], [6.4, 0], [9.2, 14], [15.7, 14], [16.2, 4, 'out'], [18.0, 12], [20.0, 6], [26.4, 3]],
    bas: [[0, 0], [15.7, 0], [16.1, -10, 'out'], [18.0, -4], [26.4, 0], [27.0, -6]],
    bakisX: [[0, .8], [9.4, .8], [9.9, 1], [15.4, .9], [21.0, .8]],
    bakisY: [[0, .1], [6.0, .1], [9.2, .5], [9.6, .1], [15.5, .1], [16.0, -.8], [18.6, -.8], [19.4, .2], [21.0, .3], [25.8, 0], [27.0, -.2]],
    titreme: [[0, 1.6], [6.4, 1.6], [9.2, 2.3]], nefesHiz: [[0, .28], [6.4, .28], [9.2, .2]],
  },
  genc: {
    ...duyguAnahtar([[9.0, 'neseli', .45], [11.6, 'mutlu', .8], [13.3, 'neseli', .7]], .3),
    goz: [[0, 1], [11.5, 1], [11.55, 0, 'lin'], [11.65, 1]],
    x: [[0, 1250], [9.0, 1250], [10.6, 520, 'lin'], [14.2, 520], [15.8, 1250, 'lin']],
    yuruG: [[0, 0], [9.0, 0], [9.15, 1], [10.45, 1], [10.6, 0], [14.2, 0], [14.35, 1], [15.65, 1], [15.8, 0]],
    yuzYon: [[0, -.7], [10.6, -.7], [10.9, .7]], bakisX: [[0, -.6], [10.6, -.6], [10.9, .7], [13.9, .7], [14.3, .9]],
    kolSagIK: [[0, 0], [10.6, 0], [11.0, 1], [13.9, 1], [14.15, 0]],
    kolSagHX: [[0, 665], [11.3, 665], [11.75, 610], [12.3, 645], [12.35, 645], [13.2, 790], [13.45, 740], [13.9, 665]],
    kolSagHY: [[0, RAF], [11.3, RAF], [11.75, 1090], [12.3, 1010], [12.35, 1010], [13.2, 955], [13.45, 1040], [13.9, RAF]],
    govde: [[0, 0], [10.6, 0], [11.0, 14], [11.4, 2], [13.6, 2], [13.9, 12], [14.15, 0]],
  },
};

let BG;
export function setup() { BG = [1, 2, 3].map(s => paper(s, [239, 231, 215])); }

// ---------------- sahne parçaları ----------------
function pencere(g, t, r) {
  const [x, y, w, h] = [170, 470, 190, 210];
  const gun = t > 5.9 && t < 9.4 ? (t - 5.9) * 1.3 : 0, faz = gun % 1, ac = .5 + .5 * Math.cos(2 * Math.PI * gun);
  const sky = [0, 1, 2].map(i => Math.round([44, 53, 80][i] + ([207, 224, 238][i] - [44, 53, 80][i]) * ac));
  g.fillStyle = `rgb(${sky})`; g.fillRect(x, y, w, h);
  g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip();
  const gx = x + w * (gun ? faz : .7), gy = y + h * (gun ? .75 - .55 * Math.sin(Math.PI * faz) : .3);
  if (ac > .5 || !gun) { g.fillStyle = SUN; g.beginPath(); g.arc(gx, gy, 20, 0, 6.29); g.fill(); }
  else { g.fillStyle = '#f3ecd6'; g.beginPath(); g.arc(gx, gy, 16, 0, 6.29); g.fill(); g.fillStyle = `rgb(${sky})`; g.beginPath(); g.arc(gx + 7, gy - 4, 14, 0, 6.29); g.fill(); }
  g.restore();
  inkLine(g, [[x, y], [x + w, y], [x + w, y + h], [x, y + h], [x, y]], 9, 1.2, r);
  inkLine(g, [[x + w / 2, y], [x + w / 2, y + h]], 6, 1, r); inkLine(g, [[x, y + h / 2], [x + w, y + h / 2]], 6, 1, r);
  inkLine(g, [[x - 14, y + h + 8], [x + w + 14, y + h + 8]], 8, 1, r);
}

function sovale(g, t, r) {
  const [x, y, w, h] = TUVAL, cx = x + w / 2;
  inkLine(g, [[cx, y - 40], [cx - 140, ZEMIN + 10]], 10, 1.4, r);
  inkLine(g, [[cx, y - 40], [cx + 140, ZEMIN + 10]], 10, 1.4, r);
  inkLine(g, [[cx, y - 40], [cx + 30, ZEMIN]], 8, 1.4, r);
  inkLine(g, [[x - 20, RAF + 10], [x + w + 20, RAF + 10]], 10, 1.4, r);
  g.fillStyle = '#fbf8f1'; g.fillRect(x, y, w, h);
  // güneş: çizgi bittikten sonra ufkun arkasından doğar
  const gs = ilerle(t, 25.9, 28.2);
  if (gs > 0) {
    g.save(); g.beginPath(); g.rect(x, y, w, 1108 - y); g.clip();
    const sy = 1150 - 105 * gs; g.fillStyle = SUN; g.beginPath(); g.arc(770, sy, 36, 0, 6.29); g.fill();
    g.strokeStyle = SUN; g.lineWidth = 5; g.globalAlpha = gs;
    for (let i = 0; i < 9; i++) { const a = Math.PI + i / 8 * Math.PI; g.beginPath(); g.moveTo(770 + Math.cos(a) * 50, sy + Math.sin(a) * 50); g.lineTo(770 + Math.cos(a) * 66, sy + Math.sin(a) * 66); g.stroke(); }
    g.restore();
  }
  const yol = (f, D, col, lw) => { const s1 = ilerle(t, ...D); if (s1 <= 0) return; g.strokeStyle = col; g.lineWidth = lw; g.lineCap = g.lineJoin = 'round'; g.beginPath();
    for (let i = 0; i <= 40; i++) { const s = s1 * i / 40, p = f(s, D[0] + (D[1] - D[0]) * s); i ? g.lineTo(...p) : g.moveTo(...p); } g.stroke(); };
  yol(yolMavi, MAVI, BLUE, 16);
  yol(yolCizgi, CIZGI, INK, 8);
  inkLine(g, [[x, y], [x + w, y], [x + w, y + h], [x, y + h], [x, y]], 10, 1.2, r);
}

function firca(g, a, b, r) {                   // a = sap ucu, b = fırça ucu
  inkLine(g, [a, b], 8, .5, r);
  const ang = Math.atan2(b[1] - a[1], b[0] - a[0]);
  g.fillStyle = BLUE; g.beginPath(); g.ellipse(b[0], b[1], 14, 9, ang, 0, 6.29); g.fill();
}
function rafFircasi(g, t, r) {
  if (ELDE(t) !== 'raf') return;
  firca(g, [FIRCA_RAF[0], RAF - 4], [FIRCA_RAF[1], RAF - 4], r);
  const ag = t < 11.15 ? ilerle(t, 6.9, 8.9) : 0;           // örümcek ağı: fırçanın ucunda büyür
  if (ag > 0) {
    const c = [FIRCA_RAF[1] - 10, RAF - 8], R = 42 * ag; g.strokeStyle = 'rgba(70,64,58,.55)'; g.lineWidth = 2;
    for (let i = 0; i < 6; i++) { const a = -Math.PI * (.08 + i * .17); g.beginPath(); g.moveTo(...c); g.lineTo(c[0] + Math.cos(a) * R, c[1] + Math.sin(a) * R); g.stroke(); }
    for (let k = 1; k <= 3; k++) { g.beginPath(); for (let i = 0; i < 6; i++) { const a = -Math.PI * (.08 + i * .17), q = R * k / 3.4; i ? g.lineTo(c[0] + Math.cos(a) * q, c[1] + Math.sin(a) * q) : g.moveTo(c[0] + Math.cos(a) * q, c[1] + Math.sin(a) * q); } g.stroke(); }
  }
}

// hayaldeki kusursuz tablo: altın çerçeve, içinde küçük bir manzara
const HC = [770, 610], HW = 230, HH = 170;
function hayalCiz(g) {
  const [cx, cy] = HC, x = cx - HW / 2, y = cy - HH / 2;
  g.fillStyle = 'rgba(251,246,230,.9)'; g.fillRect(x, y, HW, HH);
  g.fillStyle = GOLDL; g.beginPath(); g.moveTo(x, y + HH * .7); g.quadraticCurveTo(x + HW * .3, y + HH * .45, x + HW * .55, y + HH * .65); g.quadraticCurveTo(x + HW * .8, y + HH * .5, x + HW, y + HH * .62); g.lineTo(x + HW, y + HH); g.lineTo(x, y + HH); g.fill();
  g.fillStyle = GOLD; g.beginPath(); g.arc(x + HW * .7, y + HH * .32, 16, 0, 6.29); g.fill();
  g.strokeStyle = GOLD; g.lineWidth = 14; g.strokeRect(x - 7, y - 7, HW + 14, HH + 14);
  g.strokeStyle = GOLDL; g.lineWidth = 4; g.strokeRect(x - 16, y - 16, HW + 32, HH + 32);
}
const CATLAK = (() => { const r = rng(77), o = [], c = [HC[0] + 30, HC[1] - 20];
  for (let i = 0; i < 7; i++) { let a = i / 7 * 6.28 + r(), p = [...c]; const l = [p];
    for (let k = 0; k < 5; k++) { a += r() * .9; p = [p[0] + Math.cos(a) * 28, p[1] + Math.sin(a) * 22]; l.push(p); } o.push(l); }
  return o; })();
const PARCA = (() => { const r = rng(91), nx = 4, ny = 3, x0 = HC[0] - HW / 2 - 20, y0 = HC[1] - HH / 2 - 20, w = (HW + 40) / nx, h = (HH + 40) / ny, P = [];
  const pt = (i, j) => [x0 + i * w + (i % nx ? r() * 22 : 0), y0 + j * h + (j % ny ? r() * 22 : 0)];
  const G = []; for (let j = 0; j <= ny; j++) { G.push([]); for (let i = 0; i <= nx; i++) G[j].push(pt(i, j)); }
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) P.push({ q: [G[j][i], G[j][i + 1], G[j + 1][i + 1], G[j + 1][i]], v: [r() * 160, -60 + r() * 80], w: r() * 3 });
  return P; })();
function hayal(g, t) {
  const gor = t < 5.5 ? .8 * ilerle(t, .6, 1.6) : t < 15.7 ? .8 - .35 * ilerle(t, 5.5, 8) : .45 + .45 * ilerle(t, 15.4, 15.9);
  if (t > 19.6 || gor <= 0) return;
  const kir = 17.4, s = t - kir;
  if (s < 0) {
    g.save(); g.globalAlpha = gor * (.9 + .1 * Math.sin(t * 3)); hayalCiz(g); g.restore();
    const c = ilerle(t, 15.9, 17.2);                                  // çatlaklar
    if (c > 0) { g.strokeStyle = INK; g.lineWidth = 3; for (const l of CATLAK) { const n = Math.max(1, Math.floor(l.length * c)); g.beginPath(); l.slice(0, n).forEach((p, i) => i ? g.lineTo(...p) : g.moveTo(...p)); g.stroke(); } }
    return;
  }
  for (const p of PARCA) {                                              // parçalanma: her parça kendi yoluna düşer ve söner
    const a = cl(1 - s / 2.0); if (a <= 0) continue;
    g.save(); g.globalAlpha = gor * a;
    g.translate(p.v[0] * s, p.v[1] * s + 420 * s * s);
    const m = p.q.reduce((o, q) => [o[0] + q[0] / 4, o[1] + q[1] / 4], [0, 0]); g.translate(...m); g.rotate(p.w * s); g.translate(-m[0], -m[1]);
    g.beginPath(); p.q.forEach((q, i) => i ? g.lineTo(...q) : g.moveTo(...q)); g.closePath(); g.clip();
    hayalCiz(g); g.restore();
  }
}

function altyazi(g, t) {
  const c = W.chunks.find(c => t >= c.start - .15 && t < c.end + .6); if (!c) return;
  const ws = W.words.filter(w => w.start >= c.start - 1e-3 && w.end <= c.end + 1e-3);
  g.font = '66px "Patrick Hand", sans-serif'; g.textBaseline = 'middle'; g.textAlign = 'left';
  const sp = g.measureText(' ').width, tot = ws.reduce((a, w) => a + g.measureText(w.word).width, 0) + sp * (ws.length - 1);
  let x = 540 - tot / 2;
  for (const w of ws) { g.fillStyle = t >= w.start ? INK : 'rgba(43,38,34,.28)'; g.fillText(w.word, x, 1780); x += g.measureText(w.word).width + sp; }
}

// ham poz → yürüme, ses şiddeti ve çizgi yolları eklenmiş poz (takip bunun geçmişine bakar)
function hazirla(p, t, kim) {
  let o = { ...p };
  o.duyguYogun = .75 + .35 * oz('yogun', t);
  if (o.yuruG) o = yuru(o, (kim === 'genc' ? 1250 - o.x : 330 - o.x) / 150, o.yuruG, kim === 'genc' && t < 12 ? -1 : 1);
  if (kim === 'genc' && t > MAVI[0] && t < MAVI[1]) { const q = yolMavi(ilerle(t, ...MAVI)); o.kolSagHX = q[0]; o.kolSagHY = q[1]; }
  if (kim === 'ressam' && t > CIZGI[0] && t < CIZGI[1] + .05) { const q = yolCizgi(ilerle(t, ...CIZGI), t); o.kolSagHX = q[0]; o.kolSagHY = q[1]; }
  if (kim === 'ressam' && t > 21.45 && t < CIZGI[0]) { o.kolSagHX += 2.5 * Math.sin(t * 40); o.kolSagHY += 2.5 * Math.sin(t * 33); }   // titreyen el
  return duyguyuIsle(o);
}
function oyuncu(g, ctx, v, t, kim, boil) {
  const poz = takip(s => hazirla(ctx.at(s)[kim], s, kim), t);
  const simdi = hazirla(v[kim], t, kim); poz.kolSagHX = simdi.kolSagHX; poz.kolSagHY = simdi.kolSagHY;   // fırça ucu yolun üstünde kalsın
  const J = drawIskelet(g, poz, { seed: boil + (kim === 'genc' ? 40 : 0), t });
  if (ELDE(t) === kim) {
    const a = J.kolSagAltAci * Math.PI / 180, d = [Math.sin(a), -Math.cos(a)], s = J.olcek, h = J.elSag;
    firca(g, [h[0] - d[0] * 12, h[1] - d[1] * 12], [h[0] + d[0] * 95 * s, h[1] + d[1] * 95 * s], rng(boil + 90));
  }
}

export function frame(g, t, v, ctx) {
  const boil = Math.floor(t * 8);
  g.drawImage(BG[boil % 3], 0, 0);
  g.save(); g.translate(540, 1080); g.scale(1.3, 1.3); g.translate(-610, -1150);
  pencere(g, t, rng(boil + 30));
  inkLine(g, [[0, ZEMIN + 12], [1200, ZEMIN + 12]], 5, 1, rng(boil + 80));
  sovale(g, t, rng(boil + 50));
  rafFircasi(g, t, rng(boil + 60));
  hayal(g, t);
  oyuncu(g, ctx, v, t, 'ressam', boil);
  if (t > 8.8 && t < 16) oyuncu(g, ctx, v, t, 'genc', boil);
  g.restore();
  altyazi(g, t);
  if (t > DUR - 1.2) { g.fillStyle = `rgba(239,231,215,${cl((t - DUR + 1.2) / 1)})`; g.fillRect(0, 0, 1080, 1920); }
}
