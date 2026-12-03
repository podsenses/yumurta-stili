// Perde — çizgi yumurta ailesi tiyatro sahnesinde, sessiz (pandomim) deneme, 17 sn.
// Kırmızı kadife perde açılır; boyalı fon, karton güneş/ay ipte, karton dalgalar; takip spotları oyuncuları izler.
// Baba çayıyla çıkıp selam verir, Defne telefonla "trend oldun" der, Kaan kulisten ipi çekip gündüzü geceye çevirir,
// Baba dans eder; sonra kedi Pamuk sahneye girer ve spotları (ve gülleri) çalar. Perde kapanır, "SON".
// Bütün hareketler Theatre.js anahtar kareleri (KEYS, src/sekans.js); ışık bir ışık haritasıyla "multiply" edilir.
import { drawCizgi, drawKedi, FAMILY } from '/engine/src/cizgi.js';
import { paper, pen } from '/engine/src/kagit.js';
import { blinkAt, PLUM } from '/engine/src/toon.js';
export const NAME = 'perde', FPS = 30, DUR = 17;

// sahne geometrisi (1080 x 1920 dünya)
const OP = { x0: 70, x1: 1010, y0: 230, y1: 1405 };       // sahne ağzı (proscenium açıklığı)
const BACK = 1150, FRONT = 1405;                           // sahne tahtasının arka ve ön kenarı
const FLOOR = 1300, KEDI_Y = 1385, KAAN_Y = 1235, SC = .72;

