# Kareleri tarayıcıya uğramadan 4 parça hâlinde kodlar, birleştirir, sesi ekler (cizgi.mjs ile aynı x264 ayarı).
#   python video.py <cikti.mp4>
import os, subprocess, sys, tempfile
from multiprocessing import Process
import render as R
N = int(R.DUR * R.FPS); P = 4; SINIR = [N * k // P for k in range(P + 1)]
def parca(k, yol):
    R.init(); ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{R.W}x{R.H}', '-r', str(R.FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-threads', '1', yol], stdin=subprocess.PIPE)
    for i in range(SINIR[k], SINIR[k + 1]): ff.stdin.write(R.frame(i / R.FPS).tobytes())
    ff.stdin.close(); assert ff.wait() == 0
if __name__ == '__main__':
    d = tempfile.mkdtemp(); yol = [f'{d}/{k}.mp4' for k in range(P)]; ps = [Process(target=parca, args=(k, yol[k])) for k in range(P)]
    [p.start() for p in ps]; [p.join() for p in ps]; assert all(p.exitcode == 0 for p in ps)
    open(f'{d}/l.txt', 'w').write(''.join(f"file '{y}'\n" for y in yol))
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', f'{d}/l.txt', '-i', 'mix.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', sys.argv[1]], check=True)
