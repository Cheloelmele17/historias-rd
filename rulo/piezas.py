"""Piezas para armar escenas: fondos, carteles, globos y personajes extra."""
import motor as d,sys
from motor import *
NOCHE='#0D1026';VERDE='#39FF9C';ROSA='#FF3D7F';CIAN='#3DD9FF';AMA='#FFD23F'
def grid(c,t,a=NOCHE,b='#1B2150'):
    c.drawColor(col(a))
    for i in range(-1,14):c.drawLine(0,(i*150+t*40)%2100-80,1080,(i*150+t*40)%2100-80,line(b,4))
    for i in range(9):c.drawLine(i*135,0,i*135,1920,line(b,4))
def bot(c,x,y,k,t,talk=0,o=0,eye='#FF4D5E',look=0,arms=True):
    b=math.sin(t*3+o)*3
    with at(c,x,y,k):
        c.drawOval(skia.Rect.MakeLTRB(-90,-12,90,14),fill('#000000',.3))
        for s in(-1,1):rr(c,s*36-20,-44,40,44,8,'#6B7189',8)
        if arms:
            for s in(-1,1):rr(c,s*104-17,-170+b,34,104,15,'#8E95AE',8)
        rr(c,-84,-186+b,168,150,22,'#A7AEC6',9);rr(c,-40,-150+b,80,50,8,'#5B6180',7)
        c.drawLine(-22,-125+b,22,-125+b,line(VERDE,7))
        c.drawLine(0,-345+b,0,-380+b,line(INK,10));ell(c,0,-388+b,13,13,eye,7)
        rr(c,-96,-346+b,192,150,34,'#C3C9DC',9);rr(c,-74,-316+b,148,76,20,'#171A33',7)
        for s in(-1,1):rr(c,s*34-15+look*8,-296+b,30,34,8,eye,0)
        h=6+26*talk;rr(c,-34,-226+b-h/2,68,h,min(h/2,7),INK,0)
def tag(c,s,y,u,f=ROSA,sz=112,tc='#FFFFFF',r=-3):
    k=pop(u/.3)
    if k<=0:return
    w=tw(s,sz)+90
    with at(c,540,y,k,r):rr(c,-w/2,-sz*.78,w,sz*1.32,30,f,12);text(c,s,0,sz*.28,sz,tc,0 if tc==INK else 16)
def bubble(c,x,y,w,h,tail,k):
    with at(c,x,y,k):
        rr(c,-w/2,-h/2,w,h,46,'#FFFFFF',11);shape(c,f'M{tail-34} {h/2-8} L{tail+30} {h/2+66} L{tail+40} {h/2-8} Z','#FFFFFF',11);rr(c,-w/2+12,h/2-34,w-24,28,10,'#FFFFFF',0)
def espada(c,x,y,k,t):
    P_=["......AA","....AABA","...ABBA.",".DABBA..",".DDBA...","..DD....",".E.DD...","E......."]
    C={'A':'#5BE7FF','B':'#FFFFFF','D':'#FFD23F','E':'#B06BFF'}
    with at(c,x,y,k,math.sin(t*2.5)*6):
        for pas in(0,1):
            for r,l in enumerate(P_):
                for i,h in enumerate(l):
                    if h!='.':
                        z=skia.Rect.MakeXYWH(-200+i*50-(12 if not pas else 0),-200+r*50-(12 if not pas else 0),74 if not pas else 50.5,74 if not pas else 50.5)
                        c.drawRect(z,fill(INK if not pas else C[h]))
def cielo(c,t,a='#FFB25B',b='#7A3E1D',y=1180):
    c.drawColor(col(a));ell(c,860,560,130,130,'#FFE58A',0)
    for i in range(3):cloud(c,(i*430+t*18)%1400-150,500+i*110,.8+.15*i)
    shape(c,f'M-60 {y} C200 {y-190} 420 {y-60} 620 {y-120} C820 {y-200} 1000 {y-90} 1160 {y} Z','#5DB45A',9)
    c.drawRect(skia.Rect.MakeXYWH(-10,y,1100,900),fill(b));c.drawLine(0,y,1080,y,line(INK,11))
    for i in range(4):c.drawLine(0,y+90+i*150,1080,y+90+i*150,line('#63300F',12))
def hojas(c,k=1,w=0):
    for a,f in((-32,'#3FA34D'),(32,'#3FA34D'),(0,'#58C46A')):
        with at(c,0,0,k,a+w):shape(c,'M0 6 C-34 -40 -26 -104 0 -132 C26 -104 34 -40 0 6 Z',f,8)
def zana(c,x,y,k,t,o=0,mood='',talk=0,cara=True,look=(0,0),rot=0):
    with at(c,x,y-abs(math.sin(t*6+o))*18*k,k,rot+math.sin(t*4+o)*4):
        with at(c,0,-232):hojas(c,.85,math.sin(t*5+o)*6)
        shape(c,'M-74 -210 C-78 -256 78 -256 74 -210 C66 -110 34 -24 0 0 C-34 -24 -66 -110 -74 -210 Z','#FF8A2A',10)
        for q,z,w in((-52,-150,30),(28,-112,26),(-28,-66,22)):c.drawLine(q,z,q+w,z+4,line('#D9641A',8))
        if cara:eyes(c,(-27,27),-188,19,t,look,mood,o);mouth(c,0,-150,15,talk)
def joven(c,x,y,k,t,tec=True):
    with at(c,x,y,k):
        c.drawOval(skia.Rect.MakeLTRB(-190,-16,190,24),fill('#000000',.3))
        shape(c,'M-170 0 C-190 -200 -110 -270 0 -270 C110 -270 190 -200 170 0 Z','#4B5BD6',11)
        b=math.sin(t*3)*3
        shape(c,f'M-122 {-330+b} C-130 {-470+b} 130 {-470+b} 122 {-330+b} C118 {-232+b} -118 {-232+b} -122 {-330+b} Z','#3A48B5',11)
        ell(c,0,-335+b,82,88,'#151A3D',9);text(c,'?',0,-292+b,124,AMA)
        if tec:
            rr(c,-120,-150,240,150,16,'#C3C9DC',10);ell(c,0,-76,17,17,VERDE,6)
            for s in(-1,1):ell(c,s*128,-26+math.sin(t*22+s)*7,27,23,'#E8B48A',8)

def correr(escenas):
    """Llamar al final de escenas.py con {1:s1,2:s2,...}. Uso: escenas.py f 3.2 5 | escenas.py r 1"""
    d.SC=escenas
    if sys.argv[1]=='f':
        for x in sys.argv[2:]:
            s=surf();frame(s.getCanvas(),float(x));s.makeImageSnapshot().save(f'f_{x}.png',skia.kPNG)
        return
    k=int(sys.argv[2]);a=round(B[k]*FPS);b=round(B[k+1]*FPS)
    p=subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt rgba -s {W}x{H} -r {FPS} -i - -vf scale=out_color_matrix=bt709:out_range=tv -c:v libx264 -preset medium -tune animation -crf 23 -maxrate 1300k -bufsize 3M -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 tmp_{k}.mp4'.split(),stdin=subprocess.PIPE)
    s=surf();c=s.getCanvas()
    for i in range(a,b):frame(c,i/FPS);p.stdin.write(s.toarray(colorType=skia.kRGBA_8888_ColorType).tobytes())
    p.stdin.close()
    if p.wait()==0:os.rename(f'tmp_{k}.mp4',f's{k}.mp4')
    else:sys.exit(1)
