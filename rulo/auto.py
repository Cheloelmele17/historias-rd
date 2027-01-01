"""Convierte guion.json (lo escribe robot.py) en escenas. Una toma por frase. Uso: auto.py f|r|mini ..."""
import sys,json
if sys.argv[1]=='mini' and not __import__('os').path.exists('t.json'):sys.exit('falta t.json')
from iconos import *
G=json.load(open('guion.json',encoding='utf-8'));TT=G['tomas'];N0=G['n']
PAL=[('#14133A','#232260'),('#1A1145','#2A1D68'),('#123C35','#18524A'),('#3A0F22','#55182F'),('#10304A','#174463'),('#3B2410','#553518')]
RAY=[('#5B2EE5','#6B40F2'),('#E5254F','#F03A62'),('#FF8A1F','#FF9A38'),('#1E3FAE','#2A4EC4'),('#1F8A5B','#279C69'),('#B5249A','#C733AC')]
CAR=[(ROSA,'#FFFFFF'),(AMA,INK),('#7B3FF2','#FFFFFF'),(VERDE,INK),('#FF8A2A','#FFFFFF'),(CIAN,INK)]
def fit(s,mx,w):
    a=mx
    while a>40 and tw(s,a)>w:a-=4
    return a
def cart(s,y,u,i,mx=170,r=None):
    if s:
        f,tc=CAR[(i*5+N0)%6];tag(c_,s,y,u,f,fit(s,mx,780),tc,r if r is not None else (-3 if i%2 else 3))
def fondo(c,i,t,ray=None):
    k=(i*7+N0*3)%6
    if ray if ray is not None else i%3==0:rays(c,540,900,t,*RAY[k])
    else:grid(c,t,*PAL[k])
HAT=['','lentes','','detective','','gorro','','pirata']
def s_cartel(c,t,u,e,i,R):
    v=(i+N0)%4;ic=e['icono'];fondo(c,i,t);cart(e['cartel'],400,u-.15,i)
    z=pop((u-.25)/.3);hat=HAT[(i*3+N0)%8];hat='' if hat=='pirata' and N0%3 else hat
    if v==0:rulo(c,310,1310,1.2,t,R,'',hat=hat,arms=(20,100),look=(.6,-.2));icono(c,ic,790,1010,1.35*max(z,.01),t,4*math.sin(t*3))
    elif v==1:icono(c,ic,540,820,1.9*max(z,.01),t,3*math.sin(t*2.5));rulo(c,200,1340,.72,t,R,'susto',arms=(115,115),look=(.6,-.6));yema(c,900,1340,1.05,t,0,'',look=(-.6,-.6))
    elif v==2:
        for j in range(7):
            y=(t*(230+rnd(j)*200)+rnd(j,2)*1700)%2000-150;c.save();icono(c,ic,rnd(j,3)*1080,y,.42,t,t*70*(1 if j%2 else -1));c.restore()
        rulo(c,540,1310,1.55,t,R,'picaro' if i%2 else '',hat=hat,arms=(95,30),look=(0,0))
        cart(e['cartel'],400,u-.15,i)
    else:icono(c,ic,290,1010,1.35*max(z,.01),t,-4*math.sin(t*3));rulo(c,770,1310,1.2,t,R,'',hat=hat,arms=(100,20),look=(-.6,-.2))
def s_gancho(c,t,u,e,i,R):
    rays(c,540,860,t,*RAY[N0%6]);b=1+.05*math.sin(t*9);icono(c,e['icono'],540,870,2.15*pop(u/.3+.5)*b,t,5*math.sin(t*4));cart(e['cartel'],400,u+.2,i,190)
    rulo(c,215,1345,.8,t,R,'susto',arms=(115,110),look=(.6,-.5));yema(c,890,1345,1.15,t,0,'susto',look=(-.6,-.6))
