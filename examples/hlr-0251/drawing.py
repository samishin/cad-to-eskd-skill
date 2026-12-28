"""Paper-aware A1 with true two views, full cut and repeated treatment diagram."""
from geometry import ROOT,views,SCRIPTS,closed_loops
import math,sys
import cadquery as cq
from sheet_style import S,U
from paper_form1_layout import form1
from roughness_symbol import draw_symbol,general_finish,SymbolStyle
from centerlines import draw_center
def F(p):return (50+2*p[0],150-2*p[1])
def T(p):return (50+2*p[0],360-2*p[1])
def A(p):return (360+2*p[0],220-2*p[1])
def HF(p):return (365+2*p[0],375-2*p[1])
def HT(p):return (365+2*p[0],535-2*p[1])
def outline(s,g,fn):
 for l in g['sharp']+g['silhouette']:
  for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
def section(s,g,fn,hatch=True):
 path=s.c.beginPath()
 for line in closed_loops(g['section']):
  p=[fn(q) for q in line];path.moveTo(*s.p(*p[0]))
  for q in p[1:]:path.lineTo(*s.p(*q))
  path.close()
 if hatch:
  s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
  for k in range(0,1450,4):s.line((k,0),(k-594,594),s.thin)
  s.c.restoreState()
 outline(s,g['full'],fn)
def mark(s,tip):
 x,y=tip;s.line((x-3,y),(x+3,y),.8);s.line((x,y+9),(x,y),s.thin);s.arrow(x,y,0,-1);s.text(x,y+17,'А',7)
def rough(s,tip,bend,value):
 s.line(bend,tip,s.thin);dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m);draw_symbol(s,bend,value='Ra '+value,style=SymbolStyle(width=s.thin))
def band(s,x0,x1,y,mut=None):
 # Actual explicit strokes (long dash / dot / dash). Measured paper offset 0.9 mm.
 if mut=='solid':s.line((x0,y),(x1,y),.36);return
 for a,b in ((0,7),(9,10),(12,24),(26,27),(29,36)):
  s.line((x0+(x1-x0)*a/36,y),(x0+(x1-x0)*b/36,y),.36)
def render(step,pdf,mut=None,*,body=None,view_data=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle('СПУРВ.0251 — Упор контрольный')
 body=cq.importers.importStep(str(step)).val() if body is None else body;f,t,a=views(body) if view_data is None else view_data
 s.rect(20,5,836,589,.6);outline(s,f,F);outline(s,t,T);section(s,a,A,mut!='omit_hatch')
 s.text(472,147,'А–А' if mut!='wrong_section' else 'Б–Б',7)
 s.hd(50,198,75,98,98,'74±0,2')
 s.hd(50,274,180,150,132,'112±0,2' if mut!='wrong_length' else '113±0,2')
 s.vd(35,98,150,50,50,'26±0,2')
 s.vd(292,104,132,274,274,'14±0,1')
 s.vd(306,132,150,274,198,'9±0,1')
 s.vd(35,284,360,50,50,'38±0,2')
 s.vd(310,308,348,274,274,'20±0,1')
 s.vd(324,348,360,274,198,'6±0,1')
 for p in ((39,322),(285,322)):mark(s,p)
 for (cx,cy,r,label,bend,end) in ((94,322,10,'О1',(72,373),(50,373)),(158,322,16,'О2',(179,373),(204,373))):
  s.center((cx-r-3,cy),(cx+r+3,cy),anchors=[(cx,cy)])
  s.center((cx,cy-r-3),(cx,cy+r+3),anchors=[(cx,cy)])
  tip=(cx+(-1 if label=='О1' else 1)*r/math.sqrt(2),cy+r/math.sqrt(2))
  s.leader(tip,bend,end,label)
 for x in (404,468):draw_center(s,(x,161),(x,225),width=s.thin)
 # Local surface quality separate from material properties.
 rough(s,(235,104),(218,88),'1,6' if mut!='wrong_Ra' else '3,2')
 rough(s,(394,188),(402,242),'3,2')
 # Hole coordinate table: no independent redundant bore dimensions.
 cols=(650,670,700,730,762,790,833);yy=280;s.text(741,272,'Координаты и размеры отверстий, мм',4.2)
 rows=[('Поз.','X','Y','⌀ отв.','⌀ ступ.','Глубина'),('О1','22±0,1','19±0,1','10±0,1','—','—'),('О2','54±0,1','19±0,1','8±0,1','16±0,1','5±0,1')]
 if mut=='wrong_hole':rows[-1]=('О2','54±0,1','19±0,1','9±0,1','16±0,1','5±0,1')
 for x in cols:s.line((x,yy),(x,yy+27),s.thin)
 for i in range(4):s.line((cols[0],yy+i*9),(cols[-1],yy+i*9),s.thin)
 for i,row in enumerate(rows):
  for j,v in enumerate(row):s.text((cols[j]+cols[j+1])/2,yy+6.5+9*i,v,3.5)
 s.text(650,318,'Оба отверстия сквозные.',3.5,False);s.text(650,327,'Глубина ступени от верхней плоскости.',3.5,False)
 # Independent real-projection material-properties diagram, 2:1 same as main.
 s.text(477,298,'Схема участков с иной твердостью',4.7)
 outline(s,f,HF);outline(s,t,HT)
 for i,(y,tip,bend,end) in enumerate(((328.1,(574,328.1),(605,310),(647,310)),(357.9,(573,357.9),(555,382),(587,382)),(482.1,(574,482.1),(605,451),(647,451)),(523.9,(574,523.9),(605,546),(647,546)))):
  if mut=='omit_band' and i==3:continue
  if mut=='wrong_offset' and i==0:y=327.1;tip=(574,y)
  x0=553 if mut!='wrong_zone' or i!=0 else 547
  band(s,x0,589,y,'solid' if mut=='wrong_band' and i==0 else None)
  s.leader(tip,bend,end,'52...55 HRC' if not (mut=='wrong_local' and i==0) else '38...42 HRC',size=3.1)
 s.hd(553,589,406,357.9,357.9,'18±0,1' if mut!='wrong_zone_length' else '19±0,1')
 # General property with local exception, end explicitly excluded.
 notes=['1. 38...42 HRC, кроме четырех участков',
 '    боковых граней хвостовика по схеме.',
 '2. 52...55 HRC на отмеченных участках.',
 '    Правый торец хвостовика не включен.',
 '3. Ra 1,6 — четыре боковые грани',
 '    хвостовика по всей длине, без торца.',
 '    Ra 3,2 — стенки обоих отверстий,',
 '    стенка и кольцевая плоскость ступени.',
 '4. X от левого торца, Y от передней',
 '    грани основного тела.',
 '5. Способ и глубина обработки не заданы.',
 '6. Учебный лист. Не для производства.']
 if mut=='wrong_general':notes[0]='1. 52...55 HRC, кроме четырех участков'
 if mut=='wrong_scope':notes[3]='    Правый торец хвостовика включен.'
 for i,q in enumerate(notes):s.text(652,432+8.5*i,q,3.5,False)
 if mut!='missing_ra':general_finish(s,tip=(760,30),bracket_tip=(817,26),value='Ra 6,3',brackets=(800,830,27),style=SymbolStyle(width=s.thin))
 form1(s,designation='СПУРВ.0251',name='Упор контрольный',material='',scale='2:1',page_format='А1',revision='02',mass_display='',paper_mode=True)
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0251.step',ROOT/'SPURV-0251.pdf')
