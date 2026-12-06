// Fıtrat — "Gündem Ailesi" yumurta görünümüyle eklemli karakter (engine/src/yumurta2d.js). Sahne, karakter ve altyazı burada çizilir.
// Karakter anlatıcı değil, hikâyeyi yaşar; ağzı kapalı, ses iç ses gibi akar. Zamanlar sahne.json'dan (kaynak/render.py).
//   ofis  (grup 1-2)  uymayan iş: kare takozu yuvarlak deliğe sokmaya çalışır, ter, yumruk, baş ellerde, pencere, ayna
//   bahçe (grup 3)    akşamüstü yürürken yerde bir kürek ve fide fark eder, akıcı ve neşeyle diker, çiçekler açar
//   tepe  (grup 4)    eller durur, derin nefes, yüzü aydınlanır, başını kaldırıp ufka bakar
//   yol   (grup 5)    dikleşir; bir an omuzları düşer; gülümser; kararlı adımlarla ışıyan yolda ilerler
import { DEFAULT } from '/engine/src/iskelet.js';
import { drawYumurta, PLUM, shade } from '/engine/src/yumurta2d.js';
import { takip, yuru } from '/engine/src/hareket.js';
import { duyguAnahtar, duyguyuIsle as _dI } from '/engine/src/duygu.js';
const duyguyuIsle = P => ({ ..._dI(P), agiz: 0 });          // ağız hep kapalı (iç ses)
const DIR = new URL('.', import.meta.url).pathname;
const S = await (await fetch(DIR + 'sahne.json')).json();
export const NAME = 'fitrat', FPS = S.FPS, DUR = S.DUR;
const { T, C, E, FLOOR } = S;
const cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), seg = (t, a, b) => b > a ? cl((t - a) / (b - a)) : +(t >= a);
const ease = x => (x = cl(x), x * x * (3 - 2 * x)), lerp = (a, b, x) => a + (b - a) * x;
const an = (L, t) => { if (t <= L[0][0]) return L[0][1]; for (let i = 1; i < L.length; i++) if (t <= L[i][0]) return lerp(L[i - 1][1], L[i][1], ease((t - L[i - 1][0]) / (L[i][0] - L[i - 1][0]))); return L[L.length - 1][1]; };
const rng = seed => { let s = (Math.abs(Math.floor(seed)) * 7919 + 13) % 2147483647 || 1; return () => (s = (s * 16807) % 2147483647) / 2147483647 - .5; };

export async function setup() {
  const f = new FontFace('Nunito', `url(${DIR}kaynak/fonts/Nunito.ttf)`, { weight: '200 1000' });
  document.fonts.add(await f.load());
}

// ---------------- kahraman ----------------
const LOOK = { cloth: '#2f7a6a', shirt: '#f4efe6', tie: '#c2453c', buttons: '#e7c56a', hairStyle: 'sides', hairColor: '#4a3128' };
const DK = duyguAnahtar((S.DUYGU || []).filter(([, d]) => d !== 'notr').map(([t, d]) => [t - .3, d, .85]), .6);
const duygular = t => Object.fromEntries(Object.entries(DK).map(([k, L]) => [k, an(L, t)]));