def nf(n):return (f'{int(n):,}' if float(n)==int(n) else f'{n:g}')
def s_numero(c,t,u,e,i,R):
    fondo(c,i,t,True);V=float(e['valor']);p=ease((u-.2)/1.3);n=V*p if V>=20 else (V if p>.2 else 0);n=round(n) if V==int(V) else round(n,1)
    s=nf(V if p>=1 else n);sz=fit(nf(V),330,860)
    with at(c,540,470,pop(u/.3)*(1+.02*math.sin(t*12)),-3):text(c,s,0,sz*.36,sz,AMA,38);w=e.get('unidad','');text(c,w,0,sz*.36+135,fit(w,112,800),'#FFFFFF',20)
    for j in range(10):
        z=pop((u-.3-j*.08)/.25)
        if z>0:icono(c,e['icono'],130+(j%5)*205,1010+(j//5)*215-12*abs(math.sin(t*6+j)),.5*z,t)
def s_comparar(c,t,u,e,i,R):
    fondo(c,i,t,False);A,B_=e['a'],e['b'];M=max(float(A['valor']),float(B_['valor']))or 1
    for x,o,f,dl in((300,A,'#8A8FB5',0),(780,B_,AMA,.45)):
        h=max(215,640*float(o['valor'])/M)*ease((u-dl)/.5)
        if h>6:
            rr(c,x-185,1290-h,370,h+30,26,f,12)
            if h>200:s=nf(float(o['valor']))+str(o.get('sufijo',''));text(c,s,x,1290-h+118,fit(s,112,330),INK);text(c,o['nombre'],x,1262,fit(o['nombre'],62,330),INK)
    cart(e['cartel'],400,u-.9,i,130)
    if float(A['valor'])!=float(B_['valor']):
        g=300 if float(A['valor'])>float(B_['valor']) else 780
        if u>1:corona(c,g,622,.9*pop((u-1)/.3))
def s_anio(c,t,u,e,i,R):
    fondo(c,i,t,False);z=pop(u/.3)
    with at(c,700,700,max(z,.01),4+2*math.sin(t*2)):rr(c,-270,-230,540,470,36,'#FFFFFF',13);rr(c,-270,-230,540,130,36,ROSA,13);text(c,e.get('cartel') or 'AÑO',0,-132,fit(e.get('cartel') or 'AÑO',84,470),'#FFFFFF');text(c,str(e['anio']),0,140,fit(str(e['anio']),236,460),INK)
    rulo(c,300,1320,1.15,t,R,'',arms=(20,125),look=(.6,-.5));icono(c,e['icono'],800,1140,.85*max(.01,pop((u-.5)/.3)),t)
def s_pasos(c,t,u,e,i,R):
    fondo(c,i,t);q=e['pasos'][:3]
    for j,s in enumerate(q):
        z=pop((u-.15-j*.75)/.25);f,tc=CAR[(j*2+N0)%6]
        if z>0:
            with at(c,560,390+j*170,z,-2):sz=fit(s,104,620);rr(c,-370,-70,740,140,30,f,11);text(c,s,30,sz*.37,sz,tc,0 if tc==INK else 14);ell(c,-370,0,54,54,'#FFFFFF',11);text(c,str(j+1),-370,30,84,INK)
    rulo(c,300,1330,.95,t,R,'',arms=(20,105),look=(.4,-.6));icono(c,e['icono'],790,1130,1.0,t)
def s_persona(c,t,u,e,i,R):
    fondo(c,i,t,False);cart(e['cartel'],390,u-.2,i);joven(c,540 if i%2 else 400,1310,1.6,t)
    icono(c,'computadora' if e['icono']=='programador' else e['icono'],850 if not i%2 else 880,900,.85*max(.01,pop((u-.5)/.3)),t,6*math.sin(t*3))
def s_dinero(c,t,u,e,i,R):
    rays(c,540,900,t,*RAY[4])
    for j in range(13):
        y=(t*(420+rnd(j)*260)+rnd(j,2)*2000)%2100-120;icono(c,'dinero',rnd(j,3)*1080,y,.34,t+j)
    cart(e['cartel'],410,u-.1,i,190);rulo(c,540,1310,1.5,t,R,'picaro',hat='lentes',arms=(115,115))
def s_misterio(c,t,u,e,i,R):
    c.drawColor(col('#0B0D24'));q=540+300*math.sin(t*1.2)
    c.drawPath(path(f'M-40 1500 L{q-190:.0f} 560 L{q+190:.0f} 560 Z'),fill(AMA,.16));ell(c,q,560,190,130,AMA,0);c.drawOval(skia.Rect.MakeLTRB(q-175,445,q+175,675),fill('#FFE9A0'))
    icono(c,e['icono'],540,600,.95,t);cart(e['cartel'],360,u-.4,i,150);rulo(c,330,1320,1.25,t,R,'picaro',hat='detective',arms=(20,110),look=(.6,-.4));icono(c,'lupa',720,1040,.8,t)
def s_victoria(c,t,u,e,i,R):
    rays(c,540,900,t,*RAY[0])
    for x,h,f,n in((540,330,AMA,'1'),(215,200,GR,'2'),(865,140,'#D9844A','3')):rr(c,x-158,1290-h,316,h+700,18,f,12);text(c,n,x,1290-h+120,110,INK)
    icono(c,e['icono'],540,800,1.15,t);corona(c,540,640,1.15*max(.01,pop((u-.5)/.3)));cart(e['cartel'],380,u-.2,i,150);yema(c,215,1092,.85,t,0,'');rulo(c,865,1152,.5,t,R,'',arms=(110,110))
    for j in range(36):
        y=(rnd(j,2)*1900+u*700)%2000
        with at(c,rnd(j,3)*1080,y,1,t*300+j*40):c.drawRect(skia.Rect.MakeXYWH(-14,-8,28,16),fill([AMA,ROSA,'#FFFFFF',CIAN,VERDE][j%5]))
def curva(c,t,u,e,i,R,up):
    fondo(c,i,t,False);cc=VERDE if up else '#FF4D5E';p=cl((u-.1)/1.6)
    with at(c,560,860,pop(u/.3+.3)):
        rr(c,-430,-290,860,560,44,'#161B40',12);[c.drawLine(-370,-170+j*120,370,-170+j*120,line('#2B3270',5)) for j in range(4)]
        pb=skia.PathBuilder();X=Y=0
        for j in range(61):
            g=j/60*p;X=-350+g*690;Y=(190-g**2.2*400 if up else -210+g**.55*400)+math.sin(g*30)*9;(pb.moveTo if j==0 else pb.lineTo)(X,Y)
        z=pb.detach();c.drawPath(z,line(INK,32));c.drawPath(z,line(cc,17));icono(c,e['icono'],X,Y-40,.42,t)
    cart(e['cartel'],400,u-.4,i,150);rulo(c,215,1345,.72,t,R,'' if up else 'susto',arms=(20,110) if up else (115,115),look=(.6,-.5));yema(c,905,1345,1.05,t,0,'' if up else 'susto',look=(-.5,-.5))
def s_subida(*a):curva(*a,True)
def s_caida(*a):curva(*a,False)
def s_pregunta(c,t,u,e,i,R):
    grid(c,t,*PAL[N0%6]);text(c,'?',810,930,520+30*math.sin(t*4),AMA,40);cart(e['cartel'],380,u-.2,i,150);rulo(c,390,1310,1.45,t,R,'',hat='lentes' if N0%2 else '',arms=(20,115),look=(.5,-.2))
def s_yema(c,t,u,e,i,Y):
    k=(i+N0)%3
    if k==0:grid(c,t,*PAL[3]);yema(c,540,1300,3.1,t,Y,'susto',look=(.1,-.1),rot=3*math.sin(t*14)*(Y>.1))
    elif k==1:rays(c,540,1000,t,*RAY[1]);yema(c,420,1310,2.5,t,Y,'',look=(.8,0));rulo(c,860,1330,.85,t,0,'',arms=(60,20),look=(-.7,0))
    else:rays(c,540,1000,t,*RAY[3]);yema(c,540,1295,2.9,t,Y,'',look=(0,-.2));icono(c,e['icono'],850,560,.62,t,8*math.sin(t*3))
TIP=dict(cartel=s_cartel,gancho=s_gancho,numero=s_numero,comparar=s_comparar,anio=s_anio,pasos=s_pasos,persona=s_persona,dinero=s_dinero,misterio=s_misterio,victoria=s_victoria,subida=s_subida,caida=s_caida,pregunta=s_pregunta)
c_=None
def hacer(i,e):
    def f(c,t,u):
        global c_;c_=c
        if e['quien']=='H':s_yema(c,t,u,e,i,talk(t,'H'))
        else:TIP.get(e['tipo'],s_cartel)(c,t,u,e,i,talk(t,'R'))
    return f
if sys.argv[1]=='mini':
    s=surf();c=s.getCanvas();t=.6;v=N0%3
    (rays(c,540,1000,t,*RAY[(N0+1)%6]) if v else grid(c,t,*PAL[N0%6]))
    f,tc=CAR[(N0*2)%6];a,b=G['mini1'],G['mini2']
    with at(c,540,390,1,-4):sz=fit(a,190,800);rr(c,-455,-125,910,255,44,f,16);text(c,a,0,sz*.37,sz,tc,0 if tc==INK else 24)
    with at(c,540,670,1,-4):sz=fit(b,200,860);text(c,b,0,sz*.33,sz,'#FFFFFF',38)
    ic=TT[0]['icono']
    if v==0:icono(c,ic,780,1200,1.75,t,8);rulo(c,330,1560,1.6,t,.6,'susto',arms=(20,100),look=(.6,-.1))
    elif v==1:icono(c,ic,540,1090,2.1,t,-5);rulo(c,250,1680,1.25,t,.6,'susto',arms=(115,115),look=(.5,-.6));yema(c,840,1680,1.7,t,.5,'susto',look=(-.5,-.6))
    else:rulo(c,420,1600,1.85,t,.6,'picaro',hat='lentes',arms=(20,110));icono(c,ic,850,1180,1.35,t,10)
    s.makeImageSnapshot().save('mini.png',skia.kPNG)
else:correr({i+1:hacer(i,e) for i,e in enumerate(TT)})
