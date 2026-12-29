"""One-sheet teaching proof for the keyed ring, with an independent section check."""
from hashlib import sha256
import math
import fitz
from assembly_sheet import Sheet,U
from cross_channel_sheet import chain,width_dim,height_dim
from form1_layout import form1,verify_form1
from keyed_ring_geometry import NOMINAL
TRACE=((74.,71.5,81.5),(270.,262.5,272.5))
N={
(338,72):"Кольцо: ⌀84 × 12; центральное отверстие ⌀36 сквозное.",
(338,83):"Расточка ⌀42, глубина 3 от верхней плоскости.",
(338,94):"Паз: ширина 5, дно на Y=24 от центра, сквозной.",
(338,105):"7 × ⌀4 сквозных на ⌀64. Устья ⌀6 × 90° сверху.",
(338,116):"Ось первого отверстия 15° от +X к +Y; шаг 360°/7.",
(338,127):"Нуль угла задаётся перпендикуляром к оси паза.",
(338,155):"Материал, допуски и Ra не назначены.",
(338,166):"Учебная деталь. Для изготовления не выпускать.",
(64,364):"А–А проходит между отверстиями. Разрез построен по повторно импортированному STEP.",
}
def entry(use_inner=False):
 angle=math.radians(15)
 center=(172+64*math.cos(angle),134-64*math.sin(angle))
 dx,dy=2**-.5,-2**-.5
 radius=4 if use_inner else 6
 return (center[0]+radius*dx,center[1]+radius*dy),(dx,dy)

def join(es):
 a=list(es);p=a.pop(0)
 while a:
  for i,q in enumerate(a):
   if q[0]==p[-1]:p=p+a.pop(i)[1:];break
   if q[-1]==p[-1]:p=p+a.pop(i)[-2::-1];break
  else:raise ValueError("RING_WIRE")
 return p
def check_req(req):
 if (req.get("designation")!="СПУРВ.0050" or req.get("name")!="Кольцо датчика"
     or req.get("nominal")!=NOMINAL or req.get("manufacturing_release_allowed") is not False
     or any(req.get(k,"missing") is not None for k in ("material","tolerances","roughness"))):
  raise ValueError("RING_REQUIREMENTS")

