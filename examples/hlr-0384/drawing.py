from geometry import ROOT,validate_authority,views
import math,cadquery as cq
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
F=lambda q:(90+2*q[0],215-2*q[1]);T=lambda q:(90+2*q[0],350-2*q[1]);D=lambda q:(90+2*q[0],45-2*q[1]);A=lambda q:(250+2*q[0],185-2*q[1]);B=lambda q:(405+2*q[0],185-2*q[1])
def lines(s,rr,fn):
 for row in rr:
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
  for k in range(0,1450,4):s.line((k,0),(k-420,420),.30)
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
  for k in range(0,1450,4):s.line((k,0),(k-420,420),.30)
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
def plan(s,g,fn,solid,m):
 from OCP.BRepAdaptor import BRepAdaptor_Surface
 cy=[BRepAdaptor_Surface(f.wrapped).Cylinder()for f in solid.Faces()if f.geomType()=='CYLINDER']
 n=1 if fn==T else -1
 rr=[(q.Location().X(),n*q.Location().Y(),q.Radius())for q in cy if q.Radius()!=3 or n==-1]
 rows=g['sharp']+g['silhouette'];covered=[]
 for x,y,r in rr:
  hit=[i for i,row in enumerate(rows)if i not in covered and len(row)>20 and max(abs(math.hypot(a-x,b-y)-r)for a,b in row)<.35]
  assert len(hit)==1,(x,y,r,hit);covered+=hit
  if m=='polygon_plan':lines(s,[rows[hit[0]]],fn);continue
  if r>10:s.arc(*fn((x,y)),2*r,0 if n==1 else -90,90,.60)
  else:s.circle(*fn((x,y)),2*r,.60)
 lines(s,[r for i,r in enumerate(rows)if i not in covered],fn)
def render(step,pdf,m=None,authority_path=ROOT/'requirements.json'):
 R=validate_authority(authority_path);s=S(pdf,paper_mode=True);s.w,s.h=594,420;s.c.setPageSize((594*U,420*U));s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,589,415,.60)
 solid=cq.importers.importStep(str(step)).val();f,t,d,a,b=views(solid);outline(s,f,F);plan(s,t,T,solid,m);plan(s,d,D,solid,m);section0(s,a,A,m,'A');section0(s,b,(lambda q:(405+3*q[0],185-3*q[1]))if m=='wrong_scale_B'else B,m,'B')
 s.text(310,130,'А-А',7);s.text(470,130,'Б-Б'if m!='wrong_caption'else'А-А',7)
 s.vd(71,191,215,90,90,'12'if m!='wrong_H0'else'13');s.vd(205,179,215,190,190,'18'if m!='wrong_H50'else'19')
 c=T((0,0));s.center((83,350),(114,350),anchors=[c],solid=m=='solid_axis');s.center((90,357),(90,326),anchors=[c],solid=m=='solid_axis')
 c0=D((0,0));s.center((83,45),(130,45),anchors=[c0],solid=m=='solid_axis');s.center((90,38),(90,85),anchors=[c0],solid=m=='solid_axis')
 u=(math.sqrt(.5),-math.sqrt(.5));q=plus(c,u,100);el=plus(c,u,122);s.leader(q,el,(235,el[1]),'R50'if m!='wrong_R50'else'R51')
 u=(math.sqrt(.5),math.sqrt(.5));q=plus(c0,u,40);el=plus(c0,u,15);s.leader(q,el,(55,el[1]),'R20'if m!='wrong_R20'else'R21')
 s.line((130,350),(116,350),.30);s.line((90,310),(90,324),.30)
 s.arc(*c,28,0,90,.30);s.arrow(118,350,0,1);s.arrow(90,322,-1,0);s.text(110,326,'90°'if m!='wrong_angle'else'89°',3.5)
 c=T((30,15));u=(math.sqrt(.5),-math.sqrt(.5));q=plus(c,u,8);el=plus(c,u,38);s.leader(q,el,(232,el[1]),'T: ⌀8'if m!='wrong_T_d'else'T: ⌀9')
 c=D((15,-35));u=(-math.sqrt(.5),-math.sqrt(.5));q=plus(c,u,6);el=plus(c,u,30);s.leader(q,el,(55,el[1]),'B: ⌀6'if m!='wrong_B_d'else'B: ⌀7')
 for fn,xy,r in[(T,(30,15),4),(D,(30,-15),4),(D,(15,-35),3)]:
  c=fn(xy);sz=2*r+5;s.center((c[0]-sz,c[1]),(c[0]+sz,c[1]),anchors=[c],solid=m=='solid_axis');s.center((c[0],c[1]-sz),(c[0],c[1]+sz),anchors=[c],solid=m=='solid_axis')
 for q,out,xy in[((76,320),(-1,0),(68,337)),((204,320),(1,0),(216,337))]:cut_mark(s,q,out,(0,-1),'А',xy,m)
 for q,out,xy in[((120,31),(0,-1),(136,26)),((120,159),(0,1),(136,163))]:cut_mark(s,(q[0]+(4 if m=='wrong_cut_station'else 0),q[1]),out,(-1,0),'Б',xy,m)
 s.vd(525,175,185,481,505,'5'if m!='wrong_B_depth'else'6')
 s.text(260,225,'Координаты центров, мм',3.5,False)
 table(s,(260,310,350,390),234,[('Эл.','X','Y'),('T','30','15'if m!='wrong_T_addr'else'16'),('B','15','35'if m!='wrong_B_addr'else'36')])
 s.text(260,278,'T — вертикальное сквозное.',3.5,False)
 s.text(260,287,'B — глухое с нижней стороны.',3.5,False)
 s.text(260,296,'Начало — центр кольцевых дуг.',3.5,False)
 s.text(260,305,'X вправо, Y вверх на виде сверху.',3.5,False)
 s.text(260,314,'Z от нижней плоскости, мм.',3.5,False)
 notes=['1. Верхняя плоскость Z=12+0,12X.','   T: диаметр цилиндра, не эллипса.','2. Материал, допуски, шероховатость','   и технология не заданы.','3. Учебный лист. Не для производства.']
 if m=='wrong_slope_note':notes[0]='1. Верхняя плоскость Z=12+0,12Y.'
 if m=='wrong_note':notes[2]='2. Остальные поверхности Ra 3,2.'
 for i,tx in enumerate(notes):s.text(405,310+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А2',designation=R['designation'],name='',scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True);s.text=old
 for i,tx in enumerate(['Сектор учебный','кольцевой с наклонным','торцом']):s.text(504,381+8*i,tx,3.5)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0384.step',ROOT/'SPURV-0384.pdf')
