// Tam şablon karakter katmanı: sahne planındaki (sahne.json → PLAN, EYLEM) eylemleri oynayan karakter.
// Hikâyeye özel kod yok. Eylemler: dusun (eli çenede), hayal (yukarı, balona bakar), vazgec (odak nesnesine uzanır, titrer, geri çeker),
// yaslan (çöker, sakal uzar, renk solar), ciz (elindeki araçla odaktaki çizgiyi çizer; 'titreme' varsa el titrer).
// Karakter kameraya konuşmaz (ağız kapalı), etrafa bakmaz; kol uzamaz (IK hedefi kol boyuyla sınırlı). Kostüm rolden (plan.kostum).
import { drawIskelet, inkLine, solve, DEFAULT, INK } from '/engine/src/iskelet.js';
import { takip } from '/engine/src/hareket.js';
import { duyguAnahtar, duyguyuIsle } from '/engine/src/duygu.js';
const DIR = new URL('.', import.meta.url).pathname;
const S = await (await fetch(DIR + 'sahne.json')).json();
export const NAME = DIR.split('/').filter(Boolean).pop(), FPS = S.FPS, DUR = S.DUR;
const { T, C, E, FLOOR, PLAN, EYLEM, OTURAK, ODAK, TUVAL, DARBE, YAS } = S;
const BLUE = '#2f6db5', WOOD = '#96683c';
const cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), seg = (t, a, b) => b > a ? cl((t - a) / (b - a)) : +(t >= a);
const ease = x => (x = cl(x), x * x * (3 - 2 * x)), lerp = (a, b, x) => a + (b - a) * x;
const an = (L, t) => { if (t <= L[0][0]) return L[0][1]; for (let i = 1; i < L.length; i++) if (t <= L[i][0]) return lerp(L[i - 1][1], L[i][1], ease((t - L[i - 1][0]) / (L[i][0] - L[i - 1][0]))); return L[L.length - 1][1]; };
const rng = seed => { let s = seed * 7919 + 13; return () => (s = (s * 16807) % 2147483647) / 2147483647 - .5; };
const DK = duyguAnahtar((S.DUYGU || []).filter(([, d]) => d !== 'notr').map(([t, d]) => [t - .3, d, .85]), .6);
const duygular = t => Object.fromEntries(Object.entries(DK).map(([k, L]) => [k, an(L, t)]));
const belirgin = P => ({ ...P, eller: 1, gozBoy: (P.gozBoy ?? 1) * 1.2, kas: Math.max(P.kas || 0, .75) });   // tercih: mimik sade ama belirgin
const isle = P => belirgin(duyguyuIsle(P));

const eylemAt = t => EYLEM.find(([a, b]) => a <= t && t < b);
const sahneMekan = t => { const g = T.filter(x => x <= t).length - 1; return g < 0 || S.SAHNELER[g] === 'mekan'; };
const yas = t => YAS.length ? ease(seg(t, YAS[0][0], YAS[0][1])) : 0;
const ciz = EYLEM.filter(e => e[2] === 'ciz').pop();
const darbeK = t => ciz ? ease(seg(t, ciz[0] + .4, ciz[0] + .4 + .8 * (ciz[1] - ciz[0] - .4))) : 0;   // render.py: darbe_k ile aynı
const TITREME = (PLAN.gruplar || []).some(g => (g.ekler || []).some(e => e.ad === 'titreme'));

