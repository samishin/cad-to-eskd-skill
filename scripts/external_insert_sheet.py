"""A2 educational adaptation. Assembly envelope not a component drawing."""
import hashlib
from pathlib import Path
import fitz
from assembly_sheet import Sheet,U
from cross_channel_sheet import width_dim,height_dim,chain
from form1_layout import form1,verify_form1
edge_lines=(((61,62),(62,63)),((289,62),(288,63)),((61,211.6),(62,210.6)),((289,211.6),(288,210.6)))
table=((265,("Группа","X","Z","Отверстие детали")),(276,("1","±80","±60","M3–6H, скв.")),(287,("2","±60","±50","⌀8,3, скв. под вставку")))
columns=(61,87,143,199,341)
def thread(s,a,b,mode):
 s.c.setLineWidth(.48*U);s.c.circle(*s.p(a,b),6.25*U)
 r=6.5 if mode=="merged_m3" else 7.5
 s.c.setLineWidth(.18*U);s.c.arc((a-r)*U,(420-b-r)*U,(a+r)*U,(420-b+r)*U,25,270)
def note_rows(req):
 from reportlab.pdfbase.pdfmetrics import stringWidth,registerFont
 from reportlab.pdfbase.ttfonts import TTFont
 registerFont(TTFont("Drawing","/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
 y=298
 for _,note in sorted(req["notes"].items(),key=lambda z:int(z[0])):
  words=note.split();line=""
  while words:
   trial=(line+" "+words[0]).strip()
   if stringWidth(trial,"Drawing",3.55*U)/U>181:
    yield y,line
    y+=6.2;line=""
   else:line=trial;words.pop(0)
  yield y,line
  y+=6.2
def draw(path,g,req,mode=""):
 s=Sheet(path,594,420);s.rect(20,5,589,415,.6)
 s.text(297,23,"Плита подкладная. Отверстия детали и вставки сборки",5)
 s.rect(61,62,289,211.6,.6)
 if mode!="wrong_view_side":s.rect(62,63,288,210.6,.3)
 if mode not in ("missing_bevel","wrong_view_side"):
  for a,b in edge_lines:s.line(a,b,.30)
 s.text(257,56,"Вид со стороны +Y",3.9)
 chain(s,(163,136.8),(187,136.8));chain(s,(175,124.8),(175,148.8))
 s.arrow(187,136.8,1,0);s.arrow(175,124.8,0,-1)
 s.text(192,138,"X",3.7);s.text(175,121,"Z",3.7);s.text(168,144,"0",3.3)
 width_dim(s,61,289,47,62,"228")
 height_dim(s,62,211.6,43,61,"149,6")
 for x,z,d in g["holes"]:
  a,b=175+x,136.8-z
  s.c.setLineWidth(.48*U);s.c.circle(*s.p(a,b),d/2*U)
  chain(s,(a-6,b),(a+6,b));chain(s,(a,b-6),(a,b+6))
  n="1" if d==2.5 else "2"
  if mode=="swap_roles":n="1" if n=="2" else "2"
  s.text(a+9,b-6,n,3.8)
 for a in (91,139):
  b=86.8
  s.line((a-2,b),(a+2,b),.73)
  s.line((a,b+8),(a,b+1),.29);s.arrow(a,b+1,0,-1)
  s.text(a+(-4 if a<115 else 4),b+7,"А",7.6)
 s.c.setLineWidth(.25*U);s.c.circle(*s.p(255,196.8),7*U)
 s.line((260,201.7),(270,204.8),.25);s.line((270,204.8),(280,204.8),.25)
 s.text(275,203.5,"Б",7.6)
 thread(s,411,177,mode)
 chain(s,(401,177),(421,177));chain(s,(411,167),(411,187))
 s.text(431,173,"Б (5:1), группа 1",7.6,False)
 s.text(431,182,"M3–6H, условное изображение",3.8,False)
 s.rect(61,229,289,239,.55);s.line((61,230),(289,230),.25)
 height_dim(s,229,239,311,289,"10")
 s.text(61,252,"Координаты центров от середины контура вида, мм",3.8,False)
 xs=columns
 for x in xs:s.line((x,258),(x,291),.22)
 for y in (258,269,280,291):s.line((61,y),(341,y),.22)
 for i,(y,cells) in enumerate(table):
  if mode=="swap_table" and i:cells=(cells[0],*table[3-i][1][1:])
  for a,b,t in zip(xs,xs[1:],cells):s.text((a+b)/2,y,t,3.7)
 s.text(61,304,"Для каждой группы все четыре сочетания знаков X и Z.",3.65,False)
 # Geometry only, local section from a known cylindrical wall; cropped to 34 mm.
 cx=463
 for y,title,assembly in ((91,"А–А (5:1), фрагмент",False),(216,"Группа 2. Схема положения вставки",True)):
  s.text(cx,y-10,title,7.6 if not assembly else 4.2)
  for a,b in ((cx-85,cx-20.75),(cx+20.75,cx+85)):
   poly=[(a,y),(b,y),(b,y+50),(a,y+50)]
   for k in range(5,115,5):
    q=max(0,k-50);r=min(k,b-a)
    if r>q:s.line((a+q,y+k-q),(a+r,y+k-r),.16)
   s.poly(poly,.5)
  chain(s,(cx,y-4),(cx,y+54))
  if assembly:
   low,high=((1.5,.5) if mode=="mirror_insert" else (.5,1.5))
   # Layer measured up from Y=282 (bottom of both schematics), envelope not helix.
   top=y+5*high;bottom=y+50-5*low
   s.rect(cx-20,top,cx+20,bottom,.8)
   s.text(cx+88,y-1,"Y=292",3.8,False)
   s.text(cx+88,y+52,"Y=282",3.8,False)
   s.text(cx+88,top+7,"1,5",3.75,False);s.text(cx+88,bottom-3,"0,5",3.75,False)
   s.text(cx,y+63,"Вставка 1d (8 мм), 4 шт. по ведомости",3.85)
   s.text(cx,y+71,"Вставка в модели сборки: Y=282,5…290,5",3.6)
  else:
   s.text(cx,y+62,"⌀8,3 сквозное; вставка на детали не показана",3.85)
 for y,t in note_rows(req):s.text(405,y,t,3.55,False)
 form1(s,designation=req["designation"],name="Плита подкладная",material="EN AW-6082-T6",scale="1:1",page_format="А2",revision="D",auxiliary=False)
 s.finish()
def audit(path,g,req):
 if req["release_allowed"] is not False:raise ValueError("MEC022_RELEASE_GUARD")
 with fitz.open(path) as d:
  p,=d
  verify_form1(p,page_format="А2",designation=req["designation"],name="Плита подкладная",material="EN AW-6082-T6",scale="1:1",revision="D")
  def box(rect):
   return " ".join(p.get_textbox(fitz.Rect(*(v*U for v in rect))).split())
  for y,t in note_rows(req):
   if box((404,y-4.5,588,y+2))!=t:raise ValueError("MEC022_NOTE")
  paths=p.get_drawings()
  near=lambda a,b:max(abs(x-y) for x,y in zip(a,b))<.035
  for y,cells in table:
   if any(box((a+1,y-4.5,b-1,y+2))!=label for a,b,label in zip(columns,columns[1:],cells)):
    raise ValueError("MEC022_PDF_TABLE_ADDRESS")
  for code,rect in (("MEC022_OUTLINE",(61,62,289,211.6)),("MEC022_CHAMFER_SIDE",(62,63,288,210.6))):
   if sum(near(tuple(v/U for v in x["rect"]),rect)
          and any(e[0]=="re" for e in x["items"]) for x in paths)!=1:
    raise ValueError(code)
  def has(line):
   return any(near(tuple(v for q in (p0,p1) for v in q),tuple(v/U for q in (e[1],e[2]) for v in (q.x,q.y)))
          for d in paths for e in d["items"] if e[0]=="l" for p0,p1 in (line,line[::-1]))
  if not all(has(line) for line in edge_lines):raise ValueError("MEC022_CHAMFER_EDGE")
  from math import cos,sin,radians
  def pt(p):return p.x/U,p.y/U
  inset=(411,177)
  ci=[d for d in paths if len(d["items"])==4 and all(e[0]=="c" for e in d["items"])
     and near(tuple(v/U for v in d["rect"]),(404.75,170.75,417.25,183.25))]
  ar=[d for d in paths if len(d["items"])==3 and all(e[0]=="c" for e in d["items"])
     and near(pt(d["items"][0][1]),(411+7.5*cos(radians(25)),177-7.5*sin(radians(25))))]
  if len(ci)!=1 or len(ar)!=1 or (ci[0]["width"]+ar[0]["width"])/2/U>1.25-.8:
   raise ValueError("MEC022_M3_INSET")
  for x,z,dia in g["holes"]:
   a,b=175+x,136.8-z
   r=dia/2
   p0=[v for v in paths if len(v["items"])==4 and all(e[0]=="c" for e in v["items"])
       and near(tuple(w/U for w in v["rect"]),(a-r,b-r,a+r,b+r))]
   if len(p0)!=1:raise ValueError("MEC022_MAIN_BORE")
   if box((a+6,b-11,a+12,b-4))!=("1" if dia==2.5 else "2"):
    raise ValueError("MEC022_PDF_ROLE_ADDRESS")
  bounds=(443,223.5,483,263.5)
  if sum(near(tuple(w/U for w in v["rect"]),bounds)
         and any(e[0]=="re" for e in v["items"]) for v in paths)!=1:
   raise ValueError("MEC022_PDF_INSERT_SIDE")
 return dict(pdf_sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest(), verified_axes=len(g["holes"]),
             insert_records=len(g["inserts"]), bevels=len(g["chamfers_1mm"]), manufacturing_release_allowed=False)
