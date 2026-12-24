# Builds the whole soundtrack: re-cut score, narration, and every effect synthesised here and timed off the picture.
import numpy as np,soundfile as sf,subprocess,json
from scipy import signal as S
SR=48000;D=60.0;N=int(D*SR);rng=np.random.default_rng(7);T=lambda d:np.arange(int(d*SR))/SR
def load(f,a=0,d=None,ch=2,tempo=1.0):
    c=['ffmpeg','-v','error','-ss',f'{max(0,a):.4f}']+(['-t',f'{d:.4f}'] if d else [])+['-i',f]+(['-af',f'atempo={tempo}'] if tempo!=1 else [])+['-ac',str(ch),'-ar',str(SR),'-f','f32le','-']
    x=np.frombuffer(subprocess.run(c,capture_output=True).stdout,np.float32).astype(float);return x.reshape(-1,ch) if ch>1 else x
bus={k:np.zeros((N+SR*4,2)) for k in ('music','vo','fx','verb','voverb')}
db=lambda v:10**(v/20)
SH=0  # the old 48 s cut plus this many seconds
def put(b,x,t,g=0,pan=0,verb=None):
    t+=SH
    if x.ndim==1:x=np.stack([x*np.cos((pan+1)*np.pi/4),x*np.sin((pan+1)*np.pi/4)],1)*1.2
    i=int(round(t*SR))
    if i<0:x=x[-i:];i=0
    n=min(len(x),len(bus[b])-i);bus[b][i:i+n]+=x[:n]*db(g)
    if verb is not None:bus['verb'][i:i+n]+=x[:n]*db(g+verb)
def bp(x,a,b,o=2):return S.sosfilt(S.butter(o,[a,min(b,SR*.49)],'band',fs=SR,output='sos'),x,axis=0)
lp=lambda x,f,o=2:S.sosfilt(S.butter(o,f,'low',fs=SR,output='sos'),x,axis=0)
hp=lambda x,f,o=2:S.sosfilt(S.butter(o,f,'high',fs=SR,output='sos'),x,axis=0)
nz=lambda d:rng.standard_normal(int(d*SR))
def fade(x,a=.002,b=.01):
    n=len(x);i,j=max(1,int(a*SR)),max(1,int(b*SR));e=np.ones(n);e[:i]=np.linspace(0,1,i);e[-j:]*=np.linspace(1,0,j);return x*(e if x.ndim==1 else e[:,None])
norm=lambda x:x/(np.abs(x).max()+1e-9)
# --- effect voices ---
def sweep(d,fc,bw,amp,pan=None,wide=.0):
    # noise shaped by a moving band: every whoosh, gust and brush stroke
    def one():
        x=nz(d);f,t,Z=S.stft(x,SR,nperseg=1024,noverlap=768);u=np.clip(t/d,0,1);c=np.array([fc(v) for v in u]);b=np.array([bw(v) if callable(bw) else bw for v in u])
        G=np.exp(-.5*((np.log2(np.maximum(f,20))[:,None]-np.log2(c)[None])/b[None])**2);_,y=S.istft(Z*G,SR,nperseg=1024,noverlap=768);y=y[:len(x)];y=np.pad(y,(0,len(x)-len(y)));v=np.linspace(0,1,len(y));return y*np.array(amp(v))
    l=one();r=l*(1-wide)+one()*wide;y=np.stack([l,r],1);y/=np.abs(y).max()+1e-9
    y=lp(y,3600,1)*1.15
    if pan:v=np.linspace(0,1,len(y));p=pan(v);y=np.stack([y[:,0]*np.cos((p+1)*np.pi/4),y[:,1]*np.sin((p+1)*np.pi/4)],1)*1.3
    return y
bump=lambda c,a=2,b=2:(lambda v:np.where(v<c,(v/c)**a,((1-v)/(1-c))**b))
def modal(d,modes,tr=.0015):
    t=T(d);y=sum(a*np.exp(-t/q)*np.sin(2*np.pi*f*t+rng.uniform(0,1)) for f,a,q in modes);e=np.exp(-t/tr)*nz(d)*.5;return y+e
def key(big=1):
    f=rng.uniform(.92,1.1);y=modal(.09,[(195*f,.9*big,.014),(410*f,.5,.009),(1150*f,.25,.005),(2700*f,.18,.003)],.0012);up=modal(.05,[(620*f,.2,.006),(3300*f,.14,.003)],.0008);o=np.zeros(int(.16*SR));o[:len(y)]+=y;k=int(rng.uniform(.055,.075)*SR);o[k:k+len(up)]+=up*.45;return lp(hp(o,110),rng.uniform(1700,2600),1)*rng.uniform(.75,1.05)
