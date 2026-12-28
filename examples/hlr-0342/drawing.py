"""One A1, actual first-angle views and four true full cuts; §9.6 longitudinal hatch distinction."""
from functools import lru_cache
import math
from pathlib import Path
from geometry import ROOT,R,read,views,closed_loops
from check_model import sha
from sheet_style import S,U
from form1_layout import form1
from centerlines import draw_center
F=lambda q:(100+2*q[0],100-2*q[1])
T=lambda q:(100+2*q[0],310-2*q[1])
A=lambda q:(500+2*q[0],125-2*q[1])
B=lambda q:(500+2*q[0],235-2*q[1])
C=lambda q:(100+2*q[0],400-2*q[1])
D=lambda q:(450+2*q[0],400-2*q[1])
MAP={'F':F,'T':T,'A':A,'B':B,'C':C,'D':D}
@lru_cache(maxsize=3)
def actual(path,digest):return views(read(path))
def outline(s,g,fn):
 seen=set()
 for row in g['sharp']+g['silhouette']:
  for a,b in zip(row,row[1:]):
   p,q=fn(a),fn(b);k=tuple(sorted((tuple(round(v,5) for v in p),tuple(round(v,5) for v in q))))
   if k not in seen and math.dist(p,q)>1e-8:s.line(p,q,.6);seen.add(k)
def clipped_base(loop):
 # Sutherland-Hodgman clip of the actual BRep section loop against Z<=8.
 # No invented boundary/contour is stroked; this region is only the hatch clip.
 pts=list(loop[:-1]);out=[]
 for a,b in zip(pts,pts[1:]+pts[:1]):
  ain=a[1]<=8+1e-8;bin=b[1]<=8+1e-8
  if ain!=bin:
   t=(8-a[1])/(b[1]-a[1]);out.append((a[0]+t*(b[0]-a[0]),8))
  if bin:out.append(b)
 pp=[]
 for q in out:
  if not pp or math.dist(q,pp[-1])>1e-7:pp.append(q)
 if math.dist(pp[0],pp[-1])>1e-7:pp.append(pp[0])
 assert abs(abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(pp,pp[1:])))/2-1040)<.001
 return pp
def section(s,g,fn,name,mut):
 loops=closed_loops(g['section'])
 if mut!='no_'+name+'_hatch':
  path=s.c.beginPath()
  # §9.6: actual full cut geometry unchanged; only longitudinal rib material is excluded from hatch.
  if name in ('C','D') and mut!='hatch_'+name+'_rib':
   # Confirm the complete true section contains one base+rib loop; base subarea exactly actual below Z8.
   assert len(loops)==1
   pp=[fn(q) for q in clipped_base(loops[0])]
   path.moveTo(*s.p(*pp[0]))
   for q in pp[1:]:path.lineTo(*s.p(*q))
   path.close()
  elif name in ('A','B') and mut=='no_'+name+'_rib_hatch':
   # Actual deliberately damaged mutant: only part of section below Z8 hatched.
   for lo,hi in ((0,28),(52,80)) if name=='A' else ((0,27),(53,80)):
    pp=[fn(q) for q in [(lo,0),(hi,0),(hi,8),(lo,8),(lo,0)]]
    path.moveTo(*s.p(*pp[0]))
    for q in pp[1:]:path.lineTo(*s.p(*q))
    path.close()
  else:
   for l in loops:
    pp=[fn(q) for q in l];path.moveTo(*s.p(*pp[0]))
    for q in pp[1:]:path.lineTo(*s.p(*q))
    path.close()
  if mut=='hatch_window' and name=='A':
   pp=[fn(q) for q in [(28,0),(52,0),(52,8),(28,8),(28,0)]]
   path.moveTo(*s.p(*pp[0]))
   for q in pp[1:]:path.lineTo(*s.p(*q))
   path.close()
  s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
  for k in range(0,1440,3):s.line((k,0),(k-594,594),.3)
  s.c.restoreState()
 if mut==name+'_section_only':
  for l in loops:
   for p,q in zip(l,l[1:]):s.line(fn(p),fn(q),.6)
 else:outline(s,g['full'],fn)
def xy(c,v,t):return (c[0]+v[0]*t,c[1]+v[1]*t)
MARKS=[((174,139),(-1,0),'А',(195,138),(0,-1)),((174,322),(-1,0),'А',(195,330),(0,1)),
       ((288,139),(-1,0),'Б',(309,138),(0,-1)),((288,322),(-1,0),'Б',(309,330),(0,1)),
       ((87,286),(0,-1),'В',(80,307),(-1,0)),((373,286),(0,-1),'В',(380,307),(1,0)),
       ((87,174),(0,-1),'Г',(80,195),(-1,0)),((373,174),(0,-1),'Г',(380,195),(1,0))]
def direction(s,tip,d,lab,pos,o,short=False):
 L=2.7 if short else 5.2;base=xy(tip,d,-L);e=(-d[1],d[0]);w=L*math.tan(math.radians(17.5/2))
 s.line(xy(tip,o,2.5),xy(tip,o,-5.5),.8);s.line(xy(tip,d,-16),tip,.6)
 s.poly([tip,xy(base,e,w),xy(base,e,-w)],fill=1);s.text(*pos,lab,7)
HD=[('F',100,360,116,100,100,'130',False),
    ('T',252,324,194,204,204,'36',False),
    ('C',124,336,350,366,366,'106',False),
    ('D',490,674,346,362,362,'92',False)]
