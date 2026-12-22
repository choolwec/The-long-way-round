# The soundtrack, played by instruments made from sums of waves. Every note is written here.
import numpy as np, sys, subprocess, wave, os
SR=44100
def env(n,a,d): 
    t=np.arange(n)/SR; return np.minimum(1,t/max(a,1e-4))*np.exp(-t/d)
def hz(m): return 440*2**((m-69)/12)
def kalimba(m,l=1.6,v=1):
    n=int(SR*l); t=np.arange(n)/SR; f=hz(m)
    s=np.sin(2*np.pi*f*t)*np.exp(-t/0.55)+.28*np.sin(2*np.pi*f*2.0*t+.3)*np.exp(-t/.25)+.16*np.sin(2*np.pi*f*5.43*t)*np.exp(-t/.06)
    tick=np.random.default_rng(m).normal(size=n)*np.exp(-t/.004)*.12
    return (s+tick)*np.minimum(1,t/.002)*v
def rhodes(m,l=2.5,v=1):
    n=int(SR*l); t=np.arange(n)/SR; f=hz(m)
    mod=np.sin(2*np.pi*f*t)*1.1*np.exp(-t/.7)+.35*np.sin(2*np.pi*f*14*t)*np.exp(-t/.05)
    s=np.sin(2*np.pi*f*t+mod)*np.exp(-t/1.5)*(1+.18*np.sin(2*np.pi*4.6*t))
    r=np.minimum(1,(l-t)/.12); return s*np.minimum(1,t/.004)*r*v
def guitar(m,l=1.8,v=1):
    # plucked string
    n=int(SR*l); p=int(SR/hz(m)); r=np.random.default_rng(m*7+1); b=r.uniform(-1,1,p); b=np.convolve(b,np.ones(5)/5,'same')
    out=np.empty(n); k=0
    while k<n:
        e=min(p,n-k); out[k:k+e]=b[:e]; b=.498*(b+np.roll(b,1)); k+=p
    t=np.arange(n)/SR; return out*np.minimum(1,(l-t)/.1)*v*1.6
def bass(m,l,v=1):
    n=int(SR*l); t=np.arange(n)/SR; f=hz(m)
    s=np.sin(2*np.pi*f*t)+.35*np.sin(4*np.pi*f*t)*np.exp(-t/.3)+.12*np.sin(6*np.pi*f*t)*np.exp(-t/.12)
    return s*np.minimum(1,t/.008)*np.minimum(1,(l-t)/.05)*np.exp(-t/1.8)*v
def pad(ms,l,v=1):
    n=int(SR*l); t=np.arange(n)/SR; o=np.zeros((2,n))
    for m in ms:
        for c,d in ((0,.997),(1,1.003),(0,1.0015),(1,.9985)):
            f=hz(m)*d
            for h in range(1,7): o[c]+=np.sin(2*np.pi*f*h*t+h*c+m)/h**1.9
    e=np.minimum(1,t/(l*.35))*np.minimum(1,(l-t)/(l*.35)); return o*e*v/len(ms)
def flute(m,l,v=1):
    n=int(SR*l); t=np.arange(n)/SR; f=hz(m); vib=.006*np.minimum(1,t/.5)*np.sin(2*np.pi*5.1*t)/5.1*f
    s=np.sin(2*np.pi*f*t+vib*2*np.pi)+.22*np.sin(4*np.pi*f*t)+.07*np.sin(6*np.pi*f*t)
    return s*np.minimum(1,t/.07)*np.minimum(1,(l-t)/.12)*v
