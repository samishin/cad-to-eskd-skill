from geometry import ROOT,validate_authority,views
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
import math,cadquery as cq
F=lambda q:(240+2*q[0],310-2*q[1]);D=lambda q:(240+2*q[0],20-2*q[1]);T=lambda q:(240+2*q[0],525-2*q[1]);R=lambda q:(35+2*q[0],310-2*q[1])
A=lambda q:(555+2*q[0],130-2*q[1]);B=lambda q:(555+2*q[0],255-2*q[1]);V=lambda q:(555+2*q[0],380-2*q[1]);G=lambda q:(555+2*q[0],490-2*q[1])
FNS=(F,D,T,R,A,B,V,G)
def lines(s,rr,fn):
 for row in rr:
  a,b=row[0],row[-1];dx,dy=b[0]-a[0],b[1]-a[1];l2=dx*dx+dy*dy
  if len(row)>2 and l2>1e-12 and all(abs(dx*(y-a[1])-dy*(x-a[0]))<1e-7*math.sqrt(l2) and -1e-8<=(dx*(x-a[0])+dy*(y-a[1]))/l2<=1+1e-8 for x,y in row):row=[a,b]
  for a,b in zip(row,row[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
def outline(s,g,fn):
 rr=g['sharp']+g['silhouette']
 # Circular projections only on top, exact cubic native circle; retain actual center/radius.
 if fn==T:
  curves=[r for r in rr if len(r)>20];assert len(curves)==1
  assert max(abs(math.hypot(x-60,y-25)-3)for x,y in curves[0])<1e-6
  s.circle(*T((60,25)),6,.60);rr=[r for r in rr if len(r)<=20]
 lines(s,rr,fn)
def section(s,g,fn,m,label):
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
def plus(q,d,t):return(q[0]+d[0]*t,q[1]+d[1]*t)
def cut_mark(s,q,out,d,lab,anchor,m):
 if m=='reverse_'+lab:d=(-d[0],-d[1])
 oa,ia=(4,4.2)if m=='wrong_offset'else(2.5,3.5)if m=='short_stroke'else(2.5,5.7)
 s.line(plus(q,out,oa),plus(q,out,-ia),.8);s.line(plus(q,d,-13),q,.30)
 b=plus(q,d,-5.5);n=(-d[1],d[0]);w=5.5*math.tan(math.radians(8.75));s.poly([q,plus(b,n,w),plus(b,n,-w)],fill=1)
 s.text(*anchor,lab,7)
def marks():
 out=[]
 for y,lab in ((80,'А'),(116,'Б')):
  for x,d0,ax in ((223,(-1,0),208),(497,(1,0),512)):
   out.append(((x,y),d0,(0,1),lab,(ax,y-15)))
 for x,d0,ax in ((223,(-1,0),208),(497,(1,0),512)):out.append(((x,475),d0,(0,-1),'В',(ax,492)))
 for y,d0,ay in ((328,(0,-1),320),(542,(0,1),550)):out.append(((280,y),d0,(-1,0),'Г',(297,ay)))
 return out
def table(s,cols,y,rows,dy=11,size=3.5):
 for i in range(len(rows)+1):s.line((cols[0],y+i*dy),(cols[-1],y+i*dy),.30)
 for x in cols:s.line((x,y),(x,y+dy*len(rows)),.30)
 for i,row in enumerate(rows):
  for j,tx in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+8+dy*i,tx,size)
def render(step,pdf,m=None,authority_path=ROOT/'requirements.json'):
 r=validate_authority(authority_path);s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(r['designation']+' '+r['name']);s.rect(20,5,836,589,.60)
 solid=cq.importers.importStep(str(step)).val();gs=views(solid)
 for g,fn in zip(gs[:4],FNS):outline(s,g,fn)
 for g,fn,lab in zip(gs[4:],FNS[4:],('A','B','V','G')):
  section(s,g,(lambda q:(555+q[0],255-q[1]))if m=='wrong_scale_B'and lab=='B'else fn,m,lab)
 for text,x,y in [('А-А',675,35),('Б-Б'if m!='wrong_caption'else'А-А',675,160),('В-В',675,285),('Г-Г',645,400)]:s.text(x,y,text,7)
 for a in marks():cut_mark(s,*a,m)
 # Actual overall dimensions (physical 2:1), no scaling of text.
 s.hd(240,480,214,230,230,'120'if m!='wrong_L'else'121');s.vd(500,230,310,480,480,'40')
 s.vd(525,20,200,480,480,'90')
 # C true circle and source address/leader. Separate diameter from depth table.
 c=T((60,25));s.center((c[0]-11,c[1]),(c[0]+11,c[1]),anchors=[c]);s.center((c[0],c[1]-11),(c[0],c[1]+11),anchors=[c])
 u=(math.sqrt(.5),-math.sqrt(.5));a=plus(c,u,6);b=plus(c,u,28);s.leader(a,b,(430,b[1]),'C: ⌀6'if m!='wrong_C_d'else'C: ⌀7')
 # Clear independent A/B geometry identifiers, not on contours.
 s.text(286,100,'A',5);s.text(414,100,'B',5)
 # Right-side opening address through true outer wall, width/height/position in table.
 s.leader((131,270),(153,247),(197,247),'W')
 # Two coordinate tables with exact nominal definitions and control elevations.
 s.text(35,25,'Контуры полостей снизу (X, Y), мм',3.5,False)
 table(s,(35,63,100,137),35,[('Контур','X','Y'),('A1','8','10'),('A2','37','10'),('A3','51','80'),('A4','8','80'),('B1','56,8','12'),('B2','112','12'),('B3','112','78'),('B4','66,7','78')],11)
 s.text(35,146,'Z начала обеих полостей: 0.',3.5,False)
 s.text(35,155,'Потолок A: Z = 22 + 0,1X.',3.5,False)
 s.text(35,164,'Потолок B: Z = 30 - 0,08Y.',3.5,False)
 s.text(35,173,'Плановые координаты от угла',3.5,False)
 s.text(35,182,'X0, Y0 габаритного прямоугольника.',3.5,False)
 s.text(35,191,'Вершины соединить по порядку.',3.5,False)
 s.text(35,345,'Номинальные адреса, мм',3.5,False)
 table(s,(35,89,145,205),355,[('Элемент','Адрес','Границы'),('Окно W','Y','40–56'if m!='wrong_window_addr'else'41–57'),('Окно W','Z','12–20'),('Окно W','X','112–120'),('C','X; Y','60; 25'),('C','Глубина','6'if m!='wrong_C_floor'else'7')],11)
 s.text(35,450,'Начало X, Y, Z — нижний угол;',3.5,False)
 s.text(35,459,'X вправо на главном виде,',3.5,False)
 s.text(35,468,'Y вверх на виде сверху.',3.5,False)
 s.text(35,477,'Z вверх на главном виде.',3.5,False)
 s.text(35,486,'На виде снизу Y направлен вниз.',3.5,False)
 s.leader((240,525),(223,537),(196,537),'X0; Y0')
 s.text(35,495,'Окно W сообщается только с B.',3.5,False)
 s.text(35,504,'C — отдельное глухое отверстие.',3.5,False)
 notes=['1. Материал, допуски и шероховатость не заданы.','2. Технология и контроль не заданы.','3. Учебный лист. Не для производства.']
 if m=='invent_Ra':notes[0]='1. Остальные поверхности Ra 3,2.'
 for i,tx in enumerate(notes):s.text(652,504+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А1',designation='СПУРВ.0398',name='',scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True);s.text=old
 for i,t in enumerate(('Корпус учебный','с двумя раздельными','косыми потолками')):s.text(751,555+8*i,t,3.5)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0398.step',ROOT/'SPURV-0398.pdf')
