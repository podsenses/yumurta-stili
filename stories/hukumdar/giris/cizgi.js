// Nokta girişinin karakter katmanı (tools/sahne_girisi.py bu dosyayı stories/<ad>/giris/ içine kopyalar; burada düzenle):
// KAM 1 kulis: hikâyenin çizgi adamı gerinir, boynunu çevirir, kostümünü (plan.kostum: bere | tac | yok) takar, kamerayı fark edip camına tıklatır
// (ressam-tam açılışıyla aynı). 3B boş sahne: adam sağ kulisten ortadaki spota yürür, seyirciye döner (yerini giris.json verir).
// Titreme yok (Mehmet 2026-12-08): iskelet titreme 0, tohum sabit.
import { drawIskelet, solve, DEFAULT, INK } from '/engine/src/iskelet.js';
import { takip, yuru } from '/engine/src/hareket.js';
import { duyguyuIsle } from '/engine/src/duygu.js';
const DIR = new URL('.', import.meta.url).pathname;                    // /stories/<ad>/giris/
const AC = await (await fetch(DIR + '../acilis/acilis.json')).json(), PRE = AC.PRE;
const GJ = await (await fetch(DIR + 'giris.json')).json();
const PLAN = await (await fetch(DIR + '../plan.json')).json();
export const NAME = 'giris', FPS = 24, DUR = GJ.DUR;
const FLOOR = 1250, OY = 70;                                          // acilis.py: ZEMIN = FLOOR + OY
const cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), seg = (t, a, b) => b > a ? cl((t - a) / (b - a)) : +(t >= a);
const ease = x => (x = cl(x), x * x * (3 - 2 * x)), lerp = (a, b, x) => a + (b - a) * x;
const belirgin = P => ({ ...P, eller: 1, gozBoy: (P.gozBoy ?? 1) * 1.2, kas: Math.max(P.kas || 0, .75) });
const isle = P => belirgin(duyguyuIsle(P));
const yere = P => { const j = solve({ ...P, y: 0 }).J, low = Math.max(j.bilekSol[1], j.bilekSag[1], j.ayakUcuSol[1], j.ayakUcuSag[1]); return { ...P, y: FLOOR - low * P.olcek }; };
const ayakta = (x, ek = {}) => yere({ ...DEFAULT, x, y: 0, yereBas: 0, olcek: .72, kalinlik: 12.5, titreme: 0, nefes: .5, ...ek });
const plan = t => AC.planlar.find(p => p.t[0] <= t && t < p.t[1]) || AC.planlar[AC.planlar.length - 1];
function sarsinti(t, el) {
  let dx = el * (5 * Math.sin(2.1 * t) + 3 * Math.sin(3.7 * t + 1)), dy = el * (4 * Math.sin(1.7 * t + 2) + 2 * Math.sin(4.3 * t));
  for (const ti of AC.dokun) if (t > ti) { const k = Math.exp(-(t - ti) * 14); dx += 9 * k * Math.sin(70 * (t - ti)); dy += 6 * k * Math.cos(55 * (t - ti)); }
  return [dx, dy];
}
function kam(t) {
  const p = plan(t), u = ease(seg(t, ...p.t)), [dx, dy] = sarsinti(t, p.el);
  const z = Math.max(1, lerp(...p.z, u)), cx = lerp(p.c[0][0], p.c[1][0], u) + dx, cy = lerp(p.c[0][1], p.c[1][1], u) + dy;
  const w = 1080 / z, h = 1920 / z;
  return { p, z, aci: 0, x0: z === 1 ? 0 : cl(cx - w / 2, 0, 1080 - w), y0: z === 1 ? 0 : cl(cy - h / 2, 0, 1920 - h) };
}
function kostum(g, J, nerede) {                                       // rolün kostümü: elde ya da başta
  const k = PLAN.kostum; if (!k || !nerede) return;
  const s = J.olcek, r = 64 * s;
  let c, a;
  if (nerede === 'el') { c = [J.elSag[0], J.elSag[1] - 10 * s]; a = -.2; }
  else { const ba = (J.basAci || 0) * Math.PI / 180, up = [Math.sin(ba), -Math.cos(ba)]; c = [J.bas[0] + up[0] * r * .78 - 6 * s, J.bas[1] + up[1] * r * .78]; a = ba - .22; }
  g.save(); g.translate(...c); g.rotate(a); g.strokeStyle = INK; g.lineWidth = 7 * s;
  if (k === 'bere') { g.fillStyle = '#2b3a67'; g.beginPath(); g.ellipse(0, 0, r * 1.02, r * .4, 0, 0, 6.29); g.fill(); g.stroke(); g.beginPath(); g.moveTo(0, -r * .38); g.lineTo(4 * s, -r * .62); g.stroke(); }
  else if (k === 'tac') { g.fillStyle = '#cda037'; g.beginPath(); g.moveTo(-r * .8, r * .2); for (const [x, y] of [[-.8, -.5], [-.4, -.1], [0, -.6], [.4, -.1], [.8, -.5], [.8, .2]]) g.lineTo(x * r, y * r); g.closePath(); g.fill(); g.stroke(); }
  g.restore();
}
const omuz = P => { const j = solve(P).J; return [P.x + j.omuz[0] * P.olcek, P.y + j.omuz[1] * P.olcek]; };
const basUst = P => { const j = solve(P).J; return [P.x + j.bas[0] * P.olcek, P.y + (j.bas[1] - 64) * P.olcek]; };
const KX = 520, KOSTUM_MASA = [660, 1000];
function kulisPoz(t) {
  const K = AC.kulis, [d0, d1] = K.dokun;
  const fark = ease(seg(t, K.fark, K.fark + .25));
  const yak = ease(seg(t, K.yak[0], K.yak[1])) * (1 - ease(seg(t, K.geri[0], K.geri[1])));
  let it = 0; for (const ti of K.dokun) it = Math.max(it, Math.exp(-(((t - ti) / .07) ** 2)));
  const boyun = seg(t, ...K.boyun), bu = PLAN.kostum ? seg(t, ...K.bere) : 0;
  let P = ayakta(lerp(KX, 560, yak), { olcek: lerp(.72, 1.5, yak), yuzYon: lerp(.35 + .5 * Math.sin(boyun * 6.28) * (boyun > 0 && boyun < 1), 0, fark), bakisX: lerp(.3, 0, fark),
    bas: 12 * Math.sin(boyun * 6.28 * 1.5) * Math.sin(Math.PI * boyun), d_dusunceli: .4 * (1 - fark),
    d_saskin: .9 * fark * (1 - seg(t, K.yak[0], K.yak[0] + .3)), d_neseli: .6 * seg(t, d1, d1 + .3) + .3 * seg(t, K.bere[1] - .2, K.bere[1]) * (1 - fark),
    govde: -3 * it, elSagPoz: (t > K.yak[1] - .1 && t < K.geri[0] + .2) ? 'isaret' : bu > 0 && bu < .4 ? 'acik' : 'tut' });
  const ad = (t > K.yak[0] && t < K.yak[1]) || (t > K.geri[0] && t < K.geri[1]);
  if (ad) P = yuru(P, t * 2.2, .5, 1);
  P = yere(P);
  { const b = basUst(P)[1] + 64 * P.olcek; P.y += (800 - b) * yak; }
  const om = omuz(P), s = P.olcek;
  const esne = Math.sin(Math.PI * seg(t, ...K.esne));
  if (esne > 0) { P.kolSolIK = P.kolSagIK = esne; P.kolSolHX = om[0] - 70 * s; P.kolSagHX = om[0] + 70 * s; P.kolSolHY = P.kolSagHY = om[1] - 210 * s; P.kolSolBukum = -1; P.kolSagBukum = 1; P.govde = -4 * esne; }
  if (bu > 0 && bu < 1) {
    const bh = basUst(P), tgt = bu < .45 ? KOSTUM_MASA : [bh[0] + 20 * s, bh[1] - 10 * s];
    P.kolSagIK = Math.min(1, Math.sin(Math.PI * bu) * 2); P.kolSagHX = tgt[0]; P.kolSagHY = tgt[1]; P.kolSagBukum = 1; P.govde = 6 * Math.sin(Math.PI * seg(bu, 0, .5));
  }
  const kol = ease(seg(t, K.yak[1] - .15, d0 - .05)) * (1 - ease(seg(t, d1 + .15, K.geri[0] + .2)));
  if (kol > 0) { P.kolSagIK = kol; P.kolSagHX = om[0] + 115 * s; P.kolSagHY = om[1] - 40 * s - 8 * it; P.kolSagBukum = 1; }
  P._kostum = !PLAN.kostum ? null : t < K.bere[0] + .4 * (K.bere[1] - K.bere[0]) ? null : bu < .85 && bu > 0 ? 'el' : 'bas';
  return P;
}
function halkalar(g, t, S) {
  for (const ti of AC.dokun) if (t > ti && t < ti + .4) {
    const u = (t - ti) / .4;
    for (const k of [0, .25]) { const v = cl(u - k); if (v <= 0) continue;
      g.strokeStyle = `rgba(255,255,255,${.9 * (1 - v)})`; g.lineWidth = 8 * (1 - v) + 1; g.beginPath(); g.ellipse(S[0], S[1], 20 + 260 * v, 18 + 230 * v, 0, 0, 6.29); g.stroke(); }
  }
}
export function yayin(g, t, ad, tc0) {                                // canlı yayın göstergesi (giris de kullanır)
  g.save(); g.strokeStyle = 'rgba(255,255,255,.9)'; g.lineWidth = 6;
  for (const [x, y, sx, sy] of [[60, 140, 1, 1], [1020, 140, -1, 1], [60, 1780, 1, -1], [1020, 1780, -1, -1]]) {
    g.beginPath(); g.moveTo(x, y + sy * 70); g.lineTo(x, y); g.lineTo(x + sx * 70, y); g.stroke();
  }
  g.font = '800 44px Nunito, sans-serif'; g.textBaseline = 'middle';
  const aw = g.measureText(ad).width; g.fillStyle = 'rgba(30,28,26,.55)'; g.fillRect(84, 166, 200, 64); g.fillRect(996 - aw - 40, 166, aw + 40, 64);
  if (Math.floor(t * 2) % 2 === 0) { g.fillStyle = '#d23c2c'; g.beginPath(); g.arc(116, 198, 14, 0, 6.29); g.fill(); }
  g.fillStyle = '#fff'; g.fillText('CANLI', 142, 200); g.fillText(ad, 996 - aw - 20, 200);
  const s = t - tc0, tc = `00:00:${String(Math.floor(s)).padStart(2, '0')}:${String(Math.floor((s % 1) * 24)).padStart(2, '0')}`;
  g.font = '700 34px monospace'; g.fillStyle = 'rgba(255,255,255,.85)'; g.fillText(tc, 96, 1740);
  g.restore();
}
function acilis(g, t, boil) {
  if (t < AC.dalis[1]) return;
  const K = kam(t);
  let poz = takip(s => isle(kulisPoz(Math.max(K.p.t[0], s))), t);
  const simdi = kulisPoz(t);
  for (const key of ['y', 'x', 'olcek', 'kolSagIK', 'kolSagHX', 'kolSagHY', 'kolSolIK', 'kolSolHX', 'kolSolHY', 'elSagPoz']) if (key in simdi) poz[key] = simdi[key];
  g.save(); g.scale(K.z, K.z); g.translate(-K.x0, -K.y0 + OY);
  const J = drawIskelet(g, poz, { seed: 1, t });
  kostum(g, J, simdi._kostum);
  g.restore();
  if (J.parmakSag) halkalar(g, t, [(J.parmakSag[0] - K.x0) * K.z, (J.parmakSag[1] + OY - K.y0) * K.z]);
  if (t < AC.dalis[1] + .12) { g.fillStyle = `rgba(250,247,238,${1 - seg(t, AC.dalis[1], AC.dalis[1] + .12)})`; g.fillRect(0, 0, 1080, 1920); }
  yayin(g, t, K.p.ad, AC.dalis[1]);
}
export async function setup() {
  try { const f = new FontFace('Nunito', `url(${DIR}../kaynak/fonts/Nunito.ttf)`); document.fonts.add(await f.load()); } catch (e) {}
}
const ARKA = new Map();
async function arka(i) {
  if (!ARKA.has(i)) { const im = new Image(); im.src = `${DIR}arka/${String(i).padStart(5, '0')}.jpg`; await im.decode(); ARKA.set(i, im); }
  const im = ARKA.get(i); ARKA.delete(i - 2); return im;
}
const omuzH = (() => { const P = { ...DEFAULT, x: 0, y: 0, yereBas: 0, olcek: 1 }, j = solve(P).J;
  return Math.max(j.bilekSol[1], j.bilekSag[1], j.ayakUcuSol[1], j.ayakUcuSag[1]) - (j.bas[1] - 64); })();   // olcek 1'de baştan ayağa boy
