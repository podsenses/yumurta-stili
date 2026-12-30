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
import tempo as Q; R=Q.R; O=R.OLAY
def ch(name):
    root={'Am':57,'F':53,'C':48,'G':55,'Dm':50,'E':52}[name]; return root,[0,3 if name.endswith('m') else 4,7]
# 1) gergin giriş: ısrar eden sekizlikler, "Okudu mu?" sorusuna kadar yavaşlar (tempo.py)
ger=[(45,57,60),(45,57,60),(45,57,65),(44,56,59)]
son=Q.vurus_no(O['dur']-.1); v=0.
while v<son:
    ba,o1,o2=ger[int(v//4)%4]; k=round((v%4)*2)
    play(Q.an(v),o1 if k%2==0 else (o1 if k%4==1 else o2),4,.35 if v<son*.6 else .8,.62 if k%2==0 else .45)
    if k==0: play(Q.an(v),ba-12,8,1.6,.55)
    v+=.5
# 2) gece ve iş yeri: seyrek tek notalar
def seyrek(gs):
    for g,mm in gs:
        for q in mm: play(R.T[g]-.1,q,4,3.,.55)
seyrek([(7,(45,57)),(8,(52,60)),(9,(53,65)),(10,(55,64)),(11,(52,)),(12,(45,57)),(13,(56,)),(14,(45,60,64))])
# 2b) Horasan: re merkezli hicaz ezgi (re mib fa# sol la)
t0=R.T[15]-.5; bit_=R.T[25]-1.2; ez=[(0,74),(1,75),(1.5,78),(2.5,79),(3.5,78),(5,75),(6,74),(8,81),(9,79),(9.5,78),(10.5,75),(11.5,74),(13,72),(14,74)]; k=0
while t0+k*.72<bit_:
    b=k%16
    if k%4==0: play(t0+k*.72,38 if k%8==0 else 43,4,3.,.7); play(t0+k*.72,50 if k%8==0 else 55,4,3.,.45)
    if k%4==2: play(t0+k*.72,57,4,2.,.4)
    for q,n_ in ez:
        if b<=q<b+1 and t0+(k+q-b)*.72<bit_: play(t0+(k+q-b)*.72,n_,4,1.6,.6)
    k+=1
# 2c) çaydan toplantıya: seyrek; "başını kaldırıyor"dan sonra müzik susar
seyrek([(25,(45,57)),(26,(53,60)),(27,(48,55)),(28,(52,64)),(29,(53,)),(30,(45,60))])
# 3) herkes kalkınca ısınan bölüm
prog=['F','C','Dm','G','F','G','C','C']; mel={0:[(0,72),(2,77)],1:[(0,76),(2,72)],2:[(0,74),(2,77)],3:[(0,74),(2,71)],4:[(0,72),(2,77)],5:[(0,79),(2,74)],6:[(0,76),(2,79)],7:[(0,84)]}
b0=O['don']; bar=4.; nb=int(np.ceil((DUR-b0)/bar))
for b in range(nb):
    sonb=b==nb-1; root,iv=ch('C' if sonb else prog[b%8]); t0=b0+b*bar; play(t0,root-12 if root>=52 else root,4,bar,.9)
    patt=[root,root+iv[2],root+12,root+12+iv[1],root+12+iv[2],root+12+iv[1],root+12,root+iv[2]]
    for i,q in enumerate(patt[:4] if sonb else patt): play(t0+i*.5+rng.normal(0,.008),q,4,2.5,.55)
    for bt,q in mel[7] if sonb else mel[b%8]: play(t0+bt+.01,q,8,2,.5)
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
y*=np.interp(z,[0,O['sus']-.6,O['sus'],O['don']-.05,O['don']],[1,1,0,0,1])[:,None]
subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i','-','music.wav'],input=y.astype(np.float32).tobytes(),check=True)
print('ok',len(y)/SR)