def draw(path,geometry,req,mutation="",alternate=None):
 check_req(req)
 s=Sheet(path,594,420);s.rect(20,5,589,415,.6)
 s.text(297,25,"Кольцо датчика. Угловой индекс и разрез",5)
 x,y=172,134; scale=2
 def point(a,b):return x+scale*a,y-scale*b
 def circle(a,b,r,w):
  s.c.setLineWidth(w*U);s.c.circle(*s.p(a,b),r*U)
 circle(x,y,84,.58)
 s.c.setDash([6*U,2*U,1*U,2*U]);circle(x,y,64,.21);s.c.setDash()
 for r,w in ((18,.34),(21,.55)):
  a=math.degrees(math.asin(2.5/r))
  s.c.setLineWidth(w*U)
  s.c.arc((x-r*2)*U,(420-y-r*2)*U,(x+r*2)*U,(420-y+r*2)*U,90+a,360-2*a)
 notch=[point(-2.5,math.sqrt(18**2-2.5**2)),point(-2.5,24),point(2.5,24),point(2.5,math.sqrt(18**2-2.5**2))]
 if mutation!="no_key":
  for p,q in zip(notch,notch[1:]):s.line(p,q,.55)
 width_dim(s,167,177,78,86,"5")
 chain(s,(172,43),(172,67))
 # Local blank region: preserve the original lower axis dash origin/phase.
 s.c.saveState();s.c.clipPath(s.path([(171,83.6),(173,83.6),(173,223),(171,223)]),stroke=0,fill=0)
 chain(s,(172,75),(172,222));s.c.restoreState()
 chain(s,(83,134),(261,134))
 for a,b in (alternate if mutation=="rotate_holes" else geometry)["holes"]:
  u,v=point(a,b);circle(u,v,4,.48);circle(u,v,6,.26)
  chain(s,(u-8,v),(u+8,v));chain(s,(u,v-8),(u,v+8))
 s.text(274,127,"+X",3.9);s.text(174,38,"+Y",3.9)
 trace=117.435581 if mutation=="shift_trace" else y
 for a,lo,hi in TRACE:
  reverse=mutation=="reverse_trace"
  sign=-1 if reverse else 1
  s.line((lo,trace),(hi,trace),.75)
  s.line((a,trace),(a,trace+sign*8),.25)
  s.arrow(a,trace+sign*8,0,sign)
  s.text(a+(5 if a>172 else -5),trace+9,"Б" if mutation=="wrong_trace_label" and a==270 else "А",7.6)
 tip,(dx,dy)=entry(mutation=="wrong_mouth")
 elbow=(268,85)
 s.line(tip,elbow,.24);s.line(elbow,(305,85),.24)
 s.arrow(*tip,-dx,-dy)
 s.text(270,83.5,"7 × ⌀6 × 90°",3.8,False)
 s.text(172,228,"Вид сверху (2:1)",4.3)
 # A–A uses one of three independently reimported BREP cuts.
 for w in (alternate if mutation=="notched_section" else geometry)["axial_wires"]:
  pp=[(300+5*a,264+5*(12-b)) for a,b in join(w)]
  for k in range(int(min(a+b for a,b in pp))+1,int(max(a+b for a,b in pp)),5):
   q=[]
   for (a,b),(c,d) in zip(pp,pp[1:]):
    p,t=a+b,c+d
    if p<=k<t or t<=k<p:
     f=(k-p)/(t-p);q.append((a+f*(c-a),b+f*(d-b)))
   q.sort()
   for i in range(0,len(q)-1,2):s.line(q[i],q[i+1],.20)
  s.poly(pp,.55)
 chain(s,(300,257),(300,267));chain(s,(300,274),(300,333))
 s.text(300,248,"А–А (5:1)",7.6)
 width_dim(s,210,390,343,324,"⌀36")
 width_dim(s,90,510,352,324,"⌀84")
 width_dim(s,195,405,273,268,"⌀42")
 height_dim(s,264,324,532,510,"12")
 height_dim(s,264,279,63,90,"3")
 for (a,b),t in N.items():s.text(a,b,t,3.8,False)
 form1(s,designation=req["designation"],name=req["name"],material="Не задан",scale="2:1",page_format="А2",revision="",auxiliary=False)
 s.finish()
