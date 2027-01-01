"""Musica y efectos propios -> mix.wav"""
import os,sys;sys.path.insert(0,os.getcwd())
from guion import FX,SILENCIO,TEMA
import numpy as np,soundfile as sf,json
from scipy.signal import butter,lfilter
SR=44100;J=json.load(open('t.json'));L=J['L'];D=J['dur'];N=int(D*SR);rg=np.random.default_rng(4)
m=np.zeros(N+SR*3);fx=np.zeros(N+SR*3)
def put(b,x,t,g=1):
    i=int(t*SR)
    if 0<=i<N:b[i:i+len(x)]+=x[:len(b)-i]*g
def T(d):return np.arange(int(d*SR))/SR
def hz(n):return 440*2**((n-69)/12)
def pluck(n,d=.3):
    t=T(d);f=hz(n);return (np.sin(2*np.pi*f*t)+.35*np.sin(4*np.pi*f*t)*np.exp(-t*12)+.15*np.sin(8*np.pi*f*t)*np.exp(-t*30))*np.exp(-t*9)*np.minimum(1,t*400)
def bass(n,d=.24):
    t=T(d);f=hz(n);return np.tanh(2*np.sin(2*np.pi*f*t))*np.exp(-t*6)*np.minimum(1,t*300)*np.minimum(1,(d-t)*80)
def kick():t=T(.22);return np.sin(2*np.pi*(48*t+95*(1-np.exp(-t*32))/32))*np.exp(-t*15)
def nz(d,k,lo,hi):
    t=T(d);b,a=butter(2,[lo/(SR/2),hi/(SR/2)],'band');return lfilter(b,a,rg.standard_normal(len(t)))*np.exp(-t*k)
bt=60/118;ch=[(50,53,57),(50,53,57),(46,50,53),(45,49,52)] if TEMA=='menor' else [(57,60,64),(53,57,60),(60,64,67),(55,59,62)]
off=L[SILENCIO] if SILENCIO is not None else dict(a=-9,b=-9);dark=(off['a']-.25,off['b']+.35)
mel=[12,None,7,12,None,3,7,None]
for i in range(int(D/bt)*2):
    t=i*bt/2
    if dark[0]<t<dark[1]:continue
    c=ch[(i//8)%4];n=c[[0,1,2,1][i%4]]+12
    put(m,pluck(n),t,.20)
    if i%8 in(0,3,5,6):put(m,bass(c[0]-24),t,.30)
    if i%2==0:put(m,kick(),t,.55)
    if i%4==2:put(m,nz(.14,28,900,6000),t,.35)
    if i%2==1:put(m,nz(.04,90,7000,15000),t,.35)
    if (i//32)%2==1 and mel[i%8] is not None:put(m,pluck(c[0]+mel[i%8]+12,.4),t,.12)
def whoosh():
    d=.34;t=T(d);b,a=butter(2,[500/(SR/2),5000/(SR/2)],'band');return lfilter(b,a,rg.standard_normal(len(t)))*np.sin(np.pi*t/d)**2
def popx(f=500):t=T(.12);return np.sin(2*np.pi*(f*t+f*3*t*t))*np.exp(-t*28)
def ding():
    t=T(1.1);return sum(np.sin(2*np.pi*hz(n)*t)*np.exp(-t*5)*(t>k*.06) for k,n in enumerate((76,81,85,88)))*.3
q=lambda s:[o for o in L if o['s']==s]
for s in range(2,max(o['s'] for o in L)+1):
    a=q(s)[0]['a']-.13;put(fx,whoosh(),a-.15,.5);put(fx,popx(420+40*s),a+.08,.5)
for tipo,i,dt in FX:
    t0=L[i]['a']+dt
    if tipo=='ding':put(fx,ding(),t0,.5)
    elif tipo=='pop':put(fx,popx(420+70*(int(dt*10)%5)),t0,.42)
    elif tipo=='golpe':put(fx,kick(),t0,1.4);put(fx,nz(.2,22,200,2500),t0,.8)
    elif tipo=='subida':t=T(2);put(fx,np.sin(2*np.pi*(200*t+200*t*t))*np.minimum(1,t*3)*np.minimum(1,(2-t)*8),t0,.1)
    elif tipo=='caida':t=T(.6);put(fx,np.sin(2*np.pi*(420*t-300*t*t))*np.exp(-t*4),t0,.35)
v,_=sf.read('voz.wav');e=np.abs(v);k=int(.12*SR);e=np.convolve(e,np.ones(k)/k,'same');duck=1-.55*np.clip(e/.1,0,1)
mix=v*.95+m[:len(v)]*.34*duck+fx[:len(v)]*.45
f=int(.6*SR);mix[-f:]*=np.linspace(1,0,f)
sf.write('mix.wav',mix/np.abs(mix).max()*.95,SR)