function sahne(g, t, c) {                                              // 3B sahnede adam: ayak (c.x, c.y), boy c.h px
  const s = c.h / omuzH, yurur = c.yur, yon = c.yon || 0;
  let P = { ...DEFAULT, x: c.x, y: 0, yereBas: 0, olcek: s, kalinlik: Math.max(6, 12.5 * s / .72), titreme: 0, nefes: .5, eller: 1,
    yuzYon: yurur ? .7 * yon : 0, bakisX: yurur ? .7 * yon : 0, d_dusunceli: .3, d_neseli: yurur ? 0 : .3 };
  if (yurur) P = yuru(P, t * 1.8, .9, yon >= 0 ? 1 : -1);
  const j = solve({ ...P, y: 0 }).J, low = Math.max(j.bilekSol[1], j.bilekSag[1], j.ayakUcuSol[1], j.ayakUcuSag[1]);
  P.y = c.y - low * s;
  const J = drawIskelet(g, isle(P), { seed: 1, t });
  kostum(g, J, 'bas');
}
export async function frame(g, t) {
  const i = Math.min(Math.round(t * FPS), Math.floor(DUR * FPS) - 1);
  g.drawImage(await arka(i), 0, 0);
  if (t < PRE) return acilis(g, t, 1);
  const c = GJ.kar[i];
  if (c && c.g) sahne(g, t, c);
  if (c && c.seyirci) seyirci(g);
  if (c && c.yayin) yayin(g, t, c.kam, AC.dalis[1]);
}
function seyirci(g) {                                                   // seyirci başları adamın önünde kalır (sahne_girisi.py ile aynı)
  g.fillStyle = 'rgb(12,10,10)';
  for (let i = 0; i < 9; i++) { const x = 40 + i * 128 + (i % 2) * 30, y = 1720 + (i % 3) * 22;
    g.beginPath(); g.ellipse(x, y, 62, 70, 0, 0, 6.29); g.fill(); g.fillRect(x - 110, y + 40, 220, 1920); }
}