def thunk(d=.4,f=118,drop=.35):
    t=T(d);ph=2*np.pi*np.cumsum(f*(1-drop*(1-np.exp(-t/.07))))/SR;y=np.sin(ph)*np.exp(-t/.085)+.45*np.sin(2.03*ph)*np.exp(-t/.05)+.22*np.sin(3.3*ph)*np.exp(-t/.03)+bp(nz(d),700,2600)*np.exp(-t/.006)*.5;return np.tanh(y*1.4)
def impact(d=2.6,f0=105,f1=36,metal=1.0,sub=1.0):
    t=T(d);ph=2*np.pi*np.cumsum(f1+(f0-f1)*np.exp(-t/.055))/SR;s=np.sin(ph)*np.exp(-t/.42)*sub;c=bp(nz(d),900,9000)*np.exp(-t/.010)*1.1+lp(nz(d),420)*np.exp(-t/.05)*1.6
    m=sum(a*np.exp(-t/q)*np.sin(2*np.pi*f*t+k) for k,(f,a,q) in enumerate([(311,.34,.34),(467,.30,.42),(742,.24,.30),(1109,.20,.36),(1661,.15,.24),(2489,.11,.18),(3520,.08,.12),(5274,.05,.08)]))*metal;m*=1+.25*np.sin(2*np.pi*7.1*t)
    y=np.tanh((s*1.35+c*.55)*.95)*1.15+m*.55;l=y+np.roll(m,int(.0007*SR))*.12;r=y-np.roll(m,int(.0011*SR))*.12;return norm(np.stack([l,r],1))
def bell(f,d=1.8,b=.0):
    t=T(d);return (np.sin(2*np.pi*f*t+.62*np.exp(-t/.13)*np.sin(2*np.pi*f*2*t))*np.exp(-t/.52)+.10*np.sin(2*np.pi*2.756*f*t)*np.exp(-t/.10))*np.minimum(1,t/.004)
def pop(f=520,d=.09):
    t=T(d);return np.sin(2*np.pi*np.cumsum(f*(1+.8*np.exp(-t/.012)))/SR)*np.exp(-t/.018)+bp(nz(d),2500,7000)*np.exp(-t/.0035)*.35
def snap():
    d=.12;t=T(d);return bp(nz(d),1400,6500)*np.exp(-t/.008)+.7*modal(d,[(260*rng.uniform(.9,1.15),1,.018),(540,.4,.010)],.001)
def click():
    a=lp(modal(.04,[(1500,.5,.005),(2600,.28,.003),(620,.7,.009)],.0008),4200,1);o=np.zeros(int(.14*SR));o[:len(a)]+=a;k=int(.072*SR);o[k:k+len(a)]+=a*.55;return o
def thud(f=88):
    t=T(.3);return np.tanh(1.6*np.sin(2*np.pi*np.cumsum(f*(.6+.7*np.exp(-t/.02)))/SR)*np.exp(-t/.06)+bp(nz(.3),500,3500)*np.exp(-t/.007)*.7)
wh=lambda d,a,b,c=.55,w=.45,bw=.75,p=None:sweep(d,lambda u:a*(b/a)**u,bw,bump(c),p,w)
LR=lambda v:-.7+1.4*v
RL=lambda v:.7-1.4*v
# --- score: 120 bpm, first downbeat at .097 s in the source ---
OFF=.097;src=load('lyria/a.wav')
def cut(a,b):i,j=int((a+OFF)*SR),int((b+OFF)*SR);return src[i:j+int(.03*SR)].copy()
def lay(x,t,g=0):
    n=int(.012*SR);k=int(.03*SR);x=x.copy();x[:n]*=np.linspace(0,1,n)[:,None]**.5;x[-k:]*=np.linspace(1,0,k)[:,None]**.5;put('music',x,t,g)