rng=np.random.default_rng(5)
def shaker(v): n=int(SR*.09); x=rng.normal(size=n); x=np.diff(x,prepend=0); return x*env(n,.012,.022)*v
def kick(v): n=int(SR*.3); t=np.arange(n)/SR; return np.sin(2*np.pi*(52*t+3.2*(1-np.exp(-t/.03))))*np.exp(-t/.11)*v
def conga(m,v): n=int(SR*.35); t=np.arange(n)/SR; f=hz(m); return (np.sin(2*np.pi*f*t*(1+.03*np.exp(-t/.02)))*np.exp(-t/.1)+rng.normal(size=n)*np.exp(-t/.005)*.15)*v
class Mix:
    def __init__(s,beats,bpm): s.b=60/bpm; s.n=int((beats*s.b+4)*SR); s.dry=np.zeros((2,s.n)); s.wet=np.zeros((2,s.n))
    def put(s,beat,x,pan=0,wet=.3,swing=0):
        i=int(max(0,(beat*s.b+rng.normal()*.004)*SR)); 
        if x.ndim==1: x=np.stack([x*np.cos((pan+1)*np.pi/4),x*np.sin((pan+1)*np.pi/4)])
        e=min(x.shape[1],s.n-i); 
        if e<=0: return
        s.dry[:,i:i+e]+=x[:,:e]; s.wet[:,i:i+e]+=x[:,:e]*wet
    def out(s,path):
        L=int(SR*2.6); t=np.arange(L)/SR; N=1<<int(np.ceil(np.log2(s.n+L))); o=s.dry.copy()
        for c in range(2):
            ir=np.random.default_rng(c+9).normal(size=L)*np.exp(-t/.55); ir[:int(.018*SR)]=0
            ir=np.convolve(ir,np.ones(6)/6,'same'); ir/=np.sqrt((ir**2).sum())
            o[c]+=np.fft.irfft(np.fft.rfft(s.wet[c],N)*np.fft.rfft(ir,N),N)[:s.n]
        F=np.fft.rfft(o,axis=1); f=np.fft.rfftfreq(s.n,1/SR); F*=1/(1+(28/np.maximum(f,1))**4)/(1+(f/13000)**4)
        o=np.fft.irfft(F,s.n,axis=1); o/=np.abs(o).max(); o=np.tanh(o*1.7)/np.tanh(1.7)*.82
        k=int(SR*3); o[:,-k:]*=np.linspace(1,0,k)
        w=wave.open('/tmp/music/t.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((o.T*32767).astype('<i2').tobytes()); w.close()
        title=os.path.basename(path)[5:-4]
        subprocess.run(['ffmpeg','-y','-loglevel','error','-i','/tmp/music/t.wav','-c:a','libvorbis','-q:a','4','-metadata','title='+title,'-metadata','album=The Long Way Round','-metadata','artist=The Long Way Round',path],check=True)
def song(path,bpm,key,chords,melody,parts,swing=.0,seed=1,lead='kalimba',scale=(0,2,4,7,9)):
    """chords: list of (root offset, notes). melody: motif of (beat, degree, length). parts: sections as sets of layers."""
    r=np.random.default_rng(seed); bars=sum(p[0] for p in parts); m=Mix(bars*4,bpm); bar=0
    deg=lambda d: key+12+12*(d//5)+scale[d%5]
    sw=lambda b: b+(swing if abs(b*2%2-1)<.01 else 0)
    play={'kalimba':kalimba,'guitar':guitar,'flute':flute,'rhodes':rhodes}[lead]
    for n,layers in parts:
        for k in range(n):
            root,ch=chords[(bar)%len(chords)]; B=bar*4; notes=[key+root+c for c in ch]
            if 'pad' in layers: m.put(B,pad(notes+[notes[0]+12],4*m.b+1.2,.30),0,.5)
            if 'ep' in layers:
                for j,x in enumerate(notes): m.put(B+j*.03,rhodes(x,3.2*m.b,.13),-.25+.15*j,.35)
                for j,x in enumerate(notes[1:]): m.put(B+sw(2.5)+j*.02,rhodes(x+(12 if j==0 else 0),1.4*m.b,.09),.2,.35)
            if 'bass' in layers:
                for b,l,o in ((0,1.4,0),(1.5,.5,7),(2.5,1.0,0),(3.5,.5,-5 if k%2 else 7)): m.put(B+sw(b),bass(key-12+root+o,l*m.b,.34),0,.05)
            if 'arp' in layers:
                pat=[0,2,1,3,2,1,3,2] if k%2 else [0,1,2,3,1,2,0,3]
                for i,p in enumerate(pat): m.put(B+sw(i*.5),guitar(notes[p%len(notes)]+12*(p//len(notes))+12,1.1,.11+.04*(i%4==0)),.45,.25)
            if 'thumb' in layers:
                for i in range(8):
                    if r.random()<.72: m.put(B+sw(i*.5),kalimba(notes[int(r.integers(len(notes)))]+12*int(r.integers(1,3)),1.2,.10+.05*(i%2==0)),-.5,.4)
            if 'perc' in layers:
                for i in range(8): m.put(B+sw(i*.5),shaker(.06+.05*(i%2)),.35,.08)
                m.put(B,kick(.5),0,.03); m.put(B+2.5,kick(.34),0,.03)
                for b,n2,v in ((1,55,.16),(1.75,50,.09),(3,55,.17),(3.5,57,.11)): m.put(B+b,conga(n2,v),-.3,.2)
            if 'lead' in layers:
                phrase=melody[k%len(melody)]
                for b,d,l in phrase: m.put(B+sw(b),play(deg(d),l*m.b+.25 if lead=='flute' else max(1.4,l*m.b+.5),.20 if lead!='flute' else .11),.12,.45)
            bar+=1
    m.out(path); print(path,round(m.n/SR),'s')
M7=(0,4,7,11);m7=(0,3,7,10);D7=(0,4,7,10);A9=(0,4,7,14)
O=sys.argv[1]; os.makedirs(O,exist_ok=True)
S=[
 lambda:song(f'{O}/01 - The Long Way Round.ogg',92,60,[(0,A9),(-3,m7),(5,M7),(7,D7)],[[(0,2,1),(1,3,.5),(1.5,4,1),(2.5,3,.5),(3,2,1)],[(0,1,1.5),(1.5,0,.5),(2,1,1),(3,2,1)],[(0,5,1),(1,4,.5),(1.5,3,1),(2.5,4,1.5)],[(0,3,1),(1,2,.5),(1.5,1,2)]],[(4,{'pad','thumb'}),(8,{'pad','lead','bass','ep'}),(8,{'pad','lead','bass','ep','perc','arp'}),(4,{'pad','thumb','ep'}),(8,{'pad','lead','bass','arp','perc','thumb'}),(8,{'pad','lead','bass','ep','perc','arp','thumb'}),(4,{'pad','thumb'})],.06,1),
 lambda:song(f'{O}/02 - Before the Rush.ogg',72,57,[(0,M7),(5,M7),(-3,m7),(2,m7)],[[(0,4,2),(2.5,3,1)],[(1,2,1),(2,4,1.5)],[(0,5,1.5),(2,4,1),(3,2,1)],[(.5,1,3)]],[(4,{'pad'}),(8,{'pad','ep'}),(8,{'pad','ep','lead'}),(8,{'pad','ep','thumb','bass'}),(8,{'pad','lead','ep','bass'}),(4,{'pad','thumb'})],.05,2,'flute'),
 lambda:song(f'{O}/03 - Minibus to Westbank.ogg',112,62,[(0,A9),(5,A9),(0,A9),(7,D7)],[[(0,4,.5),(.5,5,.5),(1.5,4,.5),(2,3,1),(3,2,.5)],[(0,3,.5),(.5,4,.5),(1.5,6,1),(3,5,.5)],[(0,4,.5),(1,5,.5),(1.5,7,.5),(2.5,5,1)],[(0,3,1),(1.5,2,.5),(2,1,1),(3.5,2,.5)]],[(4,{'arp','perc'}),(8,{'arp','perc','bass'}),(8,{'arp','perc','bass','lead'}),(8,{'thumb','perc','bass','ep'}),(12,{'arp','perc','bass','lead','thumb'}),(8,{'arp','perc','lead','bass','ep'}),(4,{'arp','perc'})],.05,3,'guitar'),
 lambda:song(f'{O}/04 - Green Wave.ogg',84,65,[(0,M7),(-1,(0,3,7,10)),(-3,m7),(5,M7)],[[(0,2,1.5),(1.5,4,.5),(2,5,2)],[(0,4,1),(1,3,1),(2.5,2,1)],[(0,3,1.5),(2,5,1),(3,6,1)],[(0,4,3)]],[(4,{'ep'}),(8,{'ep','bass','perc'}),(8,{'ep','bass','perc','lead'}),(4,{'pad','thumb'}),(12,{'ep','bass','perc','lead','thumb'}),(8,{'ep','pad','bass','thumb'})],.09,4,'rhodes'),
 lambda:song(f'{O}/05 - Rain on the Flyover.ogg',66,55,[(0,m7),(-4,M7),(3,M7),(-2,D7)],[[(0,4,1.5),(2,3,1),(3,2,1)],[(.5,1,2.5)],[(0,2,1),(1,3,1),(2,5,2)],[(1,4,2)]],[(4,{'pad','thumb'}),(8,{'pad','thumb','ep'}),(8,{'pad','ep','bass','lead'}),(8,{'pad','thumb','lead'}),(8,{'pad','ep','thumb','bass'})],.0,5,'kalimba',(0,3,5,7,10)),
 lambda:song(f'{O}/06 - Everybody Home.ogg',78,58,[(0,A9),(7,D7),(-3,m7),(5,M7)],[[(0,4,1),(1,5,1),(2,7,2)],[(0,6,1.5),(1.5,5,.5),(2,4,2)],[(0,5,1),(1,4,1),(2,2,1),(3,4,1)],[(0,3,3)]],[(4,{'pad','ep'}),(8,{'pad','ep','lead'}),(8,{'pad','ep','lead','bass','thumb'}),(8,{'pad','arp','lead','bass','perc','ep'}),(4,{'pad','thumb'}),(4,{'pad','ep'})],.04,6,'flute')]
[s() for s in (S if len(sys.argv)<3 else [S[int(sys.argv[2])]])]