// ---- Theatre.js nesneleri (varsayılanlar) ve anahtar kareler: [saniye, değer, geçiş]
export const OBJECTS = {
  kamera: { zoom: 1, cx: 540, cy: 960 },
  salon: { ev: .45, sahne: 0, perde: 0, gece: 0, gunes: 0, ay: 0, gul: 0, alkis: 0, son: 0 },
  spotA: { x: 300, y: 820, r: 250, on: 0 },
  spotB: { x: 900, y: 900, r: 260, on: 0 },
  baba: { x: -200, walk: 0, walkAmp: 1, look: .6, expr: 'neutral', lean: 0, tilt: 0, aLa: 10, aLb: 8, aRa: 22, aRb: 70, dans: 0 },
  defne: { x: 1280, walk: 0, walkAmp: 1, look: -.6, expr: 'neutral', lean: 0, aLa: 10, aLb: 10, aRa: 10, aRb: 10, laugh: 0 },
  kaan: { x: 90, walk: 0, walkAmp: 0, look: .6, expr: 'focused', cek: 0 },
  kedi: { x: -220, walk: 0, walkAmp: 1, look: .5, tail: 0 },
};
export const KEYS = {
  kamera: { zoom: [[0, 1], [3.2, 1], [5.2, 1.07], [11.2, 1.07], [12.4, 1.15, 'out'], [13.8, 1.15], [15, 1]],
            cx: [[0, 540], [11.2, 540], [12.4, 545], [13.8, 545], [15, 540]],
            cy: [[0, 960], [3.2, 960], [5.2, 930], [11.2, 930], [12.4, 1060], [13.8, 1060], [15, 960]] },
  salon: { ev: [[0, .45], [1.6, .45], [2.3, .06], [15.4, .06], [16.2, .4]],
           sahne: [[2.2, 0], [3.4, 1], [14.2, 1], [15.2, .15]],
           perde: [[2.3, 0], [3.7, 1, 'out'], [14.2, 1], [15.3, 0, 'io']],
           gece: [[8.3, 0], [9.6, 1]], gunes: [[8.2, 0], [9.2, 1, 'in']], ay: [[8.7, 0], [9.7, 1, 'out']],
           gul: [[10, 0], [10.3, 1], [11.2, 1], [11.5, .2], [12.2, .2], [12.5, 1], [14.6, 1], [15, 0]],
           alkis: [[12.6, 0], [12.9, 1], [15.2, 1], [15.7, 0]],
           son: [[15.3, 0], [16, 1, 'out']] },
  // spot A: önce perdede gezinir, sonra babayı izler; spot B Defne'yi; ikisi de sonunda kediye kayar
  spotA: { x: [[0, 300], [.9, 720], [1.6, 540], [3.3, -120, 'hold'], [3.4, -120, 'lin'], [5.4, 420, 'out'], [11.6, 420], [12.3, 520, 'out'], [14.2, 520], [15, 540]],
           y: [[0, 820], [1.6, 860], [3.3, 1010, 'hold'], [11.6, 1010], [12.3, 1250, 'out'], [14.2, 1250], [15, 900]],
           r: [[0, 250], [1.6, 270], [3.3, 330, 'hold'], [11.6, 330], [12.3, 230], [14.2, 230], [15, 300]],
           on: [[0, 0], [.3, .85], [1.7, .85], [2.1, 0], [3.3, 0], [3.6, 1], [14.8, 1], [15.4, 0]] },
  spotB: { x: [[5.8, 1260, 'lin'], [7.4, 690, 'out'], [11.6, 690], [12.3, 570, 'out'], [14.2, 570], [15, 540]],
           y: [[5.8, 1010], [11.6, 1010], [12.3, 1250, 'out'], [14.2, 1250], [15, 900]],
           r: [[5.8, 330], [11.6, 330], [12.3, 230], [14.2, 230], [15, 300]],
           on: [[5.7, 0], [6.0, 1], [14.8, 1], [15.4, 0]] },
  baba: { x: [[3.4, -200, 'lin'], [5.4, 420, 'out']], walk: [[3.4, 0, 'lin'], [5.4, 5.2]], walkAmp: [[5.0, 1], [5.5, 0]],
          look: [[0, .6], [5.4, .6], [5.7, 0], [7.2, 0], [7.5, .55], [9.8, .55], [10, .2], [11.6, .2], [11.9, .4], [12.9, .4], [13.1, 0]],
          expr: [[0, 'neutral'], [5.5, 'smug'], [7.6, 'surprised'], [8.4, 'worried'], [9.9, 'laugh'], [11.8, 'angry'], [13.6, 'smug']],
          lean: [[5.6, 0], [5.9, 24], [6.4, 24], [6.7, 0], [7.5, 0], [7.65, -9, 'out'], [8.1, 0], [12.9, 0], [13.2, 22], [13.7, 22], [14, 0]],
          aLa: [[5.6, 10], [5.9, 60], [6.4, 60], [6.7, 10], [7.5, 10], [7.7, 80, 'out'], [8.2, 40], [9.6, 40], [9.8, 10], [11.8, 10], [12, 40], [13, 40], [13.3, 10]],
          aLb: [[5.6, 8], [5.9, 110], [6.4, 110], [6.7, 8], [7.5, 8], [7.7, 60], [8.2, 30], [9.6, 30], [9.8, 8], [11.8, 8], [12, 120], [13, 120], [13.3, 8]],
          dans: [[9.8, 0], [10.2, 1], [11.3, 1], [11.6, 0]] },
  defne: { x: [[5.8, 1280, 'lin'], [7.4, 690, 'out']], walk: [[5.8, 0, 'lin'], [7.4, 4.8]], walkAmp: [[7.0, 1], [7.5, 0]],
           look: [[0, -.6], [11.7, -.6], [12, -.25], [12.9, -.25], [13.1, 0]],
           expr: [[0, 'neutral'], [7.3, 'grin'], [8.4, 'smug'], [10, 'laugh'], [11.7, 'surprised'], [12.6, 'smile']],
           aLa: [[7.2, 10], [7.6, 150, 'out'], [8.6, 150], [8.9, 10], [12.9, 10], [13.2, 40], [13.7, 40], [14, 10]],
           aLb: [[7.2, 10], [7.6, -10], [8.6, -10], [8.9, 10]],
           aRa: [[9.9, 10], [10.2, 40], [11.4, 40], [11.6, 10]], aRb: [[9.9, 10], [10.2, 130], [11.4, 130], [11.6, 10]],
           lean: [[12.9, 0], [13.2, 22], [13.7, 22], [14, 0]],
           laugh: [[9.9, 0], [10.2, 1], [11.4, 1], [11.6, 0]] },
  kaan: { x: [[7.7, 90], [8.1, 215, 'out'], [9.8, 215], [10.4, 60, 'in']], walk: [[7.7, 0, 'lin'], [8.1, 1.2], [9.8, 1.2, 'lin'], [10.4, 2.6]],
          walkAmp: [[7.7, 1], [8.1, 0], [9.8, 0], [9.9, 1]], look: [[0, .6], [9.8, .6], [9.9, -.6]],
          expr: [[0, 'focused'], [9.5, 'grin']], cek: [[8.1, 0], [8.25, 1], [9.5, 1], [9.7, 0]] },
  kedi: { x: [[10.9, -220, 'lin'], [12.4, 545, 'out']], walk: [[10.9, 0, 'lin'], [12.4, 6.6]], walkAmp: [[12.0, 1], [12.5, 0]],
          look: [[0, .5], [12.5, .5], [12.7, .2]], tail: [[10.9, 0, 'lin'], [17, 7]] },
};
// seyirciden atılan güller: [atış zamanı, çıkış x, iniş x, iniş y]
const ROSES = [[12.7, 260, 470, 1392], [12.9, 820, 640, 1398], [13.1, 120, 520, 1408], [13.3, 640, 600, 1386], [13.45, 950, 690, 1402], [13.6, 420, 410, 1400]];
export const CUES = [{ t: 2.3, kind: 'perde' }, { t: 8.2, kind: 'ip' }, { t: 12.6, kind: 'alkis' }, { t: 14.2, kind: 'perde' }];
const SWAPS = { baba: KEYS.baba.expr.map(k => k[0]).slice(1), defne: KEYS.defne.expr.map(k => k[0]).slice(1) };

const cv = () => { const c = document.createElement('canvas'); c.width = 1080; c.height = 1920; return c; };
const lerp = (a, b, k) => a + (b - a) * k;
const mix = (c1, c2, k) => c1.map((v, i) => Math.round(lerp(v, c2[i], k)));
const rgb = (c, a = 1) => `rgba(${c[0]},${c[1]},${c[2]},${a})`;
let STAGE_D, STAGE_N, FRONTS, WAVES, PAPER, WORLD, LIGHT;

