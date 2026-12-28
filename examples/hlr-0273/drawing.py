import math
from pathlib import Path
from functools import lru_cache
from geometry import ROOT,R,views,read,sha,closed_loops,floor
from sheet_style import S,U
from form1_layout import form1
T=lambda q:(90+2*q[0],220-2*q[1])
B=lambda q:(90+2*q[0],310-2*q[1])
A=lambda q:(430+2*q[0],205-2*q[1])
C=lambda q:(430+2*q[0],430-2*q[1])
F=lambda q:(655+2*q[0],218-2*q[1])
@lru_cache(maxsize=3)
def actual(path,digest):return views(read(path))
def outline(s,g,fn):
 seen=set()
 for l in g['sharp']+g['silhouette']:
  for a,b in zip(l,l[1:]):
   if math.dist(a,b)<1e-8:continue
   p,q=fn(a),fn(b);k=tuple(sorted((tuple(round(v,5) for v in p),tuple(round(v,5) for v in q))))
   if k not in seen:s.line(p,q,.6);seen.add(k)
def section(s,g,fn,mut,name):
 loops=closed_loops(g['section'])
 if mut!='no_'+name+'_hatch':
  p=s.c.beginPath()
  for l in loops:
   pp=[fn(q) for q in l];p.moveTo(*s.p(*pp[0]))
   for q in pp[1:]:p.lineTo(*s.p(*q))
   p.close()
  s.c.saveState();s.c.clipPath(p,stroke=0,fill=0,fillMode=0)
  for k in range(0,1440,4):s.line((k,0),(k-594,594),.3)
  s.c.restoreState()
 if mut=='void_hatch' and name=='A':
  s.c.saveState();p=s.c.beginPath();p.rect(*s.p(495,112),26*U,15*U);s.c.clipPath(p,stroke=0,fill=0)
  for k in range(0,1440,4):s.line((k,0),(k-594,594),.3)
  s.c.restoreState()
 if mut==name+'_section_only':
  for l in loops:
   for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
 else:outline(s,g['full'],fn)
def direction_arrow(s,tip,d,length=16,head=5.2):
 x,y=tip;dx,dy=d;half=math.tan(math.radians(9))*head
 s.line((x-length*dx,y-length*dy),tip,.3)
 s.poly([tip,(x-head*dx-half*dy,y-head*dy+half*dx),(x-head*dx+half*dy,y-head*dy-half*dx)],fill=1)
def mark(s,tip,d,out,lab,pos,mut=None):
 x,y=tip;u,v=out;a=(x+2.5*u,y+2.5*v);b=(x-5.5*u,y-5.5*v)
 if mut=='short_trace':a=(x+3*u,y+3*v);b=(x-3*u,y-3*v)
 s.line(a,b,.8);direction_arrow(s,tip,d,12);s.text(*pos,lab,7)
def rough(s,tip,val,mut=None):
 x,y=tip;h=3.5;H=7.
 if mut=='old_ra':h,H=4.,7.8
 a=(x-h/math.sqrt(3),y-h);b=(x+H/math.sqrt(3),y-H)
 s.line(a,tip,.3);s.line(tip,b,.3);s.line(b,(x+24,y-H),.3);s.text(x+5,y-2.7,'Ra '+val,3.5,False)
