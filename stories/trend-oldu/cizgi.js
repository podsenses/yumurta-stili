// Trend Oldu — çizgi yumurta stilinde 12 sn deneme. Baba çay içiyor, Defne telefonla geliyor: babanın videosu trend olmuş.
// Hareketler Theatre.js anahtar kareleri (KEYS), konuşma balonları BUBBLES; ağız ve göz kırpma bunlardan hesaplanır.
import { drawCizgi, drawKedi, bubble, FAMILY } from '/engine/src/cizgi.js';
import { paper, pen } from '/engine/src/kagit.js';
import { blinkAt, PLUM } from '/engine/src/toon.js';
export const NAME = 'trend-oldu', FPS = 30, DUR = 12.5;
const FLOOR = 1500;

// ---- Theatre.js nesneleri (varsayılanlar) ve anahtar kareler: [saniye, değer, geçiş]
export const OBJECTS = {
  kamera: { zoom: 1, cx: 540, cy: 1100 },
  baba: { x: 330, look: .5, expr: 'neutral', aRa: 22, aRb: 70, aLa: 10, aLb: 8, tilt: 0, lean: 0, dans: 0, laugh: 0 },
  defne: { x: 1320, look: -.6, expr: 'neutral', walk: 0, walkAmp: 1, aLa: 10, aLb: 10, aRa: 10, aRb: 10, laugh: 0 },
  kedi: { x: -260, walk: 0, walkAmp: 1, look: .5 },
};
export const KEYS = {
  kamera: { zoom: [[0, 1.02], [2.6, 1.05], [3.1, 1.16, 'out'], [6.4, 1.16], [6.9, 1.06], [8.8, 1.07], [9.2, 1.14, 'out'], [12.5, 1.08]],
            cx: [[0, 540], [2.6, 560], [3.1, 380], [6.4, 400], [6.9, 560], [8.8, 540], [9.2, 420], [12.5, 470]],
            cy: [[0, 1100], [3.1, 1000], [6.4, 1000], [6.9, 1080], [9.2, 1020]] },
  baba: { aRa: [[0, 22], [.6, 22], [1.1, 34], [1.9, 34], [2.3, 22]], aRb: [[0, 70], [.6, 70], [1.1, 132], [1.9, 132], [2.3, 70]],     // çayı ağzına götürür
          tilt: [[1, 0], [1.3, -8], [1.8, -8], [2.2, 0], [3.05, 0], [3.2, -6, 'out'], [3.6, 0]],
          look: [[0, .5], [2.4, .5], [2.8, .8], [6.4, .8], [6.6, .3], [8.8, .3], [9.2, .1], [10.2, .1], [10.4, .6]],
          expr: [[0, 'neutral'], [1.2, 'smug'], [2.2, 'neutral'], [3.1, 'surprised'], [4.8, 'worried'], [6.9, 'angry'], [8.6, 'smug'], [10.3, 'laugh']],
          lean: [[3.0, 0], [3.15, -7, 'out'], [3.6, 0], [8.6, 0], [9, 5], [9.6, 0]],
          aLa: [[3, 10], [3.2, 70, 'out'], [3.6, 30], [4.8, 30], [5.1, 60], [6.3, 60], [6.6, 10], [8.6, 10], [9.0, 40], [10.2, 40], [10.4, 10]],
          aLb: [[3, 8], [3.2, 60], [3.6, 30], [4.8, 30], [5.1, 100], [6.3, 100], [6.6, 8], [8.6, 8], [9.0, 110], [10.2, 110], [10.4, 8]],
          dans: [[10.2, 0], [10.6, 1], [12.5, 1]] },
  defne: { x: [[0, 1320], [.3, 1320], [2.6, 760, 'out']], walk: [[.3, 0, 'lin'], [2.6, 3.4]], walkAmp: [[2.2, 1], [2.7, 0]],
           look: [[0, -.6], [10.3, -.6], [10.6, -.2]],
           expr: [[0, 'neutral'], [2.6, 'grin'], [4.7, 'smug'], [6.6, 'grin'], [8.7, 'neutral'], [10.4, 'laugh']],
           aLa: [[2.4, 10], [2.9, 62, 'out'], [4.6, 62], [5, 20], [6.5, 20], [6.9, 92, 'out'], [8.6, 92], [9, 20]],
           aLb: [[2.4, 10], [2.9, 70], [4.6, 70], [5, 40], [6.5, 40], [6.9, 20], [8.6, 20], [9, 30]],
           aRa: [[4.7, 10], [5, 40], [6.4, 40], [6.6, 10], [10.3, 10], [10.6, 30]], aRb: [[4.7, 10], [5, 120], [6.4, 120], [6.6, 10], [10.3, 10], [10.6, 140]],
           laugh: [[10.3, 0], [10.6, 1]] },
  kedi: { x: [[9.4, -260, 'lin'], [12.5, 420]], walk: [[9.4, 0, 'lin'], [12.5, 6]] },
};
// konuşma balonları: [başla, bitir, kim, metin]
const BUBBLES = [
  [2.8, 4.6, 'defne', 'Baba! Videon trend olmuş!'],
  [4.8, 6.5, 'baba', 'Hangi video?!'],
  [6.7, 8.6, 'defne', 'Çay içerken dans ettiğin. 2 milyon izlenme!'],
  [8.8, 10.4, 'baba', 'Demek sanatım sonunda anlaşıldı.'],
];
export const CUES = BUBBLES.map(b => ({ t: b[0], kind: 'pop' }));
const SWAPS = { baba: KEYS.baba.expr.map(k => k[0]).slice(1), defne: KEYS.defne.expr.map(k => k[0]).slice(1) };

