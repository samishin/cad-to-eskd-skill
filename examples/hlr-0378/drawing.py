from geometry import ROOT,validate_authority,views
import math,cadquery as cq
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
F=lambda q:(90+2*q[0],320-2*q[1]);T=lambda q:(90+2*q[0],545-2*q[1]);D=lambda q:(90+2*q[0],55-2*q[1]);A=lambda q:(410+2*q[0],143-2*q[1]);B=lambda q:(450+2*q[0],268-2*q[1]);VV=lambda q:(410+2*q[0],393-2*q[1])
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
def parabola(row,kind):
 if len(row)<3:return False
 k=0 if kind=='P'else 1
 f=(lambda x:12+4*((x-30)/15)**2)if kind=='P'else(lambda y:9-3*((y-55)/13)**2)
 lo,hi=(15,45)if kind=='P'else(42,68)
 return all(lo-1e-6<=a<=hi+1e-6 and abs(f(a)-b)<1e-5 for a,b in row)
def controls(solid,kind):
 from OCP.BRepAdaptor import BRepAdaptor_Curve
 faces=[f for f in solid.Faces()if f.geomType()=='EXTRUSION'and ((f.BoundingBox().xmin<20)if kind=='P'else(f.BoundingBox().xmin>70))]
 assert len(faces)==1
 ed=[e for e in faces[0].Edges()if e.geomType()=='BSPLINE'];assert len(ed)==2
 b=BRepAdaptor_Curve(ed[0].wrapped).BSpline();assert b.Degree()==2 and b.NbPoles()==3 and not b.IsRational()
 p=[b.Pole(i).Coord()for i in range(1,4)];return [(q[0 if kind=='P'else 1],q[2])for q in p]
def cubic(s,fn,p,wrong=False):
 a,b,c=p;v=lambda a,b:tuple((a[i]+2*b[i])/3 for i in(0,1))
 pp=[fn(a),fn(v(a,b)),fn(v(c,b)),fn(c)]
 if wrong:lines(s,[[a,b,c]],fn);return
 path=s.c.beginPath();path.moveTo(*s.p(*pp[0]));path.curveTo(*s.p(*pp[1]),*s.p(*pp[2]),*s.p(*pp[3]));s.c.setLineWidth(.60*U);s.c.drawPath(path,stroke=1,fill=0)
def section(s,g,fn,m,label,solid):
 kind='Q'if label=='B'else'P'
 if m!='missing_rear_'+label:
  h=g['full'];lines(s,[r for r in h['sharp']+h['silhouette'] if not parabola(r,kind)],fn)
 if m!='missing_hatch_'+label:
  path=s.c.beginPath()
  for row in closed_loops(g['section']):
   pp=[fn(p)for p in row];path.moveTo(*s.p(*pp[0]))
   for q in pp[1:]:path.lineTo(*s.p(*q))
   path.close()
  s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
  for k in range(0,1450,4):s.line((k,0),(k-594,594),.30)
  s.c.restoreState()
 lines(s,[r for r in g['section']if not parabola(r,kind)],fn)
 pp=controls(solid,kind);assert sum(len(row)>70 and parabola(row,kind)for row in g['section'])==1
 cubic(s,fn,pp,wrong=m=='polygon_floor_'+label)
def capsule_plan(s,g,fn,solid,m):
 from OCP.BRepAdaptor import BRepAdaptor_Surface
 cy=[BRepAdaptor_Surface(f.wrapped).Cylinder()for f in solid.Faces()if f.geomType()=='CYLINDER'];assert len(cy)==2
 rr=sorted([(c.Location().X(),c.Location().Y(),c.Radius())for c in cy]);n=1 if fn==T else -1
 rows=g['sharp']+g['silhouette'];arc=[]
 for row in rows:
  if len(row)>20:
   hits=[(x,y,r)for x,y,r in rr if max(abs(math.hypot(a-x,b-y*n)-r)for a,b in row)<1e-5]
   if len(hits)==1:arc.append(row);continue
  lines(s,[row],fn)
 assert len(arc)==2
 for i,(x,y,r)in enumerate(rr):
  c=fn((x,y*n))
  if m=='polygon_capsule':s.poly([fn(q)for q in arc[i][::8]],.60)
  else:s.arc(*c,2*r,90 if i==0 else -90,180,.60)
