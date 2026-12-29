from geometry import ROOT,validate_authority,views
import math,cadquery as cq
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
F=lambda q:(90+2*q[0],185-2*q[1]);T=lambda q:(90+2*q[0],385-2*q[1]);D=lambda q:(550+2*q[0],185-2*q[1]);A=lambda q:(330+2*q[0],560-2*q[1]);B=lambda q:(620+2*q[0],385-2*q[1]);VV=lambda q:(670+2*q[0],385-2*q[1])
def lines(s,rr,fn):
 for row in rr:
  for a,b in zip(row,row[1:]):
   if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
def outline(s,g,fn):lines(s,g['sharp']+g['silhouette'],fn)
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
def big(s,q,d):
 x,y=q;dx,dy=d;v=(x-5.5*dx,y-5.5*dy);s.poly([q,(v[0]-.85*dy,v[1]+.85*dx),(v[0]+.85*dy,v[1]-.85*dx)],fill=1)
def mark(s,q,d,axis,t,xy,m):
 if m=='reverse_'+t:d=(-d[0],-d[1])
 s.line((q[0]-5*axis[0],q[1]-5*axis[1]),(q[0]+5*axis[0],q[1]+5*axis[1]),.8);s.line((q[0]-12*d[0],q[1]-12*d[1]),q,.30);big(s,q,d);s.text(*xy,t,7)
def rough(s,face,el,tip,value,removal=False,method=None):
 # ГОСТ 2.309-73 рис. 2б,4: actual pointer, removal bar at h, method above shelf and Ra below.
 if method and not removal:raise ValueError('explicit authorized method requires its removal symbol')
 s.line(face,el,.30);s.line(el,tip,.30);v=(face[0]-el[0],face[1]-el[1]);d=math.hypot(*v);s.arrow(*face,v[0]/d,v[1]/d)
 x,y=tip;h=4;H=7.8;span=math.sqrt(3);a=(x-h/span,y-h);b=(x+H/span,y-H);s.line(a,tip,.30);s.line(tip,b,.30)
 if removal:s.line(a,(x+h/span,y-h),.30)
 end=(x+(38 if method else 28),y-H);s.line(b,end,.30);s.text(x+5,y-2.7,value,3.5,False)
 if method:s.text(x+5,y-H-1.6,method,3.5,False)
def cut_mark(s,q,out,d,t,xy,m):
 # ГОСТ2.305 §6.5: arrow at 2.5 mm from OUTER end; stroke length8 (2.5+5.5), 2.303 table1.
 if m=='reverse_'+t:d=(-d[0],-d[1])
 x,y=q;ox,oy=out;dx,dy=d
 oa,ia=(5,5)if m=='bad_offset'else(2.5,3.5)if m=='short_stroke'else(2.5,5.5)
 s.line((x+oa*ox,y+oa*oy),(x-ia*ox,y-ia*oy),.8);s.line((x-13*dx,y-13*dy),q,.30);big(s,q,d);s.text(*xy,t,7)
def arc_axis(s,c,r,start,sweep):
 # Explicit real dash-dot arc pattern along same nominal circle; not solid contour.
 total=math.radians(sweep)*r;at=0;i=0;pat=(10,3,1,3)
 while at<total-1e-8:
  ln=min(pat[i%4],total-at)
  if i%2==0:s.arc(*c,r,start+math.degrees(at/r),math.degrees(ln/r),.30)
  at+=ln;i+=1
def removed(s,g,fn,m,label):
 if m=='false_full_'+label:outline(s,g['full'],fn)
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
def pt(r,t):a=math.radians(t);return (r*math.cos(a),r*math.sin(a))
def title(s,x,y,t,text):
 from reportlab.pdfbase import pdfmetrics
 a=pdfmetrics.stringWidth(t,'Drawing',7*U/CAP)/U;b=pdfmetrics.stringWidth(text,'Drawing',3.5*U/CAP)/U;l=x-(a+b+2)/2;s.text(l,y,t,7,False);s.text(l+a+2,y,text,3.5,False)
