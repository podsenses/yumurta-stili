// 3B giriş karakter katmanı (tüm hikâyeler): oda3b.py'nin arka planları ve kamera.json'daki 3B yol üstünde karakter
// kapıdan girer, oturağına yürür ve oturur; etrafa bakmaz (tercih). Işık oturana kadar dimmer gibi açılır, canlı yayın göstergesi sürer.
// ?temiz=1: gösterge yok (odak geçişi için seyirci karesi).
import { drawIskelet, solve, DEFAULT, INK } from '/engine/src/iskelet.js';
import { yuru } from '/engine/src/hareket.js';
import { duyguyuIsle } from '/engine/src/duygu.js';
const DIR = new URL('.', import.meta.url).pathname;
const PLAN = await (await fetch(DIR + '../plan.json')).json();
export const NAME = 'giris', FPS = 24, DUR = 8;
const cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), ease = x => (x = cl(x), x * x * (3 - 2 * x)), lerp = (a, b, x) => a + (b - a) * x;
const ust = (P, y) => { const j = solve({ ...P, y: 0 }).J, low = Math.max(j.bilekSol[1], j.bilekSag[1], j.ayakUcuSol[1], j.ayakUcuSag[1]); return { ...P, y: y - low * P.olcek }; };
let H1;                                                               // olcek 1'de ayaktan başın tepesine piksel boyu
{ const j = solve({ ...DEFAULT, y: 0 }).J; H1 = Math.max(j.bilekSol[1], j.ayakUcuSol[1]) - (j.bas[1] - 64); }
const OTUR = { uylukBoy: .85, baldirBoy: 1.76, bacakSolKalca: -90, bacakSagKalca: -86, bacakSolDiz: 90, bacakSagDiz: 86, ayakSol: -180, ayakSag: 0,
  govde: 3, boyun: 6, bas: -4, bakisX: .7, bakisY: -.3, d_dusunceli: 1 };