lay(cut(0,7.5),0,1.5)                                           # the gag: the fill promises a drop, the green page kills it
x=cut(8,12);u=np.arange(len(x))/SR;k=np.interp(u,[0,1.95,2.12],[0,0,.72])[:,None];lay(x*(1-k)+lp(x,650,2)*k*1.15,14)   # it drops with the board, then steps next door while he types
x=cut(7,8);u=np.arange(len(x))/SR;k=np.interp(u,[0,.70,1.0],[.72,.5,0])[:,None];lay(x*(1-k)+lp(x,650,2)*k*1.15,18,1)   # its own pickup leads back in as the agent works
lay(cut(8,43.2),19)                                             # one unbroken take from here: the lift lands on the sunrise, the last chord on the flight
end=cut(24,26);t=np.arange(len(end))/SR;end*=np.exp(-t/.75)[:,None];lay(end,54,1.5);bus['verb'][int(54*SR):int(54*SR)+len(end)]+=end*1.1
for f,g in ((77.78,-13),(155.56,-17),(233.08,-20),(311.13,-21),(392.0,-23),(466.16,-25),(622.25,-28)):
    t=T(5.95);v=(S.sawtooth(2*np.pi*f*t*1.002)+S.sawtooth(2*np.pi*f*t*.998))*.35;v=lp(v,1500)*np.exp(-t/3.6)*np.minimum(1,t/.01)*np.clip((5.95-t)/1.6,0,1)**1.4;put('music',np.stack([v,np.roll(v,190)],1),54,g+7,verb=-8)
for f,g in ((155.56,-15),(311.13,-16),(392.0,-19),(466.16,-19),(622.25,-21)):put('music',lp(bell(f,1.0)*np.exp(-T(1.0)/.20),2400,1),58,g,verb=-13)
# --- small parts ---
def pen(d,g,t,p):
    # felt tip on paper: band noise that breathes with the speed of the hand
    n=int(d*SR);u=np.linspace(0,1,n);x=bp(rng.standard_normal(n),600,2200)*(.55+.45*np.abs(np.sin(2*np.pi*u*1.05+.6)))*np.interp(u,[0,.05,.9,1],[0,1,.85,0]);y=lp(x,1700,1)+.5*bp(rng.standard_normal(n),180,420)*np.interp(u,[0,.05,.9,1],[0,1,.85,0]);y=norm(y);q=.45*np.cos(2*np.pi*u*1.05-2.3)+p
    put('fx',np.stack([y*np.cos((q+1)*np.pi/4),y*np.sin((q+1)*np.pi/4)],1)*1.2,t,g,verb=-15)
def tick(ns,t,g,p0,p1):
    for i,f in enumerate(ns):put('fx',bell(f,.5)*.5,t+i*.125,g,p0+(p1-p0)*i/max(1,len(ns)-1),verb=-4)

P=[622.25,698.46,783.99,932.33,1046.5,1244.5,1396.9]
def ding(t,f,g,p=0,v=-6):put('fx',lp(bell(f,1.6),2800,1),t,g,p,verb=v)
def sub(t,g,f=39,d=1.6):q=T(d);put('fx',np.sin(2*np.pi*np.cumsum(f+40*np.exp(-q/.05))/SR)*np.exp(-q/(d*.3))*np.minimum(1,q/.003)*np.clip((d-q)/(d*.3),0,1),t,g)
def rumble(d,peak,lo=60,hi=170):
    # ground moving: brown noise with a slow swell
    n=int(d*SR);u=np.arange(n)/SR;e=np.minimum(1,(u/peak))**1.6*np.clip((d-u)/(d-peak),0,1)**1.5;l=norm(bp(np.cumsum(nz(d))*.02,lo,hi));r=norm(bp(np.cumsum(nz(d))*.02,lo,hi));x=np.stack([l*.8+r*.2,r*.8+l*.2],1);x+=.18*np.stack([norm(bp(nz(d),220,900)),norm(bp(nz(d),220,900))],1)*(e**2)[:,None];return x*e[:,None]
def glow(d,fs,at,cut0=500,cut1=4200):
    # light coming up: stacked soft saws whose filter opens
    t=T(d);u=np.clip(t/at,0,1);y=np.zeros((len(t),2))
    for i,(f,a) in enumerate(fs):
        for k,c in ((.9985,0),(1.0015,1)):y[:,c]+=a*S.sawtooth(2*np.pi*f*k*t+i)*.3+a*np.sin(2*np.pi*f*k*t)*.5
    y=lp(y,cut0,2)*(1-u)[:,None]+lp(y,cut1,1)*u[:,None];return y*(np.minimum(1,t/(at*.8))**1.3*np.clip((d-t)/(d-at),0,1)**1.3)[:,None]
def clack(g,t,p):
    # one wheelset over a rail joint
    for k,o in enumerate((0,.062)):put('fx',lp(modal(.16,[(165*rng.uniform(.96,1.04),1,.03),(420,.5,.018),(1180,.28,.010),(2350,.12,.006)],.0012),3200,1),t+o,g-k*2,p,verb=-13)
