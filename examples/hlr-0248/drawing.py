"""Actual BRep cuts, cylinder UV development and local normal sections, educational A1."""
import math,sys,json
from functools import lru_cache
from geometry import *
from check_model import check_model,uv_face
from sheet_style import S,U
from form1_layout import form1
sys.path.append(str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops,sample
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Pln
from centerlines import draw_center
R=json.loads((ROOT/'requirements.json').read_text())
@lru_cache(maxsize=3)
def actual(path,digest):
 s=read(path)
 f=cut_projection(s,1,0,-1,(1,0,0))
 end=hlr(s,(-1,0,0),(0,-1,0))
 uv,_,meta=uv_face(s,20.75)
 normals=[]
 for q,x in zip(SPEC,[21,63]):
  c=ctr(q,x);t=tangent(q,x);rad=V(0,c.y,c.z).normalized();b=t.cross(rad)
  op=BRepAlgoAPI_Section(s.wrapped,gp_Pln(c.toPnt(),t.toDir()),False);op.Build();assert op.IsDone()
  es=cq.Shape.cast(op.Shape()).Edges()
  seg=[[(v.dot(rad),v.dot(b)) for v in [u-c for u in sample(e)]] for e in es]
  r=q[-1];arcs=[p for p in seg if len(p)>10 and max(abs(math.hypot(*v)-r) for v in p)<.0002]
  assert len(arcs)==1,('true normal arc',q)
  loops=closed_loops(seg);assert len(loops)==2
  # §7.10: disconnected material traces demand full cuts. Actual retained halfspace, no mirrored section.
  box=cq.Workplane(cq.Plane(origin=c,xDir=rad,normal=-t)).rect(400,400).extrude(200).val()
  remain=s.intersect(box);assert remain.isValid() and len(remain.Solids())==1 and 0<remain.Volume()<s.Volume()
  # Complement independently computed, partition conservation; no clean that drops valid result.
  other=s.cut(box);assert other.isValid() and len(other.Solids())==1
  assert abs(remain.Volume()+other.Volume()-s.Volume())<.05
  caps=[face for face in remain.Faces() if face.geomType()=='PLANE' and abs(abs(face.normalAt().dot(t))-1)<1e-6 and abs((face.Center()-c).dot(t))<1e-5]
  assert len(caps)==2,'cut-plane material surfaces'
  area=sum(abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(l,l[1:])))/2 for l in loops)
  assert abs(sum(v.Area() for v in caps)-area)<.04
  full=hlr(remain,t.toTuple(),rad.toTuple())
  local={k:[[(p[0]-c.dot(rad),p[1]-c.dot(b)) for p in l] for l in v] for k,v in full.items()}
  aux=hlr(s,rad.toTuple(),t.toTuple())
  normals.append((seg,loops,arcs[0],local,aux,{'cut_plane_x':c.dot(t),'normal':t.toTuple(),'radial':rad.toTuple(),'volume_remain':remain.Volume(),'volume_other':other.Volume(),'volume_original':s.Volume(),'cap_area_exact':sum(v.Area() for v in caps),'cap_area_polygon':area,'cap_faces':len(caps)}))
 return f,end,uv,normals
def oriented(meta):
 t=V(*meta['normal']);rad=V(*meta['radial']);b=t.cross(rad);sign=1 if b.x>0 else -1
 return t.x,b.x,sign
def aux_layout(i,meta):
 tx,bx,_=oriented(meta);off=[(540,105),(700,105)][i]
 def af(p):return (off[0]+tx*p[0]-bx*p[1],off[1]-bx*p[0]-tx*p[1])
 # exact x0 from original center-plane equation q.t·p = q.t·center; c·t = xstation*tx
 x0=meta['cut_plane_x']/tx
 direction=(-tx,bx)
 marks=[(off[0]+a,off[1]+tx/bx*(a-x0)) for a in (-8,96)]
 return af,marks,direction
def normal_layout(i,meta):
 _,_,sign=oriented(meta);cx,cy=[(386,320),(620,320)][i]
 return (cx,cy),lambda p:(cx+sign*p[1],cy+sign*p[0])
def detail_layout(i,meta):
 _,_,sign=oriented(meta);cx,cy=[(507,308),(720,308)][i]
 return (cx,cy),lambda p:(cx+5*sign*p[1],cy+5*sign*p[0])