VD=[('T',75,150,310,100,100,'80',False),('F',80,84,100,100,100,'8',False),
    ('T',342,204,256,324,324,'26',False),
    ('T',94,283,289,124,124,'3',True),('T',329,281,291,336,336,'5',True),
    ('T',128,166,182,140,140,'8',False),('T',336,168,180,324,324,'6',True),
    ('C',375,366,384,336,336,'9',False),('D',720,362,384,674,674,'11',False)]
def short_v(s,x,a,b,xa,xb,label):
 for y,z in ((a,xa),(b,xb)):s.line((z,y),(x+(-2 if x<z else 2),y),.3)
 s.line((x,a-6),(x,b+6),.3);s.arrow(x,a,0,1);s.arrow(x,b,0,-1)
 s.dtext(x-1.8,a-9,label,True)
LEADS=[(T((37+12/math.sqrt(2),40+12/math.sqrt(2))),(205,191),(237,191),'⌀24'),
       (T((8-3/math.sqrt(2),7-3/math.sqrt(2))),(91,331),(130,331),'4×⌀6')]
ADDRESS_LEAD=(T((76,27)),(235,264),(198,264),'W2')
CENTER_LEADS=[(T((37,40)),(140,213),(118,213),'W1'),((230,286),(210,275),(180,275),'R1'),((230,174),(210,156),(180,156),'R2')]
def center_leader(s,tip,bend,end,label):
 s.line(tip,bend,.3);s.line(bend,end,.3);s.text((bend[0]+end[0])/2,bend[1]-1.5,label,3.5)
TABLE=[('Адрес','X','Y','Отсчёт'),('W1','37','40','центр'),('W2','76','27','левый передний угол'),
       ('R1','12','12','начало / ось'),('R2','20','68','начало / ось'),
       ('H1','8','7','центр'),('H2','122','7','центр'),('H3','8','73','центр'),('H4','122','73','центр')]
NOTES=['1. Координаты — в мм.', '    Ширины рёбер заданы по Y', '    в крайних сечениях x=const.', '2. В–В и Г–Г: продольные рёбра', '    не штрихуются.', '3. Материал, допуски, посадки,', '    шероховатость и технология', '    не заданы.', '4. Учебная КД. Не для производства.']
AXES=[]
for x,y,r in ((37,40,12),(8,7,3),(122,7,3),(8,73,3),(122,73,3)):
 c=T((x,y));ext=2*r+3
 AXES.extend([((c[0]-ext,c[1]),(c[0]+ext,c[1]),(c,)),((c[0],c[1]-ext),(c[0],c[1]+ext),(c,))])
AXES.extend([((118,286),(342,286),()),((134,174),(330,174),())])
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' - '+R['name']);s.rect(20,5,836,589,.6)
 gs=actual(str(Path(step).resolve()),sha(step))
 for name in ('F','T'):outline(s,gs[name],MAP[name])
 for name in ('A','B','C','D'):
  g=gs['A'] if mut=='wrong_B_plane' and name=='B' else gs[name]
  fn=(lambda q:(500+3*q[0],235-3*q[1])) if mut=='wrong_B_scale' and name=='B' else MAP[name]
  section(s,g,fn,name,mut)
 for p,lab in [((580,72),'А–А'),((580,182),'Б–Б'),((235,337),'В–В'),((580,333),'Г–Г')]:s.text(*p,lab,7)
 for tip,d,lab,pos,o in MARKS:direction(s,tip,tuple(-v for v in d) if mut=='reverse_A' and lab=='А' else d,lab,pos,o,mut=='old_view_head' and lab=='А')
 for a,b,anchors in AXES:
  if mut!='missing_axes':draw_center(s,a,b,anchors=anchors,width=.3)
 for i,(name,l,r,y,ya,yb,label,short) in enumerate(HD):s.hd(l,r,y,ya,yb,'99' if mut==f'hd{i}' else label,short=short)
 for i,(name,x,a,b,xa,xb,label,short) in enumerate(VD):
  (short_v if short else lambda s,*args:s.vd(*args))(s,x,a,b,xa,xb,'99' if mut==f'vd{i}' else label)
 for i,(tip,bend,end,label) in enumerate(LEADS):s.leader(tip,bend,end,'⌀25' if mut=='wrong_diameter' and i==0 else label)
 s.leader(*ADDRESS_LEAD[:-1],'W1' if mut=='wrong_window_address' else ADDRESS_LEAD[-1])
 for i,(tip,bend,end,label) in enumerate(CENTER_LEADS):center_leader(s,tip,bend,end,'R2' if mut=='wrong_rib_address' and i==1 else label)
 cols=[100,152,196,240,385];y0=435;dy=9
 for i in range(10):s.line((cols[0],y0+dy*i),(cols[-1],y0+dy*i),.3)
 for x in cols:s.line((x,y0),(x,y0+9*dy),.3)
 for i,row in enumerate(TABLE):
  for j,w in enumerate(row):s.text((cols[j]+cols[j+1])/2,y0+6.5+dy*i,'38' if mut=='wrong_coordinate' and (i,j)==(1,1) else w,3.5)
 s.text(100,428,'Координаты, мм',5,False);s.text(100,526,'Начало — левый передний нижний угол.',3.5,False)
 s.text(100,534,'X вправо, Y вглубь, Z вверх.',3.5,False)
 for i,w in enumerate(NOTES):s.text(718 if mut!='old_TT_position' else 600,451+i*6.5,w,3.5,False)
 if mut=='invented_Ra':s.rough(770,25,'6,3')
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',audit_mutation=mut);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0342.step',ROOT/'SPURV-0342.pdf')
