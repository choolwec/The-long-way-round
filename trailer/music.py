# The trailer's music: the game's own theme (docs/soundtrack/compose.py), arranged again to fit the picture.
# Every note is worked out here; nothing is sampled. Writes stems, so that the mix can duck them under the voice.
import numpy as np, wave, sys, os
from scipy.signal import butter, sosfilt, fftconvolve
SR=48000; BPM=92; B=60/BPM; BAR=4*B
OUT=sys.argv[1] if len(sys.argv)>1 else 'work'
TOTAL=int(SR*122)
rng=np.random.default_rng(5)
hz=lambda m:440*2**((m-69)/12)
T=lambda l:np.arange(int(SR*l))/SR
def lp(x,f,o=2): return sosfilt(butter(o,f,'low',fs=SR,output='sos'),x)
def hp(x,f,o=2): return sosfilt(butter(o,f,'high',fs=SR,output='sos'),x)
def bp(x,a,b): return sosfilt(butter(2,[a,b],'band',fs=SR,output='sos'),x)
def ends(x,a,r):
    n=len(x); t=np.arange(n)/SR; return x*np.minimum(1,t/a)*np.minimum(1,(n/SR-t)/r)
def kalimba(m,l=2.2,v=1):
    t=T(l); f=hz(m)
    s=np.sin(2*np.pi*f*t)*np.exp(-t/.7)+.28*np.sin(2*np.pi*f*2*t+.3)*np.exp(-t/.28)+.14*np.sin(2*np.pi*f*5.43*t)*np.exp(-t/.07)+.05*np.sin(2*np.pi*f*8.9*t)*np.exp(-t/.03)
    tick=bp(np.random.default_rng(m).normal(size=len(t)),900,5000)*np.exp(-t/.006)*.35
    return ends((s+tick)*v,.0015,.1)
def rhodes(m,l=2.5,v=1):
    t=T(l); f=hz(m); mod=np.sin(2*np.pi*f*t)*1.1*np.exp(-t/.7)+.35*np.sin(2*np.pi*f*14*t)*np.exp(-t/.05)
    return ends(np.sin(2*np.pi*f*t+mod)*np.exp(-t/1.5)*(1+.15*np.sin(2*np.pi*4.6*t))*v,.004,.12)
def guitar(m,l=1.6,v=1):
    n=int(SR*l); p=int(SR/hz(m)); r=np.random.default_rng(m*7+1); b=np.convolve(r.uniform(-1,1,p),np.ones(5)/5,'same'); out=np.empty(n); k=0
    while k<n:
        e=min(p,n-k); out[k:k+e]=b[:e]; b=.498*(b+np.roll(b,1)); k+=p
    return ends(out*v*1.6,.001,.1)
def bass(m,l,v=1):
    t=T(l); f=hz(m); s=np.sin(2*np.pi*f*t)+.45*np.sin(4*np.pi*f*t)*np.exp(-t/.35)+.2*np.sin(6*np.pi*f*t)*np.exp(-t/.15)
    return ends(np.tanh(s*1.2)*np.exp(-t/2)*v,.006,.05)
def strings(m,l,v=1,a=.5,bright=2600,r=.6):
    # Six players, none quite in tune
    t=T(l); o=np.zeros((2,len(t))); q=np.random.default_rng(m*3+int(l*10))
    for k in range(6):
        f=hz(m)*2**(q.normal()*.055/12*1.0); vib=.0035*np.minimum(1,t/.8)*np.sin(2*np.pi*(4.8+q.random())*t+q.random()*6)
        ph=2*np.pi*np.cumsum(f*(1+vib))/SR+q.random()*6
        s=sum(np.sin(h*ph)/h for h in range(1,min(18,int(9000/hz(m))+2)))
        pan=k/5; o[0]+=s*np.cos(pan*np.pi/2); o[1]+=s*np.sin(pan*np.pi/2)
    o=np.stack([ends(lp(x,bright),a,min(r,l*.45)) for x in o]); return o*v/6
def flute(m,l,v=1):
    t=T(l); f=hz(m); vib=.006*np.minimum(1,t/.5)*np.sin(2*np.pi*5.1*t)/5.1*f
    s=np.sin(2*np.pi*f*t+vib*2*np.pi)+.22*np.sin(4*np.pi*f*t)+.07*np.sin(6*np.pi*f*t)+.03*bp(rng.normal(size=len(t)),f,min(f*4,20000))
    return ends(s*v,.06,.12)