def horn(d,fs,g,t):
    q=T(d);y=sum((np.sin(2*np.pi*f*q)+.45*np.sin(4*np.pi*f*q)+.25*np.sin(6*np.pi*f*q)+.10*np.sin(8*np.pi*f*q)) for f in fs)*np.minimum(1,q/.03)*np.clip((d-q)/.12,0,1)*(1+.03*np.sin(2*np.pi*6*q));put('fx',lp(norm(y),1700,1),t,g,-.35,verb=-3)
def typing(s,a,b,g=-19,pan=.0):
    for i,c in enumerate(s):put('fx',key(1.2 if c==' ' else 1),a+(b-a)*(i+1)/len(s)+rng.uniform(-.01,.01),g+rng.uniform(-2.5,1.5),pan+rng.uniform(-.15,.15),verb=-16)
def chord(t,g=0,fs=((311.13,0,-10),(622.25,0,-9),(783.99,.125,-10),(932.33,.25,-10),(1244.5,.375,-12))):
    for f,a,q in fs:put('fx',lp(bell(f,2.0),2200,1)*1.25,t+a,q-7+g,0,verb=-5)
def you(t,p=.35):put('fx',wh(.42,420,2200,.35,.4,.7,RL),t-.04,-13,verb=-14);put('fx',thud(92),t,-9,p,verb=-13);put('fx',bell(466.16,.7),t,-21,p,verb=-7)    # your turn: low
def ai(t,p=-.45):put('fx',wh(.42,700,3200,.35,.4,.7,LR),t-.04,-14,verb=-14);put('fx',bell(932.33,.7),t,-20,p,verb=-6);put('fx',bell(1396.9,.6),t+.0625,-25,p,verb=-6)      # its turn: high
def drop(t,f=622.25,p=0):
    # the full stop: a small lift, then it lands and the ground turns
    put('fx',lp(bell(f*.75,.4),2400,1),t-.30,-30,p,verb=-8);put('fx',pop(f*.62,.10),t-.012,-17,p,verb=-10);put('fx',thud(120),t,-14,p,verb=-12)
def spark(t,d,n):
    for i in range(n):put('fx',bell(P[[0,2,3,5,2,3,5,6][i%8]],.45),t+d*i/n,-33+i*.4,(-.5,.5)[i%2]*.5,verb=-6)
