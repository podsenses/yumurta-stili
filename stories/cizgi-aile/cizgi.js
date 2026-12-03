// Çizgi yumurta — aile dizilimi ve ifade sayfası (durağan kareler: t = 0.5 dizilim, t = 1.5 ifadeler, t = 2.5 pozlar)
import { drawCizgi, drawKedi, FAMILY } from '/engine/src/cizgi.js';
import { paper, pen } from '/engine/src/kagit.js';
import { PLUM } from '/engine/src/toon.js';
export const NAME = 'cizgi-aile', FPS = 30, DUR = 3;
let BG;
export function setup() { BG = paper(3); }
const label = (g, x, y, t) => { g.font = '46px "Patrick Hand", sans-serif'; g.fillStyle = PLUM; g.textAlign = 'center'; g.fillText(t, x, y); };
export function frame(g, t) {
  g.drawImage(BG, 0, 0);
  const P = pen(5, 1.6); P.g = g;
  g.font = '84px "Patrick Hand", sans-serif'; g.fillStyle = PLUM; g.textAlign = 'center';
  if (t < 1) {
    g.fillText('Çizgi Yumurta Ailesi', 540, 150);
    P.line([[90, 900], [990, 900]], 6); P.line([[90, 1700], [990, 1700]], 6);
    const row1 = [['dede', 150, .78], ['babaanne', 400, .78], ['baba', 660, .78], ['anne', 920, .78]];
    const row2 = [['ogul', 170, .78], ['kiz', 430, .78], ['bebek', 650, .78]];
    const names = { dede: 'Dede', babaanne: 'Babaanne', baba: 'Baba', anne: 'Anne', ogul: 'Kaan', kiz: 'Defne', bebek: 'Bebek' };
    const pose = { baba: { look: .2, expr: 'smug', aRa: 40, aRb: 60, propR: 'tea' }, anne: { look: -.3, expr: 'smile', aLa: 20, aLb: 40 },
      dede: { look: .3, expr: 'neutral', aLa: 14, aLb: 10 }, babaanne: { look: .2, expr: 'smile', aRa: 30, aRb: 70, propR: 'needles' },
      ogul: { look: .3, expr: 'grin', aRa: 150, aRb: -20 }, kiz: { look: -.2, expr: 'neutral', aRa: 40, aRb: 90, propR: 'phone' }, bebek: { look: .1, expr: 'laugh', aLa: 120, aRa: 120, aLb: 20, aRb: 20, lLa: 14, lRa: 14 } };
    for (const [k, x, s] of row1) { g.save(); g.translate(x, 900); g.scale(s, s); drawCizgi(g, FAMILY[k], pose[k], x); g.restore(); label(g, x, 965, names[k]); }
    for (const [k, x, s] of row2) { g.save(); g.translate(x, 1700); g.scale(s, s); drawCizgi(g, FAMILY[k], pose[k], x); g.restore(); label(g, x, 1765, names[k]); }
    g.save(); g.translate(880, 1700); g.scale(.85, .85); drawKedi(g, { look: -.5, expr: 'smug', tail: .25 }); g.restore(); label(g, 880, 1765, 'Pamuk');
  } else if (t < 2) {
    g.fillText('İfadeler', 540, 150);
    const ex = ['neutral', 'smile', 'smug', 'surprised', 'worried', 'angry', 'laugh', 'grin', 'focused'];
    ex.forEach((e, i) => { const x = 200 + (i % 3) * 340, y = 250 + Math.floor(i / 3) * 540;
      g.save(); g.beginPath(); g.rect(x - 165, y, 330, 470); g.clip(); g.translate(x, y + 900); g.scale(1.05, 1.05); drawCizgi(g, i % 2 ? FAMILY.anne : FAMILY.baba, { look: (i % 3 - 1) * .4, expr: e, mouth: e === 'surprised' ? .8 : 0, laughMarks: e === 'laugh' ? 1 : 0, sweat: e === 'worried' ? 1 : 0 }, i); g.restore();
      label(g, x, y + 520, e); });
  } else {
    g.fillText('Pozlar: dirsek, diz, yürüyüş', 540, 150);
    const poses = [
      ['yürüyüş', { look: .6, walk: .25, walkAmp: 1, expr: 'neutral' }],
      ['yürüyüş', { look: .6, walk: .75, walkAmp: 1, expr: 'neutral' }],
      ['el sallama', { look: -.2, aRa: 150, aRb: -30, expr: 'smile' }],
      ['şaşkın', { look: 0, aLa: 120, aRa: 120, aLb: 60, aRb: 60, expr: 'surprised', mouth: .8, lean: -4 }],
      ['dans', { look: .3, aLa: 130, aLb: -40, aRa: 60, aRb: 80, lLa: 26, lLb: 50, lRa: 4, expr: 'laugh', tilt: 8 }],
      ['çömelme', { look: .4, lLa: 30, lLb: 100, lRa: 22, lRb: 100, aLa: 30, aLb: 80, aRa: 30, aRb: 80, expr: 'focused', lean: 12 }],
    ];
    poses.forEach(([n, p], i) => { const x = 200 + (i % 3) * 340, y = 900 + Math.floor(i / 3) * 800;
      g.save(); g.translate(x, y); g.scale(.72, .72); drawCizgi(g, i < 2 ? FAMILY.ogul : i < 4 ? FAMILY.kiz : FAMILY.baba, p, i); g.restore(); label(g, x, y + 62, n); });
  }
}