// ofis olayları (grup 0-1)
const B = { x0: -140, x1: 545 };
const BOY = { olcek: 1.15, uylukBoy: .62, baldirBoy: .62 };
const BAS_Y = FLOOR - 560;                                        // başın yaklaşık yüksekliği (eller başa giderken)                                   // giriş yürüyüşü
const OF = {
  yuru: [.2, T[0] + 1.3], it: [T[0] + 1.5, C[0][1] + 2.4], ter: C[0][1] + 2.5, terSil: [C[0][1] + 2.6, C[0][1] + 3.4], egil: [E[0] - .2, E[0] + .6],
  yumruk: C[1][0], kafa: C[1][1], pencere: C[1][2], ayna: C[1][3], cevir: C[1][3] + .9,
};
const TAKOZ = [705, 1188];                                         // takozun durduğu yer (tezgâhın üstü)
const bx = t => lerp(B.x0, B.x1, ease(seg(t, ...OF.yuru)));
function ofisPoz(t) {
  const x = bx(t), v = (bx(t + .05) - bx(t - .05)) / .1;
  const it = seg(t, ...OF.it), itme = it > 0 && it < 1 ? Math.max(0, Math.sin(it * Math.PI * 5)) : 0;   // takozu tekrar tekrar bastırır
  const tut = ease(seg(t, OF.it[0] - .4, OF.it[0])) * (1 - ease(seg(t, OF.terSil[0] - .2, OF.terSil[0] + .2)));
  const sil = seg(t, ...OF.terSil), silme = Math.sin(sil * Math.PI);
  const egil = ease(seg(t, ...OF.egil)) * (1 - ease(seg(t, OF.yumruk - .35, OF.yumruk)));
  const yum = ease(seg(t, OF.yumruk - .1, OF.yumruk + .25)) * (1 - ease(seg(t, OF.kafa - .3, OF.kafa)));
  const kafa = ease(seg(t, OF.kafa - .15, OF.kafa + .35)) * (1 - ease(seg(t, OF.pencere - .3, OF.pencere + .1)));
  const pen = ease(seg(t, OF.pencere - .2, OF.pencere + .5)) * (1 - ease(seg(t, OF.ayna - .3, OF.ayna + .1)));
  const ayn = ease(seg(t, OF.ayna - .2, OF.ayna + .4)), cev = ease(seg(t, OF.cevir, OF.cevir + .35));
  const yorgun = 1 - .5 * ease(seg(t, OF.it[0], OF.it[0] + .5));
  const P = { ...DEFAULT, ...BOY, x: x - 60 * ayn, y: FLOOR, yereBas: 1, nefes: .7, nefesHiz: .22,
    govde: 6 * yorgun + 8 * itme * tut + 10 * egil - 4 * pen + 4 * kafa, boyun: 10 * yorgun + 14 * egil + 16 * kafa,
    bas: 4 * yorgun + 12 * egil + 6 * kafa - 8 * pen,
    yuzYon: lerp(.5, .2, kafa) + .3 * pen - lerp(0, 1.15, ayn) + lerp(0, 1.4, cev) * ayn, bakisX: .5 * pen - .8 * ayn * (1 - cev) + .7 * cev * ayn,
    bakisY: .5 * egil + .6 * kafa - .3 * pen,
    kolSolOmuz: 10 + 28 * yum, kolSolDirsek: -10 - 120 * yum, kolSagOmuz: -10 - 28 * yum, kolSagDirsek: 10 + 120 * yum,
    // iki el takozda (itme) ya da başın iki yanında
    kolSagIK: tut, kolSagHX: TAKOZ[0] - 34 + 16 * itme, kolSagHY: TAKOZ[1] - 10, kolSagBukum: 1,
    kolSolIK: Math.max(tut, silme), kolSolHX: lerp(TAKOZ[0] - 66 + 16 * itme, x + 70, silme), kolSolHY: lerp(TAKOZ[1] + 10, BAS_Y - 60, silme), kolSolBukum: -1,
    elBasa: kafa,
    ter: ease(seg(t, OF.ter - .3, OF.ter)) * (1 - ease(seg(t, OF.terSil[0] + .3, OF.terSil[1]))),
    ...duygular(t), d_dusunceli: 0 };
  return yuru(P, (x - B.x0) / 120, cl(Math.abs(v) / 260) * .8, 1);
}

// ---------------- çizim yardımcıları ----------------
function glow(g, x, y, r, col, a = 1) {                              // ışık veren şeylerin geniş ve düz halesi
  const gr = g.createRadialGradient(x, y, 0, x, y, r); gr.addColorStop(0, col); gr.addColorStop(1, 'rgba(0,0,0,0)');
  g.save(); g.globalCompositeOperation = 'lighter'; g.globalAlpha = a; g.fillStyle = gr; g.fillRect(x - r, y - r, r * 2, r * 2); g.restore();
}
function box(g, x, y, w, h, fill, r = 10, lw = 6) { g.beginPath(); g.roundRect(x, y, w, h, r); g.fillStyle = fill; g.fill(); g.strokeStyle = PLUM; g.lineWidth = lw; g.stroke(); }
function vgrad(g, y0, y1, stops) { const gr = g.createLinearGradient(0, y0, 0, y1); stops.forEach(([o, c]) => gr.addColorStop(o, c)); return gr; }