def post(t,p0,p1,d=.40):put('fx',sweep(d,lambda u:600*(5)**u,.55,bump(.55),lambda v:p0+(p1-p0)*v,.3),t,-10,verb=-12)
# --- 0: the chat box: two misses ---
typing('ake a train booking page.',.04,1.18,-20);put('fx',click(),1.40,-7,.4,verb=-14);post(1.46,.3,0,.42);put('fx',thunk(.42,150),1.92,-7,0,verb=-14);put('fx',snap(),1.92,-12,0,verb=-13)
typing('Make the button green.',2.92,3.82,-20);put('fx',click(),4.02,-7,.4,verb=-14);put('fx',wh(.34,2600,500,.6,.3),4.10,-14)
put('fx',snap(),4.5,-9,0,verb=-14);put('fx',thunk(.42,128),4.5,-6,.05,verb=-14)
typing('No.',5.36,5.60,-19);typing(' The other button.',6.02,6.72,-20);put('fx',click(),6.95,-7,.4,verb=-14);put('fx',wh(.40,2600,420,.6,.3),7.10,-12)
put('fx',thud(64),7.5,1,0,verb=-16);sub(7.5,-5,46,.7)                                        # the whole page turns green; the band stops dead
# --- 8.5: the stare ---
h=T(3.46);hum=(np.sin(2*np.pi*120*h)+.5*np.sin(2*np.pi*240*h)+.25*np.sin(2*np.pi*360*h))*np.minimum(1,h/.03)*np.clip((3.46-h)/.05,0,1);put('fx',hum,8.52,-32,0)
put('fx',sweep(.30,lambda u:1500*(3.2)**u,.55,bump(.7,1.2,3),LR,.2),11.42,-8,verb=-16);put('fx',sweep(1.0,lambda u:320*(9)**u,.8,lambda v:v**2.6*np.clip((1-v)*30,0,1),None,.6),11.0,-11,verb=-12)
# --- 12: the name, then a second of nothing ---
put('fx',lp(impact(3.0,98,34,.35,1.3),4800,1),12.0,-4,verb=-7);put('fx',thud(120),12.0,-10);sub(12.0,-8)
pen(.36,-12,12.44,.1);ding(12.80,466.16,-25,0,-3)
drop(12.0,466.16,.3);put('fx',click(),13.06,-8,.3,verb=-13);ding(13.07,932.33,-24,.3,-5)     # the pointer leaves a red full stop
for t,f,p in ((16.0,622.25,.45),(18.0,932.33,.2),(21.0,622.25,.3),(25.5,932.33,.25),(28.5,622.25,.2),(31.0,932.33,.2)):drop(t,f,p)
drop(53.70,466.16,-.2)
# --- 14: the board, then the real terminal beside it ---
put('fx',wh(.62,360,2300,.55,.5),13.66,-13,verb=-13);put('fx',thud(98),14.16,-9,0,verb=-12);put('fx',snap(),14.16,-14,0)
put('fx',wh(.46,520,2600,.6,.4,.8,RL),14.86,-13,verb=-14);put('fx',thud(118),15.24,-10,-.4,verb=-13);put('fx',snap(),15.24,-12,-.4,verb=-14)
# --- 16: you ask in Claude Code, it lands ---
you(16.0,-.2);typing('Make a train booking page',16.30,17.60,-15,-.1);put('fx',key(1.6),18.0,-9,0,verb=-13);put('fx',thud(140),18.0,-10)
ai(18.0,0);spark(18.12,.75,8);put('fx',click(),18.75,-17)
put('fx',sweep(.74,lambda u:420*(9)**min(1,u*1.5)*(.35)**max(0,u*3-2),.7,bump(.6,2,2.2),LR,.5),18.68,-6,verb=-13)
put('fx',lp(impact(1.6,120,46,.12,.8),3600,1),19.5,-11,verb=-10);put('fx',snap(),19.5,-9);chord(19.5,-2);put('fx',sweep(.92,lambda u:900*(4)**u,.6,bump(.5),LR,.3),19.64,-19,verb=-10)
# --- 21: click, note, send ---
you(21.0);put('fx',wh(.6,420,2000,.7,.2,.6,RL),21.2,-20);put('fx',pop(700),21.74,-23);put('fx',click(),22.0,-2,.05,verb=-14);ding(22.01,622.25,-23,.05,-8);put('fx',thud(110),22.0,-11)
put('fx',snap(),23.06,-9,.3,verb=-14);put('fx',wh(.3,500,2200,.5,.3),22.92,-17);typing('Make this one green.',23.42,24.22,-16,.2);put('fx',click(),24.94,-7,.3,verb=-14);post(25.06,.3,-.6,.42)
# --- 25.5: it fixes ---
ai(25.5);spark(25.6,.8,8);put('fx',sweep(.55,lambda u:500*(7)**u,.7,lambda v:v**3,None,.4),25.96,-16,verb=-12)
put('fx',lp(impact(1.4,130,50,.10,.7),3600,1),26.5,-8,verb=-10);put('fx',snap(),26.5,-9,.1);chord(26.5,0);put('fx',snap(),27.12,-12,.4,verb=-14);put('fx',pop(560),27.16,-17,.4,verb=-12);put('fx',pop(740),27.24,-17,.4,verb=-12)
# --- 28.5: draw a mountain line, get mountains ---
you(28.5);put('fx',thud(120),28.78,-13,-.3,verb=-14)
for i,d in enumerate((.32,.30,.31,.31)):pen(d,-14,28.78+i*.31,-.35+.22*i);ding(28.78+i*.31,[1244.5,1568,1396.9,1864.7][i],-29,-.35+.22*i,-4)
put('fx',snap(),30.06,-9,-.3,verb=-14);typing('Mountains.',30.24,30.62,-16,-.3);put('fx',click(),30.90,-3,-.3,verb=-14);post(30.97,-.3,0,.36);ai(31.0);spark(31.05,.65,7)
put('fx',rumble(2.6,.75),31.55,-6,verb=-9);sub(31.75,-9,44);chord(31.75,-3,((311.13,0,-10),(466.16,.09,-11),(622.25,.18,-10),(783.99,.27,-11),(932.33,.36,-12)))
for i,(dl,p) in enumerate(((.0,-.2),(.10,.3),(.20,-.35),(.32,.15))):put('fx',thud(74+i*9),31.80+dl,-17,p,verb=-9)
# --- 33.5: a ring for the sun ---
you(33.5);pen(.42,-14,33.78,.3);put('fx',snap(),34.16,-10,-.2,verb=-14);typing('And the sun.',34.28,34.60,-17,-.2);put('fx',click(),34.74,-3,-.2,verb=-14)
put('fx',sweep(1.0,lambda u:300*(9)**u,.8,lambda v:v**2.4*np.clip((1-v)*30,0,1),None,.6),34.0,-12,verb=-12)
put('fx',lp(impact(2.6,92,38.9,.05,1.1),2400,1),35.0,-7,verb=-8);put('fx',glow(2.6,((311.13,.5),(466.16,.4),(622.25,.4),(783.99,.3),(932.33,.25)),.8),35.0,-22,verb=-6);chord(35.0,-7,((622.25,0,-10),(783.99,.125,-10),(932.33,.25,-10),(1244.5,.375,-11),(1568,.5,-13)))
# --- 36: and a train ---
you(36.0,.1);put('fx',click(),36.04,-6,-.3,verb=-14);put('fx',snap(),36.10,-10,-.3,verb=-14);typing('Add a train.',36.24,36.58,-17,-.3);put('fx',click(),36.76,-3,-.3,verb=-14)
q=rumble(2.1,.35,90,420);put('fx',q,37.0,-14,-.3,verb=-13);
for i,(o,p) in enumerate(((.10,-.6),(.27,-.45),(.47,-.25),(.71,-.1),(1.02,.0))):clack(-13-i*.9,37.02+o,p)
put('fx',thud(92),37.0,-7,-.4,verb=-12);chord(37.0,-3,((932.33,0,-11),(1244.5,.125,-11)))
# --- 38: he looks at it ---
put('fx',wh(.6,2200,300,.3,.6),38.48,-13,verb=-13);put('fx',thud(90),38.5,-8,0,verb=-11);chord(38.5,-1,((311.13,0,-11),(622.25,0,-10),(783.99,.125,-10),(932.33,.25,-11)));put('fx',wh(.45,420,2200,.6,.3),39.6,-22,.3)
# --- 40: apps, docs, code, everything ---
def peel(t,d,g=-7):
    # heavy paper: a dry lift at the corner, the sheet's body, and the flick as it leaves
    n=int(d*SR);u=np.linspace(0,1,n);x=bp(nz(d),900,5200)*np.interp(u,[0,.04,.2,.55,.85,1],[0,.9,.35,.75,.5,0]);x*=.55+.45*np.abs(np.interp(np.arange(n),np.arange(0,n,260),rng.standard_normal(len(np.arange(0,n,260)))));lo=bp(nz(d),180,620)*np.interp(u,[0,.3,.7,1],[0,.5,1,0]);y=norm(lp(x,3800,1)+.8*lo);p=.55-1.25*u
    put('fx',np.stack([y*np.cos((p+1)*np.pi/4),y*np.sin((p+1)*np.pi/4)],1)*1.2,t,g,verb=-14);put('fx',wh(.34,500,1900,.6,.3,.7,RL),t+d*.45,-15,verb=-13);put('fx',thud(104),t+d*.86,-14,0,verb=-13)