// ---------------------------------------------------------------- hazır çizimler (her biri 3 kez: çizgi "kaynar")
function backdrop(g, P, night) {
  g.fillStyle = '#120a14'; g.fillRect(0, 0, 1080, 1920);
  const sky = g.createLinearGradient(0, OP.y0, 0, BACK);                 // boyalı fon bezi
  if (night) { sky.addColorStop(0, '#1d2552'); sky.addColorStop(1, '#5a4c8a'); } else { sky.addColorStop(0, '#8fc3ea'); sky.addColorStop(1, '#f7e2b0'); }
  g.fillStyle = sky; g.fillRect(OP.x0 - 40, OP.y0, OP.x1 - OP.x0 + 80, BACK - OP.y0);
  g.globalAlpha = .22; P.hatch(OP.x0 - 40, OP.y0, OP.x1 - OP.x0 + 80, BACK - OP.y0, 34, night ? '#8a86c8' : '#ffffff', 5); g.globalAlpha = 1;
  g.globalAlpha = .35; for (const x of [310, 560, 800]) P.line([[x, OP.y0], [x + 6, BACK]], 3, night ? '#0f1230' : '#6c8fb0'); g.globalAlpha = 1;   // bez dikişleri
  for (const [x, y, rx] of [[260, 470, 70], [380, 430, 52], [820, 520, 64]]) if (!night) P.blob(x, y, rx, rx * .42, '#ffffff', 5, [5, 3]);       // boyalı bulutlar
  // uzak kıyı: tepeler, evler, bir kule (siluet)
  const shore = night ? '#2c2a55' : '#7f96b8';
  g.fillStyle = shore; g.beginPath(); g.moveTo(OP.x0 - 40, 1000);
  for (let x = OP.x0 - 40; x <= OP.x1 + 40; x += 40) g.lineTo(x, 990 - Math.sin(x * .011) * 40 - Math.sin(x * .031) * 12);
  g.lineTo(OP.x1 + 40, 1080); g.lineTo(OP.x0 - 40, 1080); g.fill();
  for (const [x, w, h] of [[200, 60, 50], [270, 44, 70], [330, 70, 46], [640, 54, 62], [700, 80, 44], [790, 48, 66]]) {
    g.fillStyle = shore; g.fillRect(x, 980 - h, w, h + 30); P.line([[x, 980 - h], [x + w / 2, 960 - h], [x + w, 980 - h]], 4, night ? '#151433' : '#5d7395');
    g.fillStyle = night ? '#f5d77a' : '#5d7395'; g.fillRect(x + w * .35, 995 - h, 10, 12);                    // pencereler gece yanar
  }
  g.fillStyle = shore; g.fillRect(520, 820, 26, 180); P.line([[520, 820], [533, 760], [546, 820]], 5, night ? '#151433' : '#5d7395');     // kule
  g.fillStyle = night ? '#f5d77a' : '#5d7395'; g.fillRect(527, 850, 12, 14);
  g.fillStyle = night ? '#223a7a' : '#4f9bd0'; g.fillRect(OP.x0 - 40, 1040, OP.x1 - OP.x0 + 80, BACK - 1040);       // boyalı deniz
  P.line([[OP.x0 - 40, 1040], [OP.x1 + 40, 1043]], 5);
  // sahne tahtası (perspektif)
  g.fillStyle = '#b9844c'; g.beginPath(); g.moveTo(OP.x0 + 40, BACK); g.lineTo(OP.x1 - 40, BACK); g.lineTo(1080, FRONT); g.lineTo(0, FRONT); g.fill();
  for (let i = -9; i <= 9; i++) { const xf = 540 + i * 62, xb = 540 + i * 50; P.line([[xb, BACK], [xf, FRONT]], 3, '#8c5e32'); }
  for (const y of [1190, 1250, 1330]) P.line([[0, y], [1080, y]], 2, '#a07040');
  P.line([[OP.x0 + 40, BACK], [OP.x1 - 40, BACK]], 6);
}
function front(g, P) {
  // salon duvarı ve altın çerçeveli sahne ağzı
  g.fillStyle = '#2b1422';
  g.beginPath(); g.rect(0, 0, 1080, 1920); g.roundRect(OP.x0, OP.y0 - 40, OP.x1 - OP.x0, OP.y1 - OP.y0 + 80, [120, 120, 0, 0]); g.fill('evenodd');
  g.globalAlpha = .25; P.hatch(0, 0, 1080, OP.y0 - 40, 26, '#4a2238', 4); P.hatch(0, OP.y0, OP.x0, 1180, 26, '#4a2238', 4); P.hatch(OP.x1, OP.y0, 70, 1180, 26, '#4a2238', 4); g.globalAlpha = 1;
  g.strokeStyle = '#d9a441'; g.lineWidth = 30; g.beginPath(); g.roundRect(OP.x0 - 6, OP.y0 - 46, OP.x1 - OP.x0 + 12, OP.y1 - OP.y0 + 80, [124, 124, 0, 0]); g.stroke();
  g.strokeStyle = PLUM; g.lineWidth = 6; g.beginPath(); g.roundRect(OP.x0 - 22, OP.y0 - 62, OP.x1 - OP.x0 + 44, OP.y1 - OP.y0 + 100, [140, 140, 0, 0]); g.stroke();
  g.beginPath(); g.roundRect(OP.x0 + 9, OP.y0 - 31, OP.x1 - OP.x0 - 18, OP.y1 - OP.y0 + 60, [110, 110, 0, 0]); g.stroke();
  // tabela
  P.rect(300, 70, 480, 96, '#d9a441', 7, [6, 6]); P.rect(318, 84, 444, 68, null, 3);
  g.font = '64px "Patrick Hand", sans-serif'; g.fillStyle = PLUM; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('YUMURTA SAHNESİ', 540, 122);
  for (const x of [250, 830]) P.blob(x, 118, 22, 26, '#ffffff', 5, [3, 3]);      // iki küçük yumurta süs
  // üst saçak (valans): kadife, fistolu, altın püsküllü
  const top = OP.y0 - 30, bot = OP.y0 + 80;
  g.fillStyle = '#8d1426'; g.beginPath(); g.moveTo(OP.x0 + 8, top);
  g.lineTo(OP.x1 - 8, top); g.lineTo(OP.x1 - 8, bot);
  const n = 6, sw = (OP.x1 - OP.x0 - 16) / n;
  for (let i = n - 1; i >= 0; i--) { const xa = OP.x0 + 8 + i * sw; g.quadraticCurveTo(xa + sw / 2, bot + 70, xa, bot); }
  g.closePath(); g.fill();
  for (let i = 0; i < n; i++) { const xa = OP.x0 + 8 + i * sw;
    const gr = g.createLinearGradient(xa, 0, xa + sw, 0); gr.addColorStop(0, 'rgba(40,0,10,.35)'); gr.addColorStop(.5, 'rgba(255,120,120,.18)'); gr.addColorStop(1, 'rgba(40,0,10,.35)');
    g.fillStyle = gr; g.beginPath(); g.moveTo(xa, top); g.lineTo(xa + sw, top); g.lineTo(xa + sw, bot); g.quadraticCurveTo(xa + sw / 2, bot + 70, xa, bot); g.fill();
    const pts = []; for (let k = 0; k <= 10; k++) { const u = k / 10; pts.push([xa + sw - u * sw, (1 - u) * (1 - u) * bot + 2 * u * (1 - u) * (bot + 70) + u * u * bot]); }
    P.line(pts, 14, '#d9a441'); P.line(pts.map(p => [p[0], p[1] + 9]), 4, PLUM);
    P.line([[xa, top], [xa, bot]], 4, '#5a0c18');
  }
  P.line([[OP.x0 + 8, top], [OP.x1 - 8, top]], 7);
  // sahne önü (apron) ve ayak ışıkları
  g.fillStyle = '#5a2e1c'; g.fillRect(0, FRONT, 1080, 70); P.line([[0, FRONT], [1080, FRONT]], 7); P.line([[0, FRONT + 70], [1080, FRONT + 70]], 6);
  g.globalAlpha = .4; P.hatch(0, FRONT + 4, 1080, 64, 22, '#3a1a10', 3); g.globalAlpha = 1;
  for (let x = 90; x <= 990; x += 75) { g.fillStyle = '#2a1a2c'; g.beginPath(); g.ellipse(x, FRONT + 4, 26, 12, 0, Math.PI, 0); g.fill(); }
  g.fillStyle = '#150b17'; g.fillRect(0, FRONT + 70, 1080, 1920);                // salon zemini
}
function waveStrip(c, P, col, y0) {
  const g = c.getContext('2d'); P.g = g;
  g.fillStyle = col; g.beginPath(); g.moveTo(0, y0 + 80);
  const pts = []; for (let x = 0; x <= 1200; x += 20) pts.push([x, y0 + 20 + Math.sin(x / 1200 * Math.PI * 2 * 7) * 18]);
  pts.forEach(p => g.lineTo(...p)); g.lineTo(1200, y0 + 80); g.fill(); P.line(pts, 6);
  g.globalAlpha = .5; for (let x = 40; x < 1200; x += 171) P.line([[x, y0 + 40], [x + 40, y0 + 34]], 4, '#ffffff'); g.globalAlpha = 1;
}
export function setup() {
  PAPER = paper(11, [236, 230, 222]); WORLD = cv(); LIGHT = cv();
  STAGE_D = [1, 2, 3].map(s => { const c = cv(), P = pen(s, 1.8); P.g = c.getContext('2d'); backdrop(P.g, P, false); return c; });
  STAGE_N = [1, 2, 3].map(s => { const c = cv(), P = pen(s + 5, 1.8); P.g = c.getContext('2d'); backdrop(P.g, P, true); return c; });
  FRONTS = [1, 2, 3].map(s => { const c = cv(), P = pen(s + 9, 1.6); P.g = c.getContext('2d'); front(P.g, P); return c; });
  WAVES = [0, 1].map(k => { const c = document.createElement('canvas'); c.width = 1200; c.height = 200; waveStrip(c, pen(20 + k, 1.6), k ? '#3a86c8' : '#2c6aa8', 40); return c; });
}