// oturan karakter: kalça taburenin üstünde, yüzü odak nesnesine dönük
function oturPoz(t) {
  const a = yas(t), ev = eylemAt(t), ad = ev ? ev[2] : 'dusun', u = ev ? seg(t, ev[0], ev[1]) : 0;
  const kalca = [OTURAK[0] + 10, FLOOR - 178], diz = [OTURAK[0] + 92, FLOOR - 196], cene = [OTURAK[0] + 56 + 40 * a, FLOOR - 344 + 10 * a];
  let sag = diz, sagIK = 1, el = 'tut', bakY = lerp(-.3, .6, a), govdeEk = 0;
  if (ad === 'hayal') bakY = -.8;
  if (ad === 'vazgec') {                                                 // iki kez uzanır, titrer, geri çeker
    const k = Math.max(Math.sin(Math.PI * cl(u * 2)) * (u < .5), Math.sin(Math.PI * cl(u * 2 - 1)) * (u >= .5)) * .9;
    const hedef = [TUVAL[0] - 10, (TUVAL[1] + TUVAL[3]) / 2];
    sag = [lerp(diz[0], hedef[0], k) + 3 * k * Math.sin(t * 40), lerp(diz[1], hedef[1], k) + 3 * k * Math.cos(t * 33)];
    el = k > .3 ? 'acik' : 'tut'; govdeEk = 6 * k;
  }
  if (ad === 'ciz') {                                                    // fırça ucu darbenin çizilen noktasında
    const k = darbeK(t), i = Math.min(DARBE.length - 1, Math.floor(k * (DARBE.length - 1)));
    const uc = k > 0 ? DARBE[i] : [TUVAL[0] + 40, (TUVAL[1] + TUVAL[3]) / 2];
    const tr = TITREME ? 6 * (1 - k * .5) : 0;
    sag = [uc[0] - 46 + tr * Math.sin(t * 37), uc[1] + 12 + tr * Math.cos(t * 29)];
    govdeEk = 10 * ease(seg(t, ev[0], ev[0] + .5)); bakY = .1;
  }
  return { ...DEFAULT, x: kalca[0], y: kalca[1], yereBas: 0, olcek: .72, kalinlik: 12.5, titreme: 1.6 + a,
    uylukBoy: .85, baldirBoy: 1.76, bacakSolKalca: -90, bacakSagKalca: -86, bacakSolDiz: 90, bacakSagDiz: 86, ayakSol: -180, ayakSag: 0,
    govde: 3 + 17 * a * (ad === 'ciz' ? .4 : 1) + govdeEk, boyun: 6 + 20 * a * (ad === 'ciz' ? .3 : 1), bas: -4 + 8 * a, yuzYon: .75, bakisX: .7, bakisY: bakY,
    nefes: .55 * (1 - .5 * a), nefesHiz: .28 - .08 * a,
    kolSolIK: 1, kolSolHX: cene[0], kolSolHY: cene[1], kolSolBukum: 1,
    kolSagIK: sagIK, kolSagHX: sag[0], kolSagHY: sag[1], kolSagBukum: -1, elSagPoz: el,
    ...duygular(t), goz: 1 - .45 * a * (ad === 'ciz' ? .3 : 1) };
}
// kostüm (rolden): bere | tac
function kostum(g, J) {
  const k = PLAN.kostum; if (!k) return;
  const s = J.olcek, r = 64 * s, ba = (J.basAci || 0) * Math.PI / 180, up = [Math.sin(ba), -Math.cos(ba)];
  g.save(); g.translate(J.bas[0] + up[0] * r * .78 - 6 * s, J.bas[1] + up[1] * r * .78); g.rotate(ba - .22);
  if (k === 'bere') { g.fillStyle = '#2b3a67'; g.beginPath(); g.ellipse(0, 0, r * 1.02, r * .4, 0, 0, 6.29); g.fill(); g.strokeStyle = INK; g.lineWidth = 7 * s; g.stroke(); }
  else if (k === 'tac') { g.fillStyle = '#cda037'; g.beginPath(); g.moveTo(-r * .8, r * .2); for (const [x, y] of [[-.8, -.5], [-.4, -.1], [0, -.6], [.4, -.1], [.8, -.5], [.8, .2]]) g.lineTo(x * r, y * r); g.closePath(); g.fill(); g.strokeStyle = INK; g.lineWidth = 6 * s; g.stroke(); }
  g.restore();
}
function elAraci(g, J, P) {                                             // elindeki araç (fırça/kalem): ön kol doğrultusunda
  if (!PLAN.el) return;
  const ev = eylemAt(P._t), ad = ev ? ev[2] : '';
  if (ad !== 'ciz') return;
  const e = J.elSag, a = (J.kolSagAltAci || 90) * Math.PI / 180, d = [Math.sin(a), -Math.cos(a)];
  const uc = [e[0] + d[0] * 60, e[1] + d[1] * 60];
  g.strokeStyle = WOOD; g.lineWidth = 7; g.lineCap = 'round'; g.beginPath(); g.moveTo(e[0] - d[0] * 20, e[1] - d[1] * 20); g.lineTo(...uc); g.stroke();
  g.fillStyle = PLAN.el === 'firca' ? BLUE : INK; g.beginPath(); g.arc(uc[0], uc[1], 7, 0, 6.29); g.fill();
}
function kahraman(g, t, boil) {
  if (!sahneMekan(t)) return;
  const g0 = T.filter(x => x <= t).length - 1, giris = g0 > 0 && S.SAHNELER[g0 - 1] !== 'mekan' ? ease(seg(t, T[g0], T[g0] + .5)) : 1;
  const a = yas(t), poz = takip(s => isle(oturPoz(s)), t); poz._t = t;
  const gri = Math.round(43 + (112 - 43) * a * .6);
  g.save(); g.globalAlpha = giris * (1 - .85 * seg(t, DUR - 1, DUR - .2));
  const J = drawIskelet(g, poz, { seed: boil, t, col: `rgb(${gri},${gri - 5},${gri - 9})` });
  kostum(g, J); elAraci(g, J, poz);
  if (a > .2) {                                                          // yaşlanma: sakal uzar
    const b = seg(a, .2, 1), h = J.bas, r = 46, yy = poz.yuzYon * 16;
    for (let k = 0; k < 5; k++) inkLine(g, [[h[0] - 16 + yy + k * 8, h[1] + r * .72], [h[0] - 12 + yy + k * 7 + 4, h[1] + r * .8 + 30 * b]], 3.5, .6, rng(boil + k), `rgba(150,146,140,${.9 * b})`);
  }
  g.restore();
  return J;
}

export async function setup() {}
const ARKA = new Map();
async function arka(i) {
  if (!ARKA.has(i)) { const im = new Image(); im.src = `${DIR}arka/${String(i).padStart(5, '0')}.jpg`; await im.decode(); ARKA.set(i, im); }
  const im = ARKA.get(i); ARKA.delete(i - 2); return im;
}
export const KONUM = { bas: () => null };
export async function frame(g, t) {
  const i = Math.min(Math.round(t * FPS), Math.floor(DUR * FPS) - 1), boil = Math.floor(t * 8);
  g.drawImage(await arka(i), 0, 0);
  kahraman(g, t, boil);
}
