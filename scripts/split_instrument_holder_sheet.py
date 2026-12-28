"""One A2 linking jaw sections and the separate mounting-hole addresses."""
from hashlib import sha256
import math
import fitz
from assembly_sheet import Sheet,U
from cross_channel_sheet import chain,width_dim,height_dim
from form1_layout import form1,verify_form1
from split_instrument_holder_geometry import SPEC,validate

LEAF='СПУРВ.0051'
NAME='Держатель разрезной'
NOTE=[
 (63,"Ось ⌀30: X=45, Y=31 от левой и нижней граней вида."),
 (74,"Прорезь 3 сквозная, симметрично Y=31, до ⌀30."),
 (85,"Оси ⌀5 параллельны Y, сквозь обе щеки."),
 (96,"Цековки ⌀8 только со стороны Y=64."),
 (107,"Размеры от левой грани X=0 и низа Z=0."),
 (174,"Материал, допуски и Ra не назначены."),
 (185,"Учебная деталь. Для изготовления не выпускать."),
]
TABLE_X=(371,392,431,473,515,554,588)
SCALE=2.5
MS="2,5:1"
PROJ=(70,235,SCALE)
SEC=((70,277),(318,277))

def check(req):
 validate(req,req.get("step_sha256"))
 if req.get("name")!=NAME:raise ValueError("HOLDER_PASSPORT_NAME")

def loop(w):
 a=[list(map(tuple,e)) for e in w];p=a.pop(0)
 while a:
  for i,q in enumerate(a):
   if q[0]==p[-1]:p.append(q[-1]);a.pop(i);break
   if q[-1]==p[-1]:p.append(q[0]);a.pop(i);break
  else:raise ValueError("HOLDER_WIRE")
 if p[0]!=p[-1]:raise ValueError("HOLDER_OPEN")
 return p

def poly(w,origin):
 x,z=origin
 return [(x+SCALE*y,z+SCALE*(24-h)) for y,h in loop(w)]

def main_coords():
 x,y,s=PROJ
 X=lambda a:x+s*a;Y=lambda b:y-s*b
 u=45+math.sqrt(15**2-1.5**2)
 edges=[((0,0),(90,0)),((90,0),(90,29.5)),((90,29.5),(u,29.5)),
        ((u,32.5),(90,32.5)),((90,32.5),(90,64)),((90,64),(0,64)),((0,64),(0,0))]
 return X,Y,[((X(a),Y(b)),(X(c),Y(d))) for (a,b),(c,d) in edges]

def trace(x,j=0):
 # Cut marks are outside the projection. Arrows point towards -X.
 return (x+SCALE*j,62,72,64.5),(x+SCALE*j,237,247,244.5)

def table_values(h,depth=None):
 return (h["id"],str(h["x"]),str(h["z"]),"⌀5","⌀8",str(h["depth"] if depth is None else depth))

def draw(path,g,req,mutation=""):
 check(req); s=Sheet(path,594,420);s.rect(20,5,589,415,.6)
 s.text(297,23,NAME,5)
 X,Y,lines=main_coords()
 for i,(a,b) in enumerate(lines):
  if mutation!="slot_bridge" or i!=2:s.line(a,b,.55)
 a=math.degrees(math.asin(.1))
 s.c.setLineWidth(.55*U)
 s.c.arc(X(30)*U,(420-Y(16))*U,X(60)*U,(420-Y(46))*U,a,360-2*a)
 chain(s,(X(45),Y(48)),(X(45),Y(35)))
 chain(s,(X(45),Y(29)),(X(45),Y(14)))
 chain(s,(X(27),Y(31)),(X(63),Y(31)))
 s.c.saveState()
 s.c.translate(*s.p(X(45),Y(31)))
 s.c.rotate(-45)
 s.c.setLineWidth(.24*U);s.c.line(-37.5*U,0,37.5*U,0)
 s.c.setFont("Drawing",4.2*U);s.c.drawString(2*U,2*U,"⌀30")
 s.c.restoreState()
 t=37.5/math.sqrt(2);u=1/math.sqrt(2)
 s.arrow(X(45)-t,Y(31)-t,-u,-u);s.arrow(X(45)+t,Y(31)+t,u,u)
 width_dim(s,X(0),X(90),257,Y(0),"90")
 height_dim(s,Y(64),Y(0),48,X(0),"64")
 height_dim(s,Y(32.5),Y(29.5),314,X(90),"3")
 s.text(X(1),241,"X=0",3.7,False)
 s.text(X(1),71,"Y=64",3.7,False)
 s.text(X(91),241,"Y=0",3.7,False)
 for i,h in enumerate(g["sections"]):
  x=X(h["x"]);j=3 if mutation=="trace" and i==0 else 0
  for k,(u,lo,hi,d) in enumerate(trace(x,j)):
   s.line((u,lo),(u,hi),.75)
   s.line((u+8,d),(u,d),.25);s.arrow(u,d,-1,0)
   s.text(u+12,d+1.6,h["id"],7.6)
 for (x,y),t in {(371,a):b for a,b in NOTE}.items():s.text(x,y,t,3.55,False)
 h0=("Сечение","X","Z","Отв.","Цековка","Глубина")
 rows=[h0]+[table_values(h,7 if i==0 else 10) if mutation=="table_swap" else table_values(h)
            for i,h in enumerate(g["sections"])]
 for a in TABLE_X:s.line((a,122),(a,158),.24)
 for y in (122,134,146,158):s.line((TABLE_X[0],y),(TABLE_X[-1],y),.24)
 for i,row in enumerate(rows):
  for a,b,t in zip(TABLE_X,TABLE_X[1:],row):s.text((a+b)/2,130+12*i,t,3.6)
 for i,(real,origin) in enumerate(zip(g["sections"],SEC)):
  used=g["sections"][1-i] if mutation=="section_swap" else real
  for wire in used["wires"]:
   pp=poly(wire,origin)
   if mutation=="wrong_face" and i==0:pp=[(2*origin[0]+160-x,y) for x,y in pp]
   s.c.saveState()
   s.c.clipPath(s.path(pp),stroke=0,fill=0)
   for k in range(0,900,7):
    s.line((k,0),(k-420,420),.24)
   s.c.restoreState()
   s.poly(pp[:-1],.55)
  x,z=origin
  s.text(x+80,z-4,real["id"]+"–"+real["id"]+f" ({MS})",7.6)
  chain(s,(x-4,z+30),(x+164,z+30))
  s.text(x+160,z+66,"Y=64",3.6)
  s.text(x,z+66,"Y=0",3.6)
  if i==1:height_dim(s,z,z+60,x+179,x+160,"24")
 form1(s,designation=LEAF,name=NAME,material="Не задан",scale=MS,page_format="А2",revision="",auxiliary=False)
 s.finish()

