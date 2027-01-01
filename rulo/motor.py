"""Motor de dibujo de Rulo y Yema: personajes, fondos y subtitulos. Lee t.json y voz.wav de la carpeta actual."""
import skia,json,math,sys,subprocess,os,numpy as np,soundfile as sf
W,H,FPS=1080,1920,30
T=json.load(open('t.json'));L=T['L'];DUR=T['dur']
_v,_sr=sf.read('voz.wav');_n=int(_sr/FPS)
ENV=np.array([np.sqrt(np.mean(_v[i*_n:(i+1)*_n]**2)+1e-9) for i in range(int(DUR*FPS)+1)]);ENV=np.clip(ENV/.22,0,1)
FD='/usr/share/fonts/truetype/google-fonts/ofl/'
import glob
TA=skia.Typeface.MakeFromFile(glob.glob(FD+'anton/*.ttf')[0]);TC=skia.Typeface.MakeFromFile('/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf')
INK='#1B1430'
def col(h,a=1):
    h=h.lstrip('#');return skia.Color(int(h[:2],16),int(h[2:4],16),int(h[4:6],16),int(255*max(0,min(1,a))))
def fill(h,a=1):return skia.Paint(AntiAlias=True,Color=col(h,a))
def line(h,w,a=1):return skia.Paint(AntiAlias=True,Color=col(h,a),Style=skia.Paint.kStroke_Style,StrokeWidth=w,StrokeCap=skia.Paint.kRound_Cap,StrokeJoin=skia.Paint.kRound_Join)
def cl(x,a=0,b=1):return max(a,min(b,x))
def ease(x):x=cl(x);return 1-(1-x)**3
def pop(x):
    x=cl(x);return 0 if x<=0 else 1+2.2*(x-1)**3+1.2*(x-1)**2
def P(d):
    return skia.Path.Make(d) if hasattr(skia.Path,'Make') else skia.ParseSVGString(d)
_pc={}
import re
def path(d):
    if d in _pc:return _pc[d]
    p=skia.Path();k=re.findall(r'[MLCQAZ]|-?[\d.]+(?:e-?\d+)?',d);i=0;m=''
    while i<len(k):
        if k[i].isalpha():m=k[i];i+=1
        if m=='Z':p.close();continue
        n={'M':2,'L':2,'C':6,'Q':4,'A':7}[m];v=[float(z) for z in k[i:i+n]];i+=n
        if m=='M':p.moveTo(*v)
        elif m=='L':p.lineTo(*v)
        elif m=='C':p.cubicTo(*v)
        elif m=='Q':p.quadTo(*v)
        else:p.arcTo(v[0],v[1],v[2],skia.Path.kLarge_ArcSize if v[3] else skia.Path.kSmall_ArcSize,skia.PathDirection.kCW if v[4] else skia.PathDirection.kCCW,v[5],v[6])
    if len(_pc)<4000:_pc[d]=p
    return p
def shape(c,d,f,o=9,oc=INK):
    p=path(d)
    if f:c.drawPath(p,fill(f))
    if o:c.drawPath(p,line(oc,o))
def ell(c,x,y,rx,ry,f,o=9,oc=INK):
    r=skia.Rect.MakeLTRB(x-rx,y-ry,x+rx,y+ry)
    if f:c.drawOval(r,fill(f))
    if o:c.drawOval(r,line(oc,o))
def rr(c,x,y,w,h,r,f,o=9,oc=INK,a=1):
    q=skia.Rect.MakeXYWH(x,y,w,h)
    if f:c.drawRoundRect(q,r,r,fill(f,a))
    if o:c.drawRoundRect(q,r,r,line(oc,o))
def tw(s,sz,tf=TA):return skia.Font(tf,sz).measureText(s)
def text(c,s,x,y,sz,f='#FFFFFF',o=0,tf=TA,al='c',oc=INK):
    F=skia.Font(tf,sz);F.setEdging(skia.Font.Edging.kAntiAlias);w=F.measureText(s)
    x-= w/2 if al=='c' else (w if al=='r' else 0)
    b=skia.TextBlob.MakeFromString(s,F)
    if o:c.drawTextBlob(b,x,y,line(oc,o))
    c.drawTextBlob(b,x,y,fill(f))
class at:
    def __init__(s,c,x=0,y=0,k=1,r=0,ky=None):s.a=(c,x,y,k,r,ky)
    def __enter__(s):
        c,x,y,k,r,ky=s.a;c.save();c.translate(x,y);c.rotate(r);c.scale(k,k if ky is None else ky)
    def __exit__(s,*_):s.a[0].restore()