// ---------------- ofis (gece, tek ana ışık: tezgâhın üstündeki lamba) ----------------
function sehir(g, x, y, w, h, t, insanlar) {                       // pencereden gece şehri; karşı binada neşeyle çalışan insanlar
  g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip();
  g.fillStyle = vgrad(g, y, y + h, [[0, '#1c2160'], [.6, '#3a3f9a'], [1, '#6d5fb8']]); g.fillRect(x, y, w, h);
  glow(g, x + w * .78, y + h * .2, 120, 'rgba(255,250,220,.55)'); g.fillStyle = '#fffbea'; g.beginPath(); g.arc(x + w * .78, y + h * .2, 26, 0, 6.29); g.fill();
  const r = rng(7);
  for (let i = 0; i < 40; i++) { g.fillStyle = `rgba(255,255,255,${.4 + r() * .6})`; g.fillRect(x + (r() + .5) * w, y + (r() + .5) * h * .5, 3, 3); }
  g.fillStyle = '#26245a';                                          // uzak siluet
  for (let i = 0; i < 9; i++) { const bw = 40 + 30 * (r() + .5), bh = 80 + 120 * (r() + .5), bx0 = x + i * w / 8 - 20; g.fillRect(bx0, y + h - bh, bw, bh); }
  // karşı bina: sıcak pencerelerde küçük yumurta kafalar
  const by = y + h * .46; box(g, x + 10, by, w - 20, h, '#55306a', 4, 4);
  for (let k = 0; k < 3; k++) for (let j = 0; j < 2; j++) {
    const wx = x + 34 + k * (w - 68) / 3, wy = by + 30 + j * 120, ww = (w - 68) / 3 - 22, wh = 92;
    g.fillStyle = '#ffcf6e'; g.fillRect(wx, wy, ww, wh); glow(g, wx + ww / 2, wy + wh / 2, 80, 'rgba(255,190,90,.35)');
    if (insanlar > 0) {
      const hx = wx + ww / 2 + 8 * Math.sin(t * 4 + k * 2 + j), hy = wy + wh - 22 + 4 * Math.abs(Math.sin(t * 6 + k + j * 3));
      g.globalAlpha = insanlar; g.fillStyle = ['#c2453c', '#3f7fc9', '#e29a3a'][(k + j) % 3]; g.beginPath(); g.roundRect(hx - 16, hy + 2, 32, 30, 10); g.fill();
      g.fillStyle = '#fff'; g.strokeStyle = PLUM; g.lineWidth = 3; g.beginPath(); g.ellipse(hx, hy - 14, 18, 17, 0, 0, 6.29); g.fill(); g.stroke();
      g.strokeStyle = PLUM; g.lineWidth = 3; g.beginPath(); g.arc(hx, hy - 12, 7, .2, Math.PI - .2); g.stroke();   // gülen ağız
      g.lineWidth = 5; g.beginPath(); g.moveTo(hx + 12, hy + 8); g.lineTo(hx + 26, hy - 6 - 8 * Math.abs(Math.sin(t * 5 + k))); g.stroke();   // çalışan kol
      g.globalAlpha = 1;
    }
  }
  g.restore();
}
function ofis(g, t) {
  // duvar: soğuk mor-lacivert, eşkenar dörtgen desen
  g.fillStyle = vgrad(g, 0, FLOOR, [[0, '#2a2758'], [.55, '#3d3a7c'], [1, '#4c4590']]); g.fillRect(0, 0, 1080, FLOOR);
  g.save(); g.globalAlpha = .18; g.fillStyle = '#8f86d6';
  for (let y = 60; y < FLOOR - 120; y += 120) for (let x = (y / 120 % 2) * 60; x < 1080; x += 120) { g.beginPath(); g.moveTo(x, y - 16); g.lineTo(x + 10, y); g.lineTo(x, y + 16); g.lineTo(x - 10, y); g.closePath(); g.fill(); }
  g.restore();
  g.fillStyle = '#2b2350'; g.fillRect(0, FLOOR - 150, 1080, 150);   // lambri
  g.strokeStyle = PLUM; g.lineWidth = 5; g.beginPath(); g.moveTo(0, FLOOR - 150); g.lineTo(1080, FLOOR - 150); g.stroke();
  // zemin: sıcak kiremit, yıldız karolar
  g.fillStyle = vgrad(g, FLOOR, 1920, [[0, '#7a3d3c'], [1, '#4a2236']]); g.fillRect(0, FLOOR, 1080, 1920 - FLOOR);
  g.save(); g.globalAlpha = .5; g.fillStyle = '#a5504a';
  for (let j = 0; j < 5; j++) for (let i = -1; i < 7; i++) { const yy = FLOOR + 40 + j * j * 22 + j * 60, xx = 540 + (i * 180 - 540 + (j % 2) * 90) * (1 + j * .25), s = 14 + j * 7;
    g.beginPath(); for (let k = 0; k < 8; k++) { const a = k * Math.PI / 4, rr = k % 2 ? s * .45 : s; g.lineTo(xx + Math.cos(a) * rr * 1.6, yy + Math.sin(a) * rr * .6); } g.closePath(); g.fill(); }
  g.restore();
  // pencere (sağ üst)
  const insan = ease(seg(t, OF.pencere - .4, OF.pencere + .4));
  sehir(g, 640, 330, 380, 470, t, .25 + .75 * insan);
  g.strokeStyle = PLUM; g.lineWidth = 14; g.strokeRect(640, 330, 380, 470); g.lineWidth = 9; g.beginPath(); g.moveTo(830, 330); g.lineTo(830, 800); g.moveTo(640, 560); g.lineTo(1020, 560); g.stroke();
  box(g, 620, 795, 420, 26, '#8a5a8a', 6, 6);
  // ayna (sol): altın çerçeve, içinde soluk yansıma
  const ay = [190, 640];
  g.save(); g.beginPath(); g.ellipse(...ay, 112, 160, 0, 0, 6.29); g.fillStyle = vgrad(g, ay[1] - 160, ay[1] + 160, [[0, '#9fb4e6'], [1, '#5b68a8']]); g.fill(); g.clip();
  g.globalAlpha = .35 + .4 * ease(seg(t, OF.ayna - .3, OF.ayna + .3)); g.fillStyle = '#fff'; g.beginPath(); g.ellipse(ay[0] + 10, ay[1] + 30, 56, 52, 0, 0, 6.29); g.fill();
  g.fillStyle = LOOK.cloth; g.beginPath(); g.roundRect(ay[0] - 36, ay[1] + 82, 92, 120, 30); g.fill();
  g.globalAlpha = .5; g.strokeStyle = '#fff'; g.lineWidth = 10; g.beginPath(); g.moveTo(ay[0] - 60, ay[1] - 70); g.lineTo(ay[0] - 20, ay[1] - 120); g.stroke();
  g.restore();
  g.lineWidth = 22; g.strokeStyle = '#d6a64a'; g.beginPath(); g.ellipse(...ay, 120, 168, 0, 0, 6.29); g.stroke();
  g.lineWidth = 5; g.strokeStyle = PLUM; g.beginPath(); g.ellipse(...ay, 131, 179, 0, 0, 6.29); g.stroke(); g.beginPath(); g.ellipse(...ay, 109, 157, 0, 0, 6.29); g.stroke();
  // lamba: tezgâhın üstünde sarkan, sıcak
  const lx = 800, ly = 940 + 6 * Math.sin(t * 1.3);
  g.strokeStyle = PLUM; g.lineWidth = 5; g.beginPath(); g.moveTo(lx, 0); g.lineTo(lx, ly - 50); g.stroke();
  g.fillStyle = '#e8763a'; g.beginPath(); g.moveTo(lx - 22, ly - 52); g.lineTo(lx + 22, ly - 52); g.lineTo(lx + 78, ly + 4); g.lineTo(lx - 78, ly + 4); g.closePath(); g.fill(); g.lineWidth = 6; g.stroke();
  g.save(); g.globalCompositeOperation = 'lighter'; g.globalAlpha = .22 + .03 * Math.sin(t * 9);
  g.fillStyle = vgrad(g, ly, FLOOR, [[0, '#ffd27a'], [1, 'rgba(255,170,80,0)']]);
  g.beginPath(); g.moveTo(lx - 70, ly + 4); g.lineTo(lx + 70, ly + 4); g.lineTo(lx + 330, FLOOR + 60); g.lineTo(lx - 330, FLOOR + 60); g.closePath(); g.fill(); g.restore();
  glow(g, lx, ly + 10, 260, 'rgba(255,200,110,.55)'); g.fillStyle = '#fff6d0'; g.beginPath(); g.ellipse(lx, ly + 6, 38, 12, 0, 0, 6.29); g.fill();
}
// tezgâh ve takoz: karakterin önünde değil yanında (karakterden önce çizilir); yuvarlak delikli tahta, kare kırmızı takoz
function tezgah(g, t) {
  const x0 = 590, y0 = 1210;
  box(g, x0, y0, 440, 40, '#a8673e', 8, 6);
  for (const x of [x0 + 30, x0 + 380]) box(g, x, y0 + 40, 30, FLOOR - y0 - 40, '#7a4a2e', 4, 5);
  box(g, x0 + 150, y0 - 70, 250, 70, '#c98a4e', 10, 6);                // delikli tahta
  g.fillStyle = '#2a1a2c'; g.beginPath(); g.ellipse(x0 + 275, y0 - 38, 46, 20, 0, 0, 6.29); g.fill();
  const it = seg(t, ...OF.it), itme = it > 0 && it < 1 ? Math.max(0, Math.sin(it * Math.PI * 5)) : 0;
  const tx = TAKOZ[0] + 10 * itme, ty = TAKOZ[1] - 64, sars = itme * 3 * Math.sin(t * 60);
  g.save(); g.translate(tx + 30 + sars, ty + 26); g.rotate(-.05 + .04 * itme);
  g.fillStyle = '#d24a3e'; g.beginPath(); g.roundRect(-46, -46, 92, 92, 8); g.fill(); g.fillStyle = '#ef7a62'; g.beginPath(); g.roundRect(-46, -46, 92, 30, [8, 8, 0, 0]); g.fill();
  g.strokeStyle = PLUM; g.lineWidth = 6; g.beginPath(); g.roundRect(-46, -46, 92, 92, 8); g.stroke();
  g.restore();
  if (itme > .6) { g.strokeStyle = PLUM; g.lineWidth = 5; g.lineCap = 'round'; for (const a of [-.5, 0, .5]) { g.beginPath(); g.moveTo(tx + 100 + 10 * Math.cos(a), ty + 20 + 30 * Math.sin(a)); g.lineTo(tx + 124 + 14 * Math.cos(a), ty + 20 + 40 * Math.sin(a)); g.stroke(); } }
}

