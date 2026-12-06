// İskelet adım 2 — 5 sn. Ressam nefes alarak tuvale bakar, uzanır ve çiçeğin her yaprağına fırçayı IK ile tam yaprağın üstüne götürür.
// Gecikmeli takip (hareket.js) baş ve kolları gövdenin biraz gerisinden getirir. ?dogal=0 ile nefes ve takip kapalı (karşılaştırma için).
import { drawIskelet, inkLine, DEFAULT, INK } from '/engine/src/iskelet.js';
import { takip } from '/engine/src/hareket.js';
import { paper } from '/engine/src/kagit.js';
export const NAME = 'iskelet-dogal', FPS = 30, DUR = 5;
const DOGAL = new URLSearchParams(location.search).get('dogal') !== '0';
const ZEMIN = 1520, TUVAL = [600, 820, 300, 400], CIC = [700, 960], YR = 52;
const YAPRAK = [...Array(6)].map((_, i) => { const a = i / 6 * Math.PI * 2 - Math.PI / 2; return [CIC[0] + Math.cos(a) * YR, CIC[1] + Math.sin(a) * YR, a]; });
let BG;
export function setup() { BG = [1, 2, 3].map(s => paper(s, [239, 231, 215])); }

// ---- anahtar kareler: [saniye, değer, geçiş]
const T0 = 1.5, ADIM = .42;                     // ilk yaprak ve yapraklar arası süre
const hx = [[0, YAPRAK[0][0]]], hy = [[0, YAPRAK[0][1]]];          // hedef baştan ilk yaprakta; IK karışımı 0→1 olunca kol oraya uzanır
YAPRAK.forEach(([x, y, a], i) => {
  const t = T0 + i * ADIM, d = [Math.cos(a) * 26, Math.sin(a) * 26];
  hx.push([t, x - d[0] * .3], [t + .16, x + d[0], 'out']); hy.push([t, y - d[1] * .3], [t + .16, y + d[1], 'out']);   // yaprağa dokun, dışa doğru çek
});
const tSon = T0 + 6 * ADIM;
hx.push([tSon + .2, CIC[0]], [tSon + .5, CIC[0]]); hy.push([tSon + .2, CIC[1]], [tSon + .5, CIC[1]]);          // ortaya nokta
export const OBJECTS = { adam: { ...DEFAULT, x: 350, y: ZEMIN, kolSagUzanti: 95, kolSagBukum: 1, kolSagHX: YAPRAK[0][0], kolSagHY: YAPRAK[0][1], nefes: DOGAL ? .7 : 0 } };
export const KEYS = {
  adam: {
    govde: [[0, 0], [1.0, 0], [1.45, 9, 'out'], [tSon + .5, 9], [4.75, 1]],
    boyun: [[0, 0], [1.0, 0], [1.5, 5]],
    bas: [[0, 0], [.6, 0], [1.0, 8], [tSon + .5, 8], [4.7, -6]],
    kolSagIK: [[0, 0], [1.0, 0], [1.4, 1], [tSon + .5, 1], [4.75, 0]],
    kolSagHX: hx, kolSagHY: hy,
    kolSagOmuz: [[0, -14]], kolSagDirsek: [[0, 8]],
    kolSolOmuz: [[0, 14], [1.1, 14], [1.6, 28], [tSon + .5, 28], [4.8, 14]],
    kolSolDirsek: [[0, -8], [1.1, -8], [1.6, -36], [tSon + .5, -36], [4.8, -8]],
    bacakSagKalca: [[0, -10], [1.0, -10], [1.4, -18]], bacakSolKalca: [[0, 10], [1.0, 10], [1.4, 16]],
    gulus: [[0, .7], [1.4, .45], [tSon, .5], [tSon + .4, 1]],
    goz: [[0, 1], [.7, 1], [.75, 0, 'lin'], [.85, 1], [tSon + .6, 1], [tSon + .65, 0, 'lin'], [tSon + .75, 1]],
    bakisX: [[0, 0], [.3, 0], [.6, .8]], bakisY: [[0, 0], [.6, -.1], [1.4, .3], [tSon + .5, .3], [4.6, 0]],
  },
};

function rng(seed) { let s = seed * 7919 + 13; return () => (s = (s * 16807) % 2147483647) / 2147483647 - .5; }
function sovale(g, t, r) {
  const [x, y, w, h] = TUVAL, cx = x + w / 2;
  inkLine(g, [[cx, y - 40], [cx - 140, ZEMIN + 10]], 10, 1.4, r);
  inkLine(g, [[cx, y - 40], [cx + 140, ZEMIN + 10]], 10, 1.4, r);
  inkLine(g, [[cx, y - 40], [cx + 30, ZEMIN]], 8, 1.4, r);
  inkLine(g, [[x - 20, y + h + 12], [x + w + 20, y + h + 12]], 10, 1.4, r);
  g.fillStyle = '#fbf8f1'; g.fillRect(x, y, w, h);
  inkLine(g, [[x, y], [x + w, y], [x + w, y + h], [x, y + h], [x, y]], 10, 1.2, r);
  if (t > T0 - .3) inkLine(g, [[CIC[0], CIC[1] + 60], [CIC[0] - 8, CIC[1] + 160], [CIC[0] + 4, y + h - 30]], 7, 1, r);
  YAPRAK.forEach(([px, py, a], i) => {
    if (t < T0 + i * ADIM + .1) return;
    g.save(); g.translate(px, py); g.rotate(a + Math.PI / 2);
    g.fillStyle = 'rgba(47,109,181,.22)'; g.beginPath(); g.ellipse(4, 3, 24, 32, 0, 0, 6.29); g.fill();
    g.strokeStyle = INK; g.lineWidth = 6; g.beginPath(); g.ellipse(0, 0, 24, 32, 0, 0, 6.29); g.stroke(); g.restore();
  });
  if (t > tSon + .3) { g.fillStyle = INK; g.beginPath(); g.arc(CIC[0], CIC[1], 19, 0, 6.29); g.fill(); }
}

export function frame(g, t, v, ctx) {
  const boil = Math.floor(t * 8);
  g.drawImage(BG[boil % 3], 0, 0);
  g.save(); g.translate(540, 1150); g.scale(1.3, 1.3); g.translate(-590, -1150);
  sovale(g, t, rng(boil + 50));
  inkLine(g, [[60, ZEMIN + 12], [1020, ZEMIN + 12]], 5, 1, rng(boil + 80));
  const poz = DOGAL ? takip(s => ctx.at(s).adam, t) : v.adam;
  const J = drawIskelet(g, poz, { seed: boil, t });
  const a = J.kolSagAltAci * Math.PI / 180, d = [Math.sin(a), -Math.cos(a)], s = J.olcek, h = J.elSag;
  const uc = [h[0] + d[0] * 95 * s, h[1] + d[1] * 95 * s];
  inkLine(g, [[h[0] - d[0] * 12, h[1] - d[1] * 12], uc], 8, .6, rng(boil + 90));
  g.fillStyle = '#2f6db5'; g.beginPath(); g.ellipse(uc[0], uc[1], 9, 14, a, 0, 6.29); g.fill();
  g.restore();
  g.font = '54px "Patrick Hand", sans-serif'; g.fillStyle = INK; g.textAlign = 'center'; g.globalAlpha = .55;
  g.fillText(DOGAL ? 'nefes + takip + IK' : 'yalnız IK (nefes ve takip kapalı)', 540, 1830); g.globalAlpha = 1;
}