def angled_mark(s,tip,t,d,side,rev=False):
 dx,dy=d
 if rev:dx,dy=-dx,-dy
 # open thick mark tangent to exact projected line; head at 3 mm from its end
 a=(tip[0]-3*dy,tip[1]+3*dx);b=(tip[0]+3*dy,tip[1]-3*dx)
 tail=(tip[0]-9*dx,tip[1]-9*dy)
 s.line(a,b,.8);s.line(tail,tip,.3);s.arrow(*tip,dx,dy)
 s.text(tail[0]+side*7,tail[1]+(2 if dy<0 else -2),t,7)
def seq(s,pts,fn,width=.6):
 p=[fn(q) for q in pts]
 # single connected stroke, not thousands of independent caps
 path=s.c.beginPath();path.moveTo(*s.p(*p[0]))
 for v in p[1:]:path.lineTo(*s.p(*v))
 s.c.setLineWidth(width*U);s.c.drawPath(path,stroke=1,fill=0)
def outline(s,g,fn):
 for l in g['sharp']+g['silhouette']:seq(s,l,fn)
def hatch(s,loops,fn,box=None):
 path=s.c.beginPath()
 for l in loops:
  p=[fn(q) for q in l];path.moveTo(*s.p(*p[0]))
  for q in p[1:]:path.lineTo(*s.p(*q))
  path.close()
 s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
 # bounded repetitive hatch only; not a projection
 for k in range(0,1450,4):s.line((k,0),(k-594,594),.3)
 s.c.restoreState()
def mark(s,x,y,t,direction):
 s.line((x,y-3),(x,y+3),.8);s.line((x-direction*9,y),(x,y),.3);s.arrow(x,y,direction,0);s.text(x-direction*15,y+3,t,7)
def axis(s,a,b,**kw):draw_center(s,a,b,width=.3,**kw)
def detail(s,seg,loops,arc,i,meta,r,letter,mut):
 # true local normal cut, bounded by artificial (thin break) limits
 (cx,cy),fn=detail_layout(i,meta);corners=[fn((a,b)) for a in (-2,6) for b in (-4,4)];x0=min(p[0] for p in corners);x1=max(p[0] for p in corners);y0=min(p[1] for p in corners);y1=max(p[1] for p in corners)
 # Exact actual section edges cross local clipping sides at physical material boundaries.
 def wave(a,b):
  dx=b[0]-a[0];dy=b[1]-a[1];m=math.hypot(dx,dy);n=max(2,int(m/4))
  return [(a[0]+dx*i/n+(-dy/m)*(.6 if i%2 else -.6),a[1]+dy*i/n+(dx/m)*(.6 if i%2 else -.6)) if i not in (0,n) else (a[0]+dx*i/n,a[1]+dy*i/n) for i in range(n+1)]
 def first_cross(v):
  choices=[]
  for l in seg:
   for a,b in zip(l,l[1:]):
    if (a[1]<=v<b[1]) or (b[1]<=v<a[1]):
     z=a[0]+(b[0]-a[0])*(v-a[1])/(b[1]-a[1])
     if -2<z<6:choices.append(z)
  assert len(choices)==1,choices
  return choices[0]
 w1=wave(fn((first_cross(4),4)),fn((6,4)));w2=wave(fn((6,4)),fn((6,-4)));w3=wave(fn((6,-4)),fn((first_cross(-4),-4)))
 cut=[fn((-2,4))]+w1+w2[1:]+w3[1:]+[fn((-2,-4)),fn((-2,4))]
 s.c.saveState();s.c.clipPath(s.path(cut),stroke=0,fill=0)
 if mut!='missing_detail_hatch':hatch(s,loops,fn)
 for l in seg:
  if mut=='missing_detail_arc' and l is arc:continue
  seq(s,l,fn)
 s.c.restoreState()
 for w in (w1,w2,w3):seq(s,w,lambda p:p,.3)
 s.text(cx,270,letter+' (5:1)',5)
 # true radial arc at local floor; arrow targets arc (not chord).
 q=max(arc,key=lambda v:v[0]);tip=fn(q)
 dx,dy=tip[0]-cx,tip[1]-cy;m=math.hypot(dx,dy);bend=(tip[0]-32*dx/m,tip[1]-32*dy/m)
 s.leader(tip,bend,(bend[0]+16,bend[1]),'R'+('2' if r==1.5 and mut=='wrong_radius' else str(r).replace('.',',').rstrip('0').rstrip(',')))
