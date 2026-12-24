# Felt piano, a wash stretched out of the same piano, a low sine. Everything reads its time from ../cues.json.
import numpy as np,soundfile as sf,json,scipy.signal as S,subprocess,re
SR=48000;CU=json.load(open('../cues.json'));at={c['what']:c['frame']/30 for c in CU['cues']};LEN=CU['seconds'];N=int(LEN*SR);rng=np.random.default_rng(4)
lp=lambda x,f,o=2:S.sosfilt(S.butter(o,min(f,SR*.45),'low',fs=SR,output='sos'),x,axis=0);hp=lambda x,f,o=2:S.sosfilt(S.butter(o,f,'high',fs=SR,output='sos'),x,axis=0);db=lambda d:10**(d/20)
_c={}
def smp(i,d):
    if (i,d) in _c:return _c[i,d]
    x,sr=sf.read(f'smp/Player_dyn{d}_rr1_{i:03d}.wav',always_2d=True);x=x[:,:2] if x.shape[1]>1 else np.repeat(x,2,1)
    if sr!=SR:x=S.resample_poly(x,SR,sr,axis=0)
    m=np.abs(x).max(1);p=m.max();on=int(np.argmax(m>p*.10));on=max(0,on-int(.004*SR));x=x[on:].copy();x[:int(.002*SR)]*=np.linspace(0,1,int(.002*SR))[:,None];_c[i,d]=x/p;return _c[i,d]
KEY=lambda i:21+2*i                     # file number to midi, from the pack's chart
def note(m,v=.5,dur=5,bright=1.0):      # v 0..1. soft layer only, darker when quieter
    i=min(range(0,46,2),key=lambda i:abs(KEY(i)-m));x=smp(i,2 if m>=60 else 1);r=2**((m-KEY(i))/12);n=int(min(len(x)/r-2,dur*SR));t=np.arange(n)*r;k=t.astype(int);f=(t-k)[:,None];y=x[k]*(1-f)+x[k+1]*f
    y=lp(y,(3200+7000*v**1.2+6*2**((m-36)/12)*30)*bright,1);y=y+(1.6*hp(y,900,1)+2.2*hp(y,2400,1) if m>=60 else .35*hp(y,2200));y=hp(y,60 if m<48 else 110)
    ham=S.sosfilt(S.butter(2,[140,900],'band',fs=SR,output='sos'),rng.standard_normal((int(.05*SR),2)),axis=0)*np.exp(-np.arange(int(.05*SR))/(.008*SR))[:,None]*.05
    y[:len(ham)]+=ham[:len(y)]*(.4+v);e=np.minimum(1,(n-np.arange(n))/(.4*SR));p=np.clip((m-64)/40,-.45,.45);return y*e[:,None]*np.array([1-max(p,0)*.6,1+min(p,0)*.6])*db(-20+20*v)
dry=np.zeros((N+SR*4,2));dry2=np.zeros_like(dry);wash=np.zeros_like(dry);wash2=np.zeros_like(dry);low=np.zeros_like(dry);STOP=at['black']
def put(b,x,t,g=0):
    if t>=STOP-.001:b=dry2 if b is dry else wash2 if b is wash else b
    i=int(round(t*SR));n=min(len(x),len(b)-i);b[i:i+n]+=x[:n]*db(g)