def blink(t,o=0):return ((t+o)%3.1)<.12
def eyes(c,xs,y,r,t,look=(0,0),mood='',o=0):
    for i,x in enumerate(xs):
        if blink(t,o) and mood!='susto':c.drawLine(x-r*.8,y,x+r*.8,y,line(INK,8));continue
        ell(c,x,y,r,r*1.12,'#FFFFFF',6)
        pr=r*(.32 if mood=='susto' else .55)
        ell(c,x+look[0]*r*.35,y+look[1]*r*.35,pr,pr,INK,0);ell(c,x+look[0]*r*.35-pr*.3,y+look[1]*r*.35-pr*.4,pr*.3,pr*.3,'#FFFFFF',0)
        if mood=='picaro':
            s=1 if i==0 else -1
            c.drawLine(x-r*1.1,y-r*(1.25-.35*s)-4+ (0),x+r*1.1,y-r*(1.25+.35*s)+r*.7*(1 if s>0 else 1),line(INK,10)) if False else c.drawLine(x-r,y-r*(1.5 if s>0 else .95),x+r,y-r*(.95 if s>0 else 1.5),line(INK,11))
def mouth(c,x,y,w,op,sad=False):
    if op<.12:
        k=-1 if sad else 1
        shape(c,f'M{x-w} {y} Q{x} {y+w*.75*k} {x+w} {y}',None,8)
    else:
        h=w*(.35+1.1*op);ell(c,x,y+h*.35,w*.8,h*.62,'#7A1F3D',7);ell(c,x,y+h*.62,w*.42,h*.22,'#FF7A9A',0)
# ---- Rulo el mapache: pies en (0,0), alto ~470
def rulo(c,x,y,k,t,talk=0,mood='',hat='',arms=(20,20),walk=0,look=(0,0),flip=1,hold=None):
    b=math.sin(t*5)*4+talk*-8
    with at(c,x,y,k):
        c.scale(flip,1)
        ell(c,0,4,130,22,'#000000',0) if False else c.drawOval(skia.Rect.MakeLTRB(-140,-14,140,22),fill('#000000',.22))
        # cola
        with at(c,-70,-90,1,math.sin(t*4)*8):
            d='M0 0 C-90 30 -190 -10 -185 -110 C-182 -175 -110 -180 -100 -120 C-95 -75 -50 -60 10 -50 Z'
            shape(c,d,'#8D93B8',9)
            c.save();c.clipPath(path(d),True)
            for q in((-205,-75,-90,-85),(-190,-10,-85,-55),(-95,30,-70,-60)):c.drawLine(*q,line('#3B3560',26))
            c.restore();shape(c,d,None,9)
        for s in(-1,1):
            lx=s*45;ly=-14-max(0,math.sin(t*14+(0 if s>0 else math.pi)))*26*walk
            c.drawLine(lx,-70,lx,ly,line(INK,44));c.drawLine(lx,-70,lx,ly,line('#6D7299',27));ell(c,lx+10,ly,36,18,'#3B3560',8)
        # brazo trasero
        def arm(s,ang):
            with at(c,s*70,-175+b,1,-s*ang):
                c.drawLine(0,0,s*28,82,line(INK,46));c.drawLine(0,0,s*28,82,line('#8D93B8',28));ell(c,s*30,88,25,25,'#3B3560',8)
        arm(-1,arms[0])
        shape(c,f'M-88 -60 C-100 -150 -70 {-215+b} 0 {-215+b} C70 {-215+b} 100 -150 88 -60 C80 -25 -80 -25 -88 -60 Z','#FF8A3D',9)
        rr(c,-34,-118,68,48,14,'#FFB37A',6)
        if hold:hold(c,b)
        arm(1,arms[1])
        with at(c,0,-300+b,1,math.sin(t*2.3)*3):
            for s in(-1,1):
                shape(c,f'M{s*60} -70 C{s*70} -150 {s*130} -165 {s*140} -120 C{s*146} -90 {s*130} -55 {s*110} -30 Z','#8D93B8',9);ell(c,s*108,-100,19,24,'#FFC2D1',0)
            shape(c,'M-140 10 C-150 -75 -75 -112 0 -112 C75 -112 150 -75 140 10 C135 75 60 102 0 102 C-60 102 -135 75 -140 10 Z','#A9AED0',9)
            c.save();c.clipPath(path('M-140 10 C-150 -75 -75 -112 0 -112 C75 -112 150 -75 140 10 C135 75 60 102 0 102 C-60 102 -135 75 -140 10 Z'),True)
            shape(c,'M-160 -10 C-110 -62 -40 -50 0 -8 C40 -50 110 -62 160 -10 C150 55 70 62 0 22 C-70 62 -150 55 -160 -10 Z','#3B3560',0)
            shape(c,'M-22 -120 L22 -120 L9 -30 L-9 -30 Z','#6D7299',0)
            ell(c,0,64,62,46,'#F1F0FA',0);c.restore()
            shape(c,'M-140 10 C-150 -75 -75 -112 0 -112 C75 -112 150 -75 140 10 C135 75 60 102 0 102 C-60 102 -135 75 -140 10 Z',None,9)
            eyes(c,(-58,58),-4,31,t,look,mood)
            ell(c,0,36,19,13,INK,0);ell(c,-5,32,6,4,'#FFFFFF',0)
            mouth(c,0,60,27,talk)
            if hat=='pirata':
                shape(c,'M-150 -72 C-120 -190 -50 -205 0 -185 C50 -205 120 -190 150 -72 C80 -108 -80 -108 -150 -72 Z','#D7263D',9)
                shape(c,'M0 -165 L10 -143 L34 -141 L16 -125 L22 -102 L0 -115 L-22 -102 L-16 -125 L-34 -141 L-10 -143 Z','#FFD23F',5)
            if hat=='corona':corona(c,0,-100,1)
            if hat=='lentes':
                for q in(-1,1):rr(c,q*62-52,-46,104,78,24,'#12101F',9)
                c.drawLine(-14,-18,14,-18,line(INK,14));c.drawLine(-92,-24,-66,8,line('#FFFFFF',8,.5));c.drawLine(32,-24,58,8,line('#FFFFFF',8,.5))
            if hat=='detective':
                shape(c,'M-112 -78 C-104 -190 104 -190 112 -78 Z','#8A5A34',9);shape(c,'M-168 -66 C-120 -104 120 -104 168 -66 C110 -44 -110 -44 -168 -66 Z','#6E4526',9);c.drawLine(-104,-98,104,-98,line('#3B2412',16))
            if hat=='gorro':
                shape(c,'M-105 -80 C-100 -170 100 -170 105 -80 Z','#2FA36B',9);rr(c,-120,-98,240,40,18,'#F1F0FA',9);ell(c,0,-160,24,24,'#F1F0FA',8)
