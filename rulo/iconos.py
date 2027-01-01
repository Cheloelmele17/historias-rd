"""Dibujos genericos propios (sin marcas ni personajes de nadie). Cada uno cabe en un cuadro de unos 320 px centrado en (0,0)."""
from piezas import *
B1,B2,GR,RJ,NA='#4B5BD6','#2B3270','#C3C9DC','#E5254F','#FF8A2A'
def mando(c,t):
    shape(c,'M-90 -70 L90 -70 C160 -70 185 90 150 110 C115 125 95 45 60 45 L-60 45 C-95 45 -115 125 -150 110 C-185 90 -160 -70 -90 -70 Z',B1,11)
    c.drawLine(-88,-38,-88,22,line('#FFFFFF',20));c.drawLine(-118,-8,-58,-8,line('#FFFFFF',20))
    for x,y,f in((88,-38,AMA),(118,-8,RJ),(58,-8,VERDE),(88,22,CIAN)):ell(c,x,y,14,14,f,6)
def arcade(c,t):
    shape(c,'M-100 160 L-100 -60 L-120 -160 L120 -160 L100 -60 L100 160 Z',RJ,11);rr(c,-92,-148,184,40,8,AMA,8);rr(c,-76,-92,152,110,10,'#151A3D',9)
    for i in range(5):c.drawRect(skia.Rect.MakeXYWH(-54+i*24,-64+(i%2)*22+6*math.sin(t*5),14,14),fill([VERDE,CIAN,AMA,ROSA,'#FFFFFF'][i]))
    rr(c,-96,32,192,34,6,B2,8);c.drawLine(-50,48,-50,16,line(INK,12));ell(c,-50,12,13,13,AMA,6);ell(c,20,48,11,9,CIAN,5);ell(c,56,48,11,9,VERDE,5)
def pc(c,t):
    rr(c,-150,-130,300,200,18,'#12101F',11);c.drawRect(skia.Rect.MakeXYWH(-128,-108,256,156),fill(B2))
    for i in range(4):c.drawLine(-105,-80+i*34,-105+[150,90,190,60][i]*min(1,(t*1.2+i*.2)%2),-80+i*34,line([VERDE,CIAN,AMA,'#FFFFFF'][i],10))
    c.drawLine(0,74,0,112,line(INK,30));rr(c,-80,106,160,26,10,GR,9)
def celular(c,t):
    rr(c,-85,-160,170,320,28,'#12101F',11);rr(c,-66,-128,132,244,8,CIAN,0);ell(c,0,138,10,10,'#FFFFFF',0)
    for i in range(3):
        for j in range(2):rr(c,-50+j*56,-104+i*72,44,44,10,[AMA,ROSA,VERDE,NA,'#FFFFFF',B1][i*2+j],6)
def cartucho(c,t):
    shape(c,'M-120 -130 L120 -130 L120 90 L92 90 L92 130 L-92 130 L-92 90 L-120 90 Z','#8A8FB5',11);rr(c,-84,-92,168,130,10,AMA,9);text(c,'JUEGO',0,-4,70,INK)
    for i in range(5):c.drawLine(-64+i*32,104,-64+i*32,124,line(AMA,12))
def moneda(c,t):
    k=abs(math.cos(t*2.6));k=max(k,.12)
    c.save();c.scale(k,1);ell(c,0,0,140,140,AMA,12);ell(c,0,0,108,108,None,8,'#D99A00');text(c,'$',0,62,170,'#B57A00');c.restore()
def bicho(c,t):
    for s in(-1,1):
        for i in range(3):c.drawLine(s*60,-30+i*50,s*(138+6*math.sin(t*12+i)),-62+i*62,line(INK,15))
        c.drawLine(s*26,-120,s*58,-164,line(INK,12))
    ell(c,0,30,92,114,VERDE,11);c.drawLine(0,-70,0,140,line(INK,9));ell(c,0,-94,58,46,'#1F9D55',10)
    for s in(-1,1):ell(c,s*22,-98,13,15,'#FFFFFF',5);ell(c,s*42,20,18,18,'#1F9D55',0);ell(c,s*38,80,15,15,'#1F9D55',0)
def arma(c,t):c.save();c.scale(.85,.85);espada(c,0,0,1,t);c.restore()
def bloque(c,t):
    for x,y,f,g,h in((0,60,NA,'#D96A12','#FFB070'),(-82,-52,CIAN,'#1B9FC4','#9BE9FF'),(82,-52,ROSA,'#C2224F','#FF8FB3')):
        y+=8*math.sin(t*4+x)
        shape(c,f'M{x} {y-76} L{x+78} {y-38} L{x} {y} L{x-78} {y-38} Z',h,9);shape(c,f'M{x-78} {y-38} L{x} {y} L{x} {y+82} L{x-78} {y+44} Z',f,9);shape(c,f'M{x+78} {y-38} L{x} {y} L{x} {y+82} L{x+78} {y+44} Z',g,9)
