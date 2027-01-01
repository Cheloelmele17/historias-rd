import sys;sys.path.insert(0,__import__('os').getcwd())
from piezas import *
def s1(c,t,u):
    q,w=cue(1,1),cue(1,2);R=talk(t,'R');Y=talk(t,'H')
    if t<q:
        grid(c,t,'#14133A','#232260')
        if u<3.0:
            tag(c,'16 AÑOS',400,u+.25,ROSA,210);joven(c,540,1290,1.75,t)
            for i in range(9):
                a=(t*.7+i*.111)%1;text(c,['{ }','</>','01','if','=='][i%5],130+rnd(i)*820,1250-a*650,54,VERDE)
        else:
            v=u-3.0;rays(c,540,900,t,'#5B2EE5','#6B40F2')
            with at(c,540,640,pop(v/.3),-4):text(c,'RÉCORD',0,0,300,AMA,38)
            p=ease((v-.7)/.25)
            for s in(-1,1):
                if p>0:c.drawLine(540,560,540+s*420*p,560+s*150*p,line('#FFFFFF',16));c.drawLine(540,560,540+s*300*p,560-s*220*p,line('#FFFFFF',12))
            rulo(c,540,1310,1.25,t,R,'susto',arms=(115,115),look=(0,-.6))
    elif t<w:
        grid(c,t,'#3A0F22','#55182F');yema(c,540,1300,3.1,t,Y,'susto',look=(.2,0))
    else:
        v=t-w;cielo(c,t)
        for i,(x,k) in enumerate(((190,1.25),(540,2.2),(890,1.25))):
            z=pop((v-.35-i*.08)/.3)
            if z>0:zana(c,x,1330,k*z,t,i,'picaro' if i==1 else '',look=(0,0))
def s2(c,t,u):
    q=cue(2,1);R=talk(t,'R');cielo(c,t,'#7FD6FF')
    if t<q:
        tag(c,'GROW A GARDEN',340,u-.3,'#3FA34D',142)
        rulo(c,330,1320,1.25,t,R,'',arms=(20,100),look=(.6,-.2));zana(c,790,1340,1.5*max(.01,pop((u-.6)/.3)),t,1,look=(-.6,-.2))
    else:
        v=t-q;n=3 if v>2.5 else 1+int(v>.72)+int(v>1.45)
        for i,(s,f) in enumerate((('SIEMBRAS','#8A5BFF'),('COSECHAS','#FF8A2A'),('VENDES','#3FA34D'))):
            z=pop((v-i*.72)/.25)
            if z>0:
                with at(c,300+i*0,350+i*165,z,-2):rr(c,-230,-66,460,136,28,f,11);text(c,s,0,42,106,'#FFFFFF',14)
        for i in range(5):
            x=130+i*205;g=ease((v-.1-i*.07)/.5)
            if v<.85:
                with at(c,x,1250):hojas(c,.3+.45*g,math.sin(t*5+i)*5)
            else:zana(c,x,1290-60*ease((v-.85-i*.06)/.25),.85,t,i,look=(0,-.3))
        if v>1.5:
            for i in range(12):
                a=(t*1.3+i*.083)%1;ell(c,620+rnd(i)*420,1100-a*560,30,30,AMA,8);text(c,'$',620+rnd(i)*420,1117-a*560,44,INK)
        if v>2.4:
            with at(c,800,600,pop((v-2.4)/.25),8):rr(c,-190,-100,380,190,30,'#FFFFFF',12);text(c,'YA.',0,52,150,ROSA)