def angular(s,c,r,start,sweep,lab,txr=None,dy=0):
 a0=math.radians(start);a1=math.radians(start+sweep);a=(c[0]+r*math.cos(a0),c[1]-r*math.sin(a0));b=(c[0]+r*math.cos(a1),c[1]-r*math.sin(a1));s.arc(*c,r,start,sweep,.30);s.arrow(*a,math.sin(a0),math.cos(a0));s.arrow(*b,-math.sin(a1),-math.cos(a1));aa=(a0+a1)/2;rr=txr or r+10;s.text(c[0]+rr*math.cos(aa),c[1]-rr*math.sin(aa)+dy,lab,3.5)
def plus(q,d,t):return(q[0]+t*d[0],q[1]+t*d[1])
def aligned(s,a,b,n,offset,lab,short=False):
 q=plus(a,n,offset);r=plus(b,n,offset);v=(r[0]-q[0],r[1]-q[1]);ll=math.hypot(*v);d=(v[0]/ll,v[1]/ll)
 s.line(a,plus(q,n,2),.30);s.line(b,plus(r,n,2),.30);s.line(q,r,.30);s.arrow(*q,-d[0],-d[1]);s.arrow(*r,*d)
 # Horizontal dimension text placed offset normal, independent actual dimension geometry.
 s.text((q[0]+r[0])/2+n[0]*7,(q[1]+r[1])/2+n[1]*7,lab,3.5)
def table(s,cols,y,rows,dy=11,size=3.5):
 for i in range(len(rows)+1):s.line((cols[0],y+i*dy),(cols[-1],y+i*dy),.30)
 for x in cols:s.line((x,y),(x,y+dy*len(rows)),.30)
 for i,row in enumerate(rows):
  for j,tx in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+8+dy*i,tx,size)