put('fx',wh(.30,700,2800,.7,.3,.7,LR),40.30,-14,verb=-14);put('fx',snap(),40.52,-9,-.1,verb=-14);put('fx',thud(98),40.52,-9,-.1,verb=-13)
# circle, the agent's shimmer runs over the Card, the new version clicks into place
B0=40.5
for a,(r0,r1),(w0,f0,f1),n,l in ((0,(.10,.38),(.42,.48,.76),622.25,.15),(32/30,(1.20,1.46),(1.50,1.56,1.84),698.46,-.05),(64/30,(2.26,2.52),(2.54,2.60,2.88),783.99,.05)):
    if a:put('fx',snap(),B0+a,-10,-.1,verb=-14);put('fx',thud(98),B0+a,-10,-.1,verb=-13)
    pen(r1-r0,-13,B0+r0,l);put('fx',click(),B0+w0,-15,.2);spark(B0+w0,f1-w0+.06,6);put('fx',sweep(f1-f0+.05,lambda u:520*(6)**u,.7,lambda v:v**2*np.clip((1-v)*18,0,1),LR,.5),B0+f0,-16,verb=-13);put('fx',pop(620),B0+f1-.05,-17,l,verb=-12);ding(B0+f1-.05,n*2,-22,l,-4)
put('fx',wh(.75,2600,330,.3,.6),43.42,-10,verb=-13);put('fx',lp(impact(1.4,110,44,.10,.8),3400,1),43.5,-8,verb=-10)
for i in range(9):c,r=i%3,i//3;put('fx',snap(),43.56+np.hypot(c-1,r-1)*.06+(i%2)*.035,-11,(c-1)*.7,verb=-15)
# --- 44: the agents, then the phone ---
for t,p in ((45,0),(46.5,1),(47.5,0),(48.5,1)):put('fx',wh(.42,480,3000,.6,.4,.75,LR if p else RL),t-.20,-11,verb=-15);put('fx',thud(82),t+.05,-9,.1,verb=-13)
put('fx',wh(.5,420,2600,.55,.4,.75,RL),49.30,-11,verb=-14);put('fx',thud(76),49.66,-8,.4,verb=-12);put('fx',snap(),49.66,-13,.4,verb=-13)
# --- 51: the flight, then the line writes the name ---
put('fx',wh(1.0,300,1500,.35,.8,.9),50.80,-12,verb=-11);put('fx',sweep(1.6,lambda u:380*(2.0)**np.sin(3*u),.9,bump(.4,1.5,1.5),LR,.8),51.0,-17,verb=-12)
for i,(o,d) in enumerate(((0,.42),(.44,.34),(.80,.38),(1.20,.38))):pen(d,-15,52.28+o,-.4+.25*i)
put('fx',sweep(1.2,lambda u:400*(12)**u,.7,lambda v:v**2.6*np.clip((1-v)*40,0,1),None,.7),52.72,-13,verb=-12);rv=lp(impact(1.1,120,45,.6,.6),3000,1)[::-1]*np.linspace(0,1,int(1.1*SR))[:,None]**1.5;put('fx',fade(rv,.05,.012),52.86,-13,verb=-14)
# --- 54: Draugh it ---
x=lp(impact(2.8,120,38.9,.25,1.4),5200,1);put('fx',x-.5*bp(x,170,430),54.0,-1.5,verb=-8);sub(54.0,-4,38.9,1.8)
for i in range(8):put('fx',thud(92+i*5),54.0+i*.019,-9,-.6+i*.17,verb=-14)
put('fx',sweep(.42,lambda u:2800*(.16)**u,.8,lambda v:v**3,RL,.3),54.09,-10);put('fx',lp(impact(1.0,150,60,.35,.5),4000,1),54.5,-9,.5,verb=-9);ding(54.5,932.33,-20,.5,-4)
put('fx',wh(.6,500,2200,.6,.4,.7,RL),55.5,-13,verb=-13);put('fx',thud(70),56.0,-5,-.4,verb=-9);ding(56.0,622.25,-19,-.3,-3);ding(56.0,1244.5,-25,-.3,-3)
put('fx',pop(620),56.38,-19,.1,verb=-12);put('fx',pop(420),56.67,-14,.1,verb=-12)
# --- voices ---
def vox(x,char=False):
    x=hp(x,85,3);x=x+.32*bp(x,2600,6500)-.18*bp(x,220,420);r=np.sqrt(np.mean(x[np.abs(x)>.02*np.abs(x).max()]**2));x=x/r*.115;e=np.sqrt(np.maximum(lp(x**2,18),1e-9));g=np.where(e>.09,(.09/e)**.55,1);x=x*g;return np.tanh(x*1.35)/1.35