// ---------------------------------------------------------------- sahne parçaları
function cardboardSun(g, P, x, y) {
  P.line([[x - 50, OP.y0 - 40], [x - 50, y - 60]], 3, '#3a3046'); P.line([[x + 50, OP.y0 - 40], [x + 50, y - 60]], 3, '#3a3046');
  g.fillStyle = '#f2b33a'; g.beginPath();
  for (let i = 0; i < 24; i++) { const a = i / 24 * Math.PI * 2, r = i % 2 ? 92 : 122; g.lineTo(x + Math.cos(a) * r, y + Math.sin(a) * r); }
  g.closePath(); g.fill(); g.strokeStyle = PLUM; g.lineWidth = 6; g.lineJoin = 'round'; g.stroke();
  P.blob(x, y, 82, 82, '#ffd65a', 7, [5, 4]);
  g.fillStyle = PLUM; g.beginPath(); g.arc(x - 26, y - 10, 7, 0, 7); g.arc(x + 26, y - 10, 7, 0, 7); g.fill();
  P.line([[x - 30, y + 22], [x, y + 36], [x + 30, y + 22]], 6);
}
function cardboardMoon(g, P, x, y) {
  P.line([[x + 10, OP.y0 - 40], [x + 10, y - 90]], 3, '#9a92b0');
  g.fillStyle = '#f6edc4'; g.beginPath(); g.arc(x, y, 92, 0, Math.PI * 2); g.arc(x + 44, y - 24, 80, 0, Math.PI * 2, true); g.fill('evenodd');
  g.strokeStyle = PLUM; g.lineWidth = 7; g.beginPath(); g.arc(x, y, 92, -.15, Math.PI * 1.75); g.stroke();
  g.fillStyle = PLUM; g.beginPath(); g.arc(x - 46, y + 4, 7, 0, 7); g.fill(); P.line([[x - 58, y + 36], [x - 36, y + 44]], 5);
}
function star(g, P, x, y, r, top) {
  P.line([[x, top], [x, y - r]], 2, '#9a92b0');
  g.fillStyle = '#ffe58a'; g.beginPath();
  for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i / 10 * Math.PI * 2, rr = i % 2 ? r * .45 : r; g.lineTo(x + Math.cos(a) * rr, y + Math.sin(a) * rr); }
  g.closePath(); g.fill(); g.strokeStyle = PLUM; g.lineWidth = 4; g.stroke();
}
// perdenin bir yarısı: o = 0 kapalı, 1 açık (yanlara toplanmış, bağlı). side -1 sol, +1 sağ
function drape(g, P, side, o, t) {
  const Y0 = OP.y0 + 40, TIE = 1010, Y1 = FRONT + 2, N = 9;
  const X = x => side < 0 ? x : 1080 - x;
  const xo = OP.x0 - 10, top = lerp(546, 330, o), tie = lerp(546, 168, o), bot = lerp(546, 215, o);
  const rip = Math.sin(o * Math.PI) * 16;
  const inner = y => {
    let x; if (y < TIE) { const u = (y - Y0) / (TIE - Y0); x = top + (tie - top) * u * u; } else { const u = (y - TIE) / (Y1 - TIE); x = tie + (bot - tie) * Math.sin(u * Math.PI / 2); }
    return x + Math.sin(y * .012 - t * 7) * rip;
  };
  const xs = (y, f) => xo + (inner(y) - xo) * f + Math.sin(y * .02 + f * 9 + t * 5) * rip * .3 * f;
  const ys = []; for (let y = Y0; y <= Y1; y += 35) ys.push(y); if (ys[ys.length - 1] !== Y1) ys.push(Y1);
  for (let k = 0; k < N; k++) {
    const f0 = k / N, f1 = (k + 1) / N, mid = 760;
    const a = X(xs(mid, f0)), b = X(xs(mid, f1));
    const gr = g.createLinearGradient(a, 0, b, 0);
    gr.addColorStop(0, '#5c0b1a'); gr.addColorStop(.45, k % 2 ? '#c42a3c' : '#b52234'); gr.addColorStop(.7, '#d84a55'); gr.addColorStop(1, '#6a0f1f');
    g.fillStyle = gr; g.beginPath();
    ys.forEach((y, i) => i ? g.lineTo(X(xs(y, f0)), y) : g.moveTo(X(xs(y, f0)), y));
    for (let i = ys.length - 1; i >= 0; i--) g.lineTo(X(xs(ys[i], f1) + side * 0), ys[i]);
    g.closePath(); g.fill();
    if (k) { g.globalAlpha = .45; P.line(ys.filter((_, i) => i % 2 === 0).map(y => [X(xs(y, f0)), y]), 3, '#3a0612'); g.globalAlpha = 1; }
  }
  P.line(ys.filter((_, i) => i % 2 === 0 || i === ys.length - 1).map(y => [X(inner(y)), y]), 8);         // iç kenar
  P.line([[X(xo), Y1 - 22], [X(bot), Y1 - 22]], 10, '#d9a441');                                            // altın etek şeridi
  if (o > .25) {                                                                                           // bağ ipi ve püskül
    const k = Math.min(1, (o - .25) / .3), x = X(lerp(xo, inner(TIE), .5)), w = Math.abs(X(inner(TIE)) - X(xo)) / 2 + 14;
    g.globalAlpha = k; P.line([[x - w, TIE - 6], [x, TIE + 8], [x + w, TIE - 6]], 12, '#d9a441');
    const tx = X(inner(TIE)) - side * 6; P.line([[tx, TIE], [tx, TIE + 50]], 6, '#d9a441'); P.blob(tx, TIE + 70, 16, 26, '#d9a441', 5, [3, 3]); g.globalAlpha = 1;
  }
}
function rose(g, x, y, a, s = 1) {
  g.save(); g.translate(x, y); g.rotate(a); g.scale(s, s);
  g.strokeStyle = PLUM; g.lineWidth = 10; g.lineCap = 'round'; g.beginPath(); g.moveTo(0, 0); g.lineTo(0, 70); g.stroke();
  g.strokeStyle = '#4c9a5a'; g.lineWidth = 5; g.stroke();
  g.fillStyle = '#4c9a5a'; g.beginPath(); g.ellipse(10, 38, 13, 6, -.5, 0, 7); g.fill();
  g.fillStyle = '#e0304a'; g.beginPath(); g.arc(0, -6, 17, 0, 7); g.fill(); g.strokeStyle = PLUM; g.lineWidth = 5; g.stroke();
  g.lineWidth = 3; g.beginPath(); g.arc(-2, -6, 8, .5, 4.5); g.stroke();
  g.restore();
}
function roseAt(t, [t0, x0, x1, y1]) {                // atılan gülün konumu; inmişse yerde yatar
  const u = Math.min(1, (t - t0) / .75), y0 = 1820;
  return { x: lerp(x0, x1, u), y: lerp(y0, y1, u) - Math.sin(u * Math.PI) * 620, a: u < 1 ? u * 9 + t0 : 1.45 + (t0 % 1) * .4 - .2, landed: u >= 1 };
}
// seyirci: üç sıra yumurta kafa siluet; gül, alkış
const AUD = [];
{ let s = 5; const r = () => (s = (s * 16807) % 2147483647) / 2147483647;
  for (const [y, w, n] of [[1585, 74, 9], [1735, 98, 7], [1915, 132, 5]]) {
    for (let i = 0; i < n; i++) AUD.push({ x: (i + .5 + (r() - .5) * .35) * 1080 / n + (y === 1735 ? 40 : 0), y, w: w * (.9 + r() * .2), hair: Math.floor(r() * 5), ph: r() * 6, clap: r() > .35 });
  } }