def render(step,pdf,m=None,authority_path=ROOT/'requirements.json'):
 R=validate_authority(authority_path);s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.60)
 solid=cq.importers.importStep(str(step)).val();f,t,d,a,b,v=views(solid);outline(s,f,F);capsule_plan(s,t,T,solid,m);capsule_plan(s,d,D,solid,m)
 for fn,n in((T,1),(D,-1)):
  c1=fn((64,14*n));c2=fn((90,14*n));s.center((c1[0]-14,c1[1]),(c2[0]+14,c2[1]),anchors=[c1,c2],solid=m=='solid_axis')
  for c0 in(c1,c2):s.center((c0[0],c0[1]-13),(c0[0],c0[1]+13),anchors=[c0],solid=m=='solid_axis')
 section(s,a,A,m,'A',solid);section(s,b,(lambda q:(450+3*q[0],268-3*q[1]))if m=='wrong_scale_B'else B,m,'B',solid);section(s,v,VV,m,'V',solid)
 s.text(530,82,'А-А',7);s.text(530,207,'Б-Б'if m!='wrong_caption'else'А-А',7);s.text(530,332,'В-В',7)
 s.hd(90,330,257,272,272,'120'if m!='wrong_X'else'121');s.vd(64,272,320,90,90,'24'if m!='wrong_H'else'23');s.vd(48,385,545,90,90,'80'if m!='wrong_Y'else'81')
 s.text(151,471,'P',4);s.text(270,205,'Q',4)
 c=T((90,14));u=(math.sqrt(.5),-math.sqrt(.5));q=plus(c,u,8);el=plus(c,u,23);s.leader(q,el,(315,el[1]),'2×R4'if m!='wrong_radius'else'2×R5')
 for yy,lab,ox in[(501,'А',-1),(517,'В',-1)]:
  if m=='wrong_cut_station'and lab=='В':yy+=4
  for q,out,xy in[((76,yy),(-1,0),(68,yy+11)),((344,yy),(1,0),(356,yy+11))]:cut_mark(s,q,out,(0,-1),lab,xy,m)
 for q,out,xy in[((270,41),(0,-1),(286,42)),((270,229),(0,1),(286,228))]:cut_mark(s,q,out,(-1,0),'Б',xy,m)
 # Actual station at floor/ceiling extrema, distinct from Bezier poles.
 s.vd(396,119,143,470,410,'12'if m!='wrong_P_station'else'8')
 s.vd(632,250,268,560,610,'9'if m!='wrong_Q_station'else'12')
 # The horizontal table explicitly identifies coordinate reference, actual station and off-curve poles.
 s.text(672,35,'P: X15–45; Y12–32; Z24.',3.5,False)
 s.text(672,45,'Z=12+4((X-30)/15)²',3.5,False)
 table(s,(670,736,781,826),54,[('Точка','X','Z'),('Кривая','15','16'),('Кривая','22,5','13'),('Кривая','30','12'if m!='wrong_P_table'else'8'),('Кривая','37,5','13'),('Кривая','45','16')])
 s.text(672,130,'Полюса P (X; Z), не точки кривой:',3.5,False);s.text(672,139,'(15;16), (30;8), (45;16).',3.5,False)
 s.text(672,157,'Q: X76–104; Y42–68; Z0.',3.5,False)
 s.text(672,167,'Z=9-3((Y-55)/13)²',3.5,False)
 table(s,(670,736,781,826),176,[('Точка','Y','Z'),('Кривая','42','6'),('Кривая','48,5','8,25'),('Кривая','55','9'if m!='wrong_Q_table'else'12'),('Кривая','61,5','8,25'),('Кривая','68','6')])
 s.text(672,252,'Полюса Q (Y; Z), не точки кривой:',3.5,False);s.text(672,261,'(42;6), (55;12), (68;6).',3.5,False)
 s.text(672,282,'C: сквозной продолговатый паз.',3.5,False)
 table(s,(670,718,756,794,826),291,[('Центр','X','Y','Z'),('C1','64','14','0–24'),('C2','90','14','0–24')])
 s.text(672,335,'X, Y от нижнего переднего',3.5,False);s.text(672,344,'левого угла; Z снизу, мм.',3.5,False)
 s.text(672,354,'Все координаты, мм.',3.5,False)
 notes=['1. P и Q — квадратичные линейчатые','   поверхности: P вдоль Y, Q вдоль X.','   P, Q и C не сообщаются.','2. Материал, допуски, шероховатость','   и технология не заданы.','3. Учебный лист. Не для производства.']
 if m=='wrong_note':notes[3]='2. Остальные поверхности Ra 3,2.'
 for i,tx in enumerate(notes):s.text(652,455+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А1',designation=R['designation'],name='',scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True);s.text=old
 for i,tx in enumerate(['Блок учебный','с двумя криволинейными','днищами']):s.text(751,555+8*i,tx,3.5)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0378.step',ROOT/'SPURV-0378.pdf')