P=lambda t,ms,v=.5,g=0,roll=.0,dur=5,b=1.0:[put(dry,note(m,v,dur,b),t+k*roll,g) for k,m in enumerate(ms if isinstance(ms,(list,tuple)) else [ms])]
D2,A2,B2,G2,Cs3,D3,E3,Fs3,G3,A3,B3,Cs4,D4,E4,Fs4,G4,A4,B4,Cs5,D5,E5,Fs5,G5,A5,B5,Cs6,D6,E6,Fs6,A6=38,45,47,43,49,50,52,54,55,57,59,61,62,64,66,67,69,71,73,74,76,78,79,81,83,85,86,88,90,93
W=['exam','proof','calendar','eggs','news','ketchup','map','stitch','train','lipstick','crowd','pool','spray','contact','board','blue','neon','lights','stars']
# the tune turns around one note, the way the pen does. alone at first, with room around every note; low notes arrive with the food
P(at['exam'],[Fs4],.34,-3,dur=.8);P(.87,[A4],.36,-2,dur=.9)
P(at['proof'],[B4],.40,-2,dur=1.0);P(at['proof']+.40,[A4],.26,-4,dur=.8)
P(at['calendar'],[Fs5,D4],.42,-1,.006,dur=1.1)
P(at['eggs'],[E5,A3],.45,-1,.006,dur=1.1);P(at['eggs']+.25,[Cs5],.28,-3,dur=.8)
P(at['news'],[D5,B3],.46,-.5,.006,dur=1.0);P(at['news']+.215,[A5],.33,-2,dur=.8)
P(at['ketchup'],[G2,D4,B4],.52,0,.005,dur=1.4);P(at['ketchup']+.18,[Fs5],.36,-1,dur=.8)
P(at['map'],[E5,G3],.50,0,.004,dur=1.0);P(at['map']+.165,[B5],.38,-1,dur=.8);P(at['stitch'],[D5,Fs5],.52,0,.004,dur=1.0);P(at['stitch']+.15,[A5],.40,0,dur=.8)
run=[('train',[A2,Fs5],[A5]),('lipstick',[A5],[E5]),('crowd',[B5],[Fs5]),('pool',[A5],[D5]),('spray',[Cs6],[E5]),('contact',[G2,D6],[A5]),('board',[B5],[]),('blue',[E6],[]),('neon',[D6],[]),('lights',[Fs6],[]),('stars',[A2,E3,E6],[])]
for k,(w,a,b) in enumerate(run):
    v=.52+.022*k;P(at[w],a,v,1.0,.0,1.6);nx=at[run[k+1][0]] if k+1<len(run) else at[w]+.2
    if b:P((at[w]+nx)/2,b,v*.72,0)
# inner pulse that thickens under the run
inner=[D4,Fs4,A4,Fs4,E4,A4,B4,A4];t=at['map'];k=0
while t<at['stars']+.24:
    q=(t-at['map'])/(at['stars']-at['map']);P(t,[inner[k%8]+(12 if k%5==4 else 0)],.28+.20*q,-3+2.5*q,0,1.6);t+=.165-.075*min(1,q);k+=1
stop=lambda x,t,d:x.__setitem__(slice(int(t*SR),int((t+3)*SR)),x[int(t*SR):int((t+3)*SR)]*np.exp(-np.arange(int(3*SR))/(d*SR))[:len(x[int(t*SR):int((t+3)*SR)]),None])
def paul(ch,d,seed,win=.32):              # stretch a struck chord into a still cloud
    x=np.zeros((int(5*SR),2))
    for m in ch:
        y=note(m,.45,5);x[:len(y)]+=y[:len(x)]
    x=x[int(.12*SR):int(2.2*SR)];n=int(win*SR)//2*2;w=(1-np.linspace(-1,1,n)**2)**1.25;out=np.zeros((int((d+win)*SR)+n,2));r=np.random.default_rng(seed);h=n//2;pos=0;st=(len(x)-n)/max(1,(d*SR/h))
    for i in range(0,int(d*SR),h):
        seg=x[int(pos):int(pos)+n]*w[:,None];F=np.fft.rfft(seg,axis=0);ph=r.uniform(0,2*np.pi,(F.shape[0],1))+np.array([[0,.9]])*r.uniform(-1,1,(F.shape[0],1));out[i:i+n]+=np.fft.irfft(np.abs(F)*np.exp(1j*ph),n,axis=0)*w[:,None];pos=min(pos+st,len(x)-n-1)
    o=out[:int(d*SR)];return o/np.sqrt((o**2).mean()+1e-12)*.1
