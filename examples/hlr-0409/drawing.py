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
F=lambda q:(130+2*q[0],250-2*q[1]);T=lambda q:(130+2*q[0],375-2*q[1]);D=lambda q:(130+2*q[0],79-2*q[1]);R=lambda q:(310+2*q[0],250-2*q[1]);A=lambda q:(490+2*q[0],250-2*q[1]);B=lambda q:(680+2*q[0],250-2*q[1]);C=lambda q:(310+2*q[0],385-2*q[1]);E=lambda q:(490+2*q[0],385-2*q[1]);G=lambda q:(680+2*q[0],385-2*q[1])
def plus(q,d,t):return(q[0]+t*d[0],q[1]+t*d[1])
_view_cache={}
def render(step,pdf,m=None,authority_path=ROOT/'requirements.json'):
 r=validate_authority(authority_path);s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(r['designation']+' '+r['name']);s.rect(20,5,836,589,.60)
 from pathlib import Path
 import hashlib
 digest=hashlib.sha256(Path(step).read_bytes()).hexdigest()
 if m is None or digest not in _view_cache:
  solid=cq.importers.importStep(str(step)).val();_view_cache.clear();_view_cache[digest]=views(solid)
 f,t,d,r0,a,b,c,e,g=_view_cache[digest]
 for gg,fn in zip((f,t,d,r0),(F,T,D,R)):outline(s,gg,fn)
 for gg,fn,tag in [(a,A,'A'),(b,B,'B'),(c,C,'C'),(e,E,'E'),(g,G,'G')]:section0(s,gg,(lambda q:(490+3*q[0],385-3*q[1]))if m=='wrong_scale_E'and tag=='E'else fn,m,tag)
 for tx,x,y in [('А-А',490,155),('Б-Б'if m!='wrong_caption'else'А-А',680,155),('В-В',310,305),('Г-Г',490,305),('Д-Д',680,305)]:s.text(x,y,tx,7)
 s.hd(68,192,156,170,170,'⌀62'if m!='wrong_flange_d'else'⌀60')
 s.hd(82,178,265,250,250,'⌀48')
 # ГОСТ 2.307-2011 4.13: source-defined Z40 and Z32; flange thickness is derived.
 if m!='missing_overall':s.vd(44,170,250,68,82,'40'if m!='wrong_H'else'41')
 if m in ('old_closed_chain','wrong_flange_width'):s.vd(210,170,186,192,192,'8'if m=='old_closed_chain'else'9')
 if m!='missing_shoulder':s.vd(59,186,250,82,82,'32')
 for fn,xy,rad,u,el,end,lab in [(D,(17,0),6,(math.sqrt(.5),-math.sqrt(.5)),(218,32),(270,32),'H: ⌀6'if m!='wrong_H_d'else'H: ⌀5'),(T,(-20,0),5,(-math.sqrt(.5),math.sqrt(.5)),(52,451),(92,451),'K: ⌀5'if m!='wrong_K_d'else'K: ⌀6')]:s.leader(plus(fn(xy),u,rad),el,end,lab)
 s.vd(568,240,250,530,530,'5'if m!='wrong_H_depth'else'6')
 s.vd(412,170,180,445,445,'5'if m!='wrong_K_depth'else'6')
 for q,out,xy in[((55,375),(-1,0),(41,391)),((205,375),(1,0),(220,391))]:cut_mark(s,q,out,(0,-1),'А',xy,m)
 for q,out,xy in[((130,300),(0,-1),(145,293)),((130,450),(0,1),(145,468))]:cut_mark(s,q,out,(-1,0),'Б',xy,m)
 for yy,tag in[(242,'В'),(214,'Г'),(176,'Д')]:
  for q,out,xy in[((238,yy),(-1,0),(226,yy+15)),((382,yy),(1,0),(397,yy+15))]:cut_mark(s,(q[0],q[1]+(2 if m=='wrong_station'else 0)),out,(0,1),tag,xy,m)
 # actual right-side view, out of projection arrangement explicit sight mark.
 s.line((234,198),(221,198),.30);big(s,(221,198),(-1,0));s.text(240,191,'Е',7);s.text(310,155,'Е',7)
 for fn in(F,R,A,B):
  s.center(fn((0,43)),fn((0,-3)),anchors=[fn((0,0)),fn((0,40))],solid=m=='solid_axis')
 s.center(A((17,6.5)),A((17,-1.5)),anchors=[A((17,0)),A((17,5))],solid=m=='solid_axis')
 s.center(A((-20,41.5)),A((-20,33.5)),anchors=[A((-20,35)),A((-20,40))],solid=m=='solid_axis')
 for fn,local in[(D,(17,0)),(T,(-20,0)),(C,(17,0)),(G,(-20,0)),(E,None)]:
  cc=fn((0,0));span=52 if fn in(C,E)else 66;s.center((cc[0]-span,cc[1]),(cc[0]+span,cc[1]),anchors=[cc]+([fn(local)]if local else[]),solid=m=='solid_axis')
  s.center((cc[0],cc[1]-span),(cc[0],cc[1]+span),anchors=[cc],solid=m=='solid_axis')
  if local:
   cc=fn(local);h=9 if local[0]==17 else 8;s.center((cc[0],cc[1]-h),(cc[0],cc[1]+h),anchors=[cc],solid=local[0]==-20 or m=='solid_axis')
 if m=='fake_common_axis':s.center(A((4,43)),A((4,-3)),anchors=[A((4,0))])
 s.text(290,27,'Соответствие вершин прохода (X; Y), мм',3.5,False)
 table(s,(290,335,390,445,500,555),37,[('Вершина','X при Z8','Y при Z8','X при Z28','Y при Z28'),('1','-10','-5','5,8','-10,6'),('2','6','-5','13','-1'),('3','6','5','0,2','8,6'),('4','-10','5','-7'if m!='wrong_corner'else'-8','-1')],dy=11)
 for i,tx in enumerate(['Z0–8: нижние вершины постоянны. Z28–40: верхние постоянны.','При Z8–28: X=X8+(X28-X8)(Z-8)/20; Y аналогично.','Соответствие 1–1, 2–2, 3–3, 4–4.','Начало X,Y — наружная ось; X вправо, Y вверх на виде сверху; Z0 — нижний торец.','H (17; 0), Z0–5; K (-20; 0), Z35–40.']):s.text(290,105+9*i,tx,3.5,False)
 for i,tx in enumerate(['А-А: Y0; Б-Б: X0.','В-В: Z4; Г-Г: Z18; Д-Д: Z37.','Продольные оси относятся к наружным цилиндрам, не к проходу.']):s.text(280,470+9*i,tx,3.5,False)
 notes=['1. Материал, допуски, шероховатость','   и технология не заданы.','2. Учебный лист. Не для производства.']
 if m=='wrong_note':notes[0]='1. Остальные поверхности Ra 3,2.'
 for i,tx in enumerate(notes):s.text(652,479+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А1',designation='СПУРВ.0409',name='',scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True);s.text=old
 for i,tx in enumerate(['Втулка учебная','с пространственным','четырёхугольным проходом']):s.text(751,555+8*i,tx,3.5)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0409.step',ROOT/'SPURV-0409.pdf')