// ---------------- altyazı: tek tek kelime, beyaz, kalın mor kontur, ekranın ~%80'i ----------------
const KEY = new Set(S.KEY);
function altyazi(g, t) {
  const W = S.KELIME; let i = -1;
  for (let k = 0; k < W.length; k++) if (W[k][0] - .05 <= t) i = k;
  if (i < 0) return; const [a, b, w, gr] = W[i]; const next = W[i + 1];
  const bitis = next && next[3] === gr ? next[0] : b + .6; if (t > bitis) return;
  const kelime = w.replace(/\*/g, ''), key = KEY.has(kelime.replace(/[,.;:!?]/g, '').toLocaleLowerCase('tr'));
  const k = ease(seg(t, a - .05, a + .08)), sc = .85 + .15 * k;
  g.save(); g.translate(540, 1610); g.scale(sc, sc); g.globalAlpha = k * (1 - seg(t, bitis - .08, bitis));
  g.font = '900 84px Nunito'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineJoin = 'round';
  g.shadowColor = 'rgba(20,10,30,.55)'; g.shadowBlur = 18; g.shadowOffsetY = 6;
  g.strokeStyle = PLUM; g.lineWidth = 16; g.strokeText(kelime, 0, 0); g.shadowColor = 'transparent';
  g.fillStyle = key ? '#8fd3ff' : '#ffffff'; g.fillText(kelime, 0, 0);
  g.restore();
}

// ---------------- kare ----------------
export async function frame(g, t) {
  const kam = 1 + .035 * seg(t, 0, T[2]);                            // kamera hiç durmaz: yavaş itme
  g.save(); g.translate(540, 1000); g.scale(kam, kam); g.translate(-540, -1000);
  ofis(g, t);
  tezgah(g, t);
  const poz = takip(s => duyguyuIsle(ofisPoz(Math.max(0, s))), t), now = ofisPoz(t);
  for (const k of ['kolSagHX', 'kolSagHY', 'kolSolHX', 'kolSolHY']) poz[k] = now[k];
  drawYumurta(g, poz, { t, look: { ...LOOK, rim: 'rgba(255,190,110,1)' }, lit: 1 });
  g.restore();
  altyazi(g, t);
  if (t < .4) { g.fillStyle = `rgba(20,14,40,${1 - t / .4})`; g.fillRect(0, 0, 1080, 1920); }
}