def render(step,pdf,m=None,authority_path=ROOT/'requirements.json'):
 R=validate_authority(authority_path);s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.60)
 solid=cq.importers.importStep(str(step)).val();f,t,d,a,b,v=views(solid);outline(s,f,F);outline(s,t,T);cx,cy,r=t["analytic_circle"];s.circle(*T((cx,cy)),2*r,.60) if m!="polygon_C_plan" else s.poly([T((cx+r*math.cos(k*math.pi/6),cy+r*math.sin(k*math.pi/6))) for k in range(12)],.60);outline(s,d,D);section(s,a,A,m,'A');section(s,b,(lambda q:(620+3*q[0],385-3*q[1]))if m=='wrong_scale_B'else B,m,'B');section(s,v,VV,m,'V')
 s.text(210,435,'А-А',7);s.text(500,242,'Б-Б'if m!='wrong_caption'else'А-А',7);s.text(750,230,'В-В',7)
 s.hd(90,330,34,49,73,'120'if m!='wrong_X'else'121');s.vd(55,225,385,90,90,'80'if m!='wrong_Y'else'81')
 # Geometric roof crease in actual plan: label four corners and two facet identities.
 for x,y,t0,off in[(0,0,'1',(9,10)),(120,0,'2',(-7,10)),(120,80,'3',(-7,-8)),(0,80,'4',(9,-8))]:
  q=T((x,y));s.text(q[0]+off[0],q[1]+off[1],t0,3.5)
 s.text(278,313,'R1',4);s.text(110,245,'R2',4)
 for x,y,t0,off in[(70,12,'A1',(-9,8)),(94,12,'A2',(10,8)),(70,30,'A3',(-9,-7))]:
  q=T((x,y));s.text(q[0]+off[0],q[1]+off[1],t0,3.5)
 c=T((35,55));s.center((c[0]-21,c[1]),(c[0]+21,c[1]),anchors=[c],solid=m=='solid_axis');s.center((c[0],c[1]-21),(c[0],c[1]+21),anchors=[c],solid=m=='solid_axis')
 theta=math.radians(45);u=(math.cos(theta),-math.sin(theta));q=plus(c,u,16);el=plus(c,u,33);s.leader(q,el,(224,el[1]),'C ⌀16'if m!='wrong_C_d'else'C ⌀17')
 # Open side B polygon vertices and physically positioned depth.
 for y,z,t0,off in[(45,8,'B1',(8,10)),(65,8,'B2',(-9,10)),(62,20,'B3',(-9,-7)),(48,20,'B4',(8,-7))]:
  q=D((-y,z));s.text(q[0]+off[0],q[1]+off[1],t0,3.5)
 s.leader((454,145),(478,164),(526,164),'B, глуб. 22 мм'if m!='wrong_B_depth'else'B, глуб. 23 мм')
 # Three actual cut plane addresses.
 for yy,lab in[(349,'А'),(275,'Б')]:
  if m=='wrong_cut_station'and lab=='Б':yy+=4
  for q,out,xy in[((76,yy),(-1,0),(71,yy-16)),((344,yy),(1,0),(356,yy-16))]:cut_mark(s,q,out,(0,1),lab,xy,m)
 for q,out,xy in[((160,213),(0,-1),(177,207)),((160,398),(0,1),(177,408))]:cut_mark(s,q,out,(-1,0),'В',xy,m)
 # Actual flat-bottom Z35 at C-C, not constant depth measured from a sloped face.
 s.vd(645,315,385,764,670,'35'if m!='wrong_C_floor'else'36')
 c=VV((55,35));s.center((c[0],c[1]+4),(c[0],c[1]-45),anchors=[c],solid=m=='solid_axis')
 # Independent numeric coordinate tables; four roof vertices and three A vertices fully define surfaces.
 s.text(592,35,'Вершины наружных граней, мм',3.5,False)
 table(s,(592,648,704,815),44,[('Точка','Z','Грань'),('1','24','R1/R2'),('2','48','R1'),('3','56','R1/R2'),('4','68'if m!='wrong_roof_z'else'67','R2')])
 s.text(592,110,'Общее ребро 1–3; грани плоские.',3.5,False);s.text(592,119,'XY — углы габарита на виде сверху.',3.5,False)
 s.text(592,128,'Координаты окна A и центра C, мм',3.5,False)
 table(s,(592,637,682,727,815),137,[('Эл.','X','Y','Адрес'),('A1','70','12','Вершина'),('A2','94'if m!='wrong_A_coord'else'93','12','Вершина'),('A3','70','30','Вершина'),('C','35','55','Ось')])
 s.text(592,202,'A — сквозное окно в грани R1.',3.5,False)
 s.text(592,212,'C — глухое, открыто на грани R2.',3.5,False)
 s.text(380,425,'Координаты вершин B, мм',3.5,False)
 table(s,(380,422,469,516,610),434,[('Точка','Y','Z','Адрес'),('B1','45','8','Вершина'),('B2','65','8','Вершина'),('B3','62','20','Вершина'),('B4','48','20','Вершина')])
 s.text(380,500,'B открыта слева; глубина вдоль X.',3.5,False)
 s.text(380,510,'X, Y от нижнего переднего левого угла.',3.5,False)
 s.text(380,520,'Z от нижней плоскости; мм.',3.5,False)
 notes=['1. R1 и R2 — смежные наклонные грани.', '   Устье C — эллипс на наклонной грани.', '2. A, B и C не сообщаются.', '   Дно C плоское, на уровне Z35.', '3. Материал, допуски, шероховатость','   и технология не заданы.','4. Учебный лист. Не для производства.']
 if m=='wrong_note':notes[4]='3. Остальные поверхности Ra 3,2.'
 for i,tx in enumerate(notes):s.text(652,455+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А1',designation=R['designation'],name='',scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True);s.text=old
 for i,tx in enumerate(['Блок учебный','с наклонными','гранями']):s.text(751,555+8*i,tx,3.5)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0374.step',ROOT/'SPURV-0374.pdf')
