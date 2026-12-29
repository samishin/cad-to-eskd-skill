from geometry import ROOT,validate_authority,views
import math,cadquery as cq
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
def lines(s,rr,fn):
 for row in rr:
  # Edge-on analytic curves may be returned by HLR as hundreds of collinear samples.
  a,b=row[0],row[-1];dx,dy=b[0]-a[0],b[1]-a[1];l2=dx*dx+dy*dy
  if l2>1e-12 and all(abs(dx*(y-a[1])-dy*(x-a[0]))<1e-7*math.sqrt(l2) and -1e-8<=(dx*(x-a[0])+dy*(y-a[1]))/l2<=1+1e-8 for x,y in row):
   s.line(fn(a),fn(b),.60);continue
  for a,b in zip(row,row[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
def outline(s,g,fn):lines(s,g['sharp']+g['silhouette'],fn)
def section0(s,g,fn,m,label):
 if m!='missing_rear_'+label:outline(s,g['full'],fn)
 if m!='missing_hatch_'+label:
  path=s.c.beginPath()
  for row in closed_loops(g['section']):
   pp=[fn(p)for p in row];path.moveTo(*s.p(*pp[0]))
   for q in pp[1:]:path.lineTo(*s.p(*q))
   path.close()
  s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
  for k in range(0,1450,4):s.line((k,0),(k-594,594),.30)
  s.c.restoreState()
 lines(s,g['section'],fn)
def big(s,q,d):
 x,y=q;dx,dy=d;v=(x-5.5*dx,y-5.5*dy);s.poly([q,(v[0]-.85*dy,v[1]+.85*dx),(v[0]+.85*dy,v[1]-.85*dx)],fill=1)
def cut_mark(s,q,out,d,t,xy,m):
 # ГОСТ2.305 §6.5: arrow at 2.5 mm from OUTER end; stroke length8 (2.5+5.5), 2.303 table1.
 if m=='reverse_'+t:d=(-d[0],-d[1])
 x,y=q;ox,oy=out;dx,dy=d
 oa,ia=(5,5)if m=='bad_offset'else(2.5,3.5)if m=='short_stroke'else(2.5,5.5)
 s.line((x+oa*ox,y+oa*oy),(x-ia*ox,y-ia*oy),.8);s.line((x-13*dx,y-13*dy),q,.30);big(s,q,d);s.text(*xy,t,7)
def table(s,cols,y,rows,dy=11,size=3.5):
 for i in range(len(rows)+1):s.line((cols[0],y+i*dy),(cols[-1],y+i*dy),.30)
 for x in cols:s.line((x,y),(x,y+dy*len(rows)),.30)
 for i,row in enumerate(rows):
  for j,tx in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+8+dy*i,tx,size)
F=lambda q:(135+2*q[0],283-2*q[1]);T=lambda q:(135+2*q[0],385-2*q[1]);D=lambda q:(135+2*q[0],95-2*q[1]);A=lambda q:(360+2*q[0],283-2*q[1]);B=lambda q:(560+2*q[0],283-2*q[1]);C=lambda q:(400+2*q[0],105-2*q[1])
def plus(q,d,t):return(q[0]+t*d[0],q[1]+t*d[1])
_view_cache={}
def render(step,pdf,m=None,authority_path=ROOT/'requirements.json'):
 r=validate_authority(authority_path);s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(r['designation']+' '+r['name']);s.rect(20,5,836,589,.60)
 from pathlib import Path
 import hashlib
 digest=hashlib.sha256(Path(step).read_bytes()).hexdigest()
 if m is None or digest not in _view_cache:
  solid=cq.importers.importStep(str(step)).val();_view_cache.clear();_view_cache[digest]=views(solid)
 f,t,d,a,b,c=_view_cache[digest]
 for gg,fn in zip((f,t,d),(F,T,D)):outline(s,gg,fn)
 for gg,fn,tag in [(a,A,'A'),(b,B,'B'),(c,C,'C')]:section0(s,gg,(lambda q:(400+3*q[0],105-3*q[1]))if m=='wrong_scale_C'and tag=='C'else fn,m,tag)
 for tx,x,y in [('А-А',360,188),('Б-Б'if m!='wrong_caption'else'А-А',560,188),('В-В',400,21)]:s.text(x,y,tx,7)
 # True centered outer dimensions on principal view.
 s.hd(59,211,301,283,283,'⌀76'if m!='wrong_flange_d'else'⌀78')
 s.hd(75,195,186,203,203,'⌀60')
 s.vd(38,203,283,75,59,'40'if m!='wrong_H'else'41')
 s.vd(230,269,283,211,211,'7')
 # True internal diameters on the longitudinal centered cut y=0, measured across open bore.
 s.hd(512,608,216,203,203,'⌀48'if m!='wrong_well_d'else'⌀50')
 s.leader((135-20*math.sqrt(3),365),(65,335),(30,335),'П1: ⌀40'if m!='wrong_lower_well_d'else'П1: ⌀42')
 # Direct local island outside diameter on plane y=-3 through center.
 s.hd(352,384,215,231,231,'⌀16')
 # True lower hole opening and integral island ellipse, actual contour addresses.
 c=D((-31,0));u=(math.sqrt(.5),-math.sqrt(.5));q=plus(c,u,6);el=plus(c,u,30);s.leader(q,el,(132,el[1]),'H: ⌀6'if m!='wrong_lower_d'else'H: ⌀7')
 c=T((4,-3));u=(1,0);q=plus(c,u,6);el=(235,420);s.leader(q,el,(275,420),'Э: 6×4'if m!='wrong_ellipse_axes'else'Э: 4×6')
 # Addressed section marks on different plan views and principal view.
 for q,out,xy in[((45,391),(-1,0),(34,409)),((225,391),(1,0),(236,409))]:cut_mark(s,q,out,(0,-1),'А',xy,m)
 for q,out,xy in[((45,95),(-1,0),(34,79)),((225,95),(1,0),(236,79))]:cut_mark(s,q,out,(0,1),'Б',xy,m)
 for q,out,xy in[((45,237),(-1,0),(34,255)),((225,237),(1,0),(236,255))]:cut_mark(s,(q[0],q[1]+(2 if m=='wrong_station'else 0)),out,(0,1),'В',xy,m)
 # Actual nominal concentric-axis addresses and eccentric island; small H is 12mm (not <12), minor ellipse 8mm.
 s.center((135,286),(135,200),anchors=[(135,283),(135,203)],solid=m=='solid_axis')
 # True centered B-B axis; local explicit gap for actual Ø48 dimension label only.
 from centerlines import center_segments_with_breaks
 for aa,bb in center_segments_with_breaks((560,286),(560,200),anchors=[(560,283),(560,203)],solid=m=='solid_axis',width=.30,break_boxes=[(555,207.5,565,215.8)]):s.line(aa,bb,.30)
 for fn,cx,cy,r0 in[(T,0,0,38),(D,0,0,38),(C,0,0,38)]:
  c=fn((cx,cy));sz=2*r0+4;s.center((c[0]-sz,c[1]),(c[0]+sz,c[1]),anchors=[c],solid=m=='solid_axis');s.center((c[0],c[1]-sz),(c[0],c[1]+sz),anchors=[c],solid=m=='solid_axis')
 for fn,cx,cy,r0 in[(T,4,-3,8),(C,4,-3,8),(D,-31,0,3)]:
  c=fn((cx+(1 if m=='wrong_axis_address'and fn is T else 0),cy));sz=2*r0+4;s.center((c[0]-sz,c[1]),(c[0]+sz,c[1]),anchors=[c],solid=m=='solid_axis');s.center((c[0],c[1]-sz),(c[0],c[1]+sz),anchors=[c],solid=m=='solid_axis')
 # Separate axis at actual eccentric island in section, does not claim whole part is axisymmetric.
 s.center((368,269),(368,228),anchors=[(368,267),(368,231)],solid=m=='solid_axis')
 # Ellipse and lower hole depths with actual floor and mouth on the sections.
 s.vd(498,275,283,504,504,'4'if m!='wrong_lower_depth'else'5')
 s.text(652,52,'Координаты центров и уровни, мм',3.5,False)
 table(s,(652,688,726,765,816),62,[('Эл.','X','Y','Z'),('Фл.','0','0','0–7'),('Нар.','0','0','7–40'),('П1','0','0','8–18'),('П2','0','0','18–40'),('О','4','-3','8–26'),('Э','4','-3'if m!='wrong_ellipse_center'else'-4','20–26'),('H','-31','0','0–4')])
 s.text(652,157,'Начало — центр нижнего торца.',3.5,False);s.text(652,166,'X вправо, Y вверх на виде сверху.',3.5,False);s.text(652,175,'Z от нижней плоскости.',3.5,False)
 s.text(652,205,'П1, П2 — ступени открытой полости.',3.5,False);s.text(652,214,'О — цельный островок, ⌀16.',3.5,False);s.text(652,223,'Э — глухое эллиптическое:',3.5,False);s.text(652,232,'   оси X6, Y4; глубина 6 мм.'if m!='wrong_ellipse_depth'else'   оси X6, Y4; глубина 7 мм.',3.5,False);s.text(652,241,'H — независимое нижнее глухое.',3.5,False)
 s.text(335,322,'В-В: разрез Z23.',3.5,False);s.text(335,331,'Островок соединён с нижним телом.',3.5,False);s.text(335,340,'Днища и уступы заданы уровнями Z.',3.5,False)
 notes=['1. Материал, допуски, шероховатость','   и технология не заданы.','2. Учебный лист. Не для производства.']
 if m=='wrong_note':notes[0]='1. Остальные поверхности Ra 3,2.'
 for i,tx in enumerate(notes):s.text(652,479+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А1',designation='СПУРВ.0397',name='',scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True);s.text=old
 for i,tx in enumerate(['Стакан учебный','с эксцентричным','островком']):s.text(751,555+8*i,tx,3.5)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0397.step',ROOT/'SPURV-0397.pdf')
