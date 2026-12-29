# kontrol kolajı: python kolaj.py <cikti.jpg> [saniye ...]
import sys, render as R
from PIL import Image
from multiprocessing import Pool
an = [float(x) for x in sys.argv[2:]] or [.05] + [(R.T[g] + R.E[g]) / 2 + .15 for g in range(R.NG)] + [R.OLAY['gazete'] + 1.5, R.OLAY['kapanis'] + 2.5, R.DUR - .05]
def f(t): return R.frame(t).resize((324, 576))
if __name__ == '__main__':
    with Pool(4, initializer=R.init) as p: K = p.map(f, an)
    n = 7; S = Image.new('RGB', (n * 324, -(-len(K) // n) * 576)); [S.paste(k, (i % n * 324, i // n * 576)) for i, k in enumerate(K)]; S.save(sys.argv[1], quality=90)