def corona(c,x,y,k):
    with at(c,x,y,k):
        shape(c,'M-75 0 L-88 -85 L-42 -42 L0 -105 L42 -42 L88 -85 L75 0 Z','#FFD23F',9)
        for q,z in((-88,-88),(0,-108),(88,-88)):ell(c,q,z,12,12,'#FF5D8F',6)
# ---- Yema el huevo: base en (0,0), alto ~200
def yema(c,x,y,k,t,talk=0,mood='',legs=True,look=(0,0),shell='#FFF4DC',spot='#FF9F5A',rot=0,o=0,arms=True,sq=1):
    with at(c,x,y,k*(2-sq),rot,k*sq):
        if legs:
            for s in(-1,1):
                c.drawLine(s*28,-34,s*30,-6,line(INK,16));ell(c,s*36,-6,20,9,'#FF9F1C',6)
        w=math.sin(t*9+o)*12
        if arms:
            up=-55 if mood=='susto' else 25
            for s in(-1,1):c.drawLine(s*68,-85,s*(108),-85+up+w*s*.6,line(INK,14))
        d='M0 -205 C58 -205 88 -125 84 -82 C80 -38 42 -22 0 -22 C-42 -22 -80 -38 -84 -82 C-88 -125 -58 -205 0 -205 Z'
        c.drawPath(path(d),fill(shell));c.save();c.clipPath(path(d),True)
        for q,z,r in((-62,-150,24),(66,-52,26),(20,-196,15),(-40,-34,15)):ell(c,q,z,r,r*.85,spot,0)
        c.restore();shape(c,d,None,8)
        eyes(c,(-27,27),-108,19,t,look,mood,o)
        for s in(-1,1):ell(c,s*52,-80,11,7,'#FF9AA8',0)
        mouth(c,0,-76,15,talk,mood=='susto')
def rays(c,cx,cy,t,a,b,n=14):
    c.drawColor(col(a))
    for i in range(n):
        q=t*.12+i*2*math.pi/n;p=skia.PathBuilder() if hasattr(skia,'PathBuilder') else skia.Path()
        p.moveTo(cx,cy);p.lineTo(cx+2400*math.cos(q),cy+2400*math.sin(q));p.lineTo(cx+2400*math.cos(q+math.pi/n),cy+2400*math.sin(q+math.pi/n));p.close()
        c.drawPath(p.detach() if hasattr(p,'detach') else p,fill(b))