let K, BG = {}; const TC0 = 5.5;                                  // zaman kodu kulisten devam eder (12.9 - 7.4)
export async function setup() {
  try { const f = new FontFace('Nunito', `url(${DIR}../kaynak/fonts/Nunito.ttf)`); await f.load(); document.fonts.add(f); } catch (e) {}
  K = await (await fetch(`${DIR}kamera.json`)).json();
  for (const n of [1, 2, 3]) { const im = new Image(); im.src = `${DIR}arka/kam${n}.jpg`; await im.decode(); BG[n] = im; }
}
function bere(g, J) {                                                  // rolün kostümü (plan.kostum)
  const k = PLAN.kostum; if (!k) return;
  const s = J.olcek, r = 64 * s, ba = (J.basAci || 0) * Math.PI / 180, up = [Math.sin(ba), -Math.cos(ba)];
  g.save(); g.translate(J.bas[0] + up[0] * r * .78 - 6 * s, J.bas[1] + up[1] * r * .78); g.rotate(ba - .22); g.strokeStyle = INK; g.lineWidth = 7 * s;
  if (k === 'bere') { g.fillStyle = '#2b3a67'; g.beginPath(); g.ellipse(0, 0, r * 1.02, r * .4, 0, 0, 6.29); g.fill(); g.stroke(); }
  else if (k === 'tac') { g.fillStyle = '#cda037'; g.beginPath(); g.moveTo(-r * .8, r * .2); for (const [x, y] of [[-.8, -.5], [-.4, -.1], [0, -.6], [.4, -.1], [.8, -.5], [.8, .2]]) g.lineTo(x * r, y * r); g.closePath(); g.fill(); g.stroke(); }
  g.restore();
}
export async function frame(g, t) {
  const i = Math.min(K.length - 1, Math.round(t * FPS)), k = K[i];
  g.drawImage(BG[k.kam + 1], 0, 0);
  const olcek = 1.7 * k.pxm / H1, yon = Math.abs(k.sx) < .15 ? 1 : Math.sign(k.sx);
  const yz = cl(k.sx * 1.15, -.85, .85), arkadan = k.sz > .45 ? 1 : 0;
  const temel = { ...DEFAULT, olcek, kalinlik: 12.5 * Math.min(1.6, Math.max(.7, olcek / .72)), yereBas: 0, yuzYon: arkadan ? 0 : yz, arkadan, bakisX: .6 * yz, nefes: .5, d_dusunceli: .5 };
  let P = ust(yuru({ ...temel, x: k.ayak[0] }, k.t * 1.8, k.hal === 'yuru' ? .9 : 0, yon), k.ayak[1]);
  let kirp = null;
  if (k.hal === 'otur') {
    const s = yon, o = { ...temel, ...OTUR, x: k.kalca[0], y: k.kalca[1], yuzYon: arkadan ? 0 : .75 * s, bakisX: .7 * s };
    for (const key of ['bacakSolKalca', 'bacakSagKalca', 'bacakSolDiz', 'bacakSagDiz', 'ayakSol', 'ayakSag']) o[key] = OTUR[key] * s;
    const sc = olcek / .72; o.kolSolIK = o.kolSagIK = 1; o.kolSolHX = o.x + 56 * sc * s; o.kolSolHY = o.y - 156 * sc; o.kolSagHX = o.x + 92 * sc * s; o.kolSagHY = o.y - 10 * sc;
    o.kolSolBukum = s; o.kolSagBukum = -s;
    const a = ease(k.x), Q = { ...o };
    for (const key in o) if (typeof o[key] === 'number' && typeof P[key] === 'number') Q[key] = lerp(P[key], o[key], a);
    Q.kolSolIK = Q.kolSagIK = a; P = Q;
    if (arkadan) kirp = k.kalca[1] + 10 * sc;                         // arkadan: bacaklar gövdenin ve oturağın ardında
  }
  P = duyguyuIsle(P); P.eller = 1; P.gozBoy = 1.2; P.kas = Math.max(P.kas || 0, .75);
  g.save(); if (kirp && ease(k.x) > .5) { g.beginPath(); g.rect(0, 0, 1080, kirp); g.clip(); }
  const J = drawIskelet(g, P, { seed: Math.floor(t * 8), t }); bere(g, J); g.restore();
  const on = new Image(); on.src = `${DIR}arka/on/${String(i).padStart(4, '0')}.png`; await on.decode(); g.drawImage(on, 0, 0);   // önde kalan nesneler
  // dimmer: ressam oturana kadar ışık yavaşça açılır (karakterin çevresi önce aydınlanır)
  const dk = .78 * (1 - ease(t / 5.4));
  if (dk > .003) {
    const c = [k.kalca[0], k.kalca[1] - 120 * olcek], gr = g.createRadialGradient(c[0], c[1], 80 * olcek, c[0], c[1], 1100 * olcek + 300);
    gr.addColorStop(0, `rgba(18,14,12,${dk * .35})`); gr.addColorStop(1, `rgba(18,14,12,${dk})`); g.fillStyle = gr; g.fillRect(0, 0, 1080, 1920);
  }
  if (!new URLSearchParams(location.search).get('temiz')) { yayin(g, t, k.ad); }

}

function yayin(g, t, ad) {                                              // canlı yayın göstergesi (kulisle aynı)
  g.save(); g.strokeStyle = 'rgba(255,255,255,.9)'; g.lineWidth = 6;
  for (const [x, y, sx, sy] of [[60, 140, 1, 1], [1020, 140, -1, 1], [60, 1780, 1, -1], [1020, 1780, -1, -1]]) {
    g.beginPath(); g.moveTo(x, y + sy * 70); g.lineTo(x, y); g.lineTo(x + sx * 70, y); g.stroke();
  }
  g.font = '800 44px Nunito, sans-serif'; g.textBaseline = 'middle';
  const aw = g.measureText(ad).width; g.fillStyle = 'rgba(30,28,26,.55)'; g.fillRect(84, 166, 200, 64); g.fillRect(996 - aw - 40, 166, aw + 40, 64);
  const T = t + TC0;
  if (Math.floor(T * 2) % 2 === 0) { g.fillStyle = '#d23c2c'; g.beginPath(); g.arc(116, 198, 14, 0, 6.29); g.fill(); }
  g.fillStyle = '#fff'; g.fillText('CANLI', 142, 200); g.fillText(ad, 996 - aw - 20, 200);
  const tc = `00:00:${String(Math.floor(T)).padStart(2, '0')}:${String(Math.floor((T % 1) * 24)).padStart(2, '0')}`;
  g.font = '700 34px monospace'; g.fillStyle = 'rgba(255,255,255,.85)'; g.fillText(tc, 96, 1740);
  g.restore();
}

