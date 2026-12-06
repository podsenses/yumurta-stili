// Ressam (sesli) — Mehmet'in kaydıyla senkron, 34.7 sn.
// Zamanlar voice/words.json'dan (tools/hizala.py: sessizlik + hece), ses özellikleri voice/ozellik.json'dan (tools/ses_ozellik.py).
// Hangi duygu: metindeki [etiket] (voice/metin.txt). Ne kadar güçlü: kaydın yüksekliği ve perdesi (yogun). Ağız: ses zarfı. Baş vuruşları: vurgu.
import { drawIskelet, inkLine, DEFAULT, INK } from '/engine/src/iskelet.js';
import { takip } from '/engine/src/hareket.js';
import { duyguAnahtar, duyguyuIsle } from '/engine/src/duygu.js';
import { paper } from '/engine/src/kagit.js';
const HIKAYE = new URLSearchParams(location.search).get('story') || 'ressam-ses';   // başka bir klasör aynı sahneyi kendi kaydıyla kullanabilir
const yukle = async f => (await fetch(`/stories/${HIKAYE}/voice/${f}`)).json();
const W = await yukle('words.json'), OZ = await yukle('ozellik.json');
export const NAME = 'ressam-ses', FPS = 30, DUR = W.duration;
const CH = W.chunks, BLUE = '#2f6db5';
const ZEMIN = 1520, TUVAL = [600, 820, 300, 400];

// ---- gruplar: // ya da /// ile biten parçaya kadar
const G = []; { let g = []; for (const c of CH) { g.push(c); if (c.durak >= 2) { G.push(g); g = []; } } if (g.length) G.push(g); }
const S = G.map(g => g[0].start), E = G.map(g => g[g.length - 1].end);

// ---- ses özelliği: t anındaki değer (kareler arası doğrusal)
const oz = (k, t) => { const a = OZ[k], f = t * OZ.fps, i = Math.max(0, Math.min(a.length - 2, Math.floor(f))), u = Math.max(0, Math.min(1, f - i)); return a[i] * (1 - u) + a[i + 1] * u; };
// baş vuruşu: vurgu dizisinin sönümlü yayla evrişimi (önceden hesaplanır)
const NOD = (() => { const v = OZ.vurgu, o = new Float32Array(v.length), w = 2 * Math.PI * 3.2, z = .5;
  for (let i = 0; i < v.length; i++) if (v[i] > .05) for (let k = 0; k < 30 && i + k < v.length; k++) { const tau = k / OZ.fps; o[i + k] += v[i] * Math.exp(-z * w * tau) * Math.sin(w * tau); }
  return o; })();
const nod = t => NOD[Math.max(0, Math.min(NOD.length - 1, Math.round(t * OZ.fps)))];

// ---- tuvaldeki iki çizgi: fırça ucu (IK hedefi) bu yolları izler; çizilen kısım = yolun o ana kadarki parçası
const yol1 = s => [650 + 170 * s, 960 - 60 * s + 18 * Math.sin(s * 5)];                        // "fırça darbesi": mavi tek darbe
const yol2 = (s, t) => [625 + 255 * s, 1085 - 10 * s + 4 * Math.sin(t * 11) + 2.5 * Math.sin(t * 17.3 + 1)];   // titreyen elin ilk çizgisi (ufuk)
const D1 = [CH[7].start + .1, CH[8].end - .1];                        // "hiç atılmamış bir hamleden daha değerlidir" boyunca
const D2 = [CH[12].start + .5, CH[13].end];                           // "hakikat ise o titreyen elin attığı ilk çizgidir"
const ease = x => x * x * (3 - 2 * x), ilerle = (t, [a, b]) => ease(Math.max(0, Math.min(1, (t - a) / (b - a))));

// ---- anahtar kareler
const duygular = [[S[0] - .35, CH[0].duygu], ...G.slice(1).map((g, i) => [S[i + 1] - .35, g[0].duygu])];
const goz = [[0, 1]]; for (let t = 2.3; t < DUR - .5; t += 2.9 + (t * 7 % 1.3)) goz.push([t, 1], [t + .05, 0, 'lin'], [t + .15, 1]);
export const OBJECTS = { adam: { ...DEFAULT, x: 370, y: ZEMIN, nefes: .6, kolSagUzanti: 95, kolSagBukum: 1, kolSagHX: 650, kolSagHY: 960 } };
export const KEYS = { adam: {
  ...duyguAnahtar(duygular, .45),
  goz,
  kolSagIK: [[0, 0], [CH[6].start - .5, 0], [CH[6].start, 1], [CH[6].end + .2, 1], [S[3] - .4, 1], [E[3] + .4, 1], [E[3] + 1.0, 0], [D2[0] - .7, 0], [D2[0] - .1, 1], [D2[1] + .3, 1], [D2[1] + 1.2, 0]],
  kolSagHX: [[0, 650], [CH[6].start, 700], [CH[6].start + .3, 735], [CH[6].start + .6, 700]],
  kolSagHY: [[0, 960], [CH[6].start, 1000], [CH[6].start + .3, 985], [CH[6].start + .6, 1000]],
  govde: [[0, 0], [D2[0] - .6, 0], [D2[0], 7], [D2[1] + .3, 7], [D2[1] + 1.2, -2]],
  bakisX: [[0, 0], [S[2] - .2, 0], [S[2] + .2, .8], [E[3], .8], [E[3] + .5, 0], [D2[0] - .5, 0], [D2[0], .8], [D2[1] + .4, .8], [D2[1] + 1, 0]],
} };

