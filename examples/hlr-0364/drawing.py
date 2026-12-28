from geometry import ROOT,validate_authority,views
import math,cadquery as cq
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
F=lambda q:(90+2*q[0],70-2*q[1]);T=lambda q:(90+2*q[0],300-2*q[1]);A=lambda q:(430+2*q[0],400-2*q[1]);B=lambda q:(820+2*q[0],400-2*q[1])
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
def render(step,pdf,m=None,authority_path=ROOT/'requirements.json'):
 R=validate_authority(authority_path);s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.60)
 solid=cq.importers.importStep(str(step)).val();f,t,a,b=views(solid);outline(s,f,F);outline(s,t,T);section(s,a,A,m,'A');section(s,b,(lambda q:(820+3*q[0],400-3*q[1]))if m=='wrong_scale_B'else B,m,'B')
 s.text(270,343,'А-А',7);s.text(780,343,'Б-Б'if m!='wrong_caption'else'А-А',7)
 s.hd(90,410,83,70,70,'160'if m!='wrong_width'else'161');s.vd(55,100,300,150,90,'100');s.vd(440,34,70,410,410,'18'if m!='wrong_thickness'else'19')
 for y,lab in[(210,'А'),(140,'Б')]:
  for q,out,xy in[((76,y),(-1,0),(70,y-16)),((424,y),(1,0),(435,y-16))]:cut_mark(s,q,out,(0,1),lab,xy,m)
 # Geometry only coordinate origins and uniquely labelled feature centres.
 p0=(36,45);q0=(118,55);holes=[('C',78,45,14)]+[(f'P{k+1}',36+16*math.cos(math.radians(120*k)),45+16*math.sin(math.radians(120*k)),3.5)for k in range(3)]+[(f'Q{k+1}',x,y,4.5)for k,(x,y)in enumerate([(104,45),(132,45),(104,65),(132,65)])]
 for _,x,y,r in holes:
  q=T((x,y));sz=2*r+3;s.center((q[0]-sz,q[1]),(q[0]+sz,q[1]),anchors=[q],solid=m=='solid_axis');s.center((q[0],q[1]-sz),(q[0],q[1]+sz),anchors=[q],solid=m=='solid_axis')
 c=T(p0);arc_axis(s,c,32,0,360) if m!='missing_P_pcd'else None
 s.center((c[0]-37,c[1]),(c[0]+37,c[1]),anchors=[c],solid=m=='solid_axis');s.center((c[0],c[1]-37),(c[0],c[1]+37),anchors=[c],solid=m=='solid_axis')
 c=T(q0);s.center((c[0]-32,c[1]),(c[0]+32,c[1]),anchors=[c],solid=m=='solid_axis');s.center((c[0],c[1]-24),(c[0],c[1]+24),anchors=[c],solid=m=='solid_axis')
 for x,y,t0 in[(36,45,'P'),(118,55,'Q'),(78,45,'C'),(75,80,'B')]:
  q=T((x,y));s.text(q[0]+(11 if t0=='B'else 5),q[1]-10,t0,4)
 # Lead to true circular C/P/Q walls with collinear radial geometry and clear shelves.
 for c,r,a0,R0,ex,lab in [(T((78,45)),28,110,48,195,'⌀28'if m!='wrong_C'else'⌀27'),(T((28,45+8*math.sqrt(3))),7,160,40,90,'3 отв. ⌀7'if m!='wrong_P'else'3 отв. ⌀9'),(T((132,65)),9,35,38,406,'4 отв. ⌀9'if m!='wrong_Q'else'4 отв. ⌀7')]:
  d0=(math.cos(math.radians(a0)),-math.sin(math.radians(a0)));q=plus(c,d0,r);el=plus(c,d0,R0);s.leader(q,el,(ex,el[1]),lab)
 # Direct gabarit-cut endpoint coordinates and two independent group tables.
 def table(x,y,cols,rows,dy=11):
  xx=[x]
  for w in cols:xx.append(xx[-1]+w)
  for i in range(len(rows)+1):s.line((x,y+i*dy),(xx[-1],y+i*dy),.30)
  for v in xx:s.line((v,y),(v,y+dy*len(rows)),.30)
  for i,row in enumerate(rows):
   for j,tx in enumerate(row):s.text((xx[j]+xx[j+1])/2,y+8+dy*i,tx,3.5)
 s.text(482,42,'Геометрические координаты от O, мм',3.5,False)
 table(480,50,[32,38,38,90,90],[('Эл.','X','Y','Геометрия','Примечание'),('C','78','45','см. вид','Сквозное'),('P','36','45','Окружность ⌀32','Сквозные'),('Q','118'if m!='wrong_Q_coord'else'119','55','Сетка','Сквозные'),('B','75','80','см. Б-Б','Глухое')])
 s.text(482,124,'P: фаза первого 0°, остальные через 120°.',3.5,False)
 s.text(482,134,'Q: шаг X 28; шаг Y 20; центр сетки Q.',3.5,False)
 s.text(482,144,'0° — луч +X; направления X, Y указаны на виде.',3.5,False)
 s.text(482,164,'Концы угловых срезов, координаты от O, мм',3.5,False)
 table(480,172,[32,38,38],[('Точка','X','Y'),('1','134','0'),('2','160','26'),('3','30','100'),('4','0','70')])
 for p,tx,off in[((134,0),'1',(-8,-9)),((160,26),'2',(-13,-3)),((30,100),'3',(2,11)),((0,70),'4',(11,2))]:
  q=T(p);s.text(q[0]+off[0],q[1]+off[1],tx,3.5)
 s.text(96,307,'O',4);s.text(139,313,'X',4);s.text(80,276,'Y',4);s.line((90,310),(130,310),.30);s.arrow(130,310,1,0);s.line((81,300),(81,280),.30);s.arrow(81,280,0,-1)
 # Actual oblique B section: true mouth-axis point, normal flat floor and 30° from vertical.
 c=B((-75,18));d0=(-.5,math.sqrt(3)/2);n=(-math.sqrt(3)/2,-.5);floor=plus(c,d0,18);mid=plus(c,d0,8)
 s.center(plus(c,d0,-22),plus(c,d0,22),anchors=[c,floor],solid=m=='solid_axis')
 aligned(s,c,floor,n,45,'9'if m!='wrong_B_depth'else'7,79')
 a0,b0=plus(mid,n,8),plus(mid,n,-8);aligned(s,a0,b0,(-d0[0],-d0[1]),36,'⌀8'if m!='wrong_B_d'else'⌀9')
 s.line(c,(c[0],c[1]-64),.30);s.line(plus(c,d0,-43),plus(c,d0,-64),.30)
 angular(s,c,55,60,30,'30°'if m!='wrong_B_angle'else'25°',66)
 notes=['1. C, P и Q — сквозные отверстия.','   B — независимое глухое отверстие.','2. Длина B задана вдоль оси от устья.','   Дно плоское, перпендикулярно оси.','3. Материал, допуски, шероховатость','   и технология не заданы.','4. Учебный лист. Не для производства.']
 if m=='wrong_note':notes[4]='3. Остальные поверхности Ra 3,2.'
 for i,tx in enumerate(notes):s.text(652,439+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А1',designation=R['designation'],name='',scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True);s.text=old
 for i,tx in enumerate(['Плита переходная','с двумя группами','отверстий']):s.text(751,555+8*i,tx,3.5)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0364.step',ROOT/'SPURV-0364.pdf')
