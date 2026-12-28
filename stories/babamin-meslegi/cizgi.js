// Babamın Mesleği: figürler dahil bütün çizim kaynak/render.py içinde; burada yalnız kare basılır.
const DIR = new URL('.', import.meta.url).pathname;
const S = await (await fetch(DIR + 'sahne.json')).json();
export const NAME = 'babamin-meslegi', FPS = S.FPS, DUR = S.DUR;
export async function frame(g, t) {
  const i = Math.min(Math.round(t * FPS), Math.floor(DUR * FPS) - 1), im = new Image();
  im.src = `${DIR}arka/${String(i).padStart(5, '0')}.jpg`; await im.decode(); g.drawImage(im, 0, 0);
}
