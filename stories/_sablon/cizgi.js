// Şablon karakter katmanı: kaynak/render.py'nin çizdiği arka plan karelerinin (arka/%05d.jpg) üstüne eklemli karakter.
// Hazır hâli: tek karakter sahnede durur, nefes alır, etrafa bakar; metindeki [duygu] etiketleri parça başlarında yüzüne ve bedenine geçer.
// Ağız kapalı: karakter anlatıcı değil, ses iç ses gibi. Hikâyeye göre kahramanPoz(t) değiştirilir, yeni karakterler eklenir (CIZGI_ANIMASYON.md §4).
import { drawIskelet, DEFAULT } from '/engine/src/iskelet.js';
import { takip } from '/engine/src/hareket.js';
import { duyguAnahtar, duyguyuIsle } from '/engine/src/duygu.js';
const DIR = new URL('.', import.meta.url).pathname;              // /stories/<ad>/
const S = await (await fetch(DIR + 'sahne.json')).json();
export const NAME = DIR.split('/').filter(Boolean).pop(), FPS = S.FPS, DUR = S.DUR;
const { T, C, E, OY, FLOOR } = S;
const cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), seg = (t, a, b) => b > a ? cl((t - a) / (b - a)) : +(t >= a);
const ease = x => (x = cl(x), x * x * (3 - 2 * x)), lerp = (a, b, x) => a + (b - a) * x;
// anahtar listesi [[t, değer], …] → yumuşak ara değer
const an = (L, t) => { if (t <= L[0][0]) return L[0][1]; for (let i = 1; i < L.length; i++) if (t <= L[i][0]) return lerp(L[i - 1][1], L[i][1], ease((t - L[i - 1][0]) / (L[i][0] - L[i - 1][0]))); return L[L.length - 1][1]; };

// metindeki [duygu] etiketleri → d_<ad> anahtarları (biraz önce başlasın: yüz sözden önce değişir)
const DK = duyguAnahtar((S.DUYGU || []).filter(([, d]) => d !== 'notr').map(([t, d]) => [t - .3, d, .85]), .6);
const duygular = t => Object.fromEntries(Object.entries(DK).map(([k, L]) => [k, an(L, t)]));

// ---------------- kahraman ----------------
function kahramanPoz(t) {
  const bak = Math.sin(t * .45) * .5 + Math.sin(t * 1.13) * .15;   // yavaşça etrafa bakar
  return { ...DEFAULT, x: 540, y: FLOOR, yereBas: 1, olcek: .8, kalinlik: 13,
    yuzYon: .35 * Math.sin(t * .3), bakisX: bak, bakisY: .1 * Math.sin(t * .7),
    govde: 2 * Math.sin(t * .5), bas: 3 * Math.sin(t * .37 + 1),
    nefes: .6, nefesHiz: .25, agiz: 0,
    ...duygular(t) };
}
function kahraman(g, t, boil) {
  const poz = takip(s => duyguyuIsle(kahramanPoz(Math.max(0, s))), t);
  g.save(); g.globalAlpha = ease(seg(t, .3, 1.2)) * (1 - .85 * seg(t, DUR - 1, DUR - .2));
  drawIskelet(g, poz, { seed: boil, t });
  g.restore();
}

// ---------------- kare ----------------
const ARKA = new Map();
async function arka(i) {
  if (!ARKA.has(i)) { const im = new Image(); im.src = `${DIR}arka/${String(i).padStart(5, '0')}.jpg`; await im.decode(); ARKA.set(i, im); }
  const im = ARKA.get(i); ARKA.delete(i - 2); return im;
}
export async function frame(g, t) {
  const i = Math.min(Math.round(t * FPS), Math.floor(DUR * FPS) - 1), boil = Math.floor(t * 8);
  g.drawImage(await arka(i), 0, 0);
  g.save(); g.translate(0, OY);
  kahraman(g, t, boil);
  g.restore();
}
