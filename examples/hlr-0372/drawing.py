"""A1 true full cuts; localized physical hatch on longitudinal webs, no guessed specifications."""
from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
from centerlines import draw_center
F=lambda p:(80+2*p[0],140-2*p[1]);T=lambda p:(80+2*p[0],370-2*p[1]);A=lambda p:(690+2*p[0],112-2*p[1]);B=lambda p:(450+2*p[0],225-2*p[1]);C=lambda p:(80+2*p[0],548-2*p[1]);D=lambda p:(690+2*p[0],449-2*p[1]);FNS=(F,T,A,B,C,D)
# Coordinates in actual section basis (A x=-physicalX, B x=physicalY).
LA=[(-59,18),(-57.8,17.4),(-55.5,18.1),(-53,17.2),(-50,18),(-47,17.4),(-43,18.1),(-42.4,21),(-43.1,24),(-42.4,27),(-43,30),(-42.4,34),(-45,35),(-48,34.4),(-51,35),(-54,34.4),(-57,35),(-59,34.2),(-58.5,31),(-59,28),(-58.5,25),(-59,22),(-59,18)]
LB=[(63.8,35),(64.3,32),(63.7,30),(64.3,27),(65.5,26.8),(67.5,27.2),(69.5,26.7),(72.3,27.3),(72,30),(72.6,32),(72.2,35)]
# Actual B local area bounded by jagged line plus real top edge: the latter is NOT drawn as a breakline.
def cliploops(s,loops,fn):
 path=s.c.beginPath()
 for row in loops:
  pp=[fn(x)for x in row];path.moveTo(*s.p(*pp[0]));[path.lineTo(*s.p(*x))for x in pp[1:]];path.close()
 s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
def hatch(s,q,fn,region=None):
 s.c.saveState();cliploops(s,closed_loops(q['section']),fn)
 if region:cliploops(s,region,fn)
 for k in range(0,1450,4):s.line((k,0),(k-594,594),.30)
 s.c.restoreState()
def lines(s,polys,fn,w=.6):
 for row in polys:
  for a,b in zip(row,row[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),w)
def outline(s,q,fn):lines(s,q['sharp']+q['silhouette'],fn)
def section(s,q,fn,idx,m):
 region=None
 if idx<2:
  boundary=LA if idx==0 else LB
  base=[(-120,0),(0,0),(0,8),(-120,8)]if idx==0 else [(0,0),(90,0),(90,8),(0,8)]
  region=[base,boundary]
  if m=='unhatched_local_A'and idx==0:region=[base]
  if m=='full_rib_hatch'and idx==0:region=None
  if m!='missing_break_A'or idx!=0:lines(s,[boundary],fn,.30)
  lines(s,[[(-60,8),(-12,8)]if idx==0 else [(35,8),(78,8)]],fn,.30)
 if m!='missing_transverse_C'or idx!=2:hatch(s,q,fn,region)
 if m=='rear_missing_B'and idx==1:lines(s,q['section'],fn)
 else:outline(s,q['full'],fn)
# independent view-source cut stations; outward signs already physically chosen.
MARKS=[]
for lab,y in [('А',324),('Г',234)]:
 MARKS.extend([((68,y),(0,1),(-1,0),lab,(59,y-10)),((332,y),(0,1),(1,0),lab,(344,y-10))])
for lab,x in [('Б',254),('В',182)]:
 MARKS.extend([((x,178),(-1,0),(0,-1),lab,(x+15,172)),((x,382),(-1,0),(0,1),lab,(x+15,390))])
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def mark(s,t,d,out,lab,loc,m):
 if m=='reverse_A'and lab=='А':d=tuple(-x for x in d)
 outer,inner=(5.7,2.5)if m=='wrong_outside'else (2.5,3.5)if m=='short_tick'else(2.5,5.7)
 s.line(add(t,out,outer),add(t,out,-inner),.8);s.line(add(t,d,-12),t,.3);b=add(t,d,-5.5);n=(-d[1],d[0]);w=5.5*math.tan(math.radians(8.75));s.poly([t,add(b,n,w),add(b,n,-w)],fill=1);s.text(*loc,lab,7)