def badge(c,t0,num,name,bg):
    k=pop(t0/.35)
    if k<=0:return
    with at(c,540,370,k,-3):
        w=max(560,tw(name,118)+90)
        rr(c,-w/2,-62,w,166,34,bg,11);text(c,name,0,66,118,'#FFFFFF',18)
        with at(c,0,-122,1,3):
            ell(c,0,0,74,74,'#FFD23F',11);text(c,num,0,38,100,INK)
def cloud(c,x,y,k,a=1):
    with at(c,x,y,k):
        for q,z,r in((-70,0,48),(0,-26,66),(72,0,50)):ell(c,q,z,r,r,'#FFFFFF',0)
        rr(c,-110,-4,226,52,26,'#FFFFFF',0)
def tri(c,x,y,w,h,f,o=9):shape(c,f'M{x-w} {y} L{x} {y-h} L{x+w} {y} Z',f,o)
CUES=json.load(open('t.json'))
def cue(s,i):
    q=[o for o in L if o['s']==s];return q[i]['a']
def talk(t,w):
    for o in L:
        if o['a']<=t<o['b'] and o['w']==w:return float(ENV[min(len(ENV)-1,int(t*FPS))])
    return 0
NS=max(o['s'] for o in L)
B={s:min(o['a'] for o in L if o['s']==s)-.13 for s in range(1,NS+1)};B[1]=0;B[NS+1]=DUR
def rnd(i,k=1):return (math.sin(i*127.1*k+k*311.7)*43758.5453)%1
SC={}
def pet(c,x,y,k,f,kind,t,o):
    j=abs(math.sin(t*5+o))*40
    with at(c,x,y-j,k):
        if kind=='o':
            for s in(-1,1):shape(c,f'M{s*30} -150 C{s*20} -260 {s*75} -270 {s*72} -140 Z',f,8)
        elif kind=='g':
            for s in(-1,1):shape(c,f'M{s*22} -160 L{s*68} -225 L{s*88} -125 Z',f,8)
        else:
            shape(c,'M-14 -165 L0 -255 L14 -165 Z','#FFD23F',8)
            for s in(-1,1):shape(c,f'M{s*85} -100 C{s*150} -180 {s*180} -120 {s*160} -60 C{s*140} -50 {s*110} -60 {s*85} -60 Z','#FFFFFF',8)
        shape(c,'M-98 -75 C-98 -190 98 -190 98 -75 C98 -10 -98 -10 -98 -75 Z',f,9)
        ell(c,0,-52,48,32,'#FFFFFF',0);eyes(c,(-36,36),-100,20,t,(0,-.2),'',o);ell(c,0,-76,10,7,INK,0);mouth(c,0,-64,13,.05)
        for s in(-1,1):ell(c,s*50,-20,26,15,f,7)
def corazon(c,x,y,k,f='#FF3D6E'):
    with at(c,x,y,k):shape(c,'M0 40 C-70 -10 -50 -60 -18 -50 C-5 -46 0 -34 0 -28 C0 -34 5 -46 18 -50 C50 -60 70 -10 0 40 Z',f,8)
def fruta(c,x,y,k,t,f,i):
    with at(c,x,y,k,math.sin(t*3+i)*10):
        g=skia.Paint(AntiAlias=True,Color=col('#FFFFFF',.5),MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,26));c.drawCircle(0,0,95,g)
        ell(c,0,0,76,72,f,9)
        c.save();c.clipPath(path('M-76 0 A76 72 0 1 0 76 0 A76 72 0 1 0 -76 0 Z'),True)
        if i==0:shape(c,'M12 -50 L-30 8 L-4 8 L-14 52 L32 -10 L6 -10 Z','#FFF3A0',6)
        elif i==1:shape(c,'M0 -44 C44 -10 40 46 0 46 C-40 46 -40 0 -14 -8 C-12 -22 -2 -30 0 -44 Z','#FFE14D',6)
        else:
            for a in range(3):
                with at(c,0,0,1,a*60):c.drawLine(-42,0,42,0,line('#FFFFFF',12))
        c.restore();c.drawLine(0,-72,8,-100,line(INK,13));shape(c,'M8 -96 C40 -130 74 -112 78 -92 C50 -78 24 -80 8 -96 Z','#4CC26A',7)