function audience(g, t, v, glow) {
  const s = v.salon, base = mix([22, 14, 30], [86, 66, 90], s.ev);
  let lastY = 0;
  for (const a of AUD) {
    if (a.y !== lastY && lastY) seatRow(g, lastY, base);
    lastY = a.y;
    const bob = Math.abs(Math.sin(t * 13 + a.ph)) * 7 * s.gul * (a.w / 100), hx = a.x, hy = a.y - a.w * .62 - bob, w = a.w, h = w * 1.18;
    if (s.alkis > 0 && a.clap) {                                   // kollar havada, el çırpar
      const k = s.alkis, c = Math.abs(Math.sin(t * 22 + a.ph)) * w * .16;
      g.strokeStyle = rgb(base); g.lineWidth = w * .13; g.lineCap = 'round';
      for (const sd of [-1, 1]) { g.beginPath(); g.moveTo(hx + sd * w * .45, a.y); const hx2 = hx + sd * (w * .12 + c), hy2 = hy - h * (.25 + .75 * k); g.lineTo(hx + sd * w * .7, hy - h * .1 * k); g.lineTo(hx2, hy2); g.stroke();
        g.fillStyle = rgb(base); g.beginPath(); g.arc(hx2, hy2, w * .13, 0, 7); g.fill(); g.strokeStyle = rgb(glow, .5); g.lineWidth = 3; g.stroke(); g.strokeStyle = rgb(base); g.lineWidth = w * .13; }
    }
    g.fillStyle = rgb(base); g.beginPath(); g.ellipse(hx, hy, w / 2, h / 2, 0, 0, 7); g.fill();
    if (a.hair === 1) { g.beginPath(); g.arc(hx, hy - h * .5, w * .17, 0, 7); g.fill(); }                          // topuz
    if (a.hair === 2) { g.beginPath(); g.ellipse(hx + w * .1, hy - h * .38, w * .55, w * .16, -.1, Math.PI, 0); g.fill(); }  // kasket
    if (a.hair === 3) { g.beginPath(); g.moveTo(hx - w * .3, hy - h * .4); g.lineTo(hx - w * .1, hy - h * .62); g.lineTo(hx + w * .05, hy - h * .45); g.lineTo(hx + w * .25, hy - h * .6); g.lineTo(hx + w * .32, hy - h * .35); g.fill(); }
    // sahne ışığı kafaların üstünde ince bir kenar ışığı bırakır
    g.strokeStyle = rgb(glow, .55); g.lineWidth = Math.max(3, w * .05); g.beginPath(); g.ellipse(hx, hy, w / 2 - 2, h / 2 - 2, 0, Math.PI * 1.15, Math.PI * 1.85); g.stroke();
  }
  seatRow(g, lastY, base);
}
function seatRow(g, y, base) {
  const h = y > 1800 ? 70 : y > 1700 ? 52 : 40;
  g.fillStyle = rgb(mix(base, [70, 10, 30], .45)); g.fillRect(0, y - h * .35, 1080, h * 2);
  g.strokeStyle = 'rgba(0,0,0,.45)'; g.lineWidth = 4;
  for (let x = 0; x < 1080; x += h * 2.6) { g.beginPath(); g.moveTo(x, y - h * .3); g.lineTo(x, y + h); g.stroke(); }
  g.fillStyle = 'rgba(255,190,140,.10)'; g.fillRect(0, y - h * .35, 1080, 5);
}