def s3(c,t,u):
    R=talk(t,'R');q=cue(3,0)+3.0;grid(c,t,'#123C35','#18524A')
    if t<q:
        n=int(1000*ease(u/1.4))
        with at(c,540,430,pop(u/.3),-3):text(c,f'{n:,}',0,40,300,AMA,36);text(c,'JUGADORES',0,160,100,'#FFFFFF',18)
        for i in range(10):
            z=pop((u-.2-i*.08)/.25)
            if z>0:yema(c,150+(i%5)*195,1060+(i//5)*250,1.0*z,t,0,'',look=(0,-.3),o=i,shell=['#FFF4DC','#BFEBFF','#FFD0E0','#D6F7C1','#FFE58A'][i%5],spot=['#FF9F5A','#4AA8E0','#FF6FA0','#6DBF4B','#F0A500'][i%5])
    else:
        v=t-q;tag(c,'TRATO HECHO',380,v-.9,AMA,140,INK)
        joven(c,240,1310,1.15,t,False);rulo(c,850,1310,1.15,t,R,'',hat='lentes',arms=(95,20),look=(-.4,0))
        with at(c,545,830,pop((v-.2)/.3),-4):
            rr(c,-170,-200,340,400,16,'#FFFFFF',11);text(c,'CONTRATO',0,-120,68,INK)
            for i in range(3):c.drawLine(-120,-70+i*56,120-i*40,-70+i*56,line('#C9CCDD',16))
            p=cl((v-.9)/.6);c.save();c.clipRect(skia.Rect.MakeXYWH(-140,80,280*p,110));shape(c,'M-110 150 C-70 70 -50 190 -10 130 C20 90 30 180 70 130 L115 120',None,10,ROSA);c.restore()
def s4(c,t,u):
    a,b=cue(4,1),cue(4,2);R=talk(t,'R');Y=talk(t,'H')
    if t<a:
        rays(c,540,900,t,'#FF8A1F','#FF9A38');n=int(1000+22_299_000*ease((u-.9)/2.0)**2)
        for r in range(4):
            for i in range(7):
                z=ease(u*1.3-(r*.15+rnd(i+r*7)*.5))
                zana(c,60+i*165+(r%2)*75-30,1130+r*170+(1-z)*900,.72,t,i+r,'',look=(0,-1))
        with at(c,540,440,pop(u/.3)*(1+.03*math.sin(t*14)),-3):rr(c,-470,-140,940,240,42,'#231652',13);text(c,f'{n:,}',0,62,210,AMA)
        tag(c,'A LA VEZ',650,u-1.2,ROSA,100)
    elif t<b:
        v=t-a;grid(c,t,'#1A1145','#2A1D68')
        for x,h,f,n_,s_,dl in((300,430,'#8A8FB5','15.3M','FORTNITE',0),(780,627,'#FF8A2A','22.3M','ZANAHORIAS',.25)):
            hh=h*ease((v-dl)/.5)
            if hh>4:
                rr(c,x-180,1290-hh,360,hh+30,26,f,12)
                if hh>240:text(c,n_,x,1290-hh+140,128,INK);text(c,s_,x,1262,62,INK)
        if v>.7:zana(c,780,690,.95*pop((v-.7)/.3),t,0,'picaro');corona(c,780,455,.8*pop((v-.9)/.3))
    else:
        grid(c,t,'#3A0F22','#55182F');yema(c,350,1310,2.4,t,Y,'',look=(.7,-.1))
        with at(c,800,1310,1.5):
            shape(c,'M-90 -110 L90 -110 L66 0 L-66 0 Z','#C4622D',11);rr(c,-104,-140,208,44,12,'#D9773E',10)
            with at(c,0,-140,1,62*ease((t-b-.3)/.5)):
                rr(c,-44,-220,88,230,44,'#8A9A5B',10);rr(c,40,-160,62,40,20,'#8A9A5B',8)
                for s in(-1,1):c.drawLine(s*20-9,-160,s*20+9,-142,line(INK,7));c.drawLine(s*20+9,-160,s*20-9,-142,line(INK,7))
def s5(c,t,u):
    a,b=cue(5,1),cue(5,2);R=talk(t,'R');Y=talk(t,'H')
    if t<a:
        grid(c,t,'#14133A','#232260');p=ease((u-1.6)/.4)
        c.drawArc(skia.Rect.MakeLTRB(300,300,780,780),0,360,True,fill('#3A48B5'));c.drawArc(skia.Rect.MakeLTRB(300,300,780,780),-90,180*p,True,fill('#FF8A2A'));ell(c,540,540,240,240,None,14)
        if p>.9:text(c,'50%',650,575,120,'#FFFFFF',20)
        joven(c,300,1310,1.25,t,False);rulo(c,800,1310,1.05,t,R,'',arms=(100,20),look=(-.6,-.3))
    elif t<b:
        grid(c,t,'#14133A','#232260');v=t-a
        for i in range(14):
            z=(t*.55+i*.071)%1;text(c,'$',90+rnd(i)*900,300+z*1000,90,'#2E8B57')
        joven(c,540,1310,1.9,t,False);tag(c,'NO SE SABE',390,v-.8,ROSA,160)
    else:
        v=t-b;c.drawColor(col('#1C2A6B'))
        for i in range(30):c.drawCircle(rnd(i)*1080,rnd(i,2)*560,3,fill('#FFFFFF',.6))
        c.drawRect(skia.Rect.MakeXYWH(-10,1250,1100,700),fill('#2F7D4F'));c.drawLine(0,1250,1080,1250,line(INK,11))
        d.casa(c,290,1255,360,470,'#FF9F5A','#5B2EE5',t,1)
        rr(c,610,640,430,612,12,'#FFD23F',12);c.drawRect(skia.Rect.MakeXYWH(680,1040,120,210),fill('#7A4426'));text(c,'$$$',825,780,140,'#2E8B57',0);shape(c,'M570 650 L825 470 L1080 650 Z','#E5254F',12)
        joven(c,930,1330,.72,t,False);yema(c,420,1420,1.9,t,Y,'susto',look=(.9,-.3))
def s6(c,t,u):
    R=talk(t,'R');rays(c,540,900,t,'#5B2EE5','#6B40F2');q=cue(6,0)+3.0
    for x,h,f,n in((540,330,AMA,'1'),(215,210,'#C3C9DC','2'),(865,150,'#D9844A','3')):
        rr(c,x-158,1290-h,316,h+700,18,f,12);text(c,n,x,1290-h+130,120,INK)
    rr(c,120,960-60,190,170,20,'#3A48B5',10);text(c,'AAA',215,1010,90,'#FFFFFF')
    bot(c,865,1135,.62,t,0,1,look=-1)
    zana(c,540,960,1.45*(1 if t>q else .9),t,0,'picaro',look=(0,0));corona(c,540,595 if t>q else 655,1.1 if t>q else .01)
    if t>q:
        for i in range(40):
            y=(rnd(i,2)*1900+(t-q)*700)%2000
            with at(c,rnd(i,3)*1080,y,1,t*300+i*40):c.drawRect(skia.Rect.MakeXYWH(-14,-8,28,16),fill([AMA,ROSA,'#FFFFFF',CIAN,VERDE][i%5]))
def s7(c,t,u):
    h=cue(7,1);R=talk(t,'R');Y=talk(t,'H')
    if t<h:
        grid(c,t,'#123C35','#18524A');tag(c,'3 DÍAS',350,u-.5,AMA,200,INK)
        rr(c,520,620,470,340,26,'#12101F',13);c.drawRect(skia.Rect.MakeXYWH(548,648,414,284),fill('#1E2A55'))
        text(c,'TU JUEGO',755,785,92,VERDE)
        if math.sin(t*9)>0:text(c,'AQUÍ',755,890,92,'#FFFFFF')
        c.drawLine(755,960,755,1040,line(INK,40));rulo(c,300,1310,1.2,t,R,'',hat='lentes',arms=(20,115))
    else:
        rays(c,540,1000,t,'#C21E4E','#D62F60');yema(c,540,1290,3.1,t,Y,'',look=(0,0));tag(c,'PROHIBIDO ROBAR',430,t-h-.5,AMA,118,INK)
if __name__=='__main__':correr({1:s1,2:s2,3:s3,4:s4,5:s5,6:s6,7:s7})
