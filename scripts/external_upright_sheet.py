"""Teaching draft only; actual geometry and process notes are deliberately separate."""
from pathlib import Path
import hashlib
from math import cos,sin,radians
import fitz
from assembly_sheet import Sheet,U
from cross_channel_sheet import width_dim,height_dim,chain
from form1_layout import form1,verify_form1
TITLE="Стойка профильная"
def open_poly(sheet,points,width=.5):
 q=sheet.c.beginPath()
 q.moveTo(*sheet.p(*points[0]))
 for v in points[1:]:q.lineTo(*sheet.p(*v))
 sheet.c.setLineWidth(width*U)
 sheet.c.drawPath(q,stroke=1,fill=0)
def draw(path,g,req,mutation=""):
 s=Sheet(path,594,420);s.rect(20,5,589,415,.6)
 s.text(297,21,"Стойка профильная. Торцевая обработка сквозных сердцевин",5)
 for e in g["side"]:
  open_poly(s,[(112+x,63+y) for x,y in e],.45)
 width_dim(s,112,452,47,63,"340")
 height_dim(s,63,123,490,452,"60")
 for x,dx,label in ((109,1,"Б"),(455,-1,"А")):
  s.text(x-dx*12,83,label,7.88)
  if mutation!="no_view_arrow" or label!="Б":
   s.line((x-dx*14,94),(x,94),.45);s.arrow(x,94,dx,0)
 for i,base in enumerate((81,271)):
  vv=chr(1040+i)
  s.text(base+40,144,"Торец",4.5)
  s.text(base+70,144,f"{vv} (2:1)",7.88)
  for e in g["ends"][i]:
   open_poly(s,[(base+2*x,152+2*y) for x,y in e])
  height_dim(s,152,272,base-13,base,"60")
  for j,(x,z) in enumerate(((15,15),(45,15),(15,45),(45,45)),1):
   a,b=base+2*x,152+2*z
   if not(mutation=="missing_circle" and i==1 and j==4):
    s.c.setLineWidth(.48*U);s.c.circle(*s.p(a,b),6.8*U)
   if not(mutation=="missing_arc" and i==1 and j==4):
    s.c.setLineWidth(.19*U)
    s.c.arc((a-8)*U,(420-b-8)*U,(a+8)*U,(420-b+8)*U,25,270)
   chain(s,(a-11,b),(a+11,b));chain(s,(a,b-11),(a,b+11))
   n=((2,1,4,3)[j-1] if i else j)
   if mutation=="swap_ends_labels" and i==1 and n in (1,2):n=3-n
   s.text(a+(12 if j in (1,3) else -12),b-9,str(n),3.7)
  width_dim(s,base,base+120,285,272,"60")
 x=451
 s.text(x,166,"Схема зон M8 по оси",4.1,False)
 for n,y in enumerate((188,216,244,272),1):
  s.text(x-7,y+1,str(n),3.7)
  s.line((x,y),(x+106,y),.25)
  s.line((x,y),(x+20,y),1.05)
  if mutation!="missing_zone" or y!=272:s.line((x+86,y),(x+106,y),1.05)
 s.text(x+10,181,"Б: 20",3.9)
 s.text(x+96,181,"А: 20",3.9)
 s.text(x+53,281,"4 сквозные сердцевины",3.6)
 for y,t in req["notes"]:
  if mutation=="length" and y==327:t=t.replace("20 мм","340 мм")
  s.text(405,297+8*list(v[0] for v in req["notes"]).index(y),t,3.55,False)
 form1(s,designation=req["designation"],name=TITLE,material="MISUMI HFSB6-6060",scale="1:1",page_format="А2",revision="B",auxiliary=False)
 s.finish()
def audit(path,g,req):
 if req["release_allowed"] is not False:raise ValueError("MEC003_RELEASE_GUARD")
 with fitz.open(path) as d:
  p,=d
  verify_form1(p,page_format="А2",designation=req["designation"],name=TITLE,material="MISUMI HFSB6-6060",scale="1:1",revision="B")
  for idx,(y,t) in enumerate(req["notes"]):
   ny=297+8*idx
   actual=" ".join(p.get_textbox(fitz.Rect(404*U,(ny-5)*U,589*U,(ny+2)*U)).split())
   if actual!=t:raise ValueError("MEC003_NOTE")
  paths=p.get_drawings()
  def near(p,q):return max(abs(a-b) for a,b in zip(p,q))<.035
  # Coordinates independent of the painter loop: (physical axis, center, text origin).
  addresses=req["sheet_addresses"]
  def box(x,y,w=3):
   return " ".join(p.get_textbox(fitz.Rect((x-w)*U,(y-4.5)*U,(x+w)*U,(y+1.5)*U)).split())
  for n,a,b,x,y in addresses:
   if box(x,y)!=n:raise ValueError("MEC003_END_THREAD_LABEL")
   # Closed thick circle and thin 270-degree arc must be coaxial on this PDF.
   circles=[d for d in paths if len(d["items"])==4 and all(i[0]=="c" for i in d["items"])
       and near(tuple(v/U for v in d["rect"]),(a-6.8,b-6.8,a+6.8,b+6.8))
       and near((d["width"]/U,),(.48,))
       and near(tuple(v/U for v in d["items"][0][1]),tuple(v/U for v in d["items"][-1][-1]))]
   if len(circles)!=1:raise ValueError("MEC003_END_CORE_CIRCLE")
   arcs=[d for d in paths if len(d["items"])==3 and all(i[0]=="c" for i in d["items"])
         and near((d["width"]/U,),(.19,))
         and near(tuple(v/U for v in d["items"][0][1]),(a+8*cos(radians(25)),b-8*sin(radians(25))))
         and near(tuple(v/U for v in d["items"][-1][-1]),(a+8*cos(radians(295)),b-8*sin(radians(295))))]
   if len(arcs)!=1:raise ValueError("MEC003_END_THREAD_MARK")
  def arrow_label(x,y):return " ".join(p.get_textbox(fitz.Rect((x-5)*U,(y-8)*U,(x+5)*U,(y+2)*U)).split())
  if arrow_label(97,83)!="Б" or arrow_label(467,83)!="А":raise ValueError("MEC003_VIEW_LABEL")
  if any(box(x,y,w)!=n for x,y,w,n in (
      (461,181,9,"Б: 20"),(547,181,9,"А: 20"))):
   raise ValueError("MEC003_VIEW_LABEL")
  for x,dx in ((109,1),(455,-1)):
   desired={(round(x,2),94),(round(x-dx*2.7,2),93.45),(round(x-dx*2.7,2),94.55)}
   def points(draw):
    return {(round(v.x/U,2),round(v.y/U,2)) for it in draw["items"]
            if it[0]=="l" for v in it[1:]}
   if sum(d["fill"] is not None and points(d)==desired for d in paths)!=1:
    raise ValueError("MEC003_VIEW_ARROW")
  visible=set()
  for d in paths:
   if (d["width"] or 0)/U<.70:continue
   for i in d["items"]:
    if i[0]=="l":
     a,b=[(round(v.x/U,2),round(v.y/U,2)) for v in i[1:]]
     if a[1]==b[1] and a[1] in (188,216,244,272) and (a[0],b[0]) in ((451,471),(537,557)):
      visible.add((a,b))
  if len(visible)!=8:raise ValueError("MEC003_ZONE_ADDRESS")
 return dict(pdf_sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest(), verified_axes=len(g["axes"]),
             verified_end_zones=len(g["axes"])*len(req["faces"]), manufacturing_release_allowed=False)
