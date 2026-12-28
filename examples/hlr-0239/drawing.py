"""One A1 2:1, two orthographic views, full longitudinal cut, two actual removed sections."""
import math
from pathlib import Path
from functools import lru_cache
from geometry import ROOT,R,sha,read,views,closed_loops
from sheet_style import S,U
from form1_layout import form1
from centerlines import draw_center
from roughness_symbol import draw_symbol,SymbolStyle
def F(p):return (90+2*p[0],125-2*p[1])
def T(p):return (90+2*p[0],335-2*p[1])
def A(p):return (455+2*p[0],125-2*p[1])
def B(p):return (455+4*p[0],340-4*p[1])
def C(p):return (715+2.5*p[0],340-2.5*p[1])
@lru_cache(maxsize=3)
def actual(path,digest):return views(read(path))
def outline(s,g,fn):
 for l in g['sharp']+g['silhouette']:
  for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
def hatching(s,g,fn,thin=.3):
 path=s.c.beginPath()
 for l in closed_loops(g['section']):
  p=[fn(q) for q in l];path.moveTo(*s.p(*p[0]))
  for q in p[1:]:path.lineTo(*s.p(*q))
  path.close()
 s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
 for k in range(0,1450,4):s.line((k,0),(k-594,594),thin)
 s.c.restoreState()
def cut(s,g,fn,removed=False,omit=False,thin=.3):
 if not omit:hatching(s,g,fn,thin)
 if removed:
  for l in g['section']:
   for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
 else:outline(s,g['full'],fn)
def mark(s,x,y,t,direction):
 s.line((x-3,y),(x+3,y),.8);s.line((x,y-direction*9),(x,y),.3);s.arrow(x,y,0,direction);s.text(x,y-direction*17,t,7)
def mark_side(s,x,y,t,direction):
 s.line((x,y-3),(x,y+3),.8);s.line((x-direction*9,y),(x,y),.3);s.arrow(x,y,direction,0);s.text(x-direction*15,y+3,t,7)
def axis(s,a,b,**kw):draw_center(s,a,b,width=.3,**kw)
def rough(s,tip,bend,value,omit=False):
 s.line(bend,tip,.3);v=(tip[0]-bend[0],tip[1]-bend[1]);m=math.hypot(*v);s.arrow(*tip,v[0]/m,v[1]/m);
 if not omit:draw_symbol(s,bend,value=value,style=SymbolStyle(width=.3))
 else:s.text(bend[0]+5,bend[1]-2.7,value,3.5,False)
def diameter(s,x,r,c,text):
 s.line((x,c-2*r),(x,c+2*r),.3);s.arrow(x,c-2*r,0,-1);s.arrow(x,c+2*r,0,1);s.dtext(x-1.6,c,text,True)