def shaker(v): t=T(.09); return np.diff(rng.normal(size=len(t)),prepend=0)*np.minimum(1,t/.012)*np.exp(-t/.022)*v
def kick(v): t=T(.4); return ends(np.sin(2*np.pi*(48*t+4.2*(1-np.exp(-t/.028))))*np.exp(-t/.14)*v,.0008,.05)
def conga(m,v): t=T(.35); f=hz(m); return ends((np.sin(2*np.pi*f*t*(1+.03*np.exp(-t/.02)))*np.exp(-t/.1)+rng.normal(size=len(t))*np.exp(-t/.005)*.15)*v,.0008,.05)
def clap(v):
    t=T(.25); x=bp(rng.normal(size=len(t)),900,3800); e=sum(np.where(t>=d,np.exp(-(t-d)/.012),0) for d in (0,.011,.021))+np.where(t>=.03,np.exp(-(t-.03)/.07),0)*.7; return x*e*v
def taiko(v,f=62):
    t=T(1.4); s=np.sin(2*np.pi*(f*t+5*(1-np.exp(-t/.035))))*np.exp(-t/.34)+.5*lp(rng.normal(size=len(t)),700)*np.exp(-t/.05)*2+.25*np.sin(2*np.pi*f*1.59*t)*np.exp(-t/.16)
    return ends(np.tanh(s*1.4)*v,.0008,.2)
def boom(v,l=4.5): t=T(l); return ends((np.sin(2*np.pi*(34*t+9*(1-np.exp(-t/.09))))*np.exp(-t/1.1)+.3*lp(rng.normal(size=len(t)),220)*np.exp(-t/.5)*3)*v,.001,.4)
def cymbal(v,l=3.5): t=T(l); return ends(hp(rng.normal(size=len(t)),5200)*np.exp(-t/.9)*v,.002,.4)
def riser(l,v):
    t=T(l); x=rng.normal(size=len(t)); o=np.zeros(len(t)); k=len(t)//24+1
    for i in range(24):
        a=slice(max(0,i*k-800),min(len(t),(i+1)*k)); f=300*2**(i/24*4.6); y=bp(x[a],f,min(f*2.2,21000)); y[:min(800,len(y))]*=np.linspace(0,1,min(800,len(y))); o[a]+=y
    return ends(o*(t/l)**2.4*v,.01,.01)
class Stem:
    def __init__(s): s.dry=np.zeros((2,TOTAL)); s.wet=np.zeros((2,TOTAL))
    def put(s,beat,x,pan=0,wet=.3,human=.004):
        i=int(max(0,(beat*B+rng.normal()*human)*SR))
        if x.ndim==1: x=np.stack([x*np.cos((pan+1)*np.pi/4),x*np.sin((pan+1)*np.pi/4)])*1.2
        e=min(x.shape[1],TOTAL-i)
        if e>0: s.dry[:,i:i+e]+=x[:,:e]; s.wet[:,i:i+e]+=x[:,:e]*wet
    def out(s,size=1.0):
        L=int(SR*3.4); t=np.arange(L)/SR; o=s.dry.copy()
        for c in range(2):
            ir=np.random.default_rng(c+9).normal(size=L)*np.exp(-t/(.75*size)); ir=lp(hp(ir,180),6500); ir[:int(.022*SR)]=0; ir/=np.sqrt((ir**2).sum())
            o[c]+=fftconvolve(s.wet[c],ir)[:TOTAL]*1.1
        return o