env=lambda d,a,p=2.0:(np.clip(np.arange(int(d*SR))/(a*SR),0,1)**p)[:,None]
a0=at['calendar'];d1=STOP-a0;c1=paul([D3,A3,D4,E4,Fs4,A4],d1,1);c2=paul([G2,D3,B3,D4,Fs4,A4,E5],d1,2);c3=paul([A2,E3,A3,D4,E4,B4,E5,A5],d1,3);T=np.arange(len(c1))/SR;x1=np.clip((T-(at['eggs']+.5-a0))/1.2,0,1)[:,None];x2=np.clip((T-(at['crowd']-a0))/.8,0,1)[:,None]
sw=c1*(1-x1)+c2*x1*(1-x2)+c3*x2;br=np.linspace(0,1,len(sw))[:,None]**2;sw=hp(lp(sw,1100)*(1-br)+lp(sw,5200)*br,170);put(wash,sw*env(d1,d1,2.6),a0,3)
# after the stop: one held breath, one note
put(dry,note(A5,.30,3),at['line1']+.02,-3);put(dry,note(E4,.26,3),at['line1']+.17,-5)
# the product: light, walking up
P(at['fare'],[D4,D5],.48,0,.006,dur=1.0);P(at['doc'],[E5],.48,dur=1.0);P(at['code'],[Fs5],.50,dur=1.0);P(at['art'],[A5],.52,dur=1.0);P(at['grey'],[B2,Fs4,E5],.46,-1,.008,1.6);P(at['grey']+.60,[B4],.30,-1)
P(at['line2'],[A3,E4,A4],.40,-1,.010,1.6)
for k,m in enumerate([A4,D5,E5,Fs5,A5,B5]):P(at['line2']+.10+k*.080,m,.20+.02*k,-5,0,.7)   # the agent working: a quiet run up to the answer
P(at['green'],[G2,D4,Fs5],.60,0,.005);P(at['green']+.20,[A5,D6],.58,1,.004)
g=paul([G2,D3,B3,D4,Fs4,A4],3.2,5);put(wash,lp(g,2600)*env(3.2,1.2,1.5)*np.clip((at['stop']-at['green']+.02-np.arange(len(g))/SR)/.10,0,1)[:,None],at['green']-.0,-3)
sg=paul([A2,E3,A3,D4,E4,A4,B4],.5,6);k=int((at['stop']-at['logo'])*SR);put(wash,lp(sg,3800)[:k]*(np.linspace(0,1,k)[:,None]**2.4),at['logo'],3)
# home
P(at['stop'],[26,D2,A2,Fs3,A3,E4,A4,D5,Fs5],.66,.5,.007,6);P(at['tag'],[A5],.36,-1);P(at['handle'],[Fs5],.32,-1.5);P(at['handle']+.40,[D6],.30,-2)
h=paul([D2,A2,D3,A3,D4,E4,Fs4,A4],LEN-at['stop'],7);TT=np.arange(len(h))/SR;put(wash,lp(h,1700)*(np.clip(TT/.5,0,1)*np.exp(-TT/1.5))[:,None],at['stop'],-2)
def sine(f,t,d,g,a=.01,r=.2):
    q=np.arange(int(d*SR))/SR;y=np.sin(2*np.pi*f*q)+.25*np.sin(4*np.pi*f*q);y*=np.clip(q/a,0,1)*np.clip((d-q)/r,0,1);put(low,np.stack([y,y],1),t,g)
q=np.arange(int((STOP-at['stitch'])*SR))/SR;e=(q/q[-1])**2.6;y=np.sin(2*np.pi*np.cumsum(36.7+4.5*(q/q[-1])**2)/SR)*e;put(low,np.stack([y,y],1),at['stitch'],-14)
sine(49,at['green'],1.0,-24,.005,.7);sine(36.7,at['stop'],2.6,-15,.004,2.3)
# room
def ir(d,q,lo,hi,seed):
    r=np.random.default_rng(seed);t=np.arange(int(d*SR))/SR;h=r.standard_normal((len(t),2))*np.exp(-t/q)[:,None];h=hp(lp(h,hi,1),lo,1);h[:int(.016*SR)]*=.1;return h/np.sqrt((h**2).sum(0))
