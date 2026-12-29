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
F=lambda q:(115+2*q[0],260-2*q[1]);S1=lambda q:(250+2*q[0],260-2*q[1]);T=lambda q:(115+2*q[0],360-2*q[1]);D=lambda q:(115+2*q[0],60-2*q[1]);A=lambda q:(390+2*q[0],260-2*q[1]);B=lambda q:(520+2*q[0],260-2*q[1]);C=lambda q:(390+2*q[0],360-2*q[1]);E=lambda q:(520+2*q[0],360-2*q[1])
def plus(q,d,t):return(q[0]+t*d[0],q[1]+t*d[1])
_view_cache={}
def render(step,pdf,m=None,authority_path=ROOT/'requirements.json'):

 r=validate_authority(authority_path);s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(r['designation']+' '+r['name']);s.rect(20,5,836,589,.60)
 from pathlib import Path
 import hashlib
 digest=hashlib.sha256(Path(step).read_bytes()).hexdigest()
 if m is None or digest not in _view_cache:
  solid=cq.importers.importStep(str(step)).val();_view_cache.clear();_view_cache[digest]=views(solid)
 f,g,t,d,a,b,c,e=_view_cache[digest]
 for gg,fn in zip((f,g,t,d),(F,S1,T,D)):outline(s,gg,fn)
 for gg,fn,tag in [(a,A,'A'),(b,B,'B'),(c,C,'C'),(e,E,'E')]:section0(s,gg,(lambda q:(520+3*q[0],360-3*q[1]))if m=='wrong_scale_E'and tag=='E'else fn,m,tag)
 for tx,x,y in [('А-А',390,93),('Б-Б'if m!='wrong_caption'else'А-А',520,93),('В-В',390,307),('Г-Г',520,307)]:s.text(x,y,tx,7)
 s.vd(43,108,260,89,105,'76'if m!='wrong_length'else'77')
 # True end cuts in separate plan views; projection methods are first-angle.
 for q,out,xy in[((69,56),(-1,0),(59,42)),((161,56),(1,0),(174,42))]:cut_mark(s,q,out,(0,1),'А',xy,m)
 for q,out,xy in[((69,360),(-1,0),(59,377)),((161,360),(1,0),(174,377))]:cut_mark(s,q,out,(0,-1),'Б',xy,m)
 for yy,tag in[(228,'В'),(151,'Г')]:
  for q,out,xy in[((69,yy),(-1,0),(57,yy+18)),((161,yy),(1,0),(174,yy+18))]:cut_mark(s,(q[0],q[1]+(2 if m=='wrong_station'else 0)),out,(0,1),tag,xy,m)
 # Actual lower end axial bore circle and plane normal to X.
 c=D((4,2));u=(math.sqrt(.5),-math.sqrt(.5));q=plus(c,u,6);el=plus(c,u,32);s.leader(q,el,(190,el[1]),'H: ⌀6'if m!='wrong_H_d'else'H: ⌀7')
 c=S1((0,34));u=(math.sqrt(.5),-math.sqrt(.5));q=plus(c,u,4);el=plus(c,u,32);s.leader(q,el,(315,el[1]),'K: ⌀4'if m!='wrong_K_d'else'K: ⌀5')
 # Independent cylindrical axes in each longitudinal view. 3 mm beyond the actual cylindrical axial limits.
 for fn,axis in ((F,0),(S1,1)):
  for cx,cy,z0,z1 in [(4,-2,0,12),(0,0,20,50),(-3,4,59,76)]:
   u0=(cx,cy)[axis]
   if m=='wrong_axis_address'and fn is F and z0==0:u0+=1
   if m=='common_axis':u0=0
   aa=fn((u0,z0));bb=fn((u0,z1));s.center((aa[0],aa[1]+3),(bb[0],bb[1]-3),anchors=[aa,bb],solid=m=='solid_axis')
 # Small K circle is 8 mm on paper (<12): solid thin center cross per 2.303 §11.
 for fn,cx,cy,r0,small in [(D,4,2,9,False),(S1,0,34,2,True),(T,-3,4,10,False),(T,0,0,16,False),(D,0,0,16,False)]:
  c=fn((cx,cy));sz=2*r0+4;solid=(small and m!='wrong_small_center')or m=='solid_axis';s.center((c[0]-sz,c[1]),(c[0]+sz,c[1]),anchors=[c],solid=solid);s.center((c[0],c[1]-sz),(c[0],c[1]+sz),anchors=[c],solid=solid)
 s.vd(398,248,260,404,404,'6'if m!='wrong_H_depth'else'7')
 s.text(635,97,'Координаты сечений, мм',3.5,False)
 table(s,(635,679,720,761,811),107,[('Z','Xц','Yц','⌀'),('0','4','-2','18'),('12','4','-2','18'),('20','0','0','32'),('50','0','0','32'),('59','-3','4'if m!='wrong_center'else'5','20'),('76','-3','4','20')])
 s.text(635,199,'Z от нижней плоскости.',3.5,False);s.text(635,208,'X, Y от оси среднего цилиндра.',3.5,False);s.text(635,217,'X вправо, Y вверх на виде сверху.',3.5,False)
 s.text(635,242,'Координаты элементов, мм',3.5,False)
 table(s,(635,672,716,765,811),252,[('Эл.','X','Y','Z'),('H','4','-2','0–6'),('K','9–13','0','34'),('Пл.','13','—','28–40')])
 s.text(635,316,'H — глухое осевое отверстие.',3.5,False);s.text(635,325,'K — глухое по X, глубина 4 мм.'if m!='wrong_K_depth'else'K — глухое по X, глубина 5 мм.',3.5,False);s.text(635,334,'Пл. — открытая плоскость X13.',3.5,False)
 s.text(335,420,'Разрезы Z16 и Z54,5 — В-В и Г-Г.',3.5,False)
 s.text(335,430,'Между табличными станциями Xц, Yц',3.5,False);s.text(335,439,'и ⌀ меняются линейно по Z.',3.5,False);s.text(335,448,'Образующие соединяют одинаковые',3.5,False);s.text(335,457,'азимуты соседних окружностей.',3.5,False)
 notes=['1. Материал, допуски, шероховатость','   и технология не заданы.','2. Учебный лист. Не для производства.']
 if m=='wrong_note':notes[0]='1. Остальные поверхности Ra 3,2.'
 for i,tx in enumerate(notes):s.text(652,479+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А1',designation='СПУРВ.0396',name='',scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True);s.text=old
 for i,tx in enumerate(['Образец учебный','с наклонными переходами','шеек']):s.text(751,555+8*i,tx,3.5)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0396.step',ROOT/'SPURV-0396.pdf')
