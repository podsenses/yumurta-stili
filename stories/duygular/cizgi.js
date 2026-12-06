// Duygular — 10.4 sn. Ressam sırayla dokuz duygudan geçer; yüz parçaları ve beden duruşu duygu ağırlıklarıyla yumuşakça değişir.
// ?sayfa=1: bütün duyguların tek sayfada durağan dizilimi (t = 0).
import { drawIskelet, inkLine, DEFAULT, INK } from '/engine/src/iskelet.js';
import { takip } from '/engine/src/hareket.js';
import { DUYGULAR, DUYGU_ADLARI, duyguAnahtar, duyguyuIsle } from '/engine/src/duygu.js';
import { paper } from '/engine/src/kagit.js';
export const NAME = 'duygular', FPS = 30;
const SAYFA = new URLSearchParams(location.search).get('sayfa') === '1';
const SIRA = [[0, null], [.8, 'mutlu'], [1.9, 'neseli'], [3.0, 'saskin'], [4.1, 'korkmus'], [5.2, 'uzgun'], [6.3, 'kizgin'], [7.4, 'dusunceli'], [8.5, 'utangac'], [9.6, null]];
export const DUR = SAYFA ? 1 : 10.4;
const ZEMIN = 1700;
let BG;
export function setup() { BG = [1, 2, 3].map(s => paper(s, [239, 231, 215])); }
export const OBJECTS = { adam: { ...DEFAULT, x: 540, y: ZEMIN, nefes: .6 } };
export const KEYS = { adam: {
  ...duyguAnahtar(SIRA.slice(1), .38),
  goz: [[0, 1], [2.6, 1], [2.65, 0, 'lin'], [2.75, 1], [6.9, 1], [6.95, 0, 'lin'], [7.05, 1]],
} };
const rng = seed => { let s = seed * 7919 + 13; return () => (s = (s * 16807) % 2147483647) / 2147483647 - .5; };
const yaz = (g, x, y, t, px = 64, a = 1) => { g.font = `${px}px "Patrick Hand", sans-serif`; g.fillStyle = INK; g.globalAlpha = a; g.textAlign = 'center'; g.fillText(t, x, y); g.globalAlpha = 1; };

export function frame(g, t, v, ctx) {
  const boil = Math.floor(t * 8);
  g.drawImage(BG[boil % 3], 0, 0);
  if (SAYFA) {
    yaz(g, 540, 130, 'Duygular', 84);
    ['notr', ...DUYGU_ADLARI].forEach((k, i) => {
      const cx = 190 + (i % 3) * 350, cy = 200 + Math.floor(i / 3) * 560;
      const p = { ...DEFAULT, x: cx, y: cy + 470, olcek: .62 }; if (k !== 'notr') p['d_' + k] = 1;
      drawIskelet(g, p, { seed: i + 1 });
      yaz(g, cx, cy + 535, k === 'notr' ? 'nötr' : DUYGULAR[k].ad, 54);
    });
    return;
  }
  g.save(); g.translate(540, 900); g.scale(1.9, 1.9); g.translate(-540, -1150);   // kamera: gövdenin üstü ve yüz
  inkLine(g, [[100, ZEMIN + 12], [980, ZEMIN + 12]], 5, 1, rng(boil + 80));
  const poz = takip(s => duyguyuIsle(ctx.at(s).adam), t);
  drawIskelet(g, poz, { seed: boil, t });
  g.restore();
  // o anki baskın duygu
  let en = null, w = 0; for (const k of DUYGU_ADLARI) if (v.adam['d_' + k] > w) { w = v.adam['d_' + k]; en = k; }
  yaz(g, 540, 190, w > .5 ? DUYGULAR[en].ad : 'nötr', 96, .75);
}