def render(step,pdf,mutation=None):
 step=Path(step).resolve();f,end,uv,norm=actual(str(step),sha(step));s=S(pdf);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' - '+R['name']);s.rect(20,5,836,589,.6)
 F=lambda p:(80+2*p[0],100-2*p[1]);E=lambda p:(405+2*p[0],100-2*p[1])
 # A–A is a true full cut, hatching only plane-material. End view is real HLR.
 if mutation!='no_main_hatch':hatch(s,closed_loops(f['section']),F)
 outline(s,f['full'],F);outline(s,end,E)
 s.text(168,25,'А–А',7)
 s.hd(80,256,184,164,164,'88' if mutation!='wrong_length' else '89')
 s.vd(66,60,140,80,80,'⌀40')
 s.vd(274,36,164,256,256,'⌀64')
 # horizontal centerline only where no dimensional text; no hidden-line pseudo-sections.
 axis(s,(75,100),(261,100))
 axis(s,(334,100),(476,100))
 # vertical axis break avoids arrow mark overlap.
 axis(s,(405,31),(405,169))
 for y in (28,172):mark(s,405,y,'А',-1 if mutation!='reverse_A' else 1)
 # orientation flat on left, dimension from shaft axis to flat.
 s.hd(345,405,190,100,164,'30')
 s.text(322,97,'+Y',3.5);s.text(363,21,'+Z',3.5)
 s.text(321,106,'0°',3.5)
 # φ direction and beginning of angular coordinates explicitly indicated in notes; not thread lead.
 # Auxiliary view directions from actual end view: observer radial, line direction toward axis.
 for i,(_,_,_,_,aux,meta) in enumerate(norm):
  rad=meta['radial'];v=(-rad[1],-rad[2]);tip=(405+74*v[0],100+74*v[1]);tail=(tip[0]+12*v[0],tip[1]+12*v[1])
  s.line(tail,tip,.3);h=2.7 if mutation=='short_view_arrow' else 5.2;w=h*math.tan(math.radians(9));base=(tip[0]+h*v[0],tip[1]+h*v[1]);s.poly([tip,(base[0]-w*v[1],base[1]+w*v[0]),(base[0]+w*v[1],base[1]-w*v[0])],fill=1);s.text(tail[0]+(-10 if i else 7),tail[1]+(5 if i else -3),['Е','Ж'][i],7)
  af,marks,direction=aux_layout(i,meta)
  if mutation!='missing_aux_view':outline(s,aux,af)
  letter=['Б','Д'][i]
  for j,point in enumerate(marks):angled_mark(s,point,letter,direction,(-1 if j==0 else 1),mutation=='reverse_normal_cut')
  s.text([584,744][i],55,['Е (1:1)','Ж (1:1)'][i],7)
 # projected exact cylindrical section trace; radial reading direction declared in TT.
 if mutation!='missing_cyl_trace':s.circle(405,100,40 if mutation=='wrong_cyl_trace' else 41.5,.3,dash=[3,2])
 for theta in (() if mutation=='missing_cyl_trace' else (135,315)):
  a=math.radians(theta);v=(-math.cos(a),-math.sin(a));tip=(405+41.5*v[0],100+41.5*v[1]);tail=(405+30*v[0],100+30*v[1])
  s.arc(405,100,41.5,180-theta-4,8,.8)
  s.line(tail,tip,.3);s.arrow(*tip,*((-v[0],-v[1]) if mutation=='reverse_cyl' else v));s.text(tail[0]-8*v[1],tail[1]+8*v[0]+1.5,'И',5)
 # projected native end view, no redundant name where in direct projection relation

 # True cylindrical surface section developed with exact topology. No invented projected feature edges.
 C=lambda p:(80+2*p[0],523-2*p[1])
 if mutation=='wrong_developed_radius':C=lambda p:(80+2*p[0],523-2*p[1]*20/20.75)
 if mutation!='no_cyl_hatch':hatch(s,[uv],C)
 seq(s,uv,C)
 s.text(168,246,'И–И',7)
 # fig 68: closed circle and horizontal continuation at lowest tangent, right-pointing arrow (diameter 5 mm)
 if mutation!='missing_unwrap_sign':
  s.circle(186,244,2.7,.3);s.line((186,246.7),(194,246.7),.3)
  s.line((191.5,244.3),(194,246.7),.3);s.line((191.5,249.1),(194,246.7),.3)
 s.text(168,254,'Цилиндрическое сечение ⌀41,5*  (2:1)',3.5)
 s.text(69,526,'0°',3.5);s.text(68,263,'360°',3.5)
 # Identify groove by actual *void* point via short callout on open unwrapped patch; not radius dimension.
 for q,xc,addr in [(SPEC[0],21,'К1'),(SPEC[1],63,'К2')]:
  c=ctr(q,xc);phi=math.atan2(c.z,c.y)%(2*math.pi);u=20.75*phi
  choices=[(x,v) for x,v in uv if abs(v-u)<.2 and abs(x-xc)<4]
  assert choices
  hit=(min if addr=='К1' else max)(choices,key=lambda p:p[0]);tip=C(hit)
  bend=(56,tip[1]+12) if addr=='К1' else (279,tip[1]+12)
  shelf=(37,bend[1]) if addr=='К1' else (300,bend[1])
  s.leader(tip,bend,shelf,addr if mutation!='swap_addresses' else ('К2' if addr=='К1' else 'К1'))
 # normal removed sections in explicitly defined planes; actual section loops for whole plane.
 for i,(seg,loops,arc,full,aux,meta) in enumerate(norm):
  (cx,cy),fn=normal_layout(i,meta)
  if mutation!='no_normal_hatch':hatch(s,loops,fn)
  if mutation=='normal_only_section':
   for l in seg:seq(s,l,fn)
  else:outline(s,full,fn)
  ident=['В','Г'][i];s.circle(cx,cy,4,.3);sign=(-1 if i==0 else 1);p=(cx+2.8284,cy+sign*2.8284);b=(cx+18,cy+sign*22);e=(cx+36,b[1]);s.line(p,b,.3);s.line(b,e,.3);s.text(cx+27,b[1]-2,ident,5)
  s.text(cx-12,237,['Б–Б (1:1)','Д–Д (1:1)'][i],7)
  s.text(cx-12,245,['x=21; φ=195°','x=63; φ=80°'][i],3.5)
  s.text(cx-12,252,['Нормальный разрез К1','Нормальный разрез К2'][i],3.5)
  detail(s,seg,loops,arc,i,meta,SPEC[i][-1],ident,mutation)
 # parameter table from explicit requirements. No fake production tolerances.
 cols=[321,351,426,505,568,631,703,821];y=407
 s.text(570,399,'Параметры винтовых канавок',5)
 rows=[['Адрес','Начало x','Конец x','Шаг','Знак φ','Начало φ','Профиль'],['К1','10','32','24','+','30°','В'],['К2','50','76','36','–','210°','Г']]
 if mutation=='wrong_pitch':rows[1][3]='25'
 if mutation=='swap_hands':rows[1][4],rows[2][4]=rows[2][4],rows[1][4]
 if mutation=='wrong_phase':rows[2][5]='200°'
 if mutation=='wrong_end':rows[2][2]='75'
 if mutation=='fake_thread':rows[1][6]='М40'
 for x in cols:s.line((x,y),(x,y+33),.3)
 for i in range(4):s.line((cols[0],y+11*i),(cols[-1],y+11*i),.3)
 for i,row in enumerate(rows):
  for j,word in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+7+11*i,word,3.5)
 notes=['1. * Размер для справок.','2. X — от левого торца; φ=0° — наружная лыска (+Y).','    Угол φ возрастает от +Y к +Z. Сечение И–И:','    шов φ=0° (360°), взгляд радиально от оси.','3. Начало и конец — координаты центролиний канавок.','    Знак φ определяет направление при росте X.','    Центролинии лежат на цилиндре ⌀40.','4. Радиусы профилей заданы в нормальных плоскостях.','    Концы канавок — плоскости, нормальные к центролиниям.','    Разрез Б–Б: x=21; Д–Д: x=63; плоскости нормальные.','5. Материал, допуски, шероховатость и технология не заданы.','6. Канавки не резьбовые. Учебная геометрия.','    Не для производства.']
 for i,line in enumerate(notes):
  if mutation=='missing_axis_radius' and 'Центролинии лежат' in line:continue
  if mutation=='missing_cap_rule' and 'Концы канавок' in line:continue
  s.text(321 if mutation=='tt_old_position' else 718,(460+i*9) if mutation=='tt_old_position' else (449+i*6.5),line,3.5,False)
 form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',audit_mutation=mutation)
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0248.step',ROOT/'SPURV-0248.pdf')