def render(step,pdf,mutation=None):
 step=Path(step).resolve();f,t,a,b,c=actual(str(step),sha(step));s=S(pdf);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' - '+R['name']);s.rect(20,5,836,589,.6)
 outline(s,f,F);outline(s,t,T);cut(s,a,A,removed=mutation=='A_section_only',omit=mutation=='A_unhatched',thin=.22 if mutation=='thin_hatch' else .3)
 cut(s,b,B,removed=mutation!='B_full_cut',omit=mutation=='B_unhatched');cut(s,c,C,removed=True,omit=mutation=='C_unhatched')
 s.text(555,57,'А–А' if mutation!='wrong_section_label' else 'Б–Б',7)
 s.text(455,205,'Б–Б (4:1)',7);s.text(715,270,'В–В (2,5:1)',7)
 # X baseline to step shoulders from datum left end, and overall length.
 for x,y,z,tv in [(134,56,71,'22±0,1'),(234,43,71,'72±0,1'),(290,30,81,'100±0,2')]:
  s.hd(90,x,y,85,z,'101±0,2' if mutation=='wrong_length' and x==290 else tv)
 # Actual uncut outer diameter station on each cylindrical stage.
 dx=[(107,20,'⌀40±0,1'),(151,27,'⌀54±0,1'),(264,22,'⌀44±0,1')]
 axis(s,(85,125),(295,125),break_boxes=[(x-12,112,x+.6,138) for x,_,_ in dx])
 for i,(x,r,txt) in enumerate(dx):diameter(s,x,r,125,'⌀55±0,1' if mutation=='wrong_od' and i==1 else txt)
 axis(s,(85,335),(295,335))
 # Slot starting position and length: actual side boundaries, no fictitious circular end.
 s.hd(90,164,407,375,343,'37±0,1' if mutation!='wrong_slot_x' else '38±0,1')
 s.hd(164,212,420,343,343,'24±0,1' if mutation!='wrong_slot_length' else '25±0,1')
 # Round entrance depth at actual seat X12; circular diameter displayed solely in section V.
 s.hd(455,479,62,85,101,'12±0,1' if mutation!='wrong_round_depth' else '13±0,1')
 axis(s,(450,125),(660,125))
 # Actual cut traces: A from -Y on plan, B and V from +X on front.
 for x in (74,306):mark(s,x,335,'А',1 if mutation=='reverse_A' else -1)
 for y in (65,185):mark_side(s,188,y,'Б',-1)
 for y in (65,185):mark_side(s,102,y,'В',-1)
 # Removed section B (Y horizontal, Z up). Actual open slot width at true walls y=±4.
 s.hd(439,471,222,235,235,'8±0,1' if mutation!='wrong_slot_width' else '9±0,1')
 axis(s,(340,340),(570,340),break_boxes=[(444,333,485,360)])
 axis(s,(455,225),(455,451),break_boxes=[(450,316,460,375)])
 # Offset ellipse centre has own independent center marks, not the shaft center.
 axis(s,(428,348),(505,348),anchors=[(467,348)])
 axis(s,(467,323),(467,373),anchors=[(467,348)])
 # Correct true E1 ellipse point at y=3+8*cos(45), z=-2+5*sin(45)
 theta=math.pi/4;tip=B((3+8*math.cos(theta),-2+5*math.sin(theta)))
 s.leader(tip,(562,308),(584,308),'Е1' if mutation!='swap_ellipse' else 'П1')
 s.leader(B((0,23)),(553,237),(578,237),'П1')
 rough(s,B((3-8/math.sqrt(2),-2-5/math.sqrt(2))),(314,392) if mutation=='old_ra_overlap' else (420,460),'Ra 1,6' if mutation!='swap_ra' else 'Ra 3,2',omit=mutation=='missing_ra_symbol')
 rough(s,A((52,23)),(630,65),'Ra 3,2' if mutation!='swap_ra' else 'Ra 1,6')
 # Actual V round counterbore, center is shaft center. Diameter dimension is separately drawn.
 axis(s,(660,340),(770,340),break_boxes=[(702,326,720,354)])
 axis(s,(715,285),(715,395),break_boxes=[(709,306,721,374)])
 s.line((715,310),(715,370),.3);s.arrow(715,310,0,-1);s.arrow(715,370,0,1)
 s.dtext(713.4,340,'⌀24±0,1' if mutation!='wrong_round_d' else '⌀25±0,1',True)
 # Coordinates table sizes and addresses; only independent dimensions not duplicated on image.
 cols=(330,372,500,638);ys=468
 s.text(484,460,'Параметры полости и паза',4.2)
 rows=[('Поз.','Параметр','Значение'),
 ('Е1','Большая ось (Y)','16±0,05' if mutation!='wrong_axis_a' else '15±0,05'),
 ('Е1','Малая ось (Z)','10±0,05' if mutation!='wrong_axis_b' else '11±0,05'),
 ('Е1','Центр Y','+3±0,1' if mutation!='wrong_ellipse_y' else '+4±0,1'),
 ('Е1','Центр Z','-2±0,1'),
 ('П1','Дно, Z','+23±0,1' if mutation!='wrong_slot_floor' else '+24±0,1')]
 for x in cols:s.line((x,ys),(x,ys+60),.3)
 for i in range(7):s.line((330,ys+10*i),(638,ys+10*i),.3)
 for i,row in enumerate(rows):
  for j,word in enumerate(row):s.text((cols[j]+cols[j+1])/2,ys+7+10*i,word,3.5)
 notes=['1. X — от левого торца; Y, Z — от оси вала.','    На сечениях +Y вправо, +Z вверх.','2. Б–Б и В–В — вынесенные сечения.','3. Е1 — эллиптический сквозной проход,','    сообщается с круглой расточкой.','4. П1 — наружный паз, не сообщается с Е1.','5. Ra заданы для Е1 и дна П1; остальные', '    поверхности не нормированы.','6. Материал, посадки и технология не заданы.','7. Учебная геометрия. Не для производства.']
 for i,line in enumerate(notes):s.text(652,447+i*8,line,3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='')
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0239.step',ROOT/'SPURV-0239.pdf')
