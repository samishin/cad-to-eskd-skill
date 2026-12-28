import math
from pathlib import Path
from functools import lru_cache
from geometry import ROOT,R,views,read,sha,closed_loops,frame,V
from sheet_style import S,U,CAP
from form1_layout import form1
T=lambda q:(175+2*q[0],170-2*q[1])
F=lambda q:(175+2*q[0],343-2*q[1])
A=lambda q:(415+5*q[0],246-5*q[1])
def to_p(v):return (v.x,-v.y)
@lru_cache(maxsize=3)
def actual(path,digest):return views(read(path))
def outline(s,g,fn):
 seen=set()
 for l in g['sharp']+g['silhouette']:
  for a,b in zip(l,l[1:]):
   if math.dist(a,b)<1e-8:continue
   p,q=fn(a),fn(b);k=tuple(sorted((tuple(round(v,5) for v in p),tuple(round(v,5) for v in q))))
   if k not in seen:s.line(p,q,.6);seen.add(k)
def direction_arrow(s,tip,d,length=16,head=5.2):
 x,y=tip;dx,dy=d;half=math.tan(math.radians(9))*head
 s.line((x-length*dx,y-length*dy),tip,.3)
 s.poly([tip,(x-head*dx-half*dy,y-head*dy+half*dx),(x-head*dx+half*dy,y-head*dy-half*dx)],fill=1)
def add(a,b,k=1):return a[0]+k*b[0],a[1]+k*b[1]
def along_data(c,t,n,length,side,offset,sign):
 # true corresponding lateral boundary of straight end and its two finite ends
 p0=T((c+n*(side*1.2)).toTuple()[:2]);p1=T((c+n*(side*1.2)+t*(sign*length)).toTuple()[:2])
 d=(sign*t.x,-sign*t.y);out=(side*n.x,-side*n.y)
 q0=add(p0,out,offset);q1=add(p1,out,offset)
 return p0,p1,q0,q1,d,out
def along_dim(s,data,label):
 p0,p1,q0,q1,d,out=data
 for p,q in ((p0,q0),(p1,q1)):s.line(p,add(q,out,2),.3)
 s.line(q0,q1,.3);s.arrow(*q0,-d[0],-d[1]);s.arrow(*q1,*d)
 # Text baseline above dimension, readable from bottom/right.
 dx,dy=d
 if dx<0:dx,dy=-dx,-dy
 # vertical near +90deg should read from right; local up perpendicular
 ux,uy=dy,-dx
 mid=((q0[0]+q1[0])/2+1.6*ux,(q0[1]+q1[1])/2+1.6*uy)
 s.c.saveState();s.c.translate(*s.p(*mid));s.c.rotate(-math.degrees(math.atan2(dy,dx)))
 s.c.setFont('Drawing',3.5*U/CAP);s.c.drawCentredString(0,0,label);s.c.restoreState()
def gap_actual(step):
 import cadquery as cq
 ss=read(step);f=next(f for f in ss.Faces() if f.geomType()=='PLANE' and abs(f.Center().z-8)<1e-6 and f.Area()>1000)
 z=V(0,0,8);n=V(-1,0,0)
 q=cq.Edge.makeLine(z,z+n*70).intersect(f);q=sorted(tuple(sorted(((e.startPoint()-z).dot(n),(e.endPoint()-z).dot(n)))) for e in q.Edges())
 assert len(q)==2
 return q[1][0],q[0][1]
