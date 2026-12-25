# Özgün sakin piyano parçası — Salamander Grand Piano örnekleri (CC BY 3.0, Alexander Holm)
import numpy as np,subprocess,glob,os,re,sys
import json
SR=48000; TOPLAM=float(sys.argv[1])
_j=json.load(open('timing_rec.json')); T,C=_j['T'],_j['C']; KES=_j['E'][3]+.05; BASLA=T[4]-.7      # "bir ses geliyor" deyince müzik kesilir, motor kalır, sonra normal parça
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
bpm=60; beat=60/bpm; bar=4*beat
def ch(name):
    root={'Am':57,'F':53,'C':48,'G':55,'Em':52,'Dm':50,'E':52}[name]; minor=name.endswith('m')
    return root,[0,3 if minor else 4,7]
prog=['Am','F','Dm','E','F','C','Dm','E','F','G','C','C']
mel={0:[(0,76),(2,72)],1:[(0,77),(2,72)],2:[(0,74),(2,77)],3:[(0,76),(2,71),(3,68)],
 4:[(0,69),(2,72)],5:[(0,72),(2,76)],6:[(0,77),(2,74)],7:[(0,71),(2,68)],
 8:[(0,72),(1.5,77),(2.5,81)],9:[(0,79),(2,74)],10:[(0,76),(2,79)],11:[(0,84)]}
nb=int(np.ceil(DUR/bar))
for b in range(nb):
    name='C' if b==nb-1 else prog[b%len(prog)]
    root,iv=ch(name); t0=b*bar
    bass=root-12 if root>=52 else root
    play(t0,bass,4,bar,0.9)
    patt=[root,root+iv[2],root+12,root+12+iv[1],root+12+iv[2],root+12+iv[1],root+12,root+iv[2]]
    last = b==nb-1
    for i,m in enumerate(patt if not last else patt[:4]):
        play(t0+i*beat/2+rng.normal(0,.008),m,4,beat*2.5,0.55)
    for (bt,m) in (mel.get(b%len(prog),[]) if b<nb-1 else mel[11]):
        play(t0+bt*beat+.01,m,8,beat*2,0.5)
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
# giriş: 138 bpm sekizlik nabız, KES anında bıçak gibi durur
z=np.zeros((int(TOPLAM*SR),2)); out=z; N=len(z); a0=T[0]-.22; ad=60/138/2; k=0; patt=[45,57,60,64,57,60,64,69]; dizi=[0,0,-4,-4,-7,-7,-5,-5]
while a0+k*ad<KES:
    u=(a0+k*ad-a0)/(KES-a0); s_=dizi[(k//8)%8]
    play(a0+k*ad,patt[k%8]+s_,8 if k%4==0 else 4,ad*1.4,.55+.5*u)
    if k%4==0: play(a0+k*ad,33+(s_ if s_>=-0 else s_+12),8,ad*2,.6)
    k+=1
g=int(KES*SR); f=int(.015*SR); z[g-f:g]*=np.linspace(1,0,f)[:,None]; z[g:]=0; z*=.95*np.sqrt((y[:int(20*SR)]**2).mean())/np.sqrt((z[int(a0*SR):g]**2).mean())*1.25
o=int(BASLA*SR); n=min(len(y),len(z)-o); z[o:o+n]+=y[:n]; y=z
# radyo: açılınca piyano hoparlörden gelir (bant daralır), ikinci çevirişte yükselir; kapanınca bıçak gibi susar, son sözden sonra tek akor
import os; os.environ.pop('TAHMINI',None); import render as R
E_=_j['E']; r1,r2,kp=(int(R.OLAY[k]*SR) for k in ('radyo1','radyo2','kapat')); s_=y[r1:kp]
Fq=np.fft.rfftfreq(len(s_),1/SR); H=1/(1+(350/np.maximum(Fq,1))**6)*1/(1+(Fq/3200)**6); rd=np.stack([np.fft.irfft(np.fft.rfft(s_[:,c])*H,len(s_)) for c in (0,1)],1)
g=np.interp(np.arange(len(s_))/SR,[0,.3,(r2-r1)/SR,(r2-r1)/SR+.7],[1.2,1.2,1.2,2.3])
rm=lambda q:np.sqrt((q**2).mean())+1e-9; rd*=rm(s_)/rm(rd); y[r1:kp]=rd*g[:,None]; f=int(.02*SR); y[kp-f:kp]*=np.linspace(1,0,f)[:,None]; y[r1:r1+f]*=np.linspace(.3,1,f)[:,None]; y[kp:]=0
out=np.zeros((N,2)); a=E_[-1]+.55
for i,m in enumerate((48,55,64,72,76)): play(a+.16*i,m,4,4.0,.6)
son=out[:len(y)]; son*=.5/np.abs(son).max(); q=int(1.6*SR); son[-q:]*=np.linspace(1,0,q)[:,None]; y=y+son
subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i','-','music.wav'],input=y.astype(np.float32).tobytes(),check=True)
print('ok',len(y)/SR, nb)