def cohete(c,t):
    f=30*abs(math.sin(t*16));shape(c,f'M-36 92 L0 {150+f} L36 92 Z',AMA,9)
    for s in(-1,1):shape(c,f'M{s*50} 20 L{s*108} 106 L{s*44} 88 Z',RJ,10)
    shape(c,'M0 -168 C66 -110 66 20 48 96 L-48 96 C-66 20 -66 -110 0 -168 Z','#FFFFFF',11);ell(c,0,-40,28,28,CIAN,10)
def reloj(c,t):
    ell(c,0,0,145,145,'#FFFFFF',13)
    for i in range(12):q=i*math.pi/6;c.drawLine(114*math.cos(q),114*math.sin(q),128*math.cos(q),128*math.sin(q),line(INK,9))
    c.drawLine(0,0,100*math.sin(t*6),-100*math.cos(t*6),line(RJ,12));c.drawLine(0,0,62*math.sin(t*.6),-62*math.cos(t*.6),line(INK,17))
def caja(c,t):
    shape(c,'M-140 -40 L140 -40 L120 140 L-120 140 Z','#C98A4B',11);o=18*math.sin(t*3)
    shape(c,f'M-140 -40 L-20 -40 L-70 {-120-o} L-186 {-96-o} Z','#DFA566',10);shape(c,f'M140 -40 L20 -40 L70 {-120-o} L186 {-96-o} Z','#DFA566',10);rr(c,-26,-40,52,180,4,'#F2D1A0',7)
def estrella(c,t):
    with at(c,0,0,1,8*math.sin(t*3)):shape(c,'M0 -155 L44 -50 L156 -44 L68 26 L100 136 L0 74 L-100 136 L-68 26 L-156 -44 L-44 -50 Z',AMA,12)
def amor(c,t):c.save();k=2.6+.16*math.sin(t*9);c.scale(k,k);corazon(c,0,5,1);c.restore()
def calavera(c,t):
    shape(c,'M-122 -20 C-122 -176 122 -176 122 -20 C122 30 92 52 70 62 L70 126 L-70 126 L-70 62 C-92 52 -122 30 -122 -20 Z','#F1F0FA',12)
    for s in(-1,1):ell(c,s*48,-22,32,36,INK,0)
    shape(c,'M0 18 L16 48 L-16 48 Z',INK,0)
    for x in(-32,0,32):c.drawLine(x,84,x,124,line(INK,9))
def idea(c,t):
    for i in range(8):
        q=i*math.pi/4-.4;r=150+8*math.sin(t*8);c.drawLine(r*math.cos(q),-34+r*math.sin(q),(r+30)*math.cos(q),-34+(r+30)*math.sin(q),line(AMA,13))
    shape(c,'M-52 70 C-62 24 -112 4 -106 -58 C-98 -168 98 -168 106 -58 C112 4 62 24 52 70 Z','#FFF0A0',11);rr(c,-46,74,92,54,12,GR,10);c.drawLine(-44,100,44,100,line(INK,7))
def disco(c,t):rr(c,-130,-130,260,260,16,B1,12);rr(c,-76,-130,152,92,6,GR,9);rr(c,20,-116,32,62,4,INK,0);rr(c,-92,0,184,130,8,'#FFFFFF',9);[c.drawLine(-64,36+i*30,64,36+i*30,line(GR,9)) for i in range(3)]
def mundo(c,t):
    ell(c,0,0,145,145,CIAN,12);c.save();c.clipPath(path('M-140 0 A140 140 0 1 0 140 0 A140 140 0 1 0 -140 0 Z'),True);x=(t*50)%340-170
    for q in(x-340,x-170,x,x+170,x+340):shape(c,f'M{q-60} -90 C{q} -130 {q+60} -80 {q+30} -30 C{q+10} 10 {q-40} 0 {q-60} -40 Z',VERDE,7);shape(c,f'M{q+50} 20 C{q+110} 10 {q+100} 90 {q+60} 110 C{q+20} 90 {q+20} 40 {q+50} 20 Z',VERDE,7)
    c.restore();ell(c,0,0,145,145,None,12)
def pelota(c,t):
    with at(c,0,-60*abs(math.sin(t*4)),1,t*60):ell(c,0,0,110,110,'#FFFFFF',12);shape(c,'M0 -44 L42 -14 L26 36 L-26 36 L-42 -14 Z',INK,0);[c.drawLine(44*math.sin(i*1.2566),-44*math.cos(i*1.2566),104*math.sin(i*1.2566),-104*math.cos(i*1.2566),line(INK,9)) for i in range(5)]
def auto(c,t):c.save();c.scale(1.05,1.05);carro(c,0,60,RJ,t);c.restore()
def hogar(c,t):c.save();c.scale(.72,.72);casa(c,0,190,300,290,NA,B1,t,1);c.restore()
def pajaro(c,t):
    y=14*math.sin(t*7)
    with at(c,0,y):
        ell(c,0,0,122,98,AMA,12);ell(c,46,-30,32,34,'#FFFFFF',9);ell(c,56,-28,12,14,INK,0);shape(c,'M88 0 L172 14 L90 42 Z',NA,10);w=34*math.sin(t*18);shape(c,f'M-20 0 C-70 {-40-w} -130 {-20-w} -140 {16-w} C-100 40 -50 40 -20 0 Z','#FFFFFF',10)
