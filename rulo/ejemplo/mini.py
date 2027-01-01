import sys;sys.path.insert(0,__import__('os').getcwd())
from piezas import *
s=surf();c=s.getCanvas();t=.6
rays(c,540,1000,t,'#FF8A1F','#FFA040')
for r_ in range(3):
    for i in range(7):zana(c,45+i*165+(r_%2)*75-20,1690+r_*140,.72,t,i+r_,'',look=(0,-1))
with at(c,540,390,1,-4):rr(c,-460,-130,920,270,44,'#231652',16);text(c,'TENÍA 16 AÑOS',0,68,162,AMA)
with at(c,540,680,1,-4):text(c,'22 MILLONES',0,55,182,'#FFFFFF',38)
joven(c,330,1500,1.5,t);zana(c,800,1500,2.15,t,0,'picaro');corona(c,800,965,1.25)
s.makeImageSnapshot().save('mini.png',skia.kPNG)