// ---------------------------------------------------------------- ışık haritası
function lightMap(L, v, t) {
  const s = v.salon;
  L.globalCompositeOperation = 'source-over';
  L.fillStyle = rgb(mix([26, 20, 40], [175, 160, 170], s.ev)); L.fillRect(0, 0, 1080, 1920);
  L.globalCompositeOperation = 'lighter';
  const wash = mix([150, 136, 120], [44, 58, 118], s.gece).map(c => c * s.sahne);
  const gr = L.createLinearGradient(0, OP.y0, 0, FRONT);
  gr.addColorStop(0, rgb(wash.map(c => c * .8))); gr.addColorStop(1, rgb(wash.map(c => Math.min(255, c * 1.15))));
  L.fillStyle = gr; L.fillRect(OP.x0 - 60, OP.y0 - 60, OP.x1 - OP.x0 + 120, FRONT - OP.y0 + 80);
  // ayak ışıkları: aşağıdan sıcak
  const fl = L.createLinearGradient(0, FRONT, 0, FRONT - 520);
  fl.addColorStop(0, `rgba(255,170,90,${.55 * Math.max(s.sahne, .25)})`); fl.addColorStop(1, 'rgba(255,170,90,0)');
  L.fillStyle = fl; L.fillRect(0, FRONT - 520, 1080, 600);
  // tabela lambaları
  const pl = L.createRadialGradient(540, 120, 40, 540, 120, 360); pl.addColorStop(0, 'rgba(255,200,130,.75)'); pl.addColorStop(1, 'rgba(255,200,130,0)');
  L.fillStyle = pl; L.fillRect(160, 0, 760, 300);
  // takip spotları
  for (const [sp, col] of [[v.spotA, [255, 240, 200]], [v.spotB, [255, 200, 225]]]) {
    if (sp.on <= .01) continue;
    const r = sp.r * (1 + Math.sin(t * 3.1) * .01), rg = L.createRadialGradient(sp.x, sp.y, 0, sp.x, sp.y, r);
    rg.addColorStop(0, rgb(col, sp.on)); rg.addColorStop(.86, rgb(col, sp.on * .9)); rg.addColorStop(1, rgb(col, 0));
    L.fillStyle = rg; L.beginPath(); L.arc(sp.x, sp.y, r, 0, 7); L.fill();
  }
  L.globalCompositeOperation = 'source-over';
}
function beams(g, v, t) {
  g.save(); g.globalCompositeOperation = 'screen';
  for (const [sp, src, col] of [[v.spotA, [-60, -80], '255,240,200'], [v.spotB, [1140, -80], '255,205,230']]) {
    if (sp.on <= .01) continue;
    const dx = sp.x - src[0], dy = sp.y - src[1], d = Math.hypot(dx, dy), nx = -dy / d, ny = dx / d, r = sp.r * .92;
    const gr = g.createLinearGradient(src[0], src[1], sp.x, sp.y);
    gr.addColorStop(0, `rgba(${col},${.02 * sp.on})`); gr.addColorStop(1, `rgba(${col},${.13 * sp.on})`);
    g.fillStyle = gr; g.beginPath(); g.moveTo(src[0] - nx * 14, src[1] - ny * 14); g.lineTo(src[0] + nx * 14, src[1] + ny * 14);
    g.lineTo(sp.x + nx * r, sp.y + ny * r); g.lineTo(sp.x - nx * r, sp.y - ny * r); g.fill();
    for (let i = 0; i < 26; i++) {                                     // ışıkta uçuşan toz
      const u = ((i * .137 + t * .03 * (1 + i % 3)) % 1), w = Math.sin(i * 12.9) * .8;
      const x = lerp(src[0], sp.x, u) + nx * r * u * w + Math.sin(t * .7 + i) * 6, y = lerp(src[1], sp.y, u) + ny * r * u * w;
      g.fillStyle = `rgba(${col},${.35 * sp.on * u})`; g.beginPath(); g.arc(x, y, 1.6 + (i % 3), 0, 7); g.fill();
    }
  }
  g.restore();
}

