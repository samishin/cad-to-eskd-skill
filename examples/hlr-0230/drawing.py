"""One educational spring sheet; convention only for side/end, actual cut."""
from pathlib import Path
import math
from functools import lru_cache
from geometry import ROOT,R,sha
from check_model import check_model
from sheet_style import S,U,CAP
from form1_layout import form1
NAME='Пружина кручения';K=5
def sp(z,x):return (80+K*z,116-K*x)
def ep(x,y):return (307+K*x,123-K*y)
def sec(x,z):return (130+10*(x-12),305-10*z)
def shape_poly(s,a,b,r,rounded=False):
 dx,dy=b[0]-a[0],b[1]-a[1];m=math.hypot(dx,dy);v=(-dy*r/m,dx*r/m)
 pts=[(a[0]+v[0],a[1]+v[1]),(b[0]+v[0],b[1]+v[1]),(b[0]-v[0],b[1]-v[1]),(a[0]-v[0],a[1]-v[1])]
 if rounded:
  th=math.atan2(dy,dx);p=lambda c,t:(c[0]+r*math.cos(t),c[1]+r*math.sin(t));pts=[p(a,th+math.pi/2),p(b,th+math.pi/2)]+[p(b,th+math.pi/2-i*math.pi/16) for i in range(1,17)]+[p(a,th-math.pi/2)]+[p(a,th-math.pi/2-i*math.pi/16) for i in range(1,17)]
 q=s.path(pts);s.c.saveState();s.c.setFillColorRGB(1,1,1);s.c.setLineWidth(.6*U);s.c.drawPath(q,stroke=1,fill=1);s.c.restoreState()
def chord_records(g):
 # At half-turn stations the x projection is extreme, and straight conventional connections show the turns.
 ss={round(x['t'],6):x['center'] for x in g['samples']}
 out=[]
 for a,b in zip([0,.5,1,1.5,2,2.5,3],[.5,1,1.5,2,2.5,3,3.25]):
  p,q=ss[a],ss[b];out.append((sp(p[2],p[0]),sp(q[2],q[0]),math.sin(-2*math.pi*(a+b)/2)))
 return sorted(out,key=lambda x:x[2])
def hatch(s,pts,show=True):
 q=s.path(pts);s.c.saveState();s.c.clipPath(q,stroke=0,fill=0)
 if show:
  for k in range(0,800,3):s.line((k,0),(k-420,420),.22)
 s.c.restoreState()
 for a,b in zip(pts,pts[1:]):s.line(a,b,.6)
