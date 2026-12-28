"""One A1, exact parabolic profile and actual section contours."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from roughness_symbol import draw_symbol,general_finish
NAME=R['name']
def front(p):return (70+2*p[0],180-2*p[1])
def top(p):return (70+2*p[0],410-2*p[1])
def A(p):return (480+2*p[0],180-2*p[1])
def B(p):return (350+2*p[0],400-2*p[1])
def C(p):return (650+2*p[0],400-2*p[1])
def outline(s,g,fn):
 for line in g['sharp']+g['silhouette']:
  for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def section(s,g,fn,wrong=False,wrong_curve=False):
 loops=closed_loops(g['section']);path=s.c.beginPath()
 for row in loops:
  p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
  for q in p[1:]:path.lineTo(*s.p(*q))
  path.close()
 if wrong:path.rect(*s.p(580,140),8*U,7*U)
 s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
 for k in range(0,1450,4):s.line((k,0),(k-594,594),.22)
 s.c.restoreState()
 if wrong_curve:
  changed=0
  for row in g['full']['sharp']+g['full']['silhouette']:
   bad=len(row)>5 and all(31.99<=x<=80.01 and abs(z-(18+(x-56)**2/32))<1e-4 for x,z in row)
   if bad:changed+=1
   points=[(fn(p)[0],fn(p)[1]+1.5) if bad else fn(p) for p in row]
   for l,r in zip(points,points[1:]):s.line(l,r,.6)
  assert changed,'mutation must actually alter curve'
 else:outline(s,g['full'],fn)
def mark(s,x,y,t,direction):
 s.line((x-2.5,y),(x+2.5,y),.8);q=(x,y-direction*9);s.line(q,(x,y),.22);s.arrow(x,y,0,direction);s.text(x,y-direction*13,t,7)
def mark_side(s,x,y,t,direction):
 s.line((x,y-2.5),(x,y+2.5),.8);q=(x-direction*9,y);s.line(q,(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*14,y+3,t,7)
def rough(s,tip,bend,value):
 s.line(bend,tip,.22);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);draw_symbol(s,bend,value='Ra '+value)
ROWS=[('P1','17±0,1','24±0,1','⌀8±0,1','12±0,1'),
      ('P2','17±0,1','52±0,1','⌀8±0,1','12±0,1'),
      ('P3','95±0,1','24±0,1','⌀10±0,1','16±0,1'),
      ('P4','95±0,1','52±0,1','⌀10±0,1','16±0,1')]
NOTES=['1. Координаты X, Y от левого и переднего торцов плана;',
       '    Z — от нижнего торца. * Размер для справок.',
       '2. Площадки и седло: Y = 12±0,1; длина 52±0,1 мм.',
       '3. Вершина O: X = 56±0,1; Z = 18±0,1 мм.',
       "    Профиль седла: z' = x'^2/32, x', z' в мм;",
       "    x', z' — локальные координаты от O, параллельны X, Z.",
       '    Отклонение от номинального профиля ±0,1 мм по нормали.',
       '4. Глубины в таблице — цилиндрическая часть от торца.',
       '    4 конуса 118°±1°; входные фаски 4 шт.',
       '    Ra 3,2 для цилиндрических стенок обеих пар отверстий.',
       '5. Учебный лист. Не для производства.']
def render(step,pdf,mutation=None):
 s=S(pdf);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' - '+NAME)
 solid=cq.importers.importStep(str(step)).val();f,t,a,b,c=views(solid)
 s.rect(20,5,836,589,.6);outline(s,f,front);outline(s,t,top);section(s,a,A,wrong=mutation=='wrong_hatch',wrong_curve=mutation=='wrong_curve');section(s,b,B);section(s,c,C)
 s.text(592,45,'А–А' if mutation!='wrong_section_ref' else 'Б–Б',7 if mutation!='small_label' else 3.5);s.text(462,269,'Б–Б',7);s.text(726,269,'В–В',7)
 for xx in (59,305):
  mark(s,xx,334,'А',-1 if mutation!='reverse_cut' else 1);mark(s,xx,362,'Б',-1)
 for yy in (247,423):mark_side(s,182,yy,'В',-1)
 # Body and exact locating lands.
 s.hd(70,294,206,180,180,'112±0,2' if mutation!='wrong_length' else '111±0,2')
 s.vd(38,108,180,70,70,'36±0,2')
 s.hd(70,82,52,108,100,'6±0,1',short=True);s.hd(82,126,69,100,100,'22±0,1')
 s.hd(70,238,37,108,94,'84±0,1');s.hd(238,282,69,94,94,'22±0,1')
 # Short height dimensions with external arrows and separate text shelf.
 for x,ya,yb,x0,txt in ((54,100,108,82,'4±0,1'),(307,94,108,282,'7±0,1')):
  s.line((x0,ya),(x+(-2 if x<x0 else 2),ya),.22);s.line((x0,yb),(x+(-2 if x<x0 else 2),yb),.22)
  s.line((x,ya-7),(x,yb+7),.22);s.arrow(x,ya,0,1);s.arrow(x,yb,0,-1)
  end=x+(-24 if x<x0 else 24);s.line((x,ya-7),(end,ya-7),.22);s.text((x+end)/2,ya-8.5,txt,3.5)
 s.vd(35,258,410,70,70,'76±0,2')
 s.vd(50,282,386,82,82,'52±0,1');s.vd(50,386,410,82,70,'12±0,1')
 # True parabolic section, vertex and derived mouth width for reference.
 s.hd(544,640,73,108,108,'48*')
 s.center((592,90),(592,190),anchors=[(592,144)])
 s.leader(A((56,18)),(615,88),(632,88),'O',3.5)
 rough(s,A((66,18+100/32)),(644,220),'0,8' if mutation!='wrong_ra' else '1,6')
 rough(s,front((16,40)),(142,88),'1,6');rough(s,front((96,43)),(295,82),'3,2')
 # Distinct blind hole pairs: top view addresses and actual conical ends in B-B.
 for i,(x,y,d0) in enumerate(((17,24,8),(17,52,8),(95,24,10),(95,52,10))):
  cx,cy=top((x,y));r=d0+5
  s.center((cx-r,cy),(cx+r,cy),anchors=[(cx,cy)]);s.center((cx,cy-r),(cx,cy+r),anchors=[(cx,cy)])
  tip=(cx+d0/math.sqrt(2),cy-d0/math.sqrt(2));el=(cx+25,cy-16);end=(cx+48,cy-16)
  if i>=2:el=(cx+16,cy-17);end=(cx+35,cy-17)
  s.leader(tip,el,end,'P'+str(i+1),3.5)
 # Hole diameters/depths are in addressed table, individual centers visible in actual section.
 s.center((384,307),(384,358));s.center((540,301),(540,360))
 s.leader(B((17-4,35)),(333,312),(306,312),'P1',3.5)
 s.leader(B((95+5,27)),(587,375),(613,375),'P3',3.5)
 # Conical bottom angle and 4 chamfers explicit scope.
 s.leader(B((17+2,28-2/math.tan(math.radians(59)))),(360,429),(428,429),'4×118°±1°',3.5)
 s.leader(B((95+5.25,42.75)),(581,292),(645,292),'4 фаски 0,5±0,1×45°±1°',3.5)
 rough(s,B((21,35)),(360,289),'3,2')
 rough(s,B((100,36)),(574,307),'3,2')
 # Longitudinal section shows actual blind ends, centerline only where needed.

 general_finish(s,tip=(765,29),bracket_tip=(821,27),value='Ra 6,3',brackets=(809,834,24),main_scale=1 if mutation=='small_general' else 1.5)
 # Address table, no duplicated dimensions except explicit reference.
 cols=(45,75,120,165,220,286);rows_y=[450,462,474,486,498,510]
 s.text(166,445,'Отверстия глухие, мм',5)
 for x in cols:s.line((x,450),(x,510),.22)
 for y in rows_y:s.line((45,y),(286,y),.22)
 for i,tx in enumerate(('Адрес','X','Y','Диаметр','Глубина')):s.text((cols[i]+cols[i+1])/2,458,tx,3.5)
 for k,row in enumerate(ROWS):
  for i,tx in enumerate(row):
   if mutation=='wrong_address' and k==3 and i==1:tx='94±0,1'
   if mutation=='wrong_hole_pair' and i==3:tx='⌀10±0,1' if k<2 else '⌀8±0,1'
   if mutation=='wrong_depth_pair' and i==4:tx='16±0,1' if k<2 else '12±0,1'
   s.text((cols[i]+cols[i+1])/2,470+12*k,tx,3.5)
 for i,tx in enumerate(NOTES):
  if mutation=='wrong_formula' and i==4:tx=tx.replace('/32','/30')
  if mutation=='wrong_vertex' and i==3:tx=tx.replace('56±0,1','57±0,1')
  if mutation=='wrong_profile_tol' and i==6:tx=tx.replace('±0,1','±0,2')
  s.text(540 if mutation=='old_tt_placement' else 656,444+7.5*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=NAME,material=R['material'],scale='2:1',page_format='А1',revision='01',mass_display='')
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0185.step',ROOT/'SPURV-0185.pdf')