// ---------------------------------------------------------------- kare
const S = x => x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x);
export function frame(out, t, v) {
  const g = WORLD.getContext('2d'), s = v.salon, B = Math.floor(t * 10) % 3, P = pen(40 + B, 1.6); P.g = g;
  g.globalCompositeOperation = 'source-over'; g.globalAlpha = 1;
  // 1) sahne fonu: gündüz -> gece geçişi
  g.drawImage(STAGE_D[B], 0, 0);
  if (s.gece > 0) { g.globalAlpha = s.gece; g.drawImage(STAGE_N[B], 0, 0); g.globalAlpha = 1; }
  // ipte asılı karton güneş, ay ve yıldızlar
  if (s.gunes < 1) cardboardSun(g, P, 760, lerp(560, 40, s.gunes));
  if (s.ay > 0) { cardboardMoon(g, P, 330, lerp(20, 520, s.ay));
    for (const [x, y, r, d] of [[180, 380, 26, .1], [480, 330, 20, .25], [620, 430, 30, 0], [880, 360, 24, .18], [960, 560, 18, .3]]) star(g, P, x, lerp(-40, y, S((s.ay - d) / (1 - d))), r, OP.y0 - 40); }
  // karton dalgalar: iki şerit, ters yönde sallanır
  g.drawImage(WAVES[0], -60 + Math.sin(t * 2.4) * 34, 1000); g.drawImage(WAVES[1], -90 - Math.sin(t * 2.4) * 34, 1040);
  // 2) oyuncular
  const k = v.kaan;
  if (k.x > 70) {                                                     // Kaan kulisten ipi çeker
    const pull = Math.sin(t * 12) * k.cek, ropeX = k.x + 24;
    P.line([[ropeX, OP.y0 - 40], [ropeX + 2, KAAN_Y - 300 * SC * .92 + pull * 30], [ropeX - 4, KAAN_Y - 40]], 5, '#c9a36a');
    const kp = { ...k, blink: blinkAt(t, 7), aLa: 160 * k.cek + 10 * (1 - k.cek) + pull * 18, aLb: 10, aRa: 150 * k.cek + 10 * (1 - k.cek) - pull * 18, aRb: 20 * k.cek, lean: -6 * k.cek };
    g.save(); g.translate(k.x, KAAN_Y); g.scale(SC * .9, SC * .9); drawCizgi(g, FAMILY.ogul, kp, 3); g.restore();
  }
  for (const r of ROSES) if (t > r[0]) { const q = roseAt(t, r); if (q.landed) rose(g, q.x, q.y, q.a, .85); }
  const b = v.baba, d = b.dans, ph = t * 2 * Math.PI * 1.6;
  const bp = { ...b, mouth: 0, blink: blinkAt(t, 3, SWAPS.baba), propR: 'tea', laughMarks: b.expr === 'laugh' ? 1 : 0, sweat: b.expr === 'worried' ? 1 : 0,
    tilt: b.tilt + Math.sin(ph) * 10 * d, bob: Math.abs(Math.sin(ph)) * 18 * d,
    aLa: b.aLa * (1 - d) + d * (120 + Math.sin(ph) * 30), aLb: b.aLb * (1 - d) + d * (-30 + Math.sin(ph) * 40),
    aRa: b.aRa * (1 - d) + d * (110 - Math.sin(ph) * 30), aRb: b.aRb * (1 - d) + d * (60 - Math.sin(ph) * 30),
    lLa: 6 + d * (12 + Math.sin(ph) * 10), lLb: d * Math.max(0, Math.sin(ph)) * 50, lRa: 6 + d * (12 - Math.sin(ph) * 10), lRb: d * Math.max(0, -Math.sin(ph)) * 50 };
  if (b.x > -180) { g.save(); g.translate(b.x, FLOOR); g.scale(SC, SC); drawCizgi(g, FAMILY.baba, bp, 1); g.restore(); }
  const e = v.defne;
  if (e.x < 1260) { const ep = { ...e, mouth: e.expr === 'grin' && t < 8.4 ? .4 : 0, blink: blinkAt(t, 5, SWAPS.defne), propL: 'phone', phoneText: ['#trend', 'oldun!'], laughMarks: e.laugh, bob: e.laugh * Math.abs(Math.sin(t * 14)) * 8 };
    g.save(); g.translate(e.x, FLOOR); g.scale(SC, SC); drawCizgi(g, FAMILY.kiz, ep, 2); g.restore(); }
  const c = v.kedi;
  if (c.x > -200) { g.save(); g.translate(c.x, KEDI_Y); g.scale(.62, .62); drawKedi(g, { ...c, expr: 'smug', blink: blinkAt(t, 8) }); g.restore(); }
  // 3) kadife perde, "SON" kartı, salon cephesi
  drape(g, P, -1, s.perde, t); drape(g, P, 1, s.perde, t + 1.3);
  if (s.son > 0) { const y = lerp(-260, 560, s.son) + Math.sin(t * 3) * 6 * (1 - s.son * .7);
    P.line([[420, OP.y0 - 40], [420, y]], 3, '#c9a36a'); P.line([[660, OP.y0 - 40], [660, y]], 3, '#c9a36a');
    P.rect(360, y, 360, 220, '#f6efe0', 8, [8, 8]); g.font = '130px "Patrick Hand", sans-serif'; g.fillStyle = PLUM; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('SON', 540, y + 112); }
  g.drawImage(FRONTS[B], 0, 0);
  // 4) ışık: harita "multiply" ile, sonra spot huzmeleri, ayak ışığı ampulleri
  const L = LIGHT.getContext('2d'); lightMap(L, v, t);
  g.globalCompositeOperation = 'multiply'; g.drawImage(LIGHT, 0, 0); g.globalCompositeOperation = 'source-over';
  beams(g, v, t);
  g.save(); g.globalCompositeOperation = 'lighter';
  for (let x = 90; x <= 990; x += 75) { const fl = .55 + .45 * Math.max(s.sahne, .15), rg = g.createRadialGradient(x, FRONT - 2, 0, x, FRONT - 2, 60);
    rg.addColorStop(0, `rgba(255,200,120,${.9 * fl})`); rg.addColorStop(.25, `rgba(255,160,80,${.35 * fl})`); rg.addColorStop(1, 'rgba(255,140,60,0)');
    g.fillStyle = rg; g.beginPath(); g.arc(x, FRONT - 2, 60, 0, 7); g.fill(); }
  g.restore();
  // 5) uçan güller, seyirci
  for (const r of ROSES) if (t > r[0]) { const q = roseAt(t, r); if (!q.landed) rose(g, q.x, q.y, q.a, .95); }
  const glow = mix([255, 170, 110], [150, 170, 255], s.gece).map(x => x * Math.max(.25, s.sahne));
  audience(g, t, v, glow);
  // 6) kamera + kâğıt dokusu + kenar kararması
  const K = v.kamera;
  out.save(); out.fillStyle = '#000'; out.fillRect(0, 0, 1080, 1920);
  out.translate(540, 960); out.scale(K.zoom, K.zoom); out.translate(-K.cx, -K.cy); out.drawImage(WORLD, 0, 0); out.restore();
  out.save(); out.globalCompositeOperation = 'multiply'; out.globalAlpha = .55; out.drawImage(PAPER, 0, 0); out.restore();
  const vg = out.createRadialGradient(540, 900, 500, 540, 960, 1150); vg.addColorStop(0, 'rgba(0,0,0,0)'); vg.addColorStop(1, 'rgba(0,0,0,.45)');
  out.fillStyle = vg; out.fillRect(0, 0, 1080, 1920);
}