def flatness(s,mut=None):
 x,y=565,286;h=3.5;w1=11.2;w2=14
 s.rect(x,y,x+w1+w2,y+2*h,.3);s.line((x+w1,y),(x+w1,y+2*h),.3)
 a=1.6*h;d=h/math.sqrt(3);h2=h
 if mut=='old_flatness':a=3.3;d=1.5;h2=3
 x0=x+(w1-a-d)/2;yb=y+h+h2/2;yt=y+h-h2/2
 s.poly([(x0,yb),(x0+a,yb),(x0+a+d,yt),(x0+d,yt)],.3)
 s.text(x+w1+w2/2,y+5.25,'0,1' if mut!='bad_flatness_value' else '0,2',3.5)
 tip=(510,356) if mut!='bad_flatness_address' else (510,386)
 bend=(510,289.5);s.line((x,y+3.5),bend,.3);s.line(bend,tip,.3);s.arrow(*tip,0,1)
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' - '+R['name']+' - 01')
 s.rect(20,5,836,589,.6)
 t,b,a,c=actual(str(Path(step).resolve()),sha(step))
 from geometry import hlr
 front=hlr(read(step),(0,-1,0),(1,0,0))
 outline(s,t,T);outline(s,b,B);outline(s,front,F);section(s,a,A,mut,'A');section(s,c,C,mut,'B')
 s.text(170,38,'В',7);s.text(170,285,'Г',7);s.text(510,29,'А–А' if mut!='bad_cut_label' else 'Б–Б',7);s.text(494,275,'Б–Б',7)
 # End view directions shown on actual separate side view.
 for tip,d,lab,pos in [((725,88),(0,1),'В',(739,82)),((725,228),(0,-1),'Г',(739,244))]:
  direction_arrow(s,tip,d if mut!='reverse_end' else (-d[0],-d[1]));s.text(*pos,lab,7)
 # On top end view actual centerlines, independently addressed cutting plane trace.
 for x,y in [(170,156),(170,374)]:
  s.center((x-86,y),(x+86,y),anchors=((x,y),));s.center((x,y-70),(x,y+70),anchors=((x,y),))
 for tip,out,pos in [((75,156),(-1,0),(69,172)),((265,156),(1,0),(271,172))]:
  mark(s,tip,(0,-1) if mut!='reverse_A' else (0,1),out,'А',pos,mut)
 for tip,out,pos in [((170,77),(0,-1),(186,75)),((170,234),(0,1),(186,232))]:
  mark(s,tip,(-1,0) if mut!='reverse_B' else (1,0),out,'Б',pos,mut)
 # Envelope and center dimensions via orthogonal top geometry/symmetry.
 s.hd(90,250,51,92,92,'80' if mut!='bad_length' else '81')
 s.vd(45,92,220,90,90,'64' if mut!='bad_width' else '65')
 s.hd(90,170,462,438,438,'40' if mut!='bad_center_x' else '41')
 s.vd(282,374,438,250,250,'32' if mut!='bad_center_y' else '33')
 # Section A-A actual pocket diameter addresses and depth.
 s.vd(402,85,205,430,430,'60' if mut!='bad_thickness' else '61')
 for x1,x2,y,q,lab in [(460,560,45,85,'Ø50'),(470,550,63,97,'Ø40'),(466,554,242,205,'Ø44'),(476,544,224,195,'Ø34')]:
  s.hd(x1,x2,y,q,q,'Ø41' if mut=='bad_upper_dia' and lab=='Ø40' else 'Ø35' if mut=='bad_lower_dia' and lab=='Ø34' else lab)
 s.vd(610,85,97,560,560,'6' if mut!='bad_top_step' else '7')
 s.vd(610,195,205,554,554,'5' if mut!='bad_bottom_step' else '6')
 # The two center depths correspond to floor intercept at X40.
 for x,y1,y2,yy,num in [(495,85,131,131,'23' if mut!='bad_top_depth' else '22'),(525,161,205,161,'22' if mut!='bad_bottom_depth' else '23')]:
  s.line((510,yy),(x+(-2 if x<510 else 2),yy),.3)
  s.line((x,y1),(x,y2),.3);s.arrow(x,y1,0,-1);s.arrow(x,y2,0,1);s.dtext(x-1.8,(y1+y2)/2,num,True)
 s.center((510,78),(510,211),anchors=((510,131),(510,161)))
 # Label actual floors via arrows from within cavity; angle table keyed by those addresses.
 upper=A((50,floor(50,37,12)));lower=A((30,floor(30,22,6)))
 s.leader(lower if mut=='swap_floor_addr' else upper,(535,110),(547,110),'К1')
 s.leader(upper if mut=='swap_floor_addr' else lower,(482,179),(498,179),'К2')
 # Real transverse cut, axis and addressed properties. Sign on actual upper floor;
 # lower roughness sign on a leader shelf to avoid incorrect inverted text.
 s.center((494,303),(494,437))
 if mut!='no_Ra':
  rough(s,(464,356),'1,6' if mut=='swap_Ra' else '3,2',mut)
  tip=(500,386) if mut!='bad_Ra_address' else (500,356)
  s.line(tip,(500,454),.3);s.arrow(*tip,0,-1);s.line((500,454),(538,454),.3)
  rough(s,(512,454),'3,2' if mut=='swap_Ra' else '1,6',mut)
 flatness(s,mut)
 # Exact angular dimensions in the actual section, ГОСТ 2.307 §5.3.
 # Both dimension arcs are centered at the actual floor-axis intersections.
 # A small angle uses outboard arrows and a shelf for its dimension number.
 def angular(center,r,lo,hi,label,external,bend,end,mut):
  cx,cy=center
  if mut=='bad_angle_arc':r+=1
  def pt(deg):
   a=math.radians(deg);return cx+r*math.cos(a),cy+r*math.sin(a)
  l0,h0=lo,hi
  if external:l0,h0=lo-6,hi+6
  for i in range(25):
   s.line(pt(l0+(h0-l0)*i/25),pt(l0+(h0-l0)*(i+1)/25),.3)
  for deg,sgn in [(lo,1 if external else -1),(hi,-1 if external else 1)]:
   a=math.radians(deg);s.arrow(*pt(deg),-math.sin(a)*sgn,math.cos(a)*sgn)
  contact=pt((lo+hi)/2)
  s.line(contact,bend,.3);s.line(bend,end,.3)
  s.text((bend[0]+end[0])/2,bend[1]-1.5,label,3.5)
 s.line((474,131),(493,131),.3);s.line((527,161),(544,161),.3)
 angular((510,131),33,168,180,'6°' if mut=='swap_angles' else '12°',False,(481,119),(490,119),mut)
 angular((510,161),32,-6,0,'12°' if mut=='swap_angles' else '6°',True,(533,177),(544,177),mut)
 notes=['1. Неуказанные предельные отклонения','    линейных размеров ±0,1 мм, углов ±0,5°.', '2. К1 и К2 — раздельные карманы.','    Оси карманов совпадают.','    Оба днища на А–А поднимаются вправо.','3. Ra и плоскостность — учебные.','    Шероховатость прочих поверхностей','    не нормирована.','4. Материал, назначение и технология','    не заданы.','5. Учебная геометрия.','    Не для производства.']
 if mut=='invert_angle_table':notes[4]='    Оба днища на А–А поднимаются влево.'
 if mut=='bad_TT':notes[2]='2. К1 и К2 сообщаются.'
 for i,line in enumerate(notes):s.text(470 if mut=='old_TT_position' else 718,451+i*6.5,line,3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',audit_mutation=mut);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0273.step',ROOT/'SPURV-0273.pdf')
