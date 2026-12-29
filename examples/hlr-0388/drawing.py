from geometry import ROOT,validate_authority,views
import math,cadquery as cq
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
F=lambda q:(170+2*q[0],245-2*q[1]);T=lambda q:(170+2*q[0],345-2*q[1]);D=lambda q:(170+2*q[0],75-2*q[1]);A=lambda q:(400+2*q[0],130-2*q[1]);B=lambda q:(650+2*q[0],130-2*q[1]);VV=lambda q:(400+2*q[0],300-2*q[1]);G=lambda q:(650+2*q[0],300-2*q[1])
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
def ellipse_arc(s,c,a,b,start=0,extent=360,w=.60):
 x,y=c;s.c.setLineWidth(w*U);s.c.arc(*s.p(x-a,y+b),*s.p(x+a,y-b),startAng=start,extent=extent)
def plan(s,g,fn,solid,m):
 from OCP.BRepAdaptor import BRepAdaptor_Surface,BRepAdaptor_Curve
 ex=[f for f in solid.Faces()if f.geomType()=='EXTRUSION'];outer=[f for f in ex if BRepAdaptor_Surface(f.wrapped).BasisCurve().Ellipse().MajorRadius()>20];assert len(outer)==1
 ed=[BRepAdaptor_Curve(e.wrapped).Ellipse()for e in outer[0].Edges()if e.geomType()=='ELLIPSE'];assert len(ed)==2
 rr=sorted([(q.Location().X(),q.MajorRadius(),q.MinorRadius())for q in ed]);n=1 if fn==T else -1
 rows=g['sharp']+g['silhouette'];covered=[]
 for i,(x,a,b)in enumerate(rr):
  hit=[j for j,row in enumerate(rows)if j not in covered and len(row)>20 and max(abs(((p-x)/a)**2+(q/b)**2-1)for p,q in row)<1e-5]
  assert len(hit)==(3 if (n==1 and i==1)or(n==-1 and i==0)else 1 if n==1 else 2),(x,hit)
  covered+=hit
  if m=='polygon_plan':lines(s,[rows[j]for j in hit],fn);continue
  if (n==1 and i==1)or(n==-1 and i==0):ellipse_arc(s,fn((x,0)),2*a,2*b)
  else:ellipse_arc(s,fn((x,0)),2*a,2*b,90 if n==1 else -90,180)
 # actual circular bores and distinct lower elliptical cavity
 cy=[BRepAdaptor_Surface(f.wrapped).Cylinder()for f in solid.Faces()if f.geomType()=='CYLINDER']
 for q in cy:
  x,y,_=q.Location().Coord();r=q.Radius()
  if r==3 and n==-1:continue
  hit=[j for j,row in enumerate(rows)if j not in covered and len(row)>20 and max(abs(math.hypot(p-x,v-y*n)-r)for p,v in row)<.005];assert len(hit)==1;covered+=hit
  if m=='polygon_plan':lines(s,[rows[j]for j in hit],fn)
  else:s.circle(*fn((x,y*n)),2*r,.60)
 if n==-1:
  el=[f for f in ex if f not in outer];assert len(el)==1
  a=BRepAdaptor_Surface(el[0].wrapped).BasisCurve().Ellipse();x,y,_=a.Location().Coord();aa,bb=a.MajorRadius(),a.MinorRadius()
  hit=[j for j,row in enumerate(rows)if j not in covered and len(row)>20 and max(abs(((p-x)/aa)**2+((q-y*n)/bb)**2-1)for p,q in row)<1e-5];assert len(hit)==1;covered+=hit
  if m=='polygon_plan':lines(s,[rows[j]for j in hit],fn)
  else:ellipse_arc(s,fn((x,y*n)),2*aa,2*bb)
 lines(s,[r for j,r in enumerate(rows)if j not in covered],fn)