def audit(path,geometry,req,linked=True):
 check_req(req)
 with fitz.open(path) as d:
  p,=d
  paths=p.get_drawings()
  near=lambda a,b:max(abs(x-y) for x,y in zip(a,b))<.035
  def pt(v):return (v.x/U,v.y/U)
  for a,b in geometry["holes"]:
   u,v=172+2*a,134-2*b
   for r in (4,6):
    if sum(len(g["items"])==4 and all(e[0]=="c" for e in g["items"]) and
           near(tuple(z/U for z in g["rect"]),(u-r,v-r,u+r,v+r)) for g in paths)!=1:
     raise ValueError("RING_PDF_PHASE")
  def has(g,a,b):
   return any((near(a,pt(e[1])) and near(b,pt(e[2]))) or
              (near(a,pt(e[2])) and near(b,pt(e[1]))) for e in g["items"] if e[0]=="l")
  def vector(a,b,width):
   return any(g["width"] is not None and abs(g["width"]/U-width)<.03 and has(g,a,b) for g in paths)
  def filled_triangle(tip,direction):
   tx,ty=tip;dx,dy=direction
   x,y=tx-2.7*dx,ty-2.7*dy
   return any(g["type"]=="f" and len(g["items"]) in (2,3) and
              has(g,tip,(x-.55*dy,y+.55*dx)) and
              has(g,(x-.55*dy,y+.55*dx),(x+.55*dy,y-.55*dx)) for g in paths)
  def label(x,y,t,left=6,right=6):
   box=fitz.Rect((x-left)*U,(y-(8.5 if t.startswith("А") else 4.5))*U,(x+right)*U,(y+1.5)*U)
   return " ".join(p.get_textbox(box).split())==t
  if linked:
   for a,lo,hi in TRACE:
    if not (vector((lo,134),(hi,134),.75) and vector((a,134),(a,142),.25)
            and filled_triangle((a,142),(0,1))
            and label(a+(5 if a>172 else -5),143,"А")):
     raise ValueError("RING_PDF_TRACE")
   if not label(300,248,"А–А (5:1)",27,27):
    raise ValueError("RING_PDF_TRACE")
   tip,(dx,dy)=entry()
   if not (vector(tip,(268,85),.24) and vector((268,85),(305,85),.24)
           and filled_triangle(tip,(-dx,-dy))
           and label(270,83.5,"7 × ⌀6 × 90°",1,35)):
    raise ValueError("RING_PDF_MOUTH")
  for a,b in [((167,86),(177,86)),((167,86),(167,98.35)),((177,86),(177,98.35))]:
   if not any(d["width"] and abs(d["width"]/U-.55)<.03 and has(d,a,b) for d in paths):
    raise ValueError("RING_PDF_KEY")
  for w in geometry["axial_wires"]:
   pp=[(300+5*a,264+5*(12-b)) for a,b in join(w)]
   if sum(v["width"] and abs(v["width"]/U-.55)<.03 and
          all(has(v,a,b) for a,b in zip(pp,pp[1:]) if not near(a,b)) for v in paths if v["width"])!=1:
    raise ValueError("RING_PDF_SECTION")
  for (x,y),t in N.items():
   r=fitz.Rect((x-1)*U,(y-4.5)*U,(583 if x>200 else 400)*U,(y+2)*U)
   if " ".join(p.get_textbox(r).split())!=t:raise ValueError("RING_PDF_NOTE")
  verify_form1(p,page_format="А2",designation=req["designation"],name=req["name"],scale="2:1",material="Не задан")
  # Exact selected key width address and gap: a broad text box can extract an
  # overlapping old numeral. Require the actual new baseline, line and arrows.
  tx=[q for q in p.get_texttrace() if ''.join(chr(c[0]) for c in q['chars'])=="5" and
      near(((q['bbox'][0]+q['bbox'][2])/2/U,q['chars'][0][2][1]/U),(172,76.4))]
  if len(tx)!=1 or not all(vector(a,b,.24) for a,b in
      (((167,86),(167,76)),((177,86),(177,76)),((167,78),(177,78)))) or not (
      filled_triangle((167,78),(-1,0)) and filled_triangle((177,78),(1,0))):
   raise ValueError("RING_PDF_DIMENSION_CLEAR_ADDRESS")
  ext=p.get_drawings(extended=True)
  ci=[i for i,q in enumerate(ext) if q['type']=='clip' and near(tuple(v/U for v in q['scissor']),(171,83.6,173,223))]
  if len(ci)!=1 or ci[0]+1>=len(ext):
   raise ValueError("RING_PDF_DIMENSION_CLEAR_AXIS")
  clip,axis=ext[ci[0]:ci[0]+2]
  if axis.get('level')!=clip['level']+1 or not has(axis,(172,75),(172,222)) or abs(axis['width']/U-.20)>.001 or axis['dashes']!='[ 14.17323 3.685039 2.834646 3.685039 ] 0':
   raise ValueError("RING_PDF_DIMENSION_CLEAR_AXIS")
  # Test numerals in their geometric neighbourhood, not a document-wide search.
  for x,y,t,l,r in ((172,76.4,"5",4,4),(300,271.4,"⌀42",9,9),
                    (300,341.4,"⌀36",9,9),(300,350.4,"⌀84",9,9)):
   if not label(x,y,t,l,r):raise ValueError("RING_PDF_DIMENSION")
 return dict(pdf_sha256=sha256(path.read_bytes()).hexdigest(),
             section_area_mm2=geometry["area"],shifted_section_area_mm2=geometry["substituted_area"],
             hole_axes=len(geometry["holes"]),manufacturing_release_allowed=False)