def cartas(c,t):
    for i,(r,f,s) in enumerate(((-20,'#FFFFFF','A'),(0,'#FFFFFF','7'),(20,RJ,''))):
        with at(c,(i-1)*66,20,1,r+3*math.sin(t*3+i)):
            rr(c,-62,-120,124,200,14,f,10)
            if s:text(c,s,0,26,120,(INK,ROSA)[i])
            else:ell(c,0,-20,34,34,AMA,8)
def trofeo(c,t):
    for s in(-1,1):shape(c,f'M{s*80} -110 C{s*170} -116 {s*160} 10 {s*58} 14',None,20,INK);shape(c,f'M{s*80} -110 C{s*170} -116 {s*160} 10 {s*58} 14',None,8,AMA)
    shape(c,'M-92 -140 L92 -140 C92 -20 60 40 0 48 C-60 40 -92 -20 -92 -140 Z',AMA,12);rr(c,-20,46,40,54,4,AMA,9);rr(c,-78,96,156,46,10,B2,10);text(c,'1',0,-22,110,INK)
def libro(c,t):
    for s in(-1,1):shape(c,f'M0 -90 C{s*50} -124 {s*120} -116 {s*156} -96 L{s*156} 100 C{s*120} 82 {s*50} 76 0 108 Z','#FFFFFF',11);[c.drawLine(s*30,-58+i*40,s*128,-64+i*40,line(GR,10)) for i in range(4)]
def contrato(c,t):rr(c,-105,-150,210,300,14,'#FFFFFF',11);text(c,'CONTRATO',0,-88,56,INK);[c.drawLine(-74,-50+i*36,74-i*24,-50+i*36,line(GR,11)) for i in range(3)];shape(c,'M-70 104 C-44 50 -32 128 -4 90 C14 62 22 120 48 92 L76 84',None,9,ROSA)
def lupa(c,t):
    with at(c,10*math.sin(t*3),8*math.cos(t*3)):c.drawLine(50,50,130,140,line(INK,50));c.drawLine(50,50,130,140,line('#B8653A',28));ell(c,-20,-24,98,98,'#BFEBFF',26);ell(c,-20,-24,98,98,None,12,AMA);c.drawLine(-66,-50,-36,-82,line('#FFFFFF',14))
def fuego(c,t):
    w=math.sin(t*13)*14;shape(c,f'M-95 130 C-130 30 -50 0 {-45+w} -80 C-10 -40 {5+w} -80 {10+w} -165 C66 -80 126 20 92 130 Z','#FF6A1F',11);shape(c,f'M-50 130 C-62 70 -14 50 {w} -20 C30 40 66 70 48 130 Z',AMA,0)
def musica(c,t):
    for x in(-60,80):c.drawLine(x+34,70,x+34,-120,line(INK,22));ell(c,x,82,42,32,ROSA,11)
    c.drawLine(-26,-118,114,-118,line(INK,34))
def red(c,t):
    P_=[(0,0),(-120,-90),(120,-90),(-120,100),(120,100),(0,-140)]
    for p in P_[1:]:c.drawLine(0,0,*p,line(INK,16));c.drawLine(0,0,*p,line(CIAN,7))
    for i,p in enumerate(P_):ell(c,*p,(50 if i==0 else 32)+4*math.sin(t*6+i),(50 if i==0 else 32)+4*math.sin(t*6+i),[AMA,ROSA,VERDE,CIAN,NA,'#FFFFFF'][i],10)
def robot(c,t):bot(c,0,150,.78,t,0,0)
def planta(c,t):zana(c,0,140,.8,t,0,'picaro')
def mascota(c,t):pet(c,0,130,1.15,'#9FE8C6','u',t,0)
def tronco(c,t):joven(c,0,150,.56,t)
def cerdo(c,t):
    for s in(-1,1):shape(c,f'M{s*50} -96 L{s*116} -150 L{s*112} -52 Z','#F27BA0',11)
    ell(c,0,0,138,120,'#FF9DBB',12)
    for s in(-1,1):ell(c,s*58,-34,20,22,'#FFFFFF',7);ell(c,s*54,-32,9,11,INK,0)
    ell(c,0,32,58,40+3*math.sin(t*9),'#F27BA0',10)
    for s in(-1,1):ell(c,s*22,32,9,13,INK,0)
ICONOS=dict(mando=mando,arcade=arcade,computadora=pc,celular=celular,cartucho=cartucho,dinero=moneda,error=bicho,espada=arma,bloques=bloque,cohete=cohete,reloj=reloj,caja=caja,estrella=estrella,corazon=amor,calavera=calavera,idea=idea,disquete=disco,mundo=mundo,pelota=pelota,carro=auto,casa=hogar,pajaro=pajaro,cartas=cartas,trofeo=trofeo,libro=libro,contrato=contrato,lupa=lupa,fuego=fuego,musica=musica,internet=red,robot=robot,zanahoria=planta,mascota=mascota,programador=tronco,cerdo=cerdo)
def icono(c,n,x,y,k,t,r=0):
    with at(c,x,y,k,r):ICONOS.get(n,mando)(c,t)