def audit(path,g,req):
 check(req)
 with fitz.open(path) as d:
  p,=d
  paths=p.get_drawings()
  near=lambda a,b:max(abs(x-y) for x,y in zip(a,b))<.035
  def pt(v):return (v.x/U,v.y/U)
  def has(g,a,b):
   items=[(pt(e[1]),pt(e[2])) for e in g["items"] if e[0]=="l"]
   for e in g["items"]:
    if e[0]!="re":continue
    q=e[1];corners=[pt(v) for v in (q.tl,q.tr,q.br,q.bl,q.tl)]
    items.extend(zip(corners,corners[1:]))
   if g.get("closePath") and items:items.append((items[-1][1],items[0][0]))
   return any((near(a,e) and near(b,f)) or (near(a,f) and near(b,e)) for e,f in items)
  def vec(a,b,width):
   return any(g["width"] is not None and abs(g["width"]/U-width)<.03 and has(g,a,b) for g in paths)
  def txt(x,y,l,r):
   return " ".join(p.get_textbox(fitz.Rect((x-l)*U,(y-8.5 if y in (66.1,246.1,273) else y-5)*U,(x+r)*U,(y+1.75)*U)).split())
  X,Y,lines=main_coords()
  if not all(vec(a,b,.55) for a,b in lines):raise ValueError("HOLDER_PDF_SLOT")
  endx=X(45+math.sqrt(15**2-1.5**2))
  if not any(len(j["items"])==4 and all(e[0]=="c" for e in j["items"])
       and near(pt(j["items"][0][1]),(endx,Y(32.5)))
       and near(pt(j["items"][1][-1]),(X(30),Y(31)))
       and near(pt(j["items"][-1][-1]),(endx,Y(29.5)))
       for j in paths):raise ValueError("HOLDER_PDF_BORE")
  for i,h in enumerate(g["sections"]):
   for u,lo,hi,dy in trace(X(h["x"])):
    if not vec((u,lo),(u,hi),.75) or not vec((u+8,dy),(u,dy),.25):
     raise ValueError("HOLDER_PDF_TRACE")
    if not any(j["type"]=="f" and has(j,(u,dy),(u+2.7,dy-.55)) for j in paths) or txt(u+12,dy+1.6,4,4)!=h["id"]:
     raise ValueError("HOLDER_PDF_TRACE_DIRECTION")
   origin=SEC[i]
   if txt(origin[0]+80,origin[1]-4,30,30)!=h["id"]+"–"+h["id"]+f" ({MS})":
    raise ValueError("HOLDER_PDF_TITLE")
   for wire in h["wires"]:
    pp=poly(wire,origin)
    if sum(j["width"] is not None and abs(j["width"]/U-.55)<.03
      and all(has(j,a,b) for a,b in zip(pp,pp[1:])) for j in paths)!=1:
     raise ValueError("HOLDER_PDF_SECTION")
   row=table_values(h)
   for a,b,t in zip(TABLE_X,TABLE_X[1:],row):
    if txt((a+b)/2,142+12*i,(b-a)/2-1,(b-a)/2-1)!=t:raise ValueError("HOLDER_PDF_TABLE")
  for a,t in NOTE:
   if txt(371,a,.5,217)!=t:raise ValueError("HOLDER_PDF_NOTE")
  verify_form1(p,page_format="А2",designation=LEAF,name=NAME,scale=MS,material="Не задан")
 return dict(pdf_sha256=sha256(path.read_bytes()).hexdigest(),cut_areas_mm2=[v["area"] for v in g["sections"]],
             addressed_counterbores=[(v["x"],v["depth"],v["entry_y"]) for v in g["sections"]],
             manufacturing_release_allowed=False)
