// kagit.js — kâğıt dokusu ve titrek kalem (çizgi animasyon arka planları).
// Fills are flat and a little off-register from their ink lines (like a riso print); lines wobble.
const PLUM = '#2a1a2c';   // mürekkep rengi
export function paper(seed = 1, base = [244, 238, 226]) {
  const c = document.createElement('canvas'); c.width = 1080; c.height = 1920; const g = c.getContext('2d');
  const im = g.createImageData(1080, 1920), d = im.data; let s = seed * 9301;
  const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
  const coarse = new Float32Array(136 * 241); for (let i = 0; i < coarse.length; i++) coarse[i] = rnd() - .5;
  for (let y = 0; y < 1920; y++) for (let x = 0; x < 1080; x++) {
    const cx = x / 8, cy = y / 8, i0 = (cy | 0) * 136 + (cx | 0), fx = cx % 1, fy = cy % 1;
    const n = coarse[i0] * (1 - fx) * (1 - fy) + coarse[i0 + 1] * fx * (1 - fy) + coarse[i0 + 136] * (1 - fx) * fy + coarse[i0 + 137] * fx * fy;
    const v = n * 10 + (rnd() - .5) * 7, vig = 1 - .08 * (((x - 540) / 540) ** 2 + ((y - 960) / 960) ** 2), o = (y * 1080 + x) * 4;
    d[o] = (base[0] + v) * vig; d[o + 1] = (base[1] + v) * vig; d[o + 2] = (base[2] + v) * vig; d[o + 3] = 255;
  }
  g.putImageData(im, 0, 0); return c;
}
export function pen(seed = 1, amp = 2) {
  let s = seed * 7919 + 13; const r = () => ((s = (s * 16807) % 2147483647) / 2147483647 - .5) * 2 * amp;
  const P = {
    g: null,
    line(pts, w = 7, col = PLUM) { const g = P.g; g.strokeStyle = col; g.lineWidth = w; g.lineCap = g.lineJoin = 'round'; g.beginPath();
      pts.forEach((p, i) => { const q = [p[0] + r(), p[1] + r()]; if (!i) g.moveTo(...q); else {                    // long lines sag a little in the middle
        const a = pts[i - 1], m = [(a[0] + p[0]) / 2 + r() * 1.5, (a[1] + p[1]) / 2 + r() * 1.5]; g.quadraticCurveTo(...m, ...q); } }); g.stroke(); },
    rect(x, y, w, h, fill, lw = 7, off = [7, 5]) {
      const g = P.g; if (fill) { g.fillStyle = fill; g.beginPath(); g.roundRect(x + off[0], y + off[1], w, h, 6); g.fill(); }
      P.line([[x, y], [x + w, y], [x + w, y + h], [x, y + h], [x, y]], lw); },
    blob(cx, cy, rx, ry, fill, lw = 7, off = [7, 5]) {
      const g = P.g; if (fill) { g.fillStyle = fill; g.beginPath(); g.ellipse(cx + off[0], cy + off[1], rx, ry, 0, 0, 6.29); g.fill(); }
      const pts = []; for (let i = 0; i <= 28; i++) { const a = i / 28 * 6.2832 + .1; pts.push([cx + Math.cos(a) * rx, cy + Math.sin(a) * ry]); }
      P.line(pts, lw); },
    hatch(x, y, w, h, gap = 18, col = PLUM, lw = 3) { const g = P.g; g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip();
      for (let k = -h; k < w; k += gap) P.line([[x + k, y + h], [x + k + h, y]], lw, col); g.restore(); },
  };
  return P;
}