def render(step,pdf,m=None,authority_path=ROOT/'requirements.json'):
 r=validate_authority(authority_path);s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(r['designation']+' '+r['name']);s.rect(20,5,836,589,.60)
 solid=cq.importers.importStep(str(step)).val();f,t,d,a,b,v,g=views(solid);outline(s,f,F);plan(s,t,T,solid,m);plan(s,d,D,solid,m)
 section0(s,a,A,m,'A');section0(s,b,(lambda q:(650+3*q[0],130-3*q[1]))if m=='wrong_scale_B'else B,m,'B');section0(s,v,VV,m,'V');section0(s,g,G,m,'G')
 for tx,x,y in [('А-А',410,35),('Б-Б'if m!='wrong_caption'else'А-А',660,35),('В-В',410,205),('Г-Г',650,205)]:s.text(x,y,tx,7)
 # True end translation from corresponding extreme vertices.
 s.hd(110,130,145,245,165,'10'if m!='wrong_shift'else'11');s.vd(82,165,245,130,110,'40'if m!='wrong_H'else'41')
 s.hd(130,250,406,345,345,'60'if m!='wrong_major'else'61');s.vd(270,309,381,190,190,'36'if m!='wrong_minor'else'35')
 s.center((168,253),(192,157),anchors=[F((0,0)),F((10,40))],solid=m=='solid_axis')
 for fn in(T,D):
  c0=fn((0,0));c1=fn((10,0));s.center((c0[0]-67,c0[1]),(c1[0]+67,c1[1]),anchors=[c0,c1],solid=m=='solid_axis')
  for c in(c0,c1):s.center((c[0],c[1]-43),(c[0],c[1]+43),anchors=[c],solid=m=='solid_axis')
 for fn,xy,a0,b0 in[(T,(5,8),4,4),(T,(20,-6),3,3),(D,(5,-8),4,4),(D,(-10,7),4,2)]:
  c=fn(xy);sx=2*a0+5;sy=2*b0+5;s.center((c[0]-sx,c[1]),(c[0]+sx,c[1]),anchors=[c],solid=m=='solid_axis');s.center((c[0],c[1]-sy),(c[0],c[1]+sy),anchors=[c],solid=m=='solid_axis')
 c=T((5,8));u=(math.sqrt(.5),-math.sqrt(.5));q=plus(c,u,8);el=plus(c,u,43);s.leader(q,el,(260,el[1]),'T: ⌀8'if m!='wrong_T_d'else'T: ⌀9')
 c=T((20,-6));u=(math.sqrt(.5),math.sqrt(.5));q=plus(c,u,6);el=plus(c,u,45);s.leader(q,el,(285,el[1]),'A: ⌀6'if m!='wrong_A_d'else'A: ⌀7')
 s.text(144,51,'B',4)
 for yy,lab,dd in[(329,'А',(0,-1)),(357,'Б',(0,-1))]:
  for q,out,xy in[((96,yy),(-1,0),(82,yy+18)),((264,yy),(1,0),(279,yy+18))]:cut_mark(s,q,out,dd,lab,xy,m)
 for q,out,xy in[((96,61),(-1,0),(82,45)),((264,61),(1,0),(279,45))]:cut_mark(s,q,out,(0,1),'В',xy,m)
 for q,out,xy in[((150,25),(0,-1),(166,20)),((150,125),(0,1),(166,133))]:cut_mark(s,(q[0]+(4 if m=='wrong_cut_station'else 0),q[1]),out,(-1,0),'Г',xy,m)
 s.vd(750,50,66,696,696,'8'if m!='wrong_A_depth'else'9')
 s.vd(480,286,300,388,455.2770798393,'7'if m!='wrong_B_depth'else'8')
 s.hd(372,388,318,300,300,'8'if m!='wrong_B_major'else'9')
 s.hd(632,640,318,300,300,'4'if m!='wrong_B_minor'else'5',short=True)
 s.text(360,360,'Координаты центров, мм',3.5,False)
 table(s,(360,406,451,496,550),369,[('Эл.','X','Y','Z'),('T','5','8'if m!='wrong_T_addr'else'9','0–40'),('A','20','-6','32–40'),('B','-10','-7'if m!='wrong_B_addr'else'-8','0–7')])
 s.text(360,425,'Начало — центр нижнего эллипса.',3.5,False)
 s.text(360,434,'X вправо, Y вверх на виде сверху.',3.5,False)
 s.text(360,443,'Z от нижней плоскости, мм.',3.5,False)
 s.text(360,461,'T — вертикальное сквозное.',3.5,False)
 s.text(360,470,'A — верхнее глухое круглое.',3.5,False)
 s.text(360,479,'B — нижнее глухое эллиптическое.',3.5,False)
 notes=['1. Горизонтальные сечения —','   эллипсы 60×36; центры (Z/4; 0).','   Образующие параллельны вектору','   (10; 0; 40), мм.','2. Материал, допуски, шероховатость','   и технология не заданы.','3. Учебный лист. Не для производства.']
 if m=='wrong_note':notes[4]='2. Остальные поверхности Ra 3,2.'
 for i,tx in enumerate(notes):s.text(652,433+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А1',designation='СПУРВ.0388',name='',scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True);s.text=old
 for i,tx in enumerate(['Образец учебный','с наклонными образующими','эллиптической призмы']):s.text(751,555+8*i,tx,3.5)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0388.step',ROOT/'SPURV-0388.pdf')
