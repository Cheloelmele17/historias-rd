"""Genera voz.wav y t.json a partir de guion.py"""
import os,sys;sys.path.insert(0,os.getcwd())
import numpy as np,soundfile as sf,json,subprocess
D=os.path.expanduser('~/.rulo-voz/vits-piper-es_MX-claude-high/')
from piper import PiperVoice,SynthesisConfig
V=PiperVoice.load(D+'es_MX-claude-high.onnx')
SR=44100
from guion import L
t=.15;out=[];parts=[np.zeros(int(.15*SR))]
for i,(s,w,h,c,p) in enumerate(L):
    cs=list(V.synthesize(h,SynthesisConfig(length_scale={'R':.9,'H':1.0,'B':1.15}[w],noise_w_scale=.1 if w=='B' else .8)))
    sf.write('a.wav',np.concatenate([c_.audio_float_array for c_ in cs]),cs[0].sample_rate)
    f=f'aresample={SR},'+('asetrate=%d,aresample=%d,atempo=0.99'%(SR*1.04,SR) if w=='R' else 'asetrate=%d,aresample=%d,atempo=0.84'%(SR*1.32,SR))
    if w=='B':f=f'aresample={SR},asetrate={int(SR*.86)},aresample={SR},atempo=1.12,tremolo=f=55:d=0.7,acrusher=bits=7:mix=0.35'
    f+=',silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse'
    subprocess.run(['ffmpeg','-v','error','-y','-i','a.wav','-af',f,'-ac','1','-ar',str(SR),'b.wav'],check=True)
    x,_=sf.read('b.wav');x=x/np.abs(x).max()*.85
    d=len(x)/SR;out.append(dict(s=s,w=w,c=c,a=t,b=t+d));parts+=[x,np.zeros(int(p*SR))];t+=d+p
v=np.concatenate(parts);sf.write('voz.wav',v,SR)
json.dump(dict(L=out,dur=len(v)/SR),open('t.json','w'),ensure_ascii=False)
for o in out:print(o['s'],round(o['a'],2),round(o['b'],2),o['c'])
print(len(v)/SR)