def center(s,x,y,r,width=.30):
 draw_center(s,(x-r-3,y),(x+r+3,y),anchors=[(x,y)],width=width)
 draw_center(s,(x,y-r-3),(x,y+r+3),anchors=[(x,y)],width=width)

def render(step,pdf,m=None):
 s=S(pdf);s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.6);q=views(cq.importers.importStep(str(step)).val());outline(s,q[0],F);outline(s,q[1],T)
 for i,(g,fn)in enumerate(zip(q[2:],FNS[2:])):section(s,g,fn,i,m)
 for x,y,lab in [(570,16,'А-А'),(475,142,'Б-Б'),(170,457,'В-В'),(570,352,'Г-Г')]:s.text(x,y,lab if m!='wrong_caption'or lab!='Г-Г'else'Б-Б',7)
 for z in MARKS:mark(s,*z,m)
 # Main: size and profile of web A, elevation hole located in full section A.
 s.hd(80,320,154,140,140,'120');s.vd(48,124,140,80,80,'8');s.vd(352,56,124,200,320,'34');s.hd(104,200,43,124,56,'48');s.hd(164,200,28,56,56,'18');s.hd(80,104,111,124,124,'12')
 # Four base and station dimensions on plan, away from cut endpoints.
 s.vd(42,190,370,80,80,'90');center(s,182,88,14,width=.28 if m=='undersize_A1_centers' else .30);center(s,130,210,8,width=.28 if m=='undersize_A1_centers' else .30);center(s,288,338,10,width=.28 if m=='undersize_A1_centers' else .30);s.hd(80,130,410,370,221,'25');s.hd(80,288,432,370,351,'104');s.vd(362,210,370,141,320,'80');s.vd(362,338,370,301,320,'16');s.leader((130+8/math.sqrt(2),210-8/math.sqrt(2)),(153,182),(176,182),'⌀8');s.leader((288-10/math.sqrt(2),338-10/math.sqrt(2)),(268,310),(232,310),'⌀10')
 # Web strips location and actual thickness; separately located from base projected edge.
 s.hd(120,132,453,464,464,'6');s.vd(32,330,370,104,80,'20');s.hd(246,262,200,214,214,'8');s.hd(80,246,446,370,300,'83')
 # A actual cut hole: center x51 from right reference (x=0), height z26 from base lower.
 center(s,588,397,14,width=.28 if m=='undersize_A1_centers' else .30);center(s,588,60,14,width=.28 if m=='undersize_A1_centers' else .30);s.leader((588-14/math.sqrt(2),60-14/math.sqrt(2)),(556,35),(525,35),'⌀14'if m!='wrong_hole_size'else'⌀12');s.hd(588,690,125,77,112,'51');s.vd(706,60,112,605,690,'26')
 # B longitudinal web profile, true open notch; dimensions use actual visible slopes/end.
 s.hd(520,606,137,209,155,'43');s.hd(576,606,147,155,155,'15');s.vd(632,155,209,606,606,'27');s.hd(450,520,241,225,209,'35');s.hd(580,592,165,155,155,'6');s.vd(650,155,169,592,592,'7');s.hd(450,580,120,225,155,'65')
 # Labels and technical requirements only from source; no tolerances/material/Ra.
 notes=['1. Учебная геометрия; не для производства.','2. А-А, Б-Б: местные разрезы в ребрах.','3. В-В, Г-Г: поперечные разрезы ребер.','4. Материал, допуски, шероховатость,','   нагрузка и технология не заданы.']
 for i,v in enumerate(notes):s.text(652,476+8*i,v,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А1',designation=R['designation'],name='',scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True);s.text=old;s.text(751,558,'Плита с двумя ортогональными',3.5);s.text(751,565,'перфорированными ребрами',3.5);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0372.step',ROOT/'SPURV-0372.pdf')
