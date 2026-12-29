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
F=lambda q:(135+2*q[0],270-2*q[1]);T=lambda q:(135+2*q[0],375-2*q[1]);D=lambda q:(135+2*q[0],90-2*q[1]);A=lambda q:(350+2*q[0],300-2*q[1]);B=lambda q:(575+2*q[0],300-2*q[1]);C=lambda q:(350+2*q[0],100-2*q[1]);E=lambda q:(575+2*q[0],100-2*q[1]);G=lambda q:(575+2*q[0],420-2*q[1])
def plus(q,d,t):return(q[0]+t*d[0],q[1]+t*d[1])
_view_cache={}
def render(step,pdf,m=None,authority_path=ROOT/'requirements.json'):
 r=validate_authority(authority_path);s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(r['designation']+' '+r['name']);s.rect(20,5,836,589,.60)
 from pathlib import Path
 import hashlib
 digest=hashlib.sha256(Path(step).read_bytes()).hexdigest()
 if m is None or digest not in _view_cache:
  solid=cq.importers.importStep(str(step)).val();_view_cache.clear();_view_cache[digest]=views(solid)
 f,t,d,a,b,c,e,g=_view_cache[digest]
 for gg,fn in zip((f,t,d),(F,T,D)):outline(s,gg,fn)
 for gg,fn,tag in [(a,A,'A'),(b,B,'B'),(c,C,'C'),(e,E,'E'),(g,G,'G')]:section0(s,gg,(lambda q:(575+3*q[0],100-3*q[1]))if m=='wrong_scale_E'and tag=='E'else fn,m,tag)
 for tx,x,y in [('А-А',350,204),('Б-Б'if m!='wrong_caption'else'А-А',575,204),('В-В',350,16),('Г-Г',575,16),('Д-Д',575,332)]:s.text(x,y,tx,7)
 s.hd(59,211,286,270,270,'⌀76'if m!='wrong_flange_d'else'⌀78')
 s.hd(71,199,176,190,190,'⌀64')
 s.vd(38,190,270,71,59,'40'if m!='wrong_H'else'41')
 s.vd(231,254,270,211,211,'8')
 # True opposite mouths, actual diameters; no false complete circles in the overlap.
 for fn,xy,rad,u,el,end,lab in [(D,(-6,0),18,(math.sqrt(.5),math.sqrt(.5)),(225,126),(270,126),'A: ⌀18'if m!='wrong_A_d'else'A: ⌀16'),(T,(7,0),16,(math.sqrt(.5),math.sqrt(.5)),(225,421),(270,421),'B: ⌀16'if m!='wrong_B_d'else'B: ⌀18'),(D,(16,15),6,(math.sqrt(.5),-math.sqrt(.5)),(218,33),(265,33),'H: ⌀6'if m!='wrong_H_d'else'H: ⌀7')]:
  c=fn(xy);s.leader(plus(c,u,rad),el,end,lab)
 s.vd(330,244,300,320,320,'28'if m!='wrong_A_depth'else'29')
 s.vd(370,220,272,380,380,'26'if m!='wrong_B_depth'else'25')
 s.vd(607,292,300,613,613,'4'if m!='wrong_H_depth'else'5')
 # True longitudinal cuts from different end views.
 for q,out,xy in[((45,375),(-1,0),(34,393)),((225,375),(1,0),(236,393))]:cut_mark(s,q,out,(0,-1),'А',xy,m)
 for q,out,xy in[((45,60),(-1,0),(34,44)),((225,60),(1,0),(236,44))]:cut_mark(s,q,out,(0,1),'Б',xy,m)
 for yy,tag in[(250,'В'),(230,'Г'),(202,'Д')]:
  for q,out,xy in[((45,yy),(-1,0),(29,yy+18)),((225,yy),(1,0),(244,yy+18))]:cut_mark(s,(q[0],q[1]+(2 if m=='wrong_station'else 0)),out,(0,1),tag,xy,m)
 # Actual centered outer axis, separate actual axes for offset blind bores in axial cut A.
 s.center((135,273),(135,187),anchors=[(135,270),(135,190)],solid=m=='solid_axis')
 s.center((350,303),(350,217),anchors=[(350,300),(350,220)],solid=m=='solid_axis')
 s.center((338,303),(338,241),anchors=[(338,300),(338,244)],solid=m=='solid_axis')
 s.center((364,275),(364,217),anchors=[(364,272),(364,220)],solid=m=='solid_axis')
 # Distinct hole centers in tips and actual full cuts; a shared transverse horizontal axis
 # must hit both centers at overlap station without inventing closed circular contours.
 for fn,local,r0 in[(D,[(-6,0),],38),(T,[(7,0)],38),(C,[(-6,0)],38),(E,[(-6,0),(7,0)],38),(G,[(7,0)],38)]:
  c=fn((0,0));sz=2*r0+4;aa=[c]+[fn(q)for q in local]
  s.center((c[0]-sz,c[1]),(c[0]+sz,c[1]),anchors=aa,solid=m=='solid_axis');s.center((c[0],c[1]-sz),(c[0],c[1]+sz),anchors=[c],solid=m=='solid_axis')
  for x,y in local:
   cc=fn((x+(1 if m=='wrong_axis_address'and fn is E and x==-6 else 0),y));r1=9 if x<0 else 8;ss=2*r1+4;s.center((cc[0],cc[1]-ss),(cc[0],cc[1]+ss),anchors=[cc],solid=m=='solid_axis')
 c=D((16,15));s.center((c[0]-10,c[1]),(c[0]+10,c[1]),anchors=[c],solid=m=='solid_axis');s.center((c[0],c[1]-10),(c[0],c[1]+10),anchors=[c],solid=m=='solid_axis')
 s.text(325,340,'Координаты центров и уровни, мм',3.5,False)
 table(s,(325,360,400,440,488),350,[('Эл.','X','Y','Z'),('A','-6','0','0–28'),('B','7'if m!='wrong_B_center'else'6','0','14–40'),('H','16','-15','0–4')])
 s.text(325,405,'Начало — центр нижнего торца.',3.5,False);s.text(325,414,'X вправо, Y вверх на виде сверху.',3.5,False);s.text(325,423,'Z от нижней плоскости.',3.5,False)
 s.text(325,450,'A, B — глухие участки с перекрытием.',3.5,False);s.text(325,459,'Открытия — с противоположных торцов.',3.5,False);s.text(325,468,'Днища A и B частичные, Z28 и Z14.',3.5,False);s.text(325,477,'H — отдельное нижнее глухое.',3.5,False)
 s.text(325,486,'Общая линза сквозная; не третье отверстие.',3.5,False);s.text(325,500,'В-В: Z10; Г-Г: Z20; Д-Д: Z34.',3.5,False)
 notes=['1. Материал, допуски, шероховатость','   и технология не заданы.','2. Учебный лист. Не для производства.']
 if m=='wrong_note':notes[0]='1. Остальные поверхности Ra 3,2.'
 for i,tx in enumerate(notes):s.text(652,479+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А1',designation='СПУРВ.0403',name='',scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True);s.text=old
 for i,tx in enumerate(['Втулка учебная','с перекрывающимися','глухими участками']):s.text(751,555+8*i,tx,3.5)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0403.step',ROOT/'SPURV-0403.pdf')