def ola(c,y,f,t,sp,amp,al=1):
    d=f'M-60 {y} ';p=[]
    pb=skia.PathBuilder() if hasattr(skia,'PathBuilder') else skia.Path()
    pb.moveTo(-60,2000)
    for x in range(-60,1160,20):pb.lineTo(x,y+math.sin(x*.011+t*sp)*amp)
    pb.lineTo(1160,2000);pb.close();p=pb.detach() if hasattr(pb,'detach') else pb
    c.drawPath(p,fill(f));c.drawPath(p,line(INK,9))
def casa(c,x,y,w,h,f,rf,t,i):
    rr(c,x-w/2,y-h,w,h,10,f,10)
    if rf=='flat':rr(c,x-w/2-14,y-h-26,w+28,40,10,'#3B3560',9)
    else:shape(c,f'M{x-w/2-24} {y-h+8} L{x} {y-h-130} L{x+w/2+24} {y-h+8} Z',rf,10)
    n=max(1,int((h-140)//120))
    for r in range(n):
        for s in(-1,1):rr(c,x+s*w*.24-30,y-h+36+r*120,60,66,8,'#FFE58A' if rnd(i*9+r*2+s)>.3 else '#8FDCFF',7)
    rr(c,x-34,y-104,68,104,10,'#7A4426',8)
def carro(c,x,y,f,t):
    with at(c,x,y+math.sin(t*16)*2):
        shape(c,'M-95 -78 C-80 -150 70 -150 95 -78 Z','#BFEBFF',9);rr(c,-160,-84,320,70,28,f,10)
        for s in(-1,1):ell(c,s*90,-12,34,34,INK,0);ell(c,s*90,-12,14,14,'#FFFFFF',0)
# ================= subtítulos
def chunks():
    out=[]
    for o in L:
        ws=o['c'].split();g=[];cur=[]
        for w in ws:
            cur.append(w);s=' '.join(cur)
            if len(s)>=15 or w[-1] in ',:.!?' and len(s)>5:g.append(cur);cur=[]
        if cur:
            if g and len(' '.join(cur))<6:g[-1]+=cur
            else:g.append(cur)
        num={'14':8,'2026':17,'25':10,'16':9,'2025':18,'22':8,'15':5,'6':3,'40':5,'99':14,'5':4,'1':2,'4':4,'3':3,'2':2}
        wt=lambda w:num.get(w.strip('?.,:'),len(w)+1)+(2 if w[-1] in ',:.' else 0)
        tot=sum(wt(w) for w in ws);x=0
        for k in g:
            a=o['a']+(o['b']-o['a'])*x/tot;W_=[]
            for w in k:W_.append((w,o['a']+(o['b']-o['a'])*x/tot));x+=wt(w)
            out.append((a,o['a']+(o['b']-o['a'])*x/tot,W_,o['w']))
    return out
CH=chunks()
def caps(c,t):
    for i,(a,b,ws,who) in enumerate(CH):
        nx=CH[i+1][0] if i+1<len(CH) else 99
        if a<=t<min(b+.25,nx):
            sz=84;ww=[w.upper() for w,_ in ws];F=skia.Font(TA,sz)
            lines=[];cur=[]
            for j,w in enumerate(ww):
                if cur and tw(' '.join([ww[q] for q in cur]+[w]),sz)>820:lines.append(cur);cur=[]
                cur.append(j)
            lines.append(cur)
            k=.86+.14*pop((t-a)/.14)
            with at(c,520,1420,k):
                for r,l in enumerate(lines):
                    s=' '.join(ww[q] for q in l);x=-tw(s,sz)/2;y=30+r*106
                    text(c,s,0,y,sz,'#FFFFFF',26)
                    for q in l:
                        on=ws[q][1]<=t
                        text(c,ww[q],x,y,sz,('#FFD23F' if who=='R' else '#7DF0FF') if on else '#FFFFFF',0,al='l');x+=tw(ww[q]+' ',sz)
def frame(c,t):
    s=max(k for k in range(1,NS+1) if B[k]<=t+1e-6);u=t-B[s]
    c.save()
    if s>1 and u<.2:
        z=1+.16*(1-ease(u/.2));c.translate(540,960);c.scale(z,z);c.translate(-540,-960)
    SC[s](c,t,u);c.restore()
    if s>1 and u<.13:c.drawColor(col('#FFFFFF',.55*(1-u/.13)))
    caps(c,t)
    c.drawRect(skia.Rect.MakeXYWH(0,0,W*t/DUR,12),fill('#FFD23F'))
def surf():return skia.Surface(np.zeros((H,W,4),np.uint8)) if False else skia.Surface(W,H)