SPANS=[]
def onset(x,at,lo=-.04,hi=.26):
    # where the ear hears the word land: steepest rise of voiced energy near its start
    e=np.sqrt(np.maximum(lp(bp(x,250,3000)**2,22),0));e=np.maximum(e/e.max(),1e-3)**.6;d=np.gradient(e);i,j=max(0,int((at+lo)*SR)),int((at+hi)*SR);return (i+int(np.argmax(d[i:j])))/SR
def say(l,f,a,b,at,beat,g=0,lo=-.04,hi=.26,verb=-21,shift=0,pan=0):
    x=load('vo/'+f+'.mp3',a-.045,b-a+.15,1)
    if shift:
        r=2**(shift/12);sf.write('/dev/shm/s.wav',x,SR);x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i','/dev/shm/s.wav','-af',f'asetrate={int(SR*r)},aresample={SR},atempo={1/r}','-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout,np.float32).astype(float)
    o=onset(x,at+.045,lo,hi);t=max(.05,beat-o+.045);y=fade(vox(x),.012,.06);put('vo',y,t-.045,g,pan);i=int((t-.045)*SR);bus['voverb'][i:i+len(y)]+=y[:,None]*db(g+verb);SPANS.append((t,t+b-a));print(f'{t:6.2f}-{t+b-a:6.2f}  {l}  [{f}, beat {beat}]')