I=ir(3.2,.75,220,5200,9);conv=lambda x:np.stack([S.fftconvolve(x[:,c],I[:,c])[:len(x)] for c in (0,1)],1)
stop(dry,STOP-.004,.030);stop(wash,STOP-.004,.030)
wA=conv(dry)*db(-9);i1=int(STOP*SR);f=np.ones(len(wA));f[i1:]=np.exp(-np.arange(len(f)-i1)/(.10*SR));wA*=f[:,None];wB=conv(dry2)*db(-8)
ride=np.interp(np.arange(len(dry))/SR,[0,2.4,4.3,STOP-.1,STOP],[2.5,1.5,.5,0,0]);dry*=db(ride)[:,None];wA*=db(ride)[:,None]
mus=dry+dry2+wash+wash2+wA+wB;mus=mus[:N];low=low[:N]
fol,_=sf.read('../snd/stem_foley.wav',always_2d=True);lo2,_=sf.read('../snd/stem_low.wav',always_2d=True)
CUT=lambda x:np.concatenate([x[:int(8.0*SR)],x[int(8.0*SR)+int(14/30*SR):]]);fol,lo2=CUT(fol),CUT(lo2)   # the hold on black is 14 frames shorter than when the effects were laid
G=dict(mus=float(__import__('os').environ.get('GM','-4')),fol=float(__import__('os').environ.get('GF','1')))
# foley makes a little room for the note underneath it, never the other way round
m=mus*db(G['mus']);fr=np.interp(np.arange(N)/SR,[0,3,4.3,6,STOP,STOP+.01],[0,0,-.5,-2.5,-2.5,-1]);f=fol[:N]*db(G['fol']+fr)[:,None];l=lo2[:N]*db(-5)+low
# breathe in for 40 ms before each fast cut, so every one of them still lands
dip=np.ones(N)
for w in ['map','stitch','train','lipstick','crowd','pool','spray','contact','board','blue','neon','lights','stars']:
    i=int(at[w]*SR)-int(.003*SR);n=int(.045*SR);dip[i-n:i]=np.minimum(dip[i-n:i],1-.72*np.linspace(0,1,n)**.7);k=int(.003*SR);dip[i:i+k]=np.linspace(.28,1,k)
m*=dip[:,None];f*=dip[:,None]
for w,g in [('crowd',-13),('contact',-11),('blue',-10),('lights',-10),('stars',-9)]:   # knuckle on the piano's case
    n=int(.09*SR);q=np.arange(n)/SR;y=(np.sin(2*np.pi*(190+240*np.exp(-q/.006))*q)*np.exp(-q/.018)+.5*hp(rng.standard_normal(n),1800)*np.exp(-q/.004));i=int(at[w]*SR);f[i:i+n]+=(y*db(g))[:,None]
mix=m+f+l;mix[-int(.35*SR):]*=np.linspace(1,0,int(.35*SR))[:,None]**1.5
def lufs(p):
    r=subprocess.run(['ffmpeg','-hide_banner','-i',p,'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr;s=r[r.rindex('Summary'):];return [float(re.search(k,s).group(1)) for k in (r'I:\s+(-?[\d.]+)',r'Peak:\s+(-?[\d.]+)',r'LRA:\s+([\d.]+)')]
from scipy.ndimage import maximum_filter1d,uniform_filter1d
def limit(x,c):
    p=np.abs(S.resample_poly(x,4,1,axis=0)).max(1).reshape(-1,4).max(1);w=int(.004*SR);p=maximum_filter1d(p,2*w+1);g=np.minimum(1,c/np.maximum(p,1e-9));return x*uniform_filter1d(g,w)[:,None]
y=mix
for _ in range(5):
    sf.write('../short.wav',y,SR,subtype='PCM_24');i,p,r=lufs('../short.wav');print('LUFS',i,'TP',p,'LRA',r)
    if abs(i+14.5)<.3 and p<=-1.0:break
    y=limit(y*db(-14.5-i),db(-1.5))
sf.write('stem_music.wav',m,SR);sf.write('stem_foley.wav',f,SR);sf.write('stem_low.wav',l,SR)
rms=lambda x,a,b:20*np.log10(np.sqrt((x[int(a*SR):int(b*SR)]**2).mean())+1e-9)
print('  t     mix   mus   fol   low');[print(f'{a:5.1f} '+' '.join(f'{rms(x,a,a+.6):6.1f}' for x in (y,m,f,l))) for a in np.arange(0,LEN-.6,.6)]
