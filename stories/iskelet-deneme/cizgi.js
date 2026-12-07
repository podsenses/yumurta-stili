// İskelet denemesi — 3 sn. Ressam şövalenin önünde gülümsüyor (poz A), fırçalı kolunu tuvale uzatır (poz B), çiçeği boyar.
// Pozlar engine/iskelet.html'de kaydırıcılarla kuruldu; hareket Theatre.js anahtar kareleri (KEYS) ile.
import { drawIskelet, inkLine, DEFAULT, INK } from '/engine/src/iskelet.js';
import { paper } from '/engine/src/kagit.js';
export const NAME = 'iskelet-deneme', FPS = 30, DUR = 3;
const ZEMIN = 1520;
let BG;
export function setup() { BG = [1, 2, 3].map(s => paper(s, [239, 231, 215])); }

const A = { x: 330, y: ZEMIN, yereBas: 1, govde: 0, boyun: 0, bas: 0, kolSagOmuz: -14, kolSagDirsek: 8, kolSolOmuz: 14, kolSolDirsek: -8, gulus: .8 };
const B = { govde: 8, boyun: 4, bas: 10, kolSagOmuz: -104, kolSagDirsek: -18, kolSolOmuz: 26, kolSolDirsek: -30, bacakSagKalca: -16, bacakSolKalca: 14 };
const k = (prop, ...list) => [prop, list];
export const OBJECTS = { adam: { ...DEFAULT, ...A } };
export const KEYS = {
  adam: Object.fromEntries([
    k('govde', [0, 0], [.5, 0], [1.3, B.govde], [2.7, B.govde], [3, 2]),
    k('boyun', [0, 0], [.6, 0], [1.3, B.boyun]),
    k('bas', [0, 0], [.6, 0], [1.4, B.bas], [2.2, 4], [2.8, 12]),
    k('kolSagOmuz', [0, -14], [.5, -14], [1.3, B.kolSagOmuz], [1.6, -98], [1.9, -108], [2.2, -96], [2.5, -106], [2.8, -100]),
    k('kolSagDirsek', [0, 8], [.5, 8], [1.3, B.kolSagDirsek], [1.6, -4], [1.9, -24], [2.2, -8], [2.5, -26], [2.8, -14]),
    k('kolSolOmuz', [0, 14], [.6, 14], [1.4, B.kolSolOmuz]),
    k('kolSolDirsek', [0, -8], [.6, -8], [1.4, B.kolSolDirsek]),
    k('bacakSagKalca', [0, -10], [.5, -10], [1.2, B.bacakSagKalca]),
    k('bacakSolKalca', [0, 10], [.5, 10], [1.2, B.bacakSolKalca]),
    k('gulus', [0, .8], [1.2, .5], [1.8, .9]),
    k('goz', [0, 1], [.9, 1], [.95, 0, 'lin'], [1.05, 1], [2.3, 1], [2.35, 0, 'lin'], [2.45, 1]),
    k('bakisX', [0, 0], [.4, 0], [.8, .8], [3, .8]),
    k('bakisY', [0, 0], [.4, 0], [.8, -.2]),
  ]),
};

const TUVAL = [610, 820, 330, 400];               // x, y, w, h
function sovale(g, t, r) {
  const [x, y, w, h] = TUVAL, cx = x + w / 2;
  inkLine(g, [[cx, y - 40], [cx - 150, ZEMIN + 10]], 10, 1.4, r);
  inkLine(g, [[cx, y - 40], [cx + 150, ZEMIN + 10]], 10, 1.4, r);
  inkLine(g, [[cx, y - 40], [cx + 30, ZEMIN]], 8, 1.4, r);
  inkLine(g, [[x - 20, y + h + 12], [x + w + 20, y + h + 12]], 10, 1.4, r);
  g.fillStyle = '#fbf8f1'; g.fillRect(x, y, w, h);
  inkLine(g, [[x, y], [x + w, y], [x + w, y + h], [x, y + h], [x, y]], 10, 1.2, r);
  // çiçek: sap ve yapraklar fırça darbeleriyle (1.5 sn'den sonra) belirir
  const fx = cx + 10, fy = y + 150, n = Math.max(0, Math.min(6, Math.floor((t - 1.45) / .22)));
  if (t > 1.3) inkLine(g, [[fx, fy + 60], [fx - 8, fy + 160], [fx + 4, y + h - 30]], 7, 1, r);
  for (let i = 0; i < n; i++) {
    const a = i / 6 * Math.PI * 2 - Math.PI / 2, px = fx + Math.cos(a) * 52, py = fy + Math.sin(a) * 52;
    g.save(); g.translate(px, py); g.rotate(a + Math.PI / 2);
    g.fillStyle = 'rgba(47,109,181,.18)'; g.beginPath(); g.ellipse(4, 3, 26, 34, 0, 0, 6.29); g.fill();
    g.strokeStyle = INK; g.lineWidth = 6; g.beginPath(); g.ellipse(0, 0, 26, 34, 0, 0, 6.29); g.stroke(); g.restore();
  }
  if (n >= 6) { g.fillStyle = INK; g.beginPath(); g.arc(fx, fy, 20, 0, 6.29); g.fill(); }
}
function rng(seed) { let s = seed * 7919 + 13; return () => (s = (s * 16807) % 2147483647) / 2147483647 - .5; }

export function frame(g, t, v) {
  const boil = Math.floor(t * 8);
  g.drawImage(BG[boil % 3], 0, 0);
  g.save(); g.translate(540, 1150); g.scale(1.3, 1.3); g.translate(-625, -1150);   // kamera: sahneye yakın
  sovale(g, t, rng(boil + 50));
  inkLine(g, [[60, ZEMIN + 12], [1020, ZEMIN + 12]], 5, 1, rng(boil + 80));
  const J = drawIskelet(g, v.adam, { seed: boil });
  // fırça sağ elde, ön kol doğrultusunda
  const a = J.kolSagAltAci * Math.PI / 180, d = [Math.sin(a), -Math.cos(a)], s = J.olcek, h = J.elSag;
  const uc = [h[0] + d[0] * 95 * s, h[1] + d[1] * 95 * s];
  inkLine(g, [[h[0] - d[0] * 12, h[1] - d[1] * 12], uc], 8, .6, rng(boil + 90));
  g.fillStyle = '#2f6db5'; g.beginPath(); g.ellipse(uc[0], uc[1], 9, 14, a, 0, 6.29); g.fill();
  g.restore();
}
