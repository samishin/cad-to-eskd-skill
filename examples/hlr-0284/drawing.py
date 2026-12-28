from geometry import ROOT,views,SCRIPTS,closed_loops,normal_frame
import math,cadquery as cq
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from roughness_symbol import draw_symbol,general_finish,SymbolStyle
def F(p):return (205+2*p[0],154-2*p[1])
# left end view: right of main view in first-angle projection, +Z upward and -Y right.
def E(p):return (505+2*p[0],154-2*p[1])
alpha=math.atan(50/(4*math.pi*20.5))
def C(idx,p):
 # natural plane-trace orientation, local x=-v, local y=rad.
 u,v=p;xx=-2*v;yy=-2*u;cx=(205,535)[idx];cy=365
 return (cx+xx*math.cos(alpha)+yy*math.sin(alpha),cy-xx*math.sin(alpha)+yy*math.cos(alpha))
def outline(s,g,fn):
 for l in g['sharp']+g['silhouette']:
  for a,b in zip(l,l[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def section(s,lines,fn,mut=None):
 path=s.c.beginPath()
 for line in closed_loops(lines):
  p=[fn(q) for q in line];path.moveTo(*s.p(*p[0]))
  for q in p[1:]:path.lineTo(*s.p(*q))
  path.close()
 if mut!='no_hatch':
  s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
  for k in range(0,1450,4):s.line((k,0),(k-594,594),s.thin)
  s.c.restoreState()
 for l in lines:
  for a,b in zip(l,l[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def mark(s,tip,d,t):
 x,y=tip;dx,dy=d;s.line((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8)
 s.line((x-9*dx,y-9*dy),tip,.3);s.arrow(x,y,dx,dy);s.text(x-16*dx,y-16*dy+1,t,7)
def rough(s,tip,bend,value):
 s.line(bend,tip,s.thin);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);draw_symbol(s,bend,value='Ra '+value,style=SymbolStyle(width=s.thin))
def normal_width(lines):
 xs=[]
 for l in lines:
  for a,b in zip(l,l[1:]):
   if a[0]*b[0]<=0 and abs(a[0]-b[0])>1e-12:
    q=a[1]+(b[1]-a[1])*(-a[0])/(b[0]-a[0])
    if abs(q)<10:xs.append(q)
 assert len(xs)==2;return min(xs),max(xs)
def table(s,cols,y,rows,title,sz=3.5):
 s.text((cols[0]+cols[-1])/2,y-5,title,4.2)
 for x in cols:s.line((x,y),(x,y+9*len(rows)),.3)
 for i in range(len(rows)+1):s.line((cols[0],y+9*i),(cols[-1],y+9*i),.3)
 for i,row in enumerate(rows):
  for j,t in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+6.5+9*i,t,sz)
def render(step,pdf,mut=None,*,body=None,view_data=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle('СПУРВ.0284 — Вал винтовой профильный')
 body=cq.importers.importStep(str(step)).val() if body is None else body;g,e,a,b=views(body) if view_data is None else view_data
 s.rect(20,5,836,589,.6);outline(s,g,F)
 # Axial HLR drops most coincident crest seam projections. Complete the analytically
 # proven closed physical radial silhouette from actual STEP crest coverage.
 for row in e['sharp']+e['silhouette']:
  if all(abs(math.hypot(*p)-23)<.001 for p in row):continue
  for aa,bb in zip(row,row[1:]):
   if math.dist(aa,bb)>1e-8:s.line(E(aa),E(bb),.6)
 if mut!='missing_end_envelope':s.circle(505,154,46,.6)
 # Main axial dimensions with physical clearance; central body length derived, not duplicate.
 s.hd(205,381,238,182,178,'88±0,1')
 s.hd(205,229,224,182,190,'12±0,1')
 s.hd(357,381,224,190,178,'12±0,1')
 s.vd(186,126,182,205,205,'⌀28±0,1')
 s.vd(398,130,178,381,381,'⌀24±0,1')
 # Axis, root diameter and crest reference on end view. Phase zero on +Y (left in end view).
 s.center((196,154),(389,154),anchors=[(205,154),(381,154)])
 s.center((449,154),(561,154),anchors=[(505,154)]);s.center((505,98),(505,210),anchors=[(505,154)]);s.text(446,165,'+Y',3.5);s.text(505,90,'+Z',3.5)
 s.leader(E((36/math.sqrt(8),36/math.sqrt(8))),(544.5979797464467,114.4020202535533),(568,114.4020202535533),'⌀36±0,1')
 # Actual crest envelope not a standard thread size; radial extent checked from BRep.
 s.leader(E((-46/math.sqrt(8),46/math.sqrt(8))),(452.6740981921955,101.6740981921955),(418,101.6740981921955),'⌀46±0,1' if mut!='wrong_diameter' else '⌀45±0,1')
 rough(s,F((6,14)),(208,93),'1,6')
 rough(s,F((82,-12)),(376,206),'1,6' if mut!='wrong_Ra' else '3,2')
 # Exact two parallel plane traces (in XZ projection), arrows along projected direction of sight -normal.
 # u=sin(alpha), z=-cos(alpha); arrow toward material down normal sight = (-u,-cos(alpha) screen).
 for k,label in ((.25,'А'),(.75,'Б')):
  c=normal_frame(k)[0];m=math.tan(alpha)
  for X in ((-15,104) if label=='А' else (-24,116)):
   Z=m*(X-c.x)
   mark(s,F((X,Z)),(-math.sin(alpha),-math.cos(alpha)),label)
 # True removed sections, natural orientation (no projected behind geometry).
 for idx,lines in enumerate((a,b)):
  if mut=='swapped_sections':lines=(b,a)[idx]
  fn=lambda q:C(idx,q)
  section(s,lines,fn,mut);s.text((205,535)[idx],288,['А–А','Б–Б'][idx],7)
  lo,hi=normal_width(lines)
  # Width measured on local reference radial coordinate u=0, actual plane-normal section.
  p,q=fn((0,hi)),fn((0,lo))
  n=(-math.sin(alpha),-math.cos(alpha));u=(math.cos(alpha),-math.sin(alpha))
  shift=lambda a,z:(a[0]+z*n[0],a[1]+z*n[1])
  pp,qq=shift(p,23),shift(q,23)
  for aa,bb in ((p,pp),(q,qq)):s.line(aa,shift(bb,2),s.thin)
  s.line((pp[0]-6*u[0],pp[1]-6*u[1]),(qq[0]+6*u[0],qq[1]+6*u[1]),s.thin);s.arrow(*pp,*u);s.arrow(*qq,-u[0],-u[1])
  center=shift(((pp[0]+qq[0])/2,(pp[1]+qq[1])/2),1.8)
  # short width labels above extension, suppress overlap at 4.91mm nominal.
  s.c.saveState();s.c.translate(*s.p(*center));s.c.rotate(math.degrees(alpha));s.c.setFont('Drawing',3.5*U/CAP);s.c.drawCentredString(0,0,('4,91*','6,87*')[idx] if mut!='wrong_width' else ('4,91*','5,87*')[idx]);s.c.restoreState()
 # Own analytical coordinate schema (not a worm gear table) specifies positive helix, start/end phase and linear increasing width.
 table(s,(570,617,661,706,760,828),72,[('Станция','Угол','X центра','Ширина','Назначение'),
 ('Начало','0°','19±0,1','4±0,1','Осевой размер'),
 ('А','180°','31,5*','5*','Сечение'),
 ('Б','540°','56,5*','7*','Сечение'),
 ('Конец','720°','69*','8±0,1','Осевой размер')],'Координаты винтового выступа',3.5)
 lines=['Направление правое. Число оборотов 2.','Шаг средней линии 25±0,1.','Ширина растёт линейно по полному углу.','Фаза начала 0°±1° (луч +Y на торце).','Положительный поворот вокруг +X; X=0 — левый торец.']
 if mut=='wrong_hand':lines[0]='Направление левое. Число оборотов 2.'
 for i,q in enumerate(lines):s.text(570,131+9*i,q,3.8,False)
 notes=['1. * Размеры для справок.', '2. Боковые поверхности радиальные.', '    Ширина в таблице измерена вдоль оси.', '3. В сечениях А–А, Б–Б ширина дана', '    на радиальной координате 20,5.', '4. Ra 1,6 — поверхности обеих цапф.', '5. Профиль авторский, не зацепление.', '6. Учебный лист. Не для производства.']
 if mut=='fake_standard':notes[6]='5. Червяк ZA по ГОСТ 2.406-76.'
 for i,q in enumerate(notes):s.text(652,458+9*i,q,3.5,False)
 general_finish(s,tip=(760,30),bracket_tip=(817,26),value='Ra 6,3',brackets=(800,830,27),style=SymbolStyle(width=s.thin))
 form1(s,designation='СПУРВ.0284',name='Вал винтовой профильный',name_size=3.8,material='',scale='2:1',page_format='А1',revision='01',mass_display='',paper_mode=True)
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0284.step',ROOT/'SPURV-0284.pdf')