@lru_cache(maxsize=3)
def actual(path,digest):return check_model(path)[1]
def render(step,pdf,mutation=None):
 p=Path(step).resolve();g=actual(str(p),sha(p));s=S(pdf);s.c.setTitle('СПУРВ.0230 - Пружина кручения');s.rect(20,5,589,415,.6)
 s.center((56,116),(184,116),anchors=[(80,116),(155,116)])
 # conventional side projection: all coils, no omissions; near turns mask far turns.
 for i,(a,b,_) in enumerate(chord_records(g)):
  if mutation=='missing_turn' and i==1:continue
  shape_poly(s,a,b,6.25,rounded=True)
 # left leg projects to end cap, right leg to true length along x.
 s.c.saveState();s.c.setFillColorRGB(1,1,1);s.c.setLineWidth(.6*U);s.c.circle(*s.p(*sp(0,12)),6.25*U,stroke=1,fill=1);s.c.restoreState()
 shape_poly(s,sp(15,0),sp(15,-21),6.25)
 s.text(120,244,'Условный боковой вид',3.5)
 s.hd(73.75,161.25,29,56,116,'17,50*' if mutation!='wrong_length' else '17,6*')
 # outer diameter addressed to coil bounds, not to the projecting right leg
 s.vd(190,49.75,182.25,126.875,139.375,'⌀26,5±0,1' if mutation!='wrong_od' else '⌀26,6±0,1')
 # conventional end projection; circles = measured coil diameters, straight legs from measured cylinders
 s.circle(*ep(0,0),66.25,.6);s.circle(*ep(0,0),53.75,.6)
 shape_poly(s,ep(12,0),ep(12,14),6.25)
 shape_poly(s,ep(0,-12),ep(-21,-12),6.25)
 s.center((190,123),(387,123),anchors=[ep(0,0)])
 s.center((307,44),(307,199),anchors=[ep(0,0)])
 # axial centre lines on the two straight legs, dimensions measured between tangent start and flat terminal
 s.center(ep(12,-2),ep(12,15),anchors=[ep(12,0),ep(12,14)])
 s.center(ep(2,-12),ep(-22,-12),anchors=[ep(0,-12),ep(-21,-12)])
 s.vd(387,53,123,367,367,'14*' if mutation!='swap_legs' else '21*')
 s.hd(202,307,216,183,183,'21*' if mutation!='swap_legs' else '14*')
 s.text(302,235,'Условное торцевое изображение',3.5)
 # Direction angle shown in blank quadrant by extension of the two straight axes to their intersection.
 ic=ep(12,-12);s.line(ic,ep(12,0),.22);s.line(ic,ep(0,-12),.22)
 # use true angular dimension arc in top-left quadrant from common virtual vertex.
 rr=29;s.arc(*ic,rr,90,90,.22)
 s.arrow(ic[0],ic[1]-rr,1,0);s.arrow(ic[0]-rr,ic[1],0,1)
 s.text(ic[0]-24,ic[1]-25,'90°*' if mutation!='wrong_angle' else '80°*',3.5)
 # Actual cut y=13.5: horizontal open cutting marks outside single wire, arrow downward.
 yy=ep(12,13.5)[1]
 for x,a in [(354,351),(380,383)]:
  s.line((x,yy),(a,yy),.7);s.line((a,yy-9),(a,yy),.22);s.arrow(a,yy,0,-1 if mutation=='reverse_cut' else 1);s.text(a,yy-12,'А',7)
 s.text(130,271,'А-А (10:1)' if mutation!='wrong_section' else 'Б-Б (10:1)',7)
 pts=[sec(x,z) for x,y,z in g['actual_section']];hatch(s,pts,mutation!='missing_hatch')
 s.center((104,305),(156,305),anchors=[(130,305)]);s.center((130,279),(130,331),anchors=[(130,305)])
 s.hd(117.5,142.5,339,305,305,'⌀2,5*' if mutation!='wrong_wire' else '⌀2,6*')
 rows=[('Диаметр проволоки','Сечение А-А'),('Диаметр наружный','Боковой вид'),('Диаметр внутренний','21,5*'),('Витки, число полное','3,25'),('Число рабочих витков','Не задано'),('Шаг средней зоны','5*'),('Плавные переходы','по 0,25 витка'),('Направление навивки','Левая'),('Угол концов','Торцевой вид')]
 if mutation=='duplicate_dimension':rows[1]=('Диаметр наружный','26,5±0,1')
 if mutation=='wrong_hand':rows[7]=('Направление навивки','Правая')
 if mutation=='wrong_turns':rows[3]=('Витки, число полное','3')
 if mutation=='wrong_pitch':rows[5]=('Шаг средней зоны','6*')
 s.text(490,26,'Геометрические параметры',5)
 for x in (405,521,579):s.line((x,32),(x,132),.24)
 for y in range(32,133,10):s.line((405,y),(579,y),.24)
 s.text(463,39,'Параметр',3.5);s.text(550,39,'Значение',3.5)
 for i,(a,b) in enumerate(rows):
  y=49+i*10;s.text(408,y,a,3.5,False);s.text(550,y,b,3.5)
 notes=['1. * Размеры и параметры для справок.','2. Навивка левая, концы прямые.','3. Шаг плавно переходит к нулю у концов.','4. Допуск наружного диаметра учебный.','5. Материал, термообработка, силовые','    параметры и рабочие витки не заданы.','6. Учебная геометрия. Не для производства.']
 for i,n in enumerate(notes):s.text(405,270+7*i,n,3.5,False)
 if mutation=='invent_force':s.text(405,330,'Момент 100 Нм',3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=NAME,material='Сталь' if mutation=='fake_material' else '',scale='5:1',page_format='А2',revision='01',mass_display='')
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0230.step',ROOT/'SPURV-0230.pdf')