const rng = seed => { let s = seed * 7919 + 13; return () => (s = (s * 16807) % 2147483647) / 2147483647 - .5; };
let BG;
export function setup() { BG = [1, 2, 3].map(s => paper(s, [239, 231, 215])); }

// ham poza sesten gelenleri ekle (takip bu fonksiyonun geçmişine bakar, yani baş vuruşları da yay gibi izlenir)
function sesli(p, t) {
  const o = { ...p };
  o.duyguYogun = .55 + .75 * oz('yogun', t);
  o.agiz = Math.min(1, (o.agiz || 0) + oz('env', t) * .85);
  o.bas += 6 * nod(t); o.boyun += 2 * nod(t);
  if (t > D1[0] - .4 && t < D1[1] + .4) { const q = yol1(ilerle(t, D1)); o.kolSagHX = q[0]; o.kolSagHY = q[1]; }
  if (t > D2[0] - .6) { const q = yol2(ilerle(t, D2), t); o.kolSagHX = q[0]; o.kolSagHY = q[1]; }
  return o;
}

function sovale(g, t, r) {
  const [x, y, w, h] = TUVAL, cx = x + w / 2;
  inkLine(g, [[cx, y - 40], [cx - 140, ZEMIN + 10]], 10, 1.4, r);
  inkLine(g, [[cx, y - 40], [cx + 140, ZEMIN + 10]], 10, 1.4, r);
  inkLine(g, [[cx, y - 40], [cx + 30, ZEMIN]], 8, 1.4, r);
  inkLine(g, [[x - 20, y + h + 12], [x + w + 20, y + h + 12]], 10, 1.4, r);
  g.fillStyle = '#fbf8f1'; g.fillRect(x, y, w, h);
  inkLine(g, [[x, y], [x + w, y], [x + w, y + h], [x, y + h], [x, y]], 10, 1.2, r);
  const ciz = (f, D, col, lw) => { const s1 = ilerle(t, D); if (s1 <= 0) return; const pts = [];
    for (let i = 0; i <= 40; i++) { const s = s1 * i / 40, tt = D[0] + (D[1] - D[0]) * s; pts.push(f(s, tt)); }
    g.strokeStyle = col; g.lineWidth = lw; g.lineCap = g.lineJoin = 'round'; g.beginPath(); pts.forEach((p, i) => i ? g.lineTo(...p) : g.moveTo(...p)); g.stroke(); };
  ciz(yol1, D1, BLUE, 16);
  ciz(yol2, D2, INK, 9);
}

function altyazi(g, t) {
  const c = CH.find(c => t >= c.start - .15 && t < c.end + .6); if (!c) return;
  const ws = W.words.filter(w => w.start >= c.start - 1e-3 && w.end <= c.end + 1e-3);
  g.font = '72px "Patrick Hand", sans-serif'; g.textBaseline = 'middle';
  const sp = g.measureText(' ').width, tot = ws.reduce((a, w) => a + g.measureText(w.word).width, 0) + sp * (ws.length - 1);
  let x = 540 - tot / 2;
  for (const w of ws) { g.fillStyle = t >= w.start ? INK : 'rgba(43,38,34,.28)'; g.textAlign = 'left'; g.fillText(w.word, x, 1760); x += g.measureText(w.word).width + sp; }
}

export function frame(g, t, v, ctx) {
  const boil = Math.floor(t * 8);
  g.drawImage(BG[boil % 3], 0, 0);
  g.save(); g.translate(540, 1080); g.scale(1.3, 1.3); g.translate(-590, -1150);
  sovale(g, t, rng(boil + 50));
  inkLine(g, [[60, ZEMIN + 12], [1020, ZEMIN + 12]], 5, 1, rng(boil + 80));
  const poz = takip(s => duyguyuIsle(sesli(ctx.at(s).adam, s)), t);
  const simdi = sesli(v.adam, t); poz.kolSagHX = simdi.kolSagHX; poz.kolSagHY = simdi.kolSagHY;   // fırça ucu çizginin tam üstünde kalsın
  const J = drawIskelet(g, poz, { seed: boil, t });
  const a = J.kolSagAltAci * Math.PI / 180, d = [Math.sin(a), -Math.cos(a)], s = J.olcek, h = J.elSag;
  const uc = [h[0] + d[0] * 95 * s, h[1] + d[1] * 95 * s];
  inkLine(g, [[h[0] - d[0] * 12, h[1] - d[1] * 12], uc], 8, .6, rng(boil + 90));
  g.fillStyle = BLUE; g.beginPath(); g.ellipse(uc[0], uc[1], 9, 14, a, 0, 6.29); g.fill();
  g.restore();
  altyazi(g, t);
  if (t > DUR - 1) { g.fillStyle = `rgba(239,231,215,${Math.min(1, (t - DUR + 1) / .8)})`; g.fillRect(0, 0, 1080, 1920); }
}
