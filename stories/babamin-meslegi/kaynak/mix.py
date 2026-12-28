# repo engine/audio/mix.py mantığı: müzik konuşmanın altında, konuşurken kısılıyor (ducking), sonra -14 LUFS
import numpy as np,subprocess,json,sys
SR=48000
def load(p,ch):
    r=subprocess.run(['ffmpeg','-v','error','-i',p,'-ac',str(ch),'-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout
    return np.frombuffer(r,np.float32).reshape(-1,ch).copy()
v=load('voice_clean.wav',1)[:,0]; m=load('music.wav',2)
N=len(m); vv=np.zeros(N); vv[:len(v)]=v
# voice activity envelope (attack 60ms, release 400ms)
hop=480; e=np.array([np.sqrt(np.mean(vv[i:i+hop]**2)) for i in range(0,N,hop)])
act=(20*np.log10(e+1e-9)>-42).astype(float)
sm=np.zeros_like(act); a=0
for i,x in enumerate(act):
    k=.35 if x>a else .03; a+=k*(x-a); sm[i]=a
# look-ahead 150ms so the music dips before the word
sm=np.maximum(sm,np.concatenate([sm[15:],np.zeros(15)]))
duck=np.repeat(1-.55*sm,hop)[:N]
rms=lambda x:np.sqrt(np.mean(x**2))
vr=rms(v[np.abs(v)>1e-3])
m=m*(vr/rms(m))*10**(-10/20)
mix=np.stack([vv,vv],1)+m*duck[:,None]
subprocess.run([sys.executable,'efekt.py'],check=True); ef=load('efekt.wav',1)[:,0]; n=min(N,len(ef)); mix[:n]+=ef[:n,None]*(vr/.1)
subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i','-','premix.wav'],input=mix.astype(np.float32).tobytes(),check=True)
subprocess.run(['ffmpeg','-v','error','-y','-i','premix.wav','-af','loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000','-c:a','pcm_s16le','mix.wav'],check=True)