let BGS;
export function setup() {
  const base = paper(7);
  BGS = [1, 2, 3].map(sd => {                                  // the set, drawn three times: its line boils too
    const c = document.createElement('canvas'); c.width = 1080; c.height = 1920; const g = c.getContext('2d');
    g.drawImage(base, 0, 0); const P = pen(sd, 1.8); P.g = g;
    g.fillStyle = '#e4dcf0'; g.fillRect(0, 0, 1080, FLOOR);                   // wall wash
    g.globalAlpha = .5; P.hatch(0, 0, 1080, FLOOR, 60, '#d6cbe8', 3); g.globalAlpha = 1;
    g.fillStyle = '#e0b27a'; g.fillRect(0, FLOOR, 1080, 420);                   // floor
    P.line([[-20, FLOOR], [1100, FLOOR]], 8);
    for (const y of [1580, 1690, 1830]) P.line([[-20, y], [1100, y + 6]], 3, '#b98a52');
    P.rect(80, 300, 330, 380, '#9cc8ea', 8);                                    // window: a day sky, two clouds, rooftops
    P.blob(190, 390, 50, 22, '#ffffff', 5, [4, 3]); P.blob(320, 450, 40, 18, '#ffffff', 5, [4, 3]);
    g.fillStyle = '#c96a4a'; g.fillRect(90, 590, 120, 82); g.fillStyle = '#8c6bb0'; g.fillRect(230, 560, 170, 112);
    P.line([[90, 590], [150, 545], [210, 590]], 5); P.line([[230, 560], [400, 560]], 5);
    P.line([[245, 300], [245, 680]], 7); P.line([[80, 490], [410, 490]], 7);
    P.rect(60, 680, 370, 26, '#f3eee4', 6);
    P.rect(640, 330, 260, 200, '#f2c94c', 8); P.rect(668, 356, 204, 148, '#f6efe0', 5);   // framed family drawing (eggs on sticks)
    for (const [x, r] of [[720, 22], [770, 26], [820, 20]]) { P.blob(x, 410, r, r * .9, '#ffffff', 4, [2, 2]); P.line([[x, 410 + r], [x, 480]], 4); }
    P.line([[980, 520], [980, 1490]], 7); P.rect(940, 1488, 80, 14, '#3a3046', 5);     // floor lamp
    g.fillStyle = '#ffe9a8'; g.beginPath(); g.moveTo(915, 540); g.lineTo(1045, 540); g.lineTo(1015, 430); g.lineTo(945, 430); g.closePath(); g.fill();
    P.line([[915, 540], [1045, 540], [1015, 430], [945, 430], [915, 540]], 7);
    P.rect(500, 1210, 230, 290, '#a8703f', 7); P.line([[500, 1350], [730, 1350]], 5);   // low cabinet with a plant
    P.blob(615, 1150, 70, 60, '#5aa86a', 7); P.rect(580, 1180, 70, 34, '#c96a4a', 6);
    return c;
  });
}
const S = x => x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x);
function talking(who, t) {
  for (const [a, b, w] of BUBBLES) if (w === who && t > a + .15 && t < b - .2) { const f = Math.floor(t * 30); return [.85, .5, .15, .6, .9, .3][Math.floor(f / 2) % 6]; }
  return 0;
}
export function frame(g, t, v) {
  const K = { ...v.kamera };
  K.cx = Math.max(540 / K.zoom, Math.min(1080 - 540 / K.zoom, K.cx));          // the view never leaves the drawn set
  K.cy = Math.max(1100 / K.zoom, Math.min(1920 - 820 / K.zoom, K.cy));
  g.save();
  g.translate(540, 1100); g.scale(K.zoom, K.zoom); g.translate(-K.cx, -K.cy);
  g.drawImage(BGS[Math.floor(t * 10) % 3], 0, 0);
  // baba
  const b = v.baba, d = b.dans, ph = t * 2 * Math.PI * 1.6;
  const bp = { ...b, look: b.look, mouth: talking('baba', t), blink: blinkAt(t, 3, SWAPS.baba), propR: 'tea', laughMarks: b.expr === 'laugh' ? 1 : 0,
    tilt: b.tilt + Math.sin(ph) * 10 * d, bob: Math.abs(Math.sin(ph)) * 18 * d,
    aLa: b.aLa * (1 - d) + d * (120 + Math.sin(ph) * 30), aLb: b.aLb * (1 - d) + d * (-30 + Math.sin(ph) * 40),
    aRa: b.aRa * (1 - d) + d * (110 - Math.sin(ph) * 30), aRb: b.aRb * (1 - d) + d * (60 - Math.sin(ph) * 30),
    lLa: 6 + d * (12 + Math.sin(ph) * 10), lLb: d * Math.max(0, Math.sin(ph)) * 50, lRa: 6 + d * (12 - Math.sin(ph) * 10), lRb: d * Math.max(0, -Math.sin(ph)) * 50 };
  g.save(); g.translate(b.x, FLOOR); g.scale(1.15, 1.15); drawCizgi(g, FAMILY.baba, bp, 1); g.restore();
  // defne
  const e = v.defne;
  const ep = { ...e, mouth: talking('defne', t), blink: blinkAt(t, 5, SWAPS.defne), propL: 'phone', phoneText: ['#trend', '2M'], laughMarks: e.laugh,
    bob: e.laugh * Math.abs(Math.sin(t * 14)) * 8 };
  g.save(); g.translate(e.x, FLOOR); g.scale(1.15, 1.15); drawCizgi(g, FAMILY.kiz, ep, 2); g.restore();
  // kedi
  const k = v.kedi;
  if (k.x > -250) { g.save(); g.translate(k.x, FLOOR + 210); g.scale(.9, .9); drawKedi(g, { ...k, expr: 'smug', tail: t * .8, blink: blinkAt(t, 8) }); g.restore(); }
  g.restore();
  // speech bubbles (screen space)
  for (const [a, bb, who, text] of BUBBLES) {
    if (t < a || t > bb + .15) continue;
    const kpop = Math.min(1, (t - a) / .25), out = 1 - S((t - bb) / .15);
    const sx = ((who === 'baba' ? b.x : e.x) - K.cx) * K.zoom + 540, sy = (FLOOR - 900 - K.cy) * K.zoom + 1100;   // the speaker's head on screen
    const x = Math.max(380, Math.min(700, sx)), y = Math.min(420, sy - 260), tx = sx, ty = sy - 40;
    g.save(); g.globalAlpha = out; bubble(g, x, y, text, kpop, tx, ty, { size: 66, maxW: 700 }); g.restore();
  }
}