def render(step,pdf,mut=None):
 s=S(pdf,paper_mode=True);s.w,s.h=594,420;s.c.setPageSize((594*U,420*U));s.c.setTitle(R['designation']+' - '+R['name']+' - 01')
 s.rect(20,5,589,415,.6)
 f,e,a=actual(str(Path(step).resolve()),sha(step));outline(s,f,T);outline(s,e,F)
 loops=closed_loops(a['section']);assert len(loops)==1
 if mut!='no_hatch':
  p=s.c.beginPath()
  for l in loops:
   pp=[A(q) for q in l];p.moveTo(*s.p(*pp[0]))
   for q in pp[1:]:p.lineTo(*s.p(*q))
   p.close()
  s.c.saveState();s.c.clipPath(p,stroke=0,fill=0,fillMode=0)
  for k in range(0,1100,3):s.line((k,0),(k-420,420),.3)
  s.c.restoreState()
 for l in loops:
  for q,r in zip(l,l[1:]):s.line(A(q),A(r),.6)
 # Explicit plane normal located on the outer straight segment.
 c0,t0,n0=frame(0);c1,t1,n1=frame(math.radians(810));p=c1+t1*50
 center=T(p.toTuple()[:2]);nn=to_p(n1);d=to_p(-t1)
 s.text(415,190,'А–А (5:1)' if mut!='bad_cut_label' else 'Б–Б (5:1)',7)
 for sign in (-1,1):
  tip=add(center,nn,sign*10);out=(nn[0]*sign,nn[1]*sign)
  trace=6 if mut=='short_trace' else 8
  s.line(add(tip,out,2.5),add(tip,out,-(trace-2.5)),.8)
  direction_arrow(s,tip,d if mut!='reverse_cut' else (-d[0],-d[1]),12)
  s.text(tip[0]+9,tip[1]-3 if sign==-1 else tip[1]+5,'А',7)
 s.hd(409,421,261,246,246,'2,4' if mut!='wrong_width' else '2,5')
 s.vd(438,206,246,421,421,'8' if mut!='wrong_height' else '9')
 # Two length dimensions on real straight boundaries, not rotated bounding box proxies.
 along_dim(s,along_data(c0,t0,n0,12,1,13,-1),'58' if mut=='swap_end_values' else '12')
 along_dim(s,along_data(c1,t1,n1,58,-1,22,1),'12' if mut=='swap_end_values' else '58')
 # Actual reference radial clearance at alpha=180° between first and second turns.
 r2,r1=gap_actual(step);x0,x1=175-2*r2,175-2*r1
 if mut=='wrong_gap_address':x0+=2
 s.line((x0,170),(x1,170),.3);s.arrow(x0,170,-1,0);s.arrow(x1,170,1,0);s.dtext((x0+x1)/2,168.3,'9,6*' if mut!='wrong_gap_value' else '9,8*')
 # Origin, zero ray and direction of increasing angle; construction line only.
 s.line((167,170),(183,170),.3);s.line((175,162),(175,178),.3)
 s.line((183,170),(223,170),.3);s.text(180,158,'O',5)
 s.text(198,167,'0°',3.5)
 radius=17;angles=(0,50) if mut!='reverse_alpha' else (0,-50)
 for i in range(20):
  def p_at(k):
   z=math.radians(angles[0]+(angles[1]-angles[0])*k/20);return (175+radius*math.cos(z),170-radius*math.sin(z))
  s.line(p_at(i),p_at(i+1),.3)
 th=math.radians(angles[1]);dd=(-math.sin(th),-math.cos(th))
 if mut=='reverse_alpha':dd=(-dd[0],-dd[1])
 s.arrow(*p_at(20),*dd);s.text(186,147,'α',5)
 # Secondary facade: actual direction arrow on plan and labeled view below.
 direction_arrow(s,(175,279),(0,-1) if mut!='reverse_view' else (0,1));s.text(188,294,'Б',7);s.text(175,315,'Б',7)
 # Explicit parameter definition; reference pitch is redundant only as reference.
 xs=[330,395,580];ys=[42,58,75,92,109,126]
 s.text(455,35,'Параметры средней линии спирали',7)
 for y in ys:s.line((xs[0],y),(xs[-1],y),.3)
 for x in xs:s.line((x,ys[0]),(x,ys[-1]),.3)
 s.text(362.5,53,'Параметр',3.5);s.text(487.5,53,'Значение',3.5)
 rows=[('Уравнение','r = 24 + α/30, мм' if mut!='wrong_formula' else 'r = 24 + α/31, мм'),('Пределы α','0...810°' if mut!='wrong_turns' else '0...780°'),('Направление','Против часовой стрелки от внутреннего конца' if mut!='wrong_direction' else 'По часовой стрелке от внутреннего конца'),('Радиальный шаг*','12 мм' if mut!='wrong_pitch' else '11 мм')]
 for y,(lab,val) in zip((69,86,103,120),rows):s.text(362.5,y,lab,3.5);s.text(487.5,y,val,3.5)
 notes=['1. * Размеры для справок.','2. α отсчитывается от луча O—0° в градусах.','    Средняя линия — по таблице.','    Зазор указан на луче α=180°.','3. Концы прямые и касательные','    в начале и конце средней линии.','4. Материал, допуски, Ra, технология','    не заданы.','5. Момент, жесткость, ресурс не заданы.','6. Учебная геометрия.','    Не для производства.']
 if mut=='bad_TT':notes[4]='3. Концы не касательные.'
 for i,line in enumerate(notes):s.text(320 if mut=='old_TT_position' else 470,282+i*6.5,line,3.5,False)
 if mut=='mask_gap':
  s.c.saveState();s.c.setFillColorRGB(1,1,1);s.c.rect(*s.p(x0+3,170.5),4*U,1*U,stroke=0,fill=1);s.c.restoreState()
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А2',revision='01',mass_display='',audit_mutation=mut);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0278.step',ROOT/'SPURV-0278.pdf')