mel,band,strg,drum,low=(Stem() for _ in range(5))
A9=(0,4,7,14); M7=(0,4,7,11); m7=(0,3,7,10); D7=(0,4,7,10)
CH=[(0,A9),(-3,m7),(5,M7),(7,D7)]; SC=(0,2,4,7,9)
MEL=[[(0,2,1),(1,3,.5),(1.5,4,1),(2.5,3,.5),(3,2,1)],[(0,1,1.5),(1.5,0,.5),(2,1,1),(3,2,1)],[(0,5,1),(1,4,.5),(1.5,3,1),(2.5,4,1.5)],[(0,3,1),(1,2,.5),(1.5,1,2)]]
def deg(key,d): return key+12+12*(d//5)+SC[d%5]
def lead(bar,k,key,v=.2,inst=kalimba,up=0,st=None,wet=.45):
    for b,d,l in MEL[k%4]: (st or mel).put(bar*4+b,inst(deg(key,d)+up,max(1.8,l*B+.8) if inst is kalimba else l*B+.2,v),.1,wet)
def chord(k,key): r,c=CH[k%4]; return key+r,[key+r+x for x in c]
def comp(bar,k,key,v=1):
    _,n=chord(k,key)
    for j,x in enumerate(n): band.put(bar*4+j*.03,rhodes(x,3.2*B,.12*v),-.3+.18*j,.35)
    for j,x in enumerate(n[1:]): band.put(bar*4+2.5+j*.02,rhodes(x+(12 if j==0 else 0),1.4*B,.085*v),.25,.35)
def arp(bar,k,key,v=1):
    _,n=chord(k,key)
    for i,p in enumerate([0,2,1,3,2,1,3,2] if k%2 else [0,1,2,3,1,2,0,3]): band.put(bar*4+i*.5,guitar(n[p]+12,1.1,(.11+.04*(i%4==0))*v),.5,.25)
def groove(bar,k,key,v=1):
    r,_=chord(k,key)
    for b,l,o in ((0,1.4,0),(1.5,.5,7),(2.5,1,0),(3.5,.5,-5 if k%2 else 7)): low.put(bar*4+b,bass(r-12+o,l*B,.34*v),0,.04)
def perc(bar,k,v=1,claps=True):
    for i in range(16): drum.put(bar*4+i*.25,shaker((.05+.05*(i%4==2)+.02*(i%2==0))*v),.4,.08)
    for b,q in ((0,.55),(1.5,.3),(2.5,.42)): drum.put(bar*4+b,kick(q*v),0,.03)
    for b,n,q in ((.75,60,.1),(1,55,.16),(1.75,50,.1),(3,55,.17),(3.25,57,.08),(3.5,57,.12)): drum.put(bar*4+b,conga(n,q*v),-.35,.22)
    if claps:
        for b in (1,3): drum.put(bar*4+b,clap(.32*v),.1,.3)
def pad(bar,k,key,v=1,bars=1,bright=2200):
    r,n=chord(k,key)
    for x in [n[0]-12]+n: strg.put(bar*4,strings(x,bars*BAR+.7,.085*v,.7,bright,.9),0,.5)
K=60
# 1-2  before dawn (bars 0-6): silence, then a kalimba finding its tune
for bar,notes in {2:[(2,2)],3:[(0,2),(1.5,4),(3,3)],4:[(0,1),(1.5,0),(2.5,1)],5:[(0,5),(1.5,3),(2.5,4)],6:[(0,3),(1.5,1)]}.items():
    for b,d in notes: mel.put(bar*4+b,kalimba(deg(K,d),2.6,.22),.05,.6)
for bar in range(3,7): pad(bar,bar-3,K,.35+.08*(bar-3),bright=1200)
strg.put(5*4,riser(2*BAR,.05),0,.4)
# 3  the city (bars 7-12): it grows a layer every two bars
for bar in range(7,13):
    k=bar-7; pad(bar,k,K,.75+.05*k); lead(bar,k,K,.21); comp(bar,k,K,.8)
    if k>=1: groove(bar,k,K,.85)
    if k>=2: arp(bar,k,K,.85)
    if k>=2: perc(bar,k,.55+.09*k,k>=4)
    if k==0: low.put(bar*4,boom(.35),0,.2); drum.put(bar*4,cymbal(.05),.2,.4)
# bar 12's last beat falls silent; the title lands on bar 13
low.put(13*4,boom(.75,6),0,.35); drum.put(13*4,taiko(.5),0,.5)
for x in (48,55,60,62,67): strg.put(13*4,strings(x,2*BAR-.3,.12,.02,2000,2.2),0,.7)
for i,d in enumerate((2,4,5,7)): mel.put(13*4+2+i*.5,kalimba(deg(K,d),2.4,.2),-.3+.2*i,.8)
drum.put(14*4+0,riser(BAR,.14),0,.3)
# 4  the job (bars 15-23)
for bar in range(15,24):
    k=bar-15; comp(bar,k,K); groove(bar,k,K,1.05); arp(bar,k,K); perc(bar,k,1); lead(bar,k,K,.2)
    pad(bar,k,K,.55,bright=3000)
    if bar in (15,19): drum.put(bar*4,cymbal(.09),.3,.4); drum.put(bar*4,taiko(.35),0,.3)
    if bar>=19:
        for b,d,l in MEL[k%4]: strg.put(bar*4+b,strings(deg(K,d),l*B+.25,.085,.06,3800,.2),0,.4)
for i in range(8): drum.put(23*4+2+i*.25,conga(50+i,.1+.025*i),-.4+.1*i,.25)
# 5  the city pushes back (bars 24-29): the same tune in the minor, with weight
MN=[(-3,(0,3,7,12)),(-7,(0,4,7,12)),(-3,(0,3,7,12)),(-5,(0,4,7,12)),(-7,(0,4,7,12)),(-8,(0,4,7,10))]
for bar in range(24,30):
    k=bar-24; r,c=MN[k]; g=1+.09*k; root=K+r
    for i in range(16): strg.put(bar*4+i*.25,strings(root-12+(12 if i%8 in (3,6) else 0),.19,.15*g*(1.35 if i%4==0 else 1),.008,1700+230*k,.08),0,.16)
    for x in c: strg.put(bar*4,strings(root+x,BAR+.3,.07*g,.25,1800+350*k,.5),0,.45)
    if k>=2:
        for x,b in ((c[2]+12,0),(c[1]+12,1.5),(c[3]+12,3)): strg.put(bar*4+b,strings(root+x,1.6*B,.06*g,.1,4200,.4),0,.5)
    low.put(bar*4,bass(root-24,BAR,.4),0,.05)
    for b,q in ((0,.62),(.75,.3),(1.5,.42),(2.5,.5),(3.25,.3),(3.5,.36)): drum.put(bar*4+b,taiko(q*g*.85,62 if b<2 else 70),(-.25 if b in(.75,3.25) else .2),.3)
    for i in range(16): drum.put(bar*4+i*.25,shaker(.07*g*(1.5 if i%4==2 else .8)),.35,.08)
    if k in (0,2,4): drum.put(bar*4,cymbal(.08*g),-.2,.4)
drum.put(28*4,riser(2*BAR,.34),0,.2)
low.put(30*4,boom(.95,5.2),0,.5)
# 6  nothing (bars 30-31): one held note a long way off
strg.put(30*4,strings(69,2*BAR+1,.035,1.2,1100,2),0,.9)
# 7  the letter (bars 32-35)
for bar in range(32,36):
    k=bar-32
    for b,d,l in MEL[k]: mel.put(bar*4+b,kalimba(deg(K,d),2.8,.22),.05,.65)
    pad(bar,k,K,.3+.12*k,bright=1300)
    if k>=2: comp(bar,k,K,.55)
drum.put(34*4,riser(2*BAR,.13),0,.3)
for i in range(8): drum.put(35*4+2+i*.25,taiko(.1+.05*i),-.3+.08*i,.3)
# 8  everybody home (bars 36-40), a tone higher
H=62
for bar in range(36,41):
    k=bar-36; r,n=chord(k,H); comp(bar,k,H,1.1); groove(bar,k,H,1.15); arp(bar,k,H,1.1); perc(bar,k,1.05); lead(bar,k,H,.2); lead(bar,k,H,.09,flute,12)
    for x in [n[0]-12,n[0]-5]+n: strg.put(bar*4,strings(x,BAR+.5,.12,.15,3600,.5),0,.5)
    for b,d,l in MEL[k%4]:
        for u,v in ((0,.12),(12,.10)): strg.put(bar*4+b,strings(deg(H,d)+u,l*B+.3,v,.05,5200,.22),0,.5)
    drum.put(bar*4,taiko(.55),0,.35); drum.put(bar*4+2.5,taiko(.36,70),.2,.3)
    if k in (0,2,4): drum.put(bar*4,cymbal(.12),.2,.45)
for i in range(8): drum.put(40*4+2+i*.25,taiko(.16+.06*i),-.3+.08*i,.3)
# 9  the name (bar 41): the last chord, and the tune's last three notes
low.put(41*4,boom(.9,6),0,.4); drum.put(41*4,taiko(.75),0,.5); drum.put(41*4,cymbal(.16,5),0,.6); low.put(41*4,bass(H-24,2.4*BAR,.4),0,.1)
for x in (50,57,62,64,66,69,74,78): strg.put(41*4,strings(x,2.45*BAR,.13,.03,3600,3.2),0,.7)
for i,(b,d) in enumerate(((1,4),(2,5),(3,7),(4.5,10))): mel.put(41*4+b,kalimba(deg(H,d),3.2,.2),-.2+.13*i,.8)
os.makedirs(OUT,exist_ok=True)
mix=np.zeros((2,TOTAL)); GAIN=dict(mel=1.0,band=.9,strg=.95,drum=.85,low=.85)
for n,s in dict(mel=mel,band=band,strg=strg,drum=drum,low=low).items(): mix+=s.out()*GAIN[n]
# A breath before each landing
t=np.arange(TOTAL)/SR
def hush(at,l):
    a,b=int((at-l)*SR),int(at*SR); w=int(.03*SR); mix[:,a:a+w]*=np.linspace(1,.0,w); mix[:,a+w:b]*=0
hush(13*BAR,.62); hush(41*BAR,.12)
mix=np.stack([hp(x,26) for x in mix]); mix/=np.percentile(np.abs(mix),99.97); mix=np.tanh(mix*1.05)*.8
def save(p,x):
    w=wave.open(p,'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x,-1,1).T*32767).astype('<i2').tobytes()); w.close()
save(f'{OUT}/music.wav',mix)
print('bars at',{b:round(b*BAR,2) for b in (0,3,7,13,15,24,30,32,36,41,44)})
for b in range(0,46,2): 
    q=mix[:,int(b*BAR*SR):int((b+2)*BAR*SR)]; print(b,round(20*np.log10(np.sqrt((q**2).mean())+1e-6),1),end=' | ')