import os
for c in json.load(open('cues11.json')):say(**c)
# --- rooms, ducking, sum ---
def ir(d,q,lo,hi,seed):r=np.random.default_rng(seed);t=T(d);h=r.standard_normal((len(t),2))*np.exp(-t/q)[:,None];h=bp(h,lo,hi,1);h[:int(.012*SR)]*=.2;return h/np.sqrt((h**2).sum(0))
conv=lambda x,h:np.stack([S.fftconvolve(x[:,c],h[:,c])[:len(x)] for c in (0,1)],1)
wet=conv(bus['verb'],ir(2.6,.62,250,7500,1))*1.0;vwet=conv(bus['voverb'],ir(1.1,.22,350,6500,2))
v=bus['vo'].sum(1);env=np.sqrt(np.maximum(lp(v**2,6),0));k=np.clip(env/.045,0,1);k=S.lfilter([1-np.exp(-1/(.16*SR))],[1,-np.exp(-1/(.16*SR))],np.maximum(k,0));k=np.clip(k*1.25,0,1)
m=bus['music'];mid=bp(m,1800,5200,1);late=np.interp(np.arange(len(m))/SR,[34.9,35.4],[0,.8]);duck=10**(-((5.2+1.8*late)*k)/20);mu=(m-mid*((.45+.2*late)*k)[:,None])*duck[:,None]
fx=(bus['fx']+wet)*10**(-((2.6+2.6*late)*k)/20)[:,None]
# ride every line: open a pocket in the speech band until the voice clears the bed by 9 dB
mu=mu-.28*hp(mu,3600,1)*late[:,None]
rms=lambda x:np.sqrt(np.mean(x**2)+1e-12);W=np.zeros(len(m));VG=np.zeros(len(m));tt=np.arange(len(m))/SR
Vb=bp(bus['vo'].mean(1),300,4000)*db(2.2);Bb=bp(mu.mean(1),300,4000)*db(-3.6)+bp(fx.mean(1),300,4000)*db(-3)
for a,b in SPANS:
    i,j=int(a*SR),int(b*SR);need=max(0,9-20*np.log10(rms(Vb[i:j])/rms(Bb[i:j])));up=min(2.2,need*.3);e=np.clip(np.minimum((tt-a+.12)/.11,(b+.22-tt)/.2),0,1);e=e*e*(3-2*e);W=np.maximum(W,e*(need-up)*1.25);VG=np.maximum(VG,e*up)
pocket=lambda x:x-bp(x,260,4600,1)*(1-10**(-W/20))[:,None]
mu=pocket(mu)*10**(-W*.18/20)[:,None];fx=pocket(fx);bus['vo']*=10**(VG/20)[:,None]
# music sits lower while the joke is told, and gives way to the impact
tt=np.arange(len(m))/SR
g=np.interp(tt,[0,7.47,7.5,13.95,14.0,53.3,53.86,53.96,53.995,54.0],[1,1,.0,.0,1,1,.8,.10,.10,1.1]);gap=np.interp(tt,[0,31.585,31.655,31.744,31.75],[1,1,.02,.02,1])[:,None] # everything holds its breath before the mountains land
mix=mu*g[:,None]*db(-3.6)*gap+fx*db(-3)*gap+bus['vo']*db(2.2)+vwet*gap
mix=mix[:N];mix=hp(mix,24);n=int(.5*SR);mix[-n:]*=np.linspace(1,0,n)[:,None]
def limit(x,c):
    p=np.abs(x).max(1);w=int(.004*SR);from scipy.ndimage import maximum_filter1d,uniform_filter1d;p=maximum_filter1d(p,2*w+1);g=np.minimum(1,c/np.maximum(p,1e-9));return x*uniform_filter1d(g,w)[:,None]
mix=np.tanh(mix*1.05)/1.05;OUT='master11.wav'
sf.write('premaster11.wav',mix,SR,subtype='FLOAT')
def lufs(f):
    r=subprocess.run(['ffmpeg','-hide_banner','-i',f,'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr;s=r[r.rindex('Summary'):];import re;return float(re.search(r'I:\s+(-?[\d.]+)',s).group(1)),float(re.search(r'Peak:\s+(-?[\d.]+)',s).group(1)),float(re.search(r'LRA:\s+([\d.]+)',s).group(1))
y=mix
for _ in range(4):
    sf.write(OUT,y,SR,subtype='PCM_24');i,p,r=lufs(OUT);print('LUFS',i,'TP',p,'LRA',r)
    if abs(i+14)<.25 and p<-1.2:break
    y=limit(y*db(-14-i),db(-1.7))
for n,b in (('stem_vo',bus['vo'][:N]),('stem_fx',fx[:N]),('stem_music',mu[:N])):sf.write(n+'.wav',b,SR)
