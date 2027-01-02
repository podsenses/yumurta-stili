# Özgün sakin piyano parçası — Salamander Grand Piano örnekleri (CC BY 3.0, Alexander Holm)
import numpy as np,subprocess,glob,os,re,sys
import json
SR=48000; TOPLAM=float(sys.argv[1])
_j=json.load(open('timing_rec.json')); T,C=_j['T'],_j['C']; BASLA=0.
DUR=TOPLAM-BASLA
rng=np.random.default_rng(3)
NN={'C':0,'D#':3,'F#':6,'A':9}
def load(p):
    r=subprocess.run(['ffmpeg','-v','error','-i',p,'-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout
    return np.frombuffer(r,np.float32).reshape(-1,2).copy()
S={}
for v in (4,8):
    for f in glob.glob(f'piano/audio-samples-piano-mp3-velocity{v}-1.0.5/package/audio/*.mp3'):
        m=re.match(r'([A-G]#?)(\d)v',os.path.basename(f)); midi=12*(int(m.group(2))+1)+NN[m.group(1)]
        if 33<=midi<=96: S[(v,midi)]=load(f)
def note(midi,v):
    keys=[k for k in S if k[0]==v]; k=min(keys,key=lambda k:abs(k[1]-midi)); s=S[k]
    r=2**((midi-k[1])/12); idx=np.arange(0,len(s)-1,r)
    return np.stack([np.interp(idx,np.arange(len(s)),s[:,c]) for c in (0,1)],1)
N=int((DUR+4)*SR); out=np.zeros((N,2))
def play(t,midi,v,length,gain=1.0):
    s=note(midi,v); n=min(len(s),int((length+.8)*SR)); s=s[:n].copy()
    rel=int(.8*SR); 
    if n>rel: s[-rel:]*=np.linspace(1,0,rel)[:,None]**2
    o=int(t*SR); e=min(N,o+n); out[o:e]+=s[:e-o]*gain
import render as R; O=R.OLAY; T,C,E=R.T,R.C,R.E
# seyrek gece piyanosu; adam gitarı eline alınca susar, yerini gitara bırakır (gitar sesi efekt.py'de)
def seyrek(t,mm,g=.55,v=4):
    for i,q in enumerate(mm): play(t+.09*i,q,v,3.2,g)
# açılış: tempolu, söylenen bas; gitar inince tek vuruşla kesilir
v=0
while T[0]-.3+v*.22<O['atla']-.1:
    k=v%8; play(T[0]-.3+v*.22,[45,52,57,52,44,52,56,52][k],8 if k%4==0 else 4,.3,.6)
    if k in(2,6): play(T[0]-.3+v*.22,[60,64,59,62][v//8%4],4,.25,.45)
    v+=1
seyrek(O['atla']+.42,(33,45,51,57),.9,8); seyrek(T[6],(45,46),.5); seyrek(C[8][1]-.1,(44,50,53),.7,8); seyrek(T[9],(45,52),.6); seyrek(T[9]+.5,(46,53),.6); seyrek(T[9]+1.,(47,54),.7,8)
for g,mm in [(10,(48,55,64)),(8,(45,57,60)),(7,(41,53,57)),(11,(43,55,59)),(12,(44,56,59)),(13,(45,57,64)),(14,(41,53,60)),(15,(50,57,62)),(16,(43,55,59)),(17,(45,57)),(18,(44,56,59)),(19,(45,57,60))]: seyrek(T[g]-.1,mm)
for i in range(14):                      # "gitar çalan hâlin": tek sıcak cümle
    if T[20]-.1+i*.17<T[21]-.2: play(T[20]-.1+i*.17,[53,60,65,69,72,69,65,60,55,62,67,71,74,71][i],4,1.6,.5)
seyrek(T[21]-.1,(45,57,60)); seyrek(T[22],(41,53))
for g,mm in [(23,(48,55,64)),(24,(53,57,60,65))]: seyrek(T[g]-.1,mm)
# reverb
L=int(2.4*SR); tt=np.arange(L)/SR
ir=rng.normal(0,1,(L,2))*np.exp(-tt/0.55)[:,None]
k=np.ones(12)/12; ir=np.stack([np.convolve(ir[:,c],k,'same') for c in (0,1)],1); ir[:int(.02*SR)]=0
ir/=np.sqrt((ir**2).sum())
F=1<<int(np.ceil(np.log2(N+L)))
wet=np.stack([np.fft.irfft(np.fft.rfft(out[:,c],F)*np.fft.rfft(ir[:,c],F),F)[:N] for c in (0,1)],1)
y=out*0.8+wet*0.9
y=y[:int(DUR*SR)]
f=int(3.0*SR); y[-f:]*=np.linspace(1,0,f)[:,None]**1.5
y/=np.abs(y).max()*1.12
N=len(y); z=np.arange(N)/SR
y*=np.interp(z,[0,O['akor'][0]-1.,O['akor'][0]-.1],[1,1,0])[:,None]
subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i','-','music.wav'],input=y.astype(np.float32).tobytes(),check=True)
print('ok',len(y)/SR)
