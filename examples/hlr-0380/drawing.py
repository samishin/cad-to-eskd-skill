from geometry import ROOT,validate_authority,views
import math,cadquery as cq
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
F=lambda q:(320+2*q[0],130-2*q[1]);T=lambda q:(170+2*q[0],130-2*q[1]);D=lambda q:(660+2*q[0],130-2*q[1]);A=lambda q:(120+2*q[0],300-2*q[1]);B=lambda q:(425+2*q[0],300-2*q[1]);VV=lambda q:(180+2*q[0],477-2*q[1])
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
def radial(z,kind):return 19+5*((z-30)/12)**2 if kind=='P'else 27-3*((z-66)/12)**2
def classify(row):
 if len(row)<3:return None
 for k,lo,hi in(('P',18,42),('Q',54,78)):
  for sign in(-1,1):
   if all(lo-1e-6<=a<=hi+1e-6 and abs(sign*radial(a,k)-b)<1e-5 for a,b in row):return k,sign
 return None
def control_data(solid):
 from OCP.BRepAdaptor import BRepAdaptor_Surface
 out={}
 for f in solid.Faces():
  if f.geomType()=='REVOLUTION':
   b=BRepAdaptor_Surface(f.wrapped).BasisCurve().BSpline();assert b.Degree()==2 and b.NbPoles()==3 and not b.IsRational();p=[b.Pole(i).Coord()for i in(1,2,3)];out['P'if p[0][2]<30 else'Q']=[(z,math.hypot(x,y))for x,y,z in p]
 assert len(out)==2;return out
def cubic(s,fn,p,wrong=False):
 a,b,c=p;v=lambda a,b:tuple((a[i]+2*b[i])/3 for i in(0,1));pp=[fn(a),fn(v(a,b)),fn(v(c,b)),fn(c)]
 if wrong:lines(s,[[a,b,c]],fn);return
 path=s.c.beginPath();path.moveTo(*s.p(*pp[0]));path.curveTo(*s.p(*pp[1]),*s.p(*pp[2]),*s.p(*pp[3]));s.c.setLineWidth(.60*U);s.c.drawPath(path,stroke=1,fill=0)
def longitudinal(s,g,fn,m,label,solid,cut=False):
 h=g['full']if cut else g
 if m!='missing_rear_'+label:lines(s,[r for r in h['sharp']+h['silhouette']if classify(r)is None],fn)
 if cut:
  if m!='missing_hatch_'+label:
   path=s.c.beginPath()
   for row in closed_loops(g['section']):
    pp=[fn(p)for p in row];path.moveTo(*s.p(*pp[0]))
    for q in pp[1:]:path.lineTo(*s.p(*q))
    path.close()
   s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
   for k in range(0,1450,4):s.line((k,0),(k-594,594),.30)
   s.c.restoreState()
  lines(s,[r for r in g['section']if classify(r)is None],fn)
 rr=h['sharp']+h['silhouette']+(g['section']if cut else[])
 pp=control_data(solid)
 assert set(classify(row)for row in rr if classify(row))=={(k,sg)for k in('P','Q')for sg in(-1,1)}
 for k in('P','Q'):
  for sg in(-1,1):cubic(s,fn,[(z,sg*r)for z,r in pp[k]],wrong=m=='polygon_'+label)
def end_circles(s,g,fn,solid,m):
 from OCP.BRepAdaptor import BRepAdaptor_Surface
 # actual outer revolved radius and real bore cylinder address; derive from BRep, not nominal substitution.
 right=fn==T;n=1 if right else -1;cc=[]
 for f in solid.Faces():
  if f.geomType()=='CYLINDER':
   c=BRepAdaptor_Surface(f.wrapped).Cylinder();x,y,z=c.Location().Coord()
   if math.hypot(x,y)>1 and ((z>80)if right else(z<1)):cc.append((-n*y,x,c.Radius()))
 assert len(cc)==1
 rs=sorted(set(round(BRepAdaptor_Surface(f.wrapped).Cylinder().Radius(),8)for f in solid.Faces()if f.geomType()=='CYLINDER'and BRepAdaptor_Surface(f.wrapped).Cylinder().Radius()>20));assert len(rs)==1
 maxr=max(r for k,p in control_data(solid).items()for r in [p[0][1]/4+p[1][1]/2+p[2][1]/4])
 target=[(0,0,rs[0]),(0,0,maxr),cc[0]]
 rows=g['sharp']+g['silhouette'];assert len(rows)==3
 for x,y,r in target:
  hits=[row for row in rows if len(row)>20 and max(abs(math.hypot(a-x,b-y)-r)for a,b in row)<.005];assert len(hits)==1
  if m=='polygon_end':lines(s,hits,fn)
  else:s.circle(*fn((x,y)),2*r,.60)
def norm(v):
 ll=math.hypot(*v);return(v[0]/ll,v[1]/ll)
def lens_mark(s,c,axis,d,lab,m):
 for sg in(-1,1):
  out=(axis[0]*sg,axis[1]*sg);q=plus(c,out,67);xy=plus(plus(q,out,8),d,-12);cut_mark(s,q,out,d,lab,xy,m)
def render(step,pdf,m=None,authority_path=ROOT/'requirements.json'):
 R=validate_authority(authority_path);s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.60)
 solid=cq.importers.importStep(str(step)).val();f,t,d,a,b,v=views(solid);longitudinal(s,f,F,m,'F',solid);end_circles(s,t,T,solid,m);end_circles(s,d,D,solid,m)
 longitudinal(s,a,A,m,'A',solid,True);longitudinal(s,b,(lambda q:(425+3*q[0],300-3*q[1]))if m=='wrong_scale_B'else B,m,'B',solid,True);section0(s,v,VV,m,'V')
 s.text(216,218,'А-А',7);s.text(521,218,'Б-Б'if m!='wrong_caption'else'А-А',7);s.text(180,410,'В-В',7)
 s.hd(320,512,44,82,82,'96'if m!='wrong_length'else'95');s.vd(540,82,178,512,512,'⌀48'if m!='wrong_OD'else'⌀47')
 for fn in(F,A,B):
  c1=fn((0,0));c2=fn((96,0));s.center((c1[0]-7,c1[1]),(c2[0]+7,c2[1]),anchors=[c1,c2],solid=m=='solid_axis')
 for fn,pc in((T,(-4,-7)),(D,(-5,6))):
  c=fn((0,0));s.center((c[0]-61,c[1]),(c[0]+61,c[1]),anchors=[c],solid=m=='solid_axis');s.center((c[0],c[1]-61),(c[0],c[1]+61),anchors=[c],solid=m=='solid_axis')
  cc=fn(pc);s.center((cc[0]-14,cc[1]),(cc[0]+14,cc[1]),anchors=[cc],solid=m=='solid_axis');s.center((cc[0],cc[1]-14),(cc[0],cc[1]+14),anchors=[cc],solid=m=='solid_axis')
 # Direct eccentric hole diameters, correct radial arrows from actual projected center.
 c=T((-4,-7));u=norm((-1,1));q=plus(c,u,10);el=plus(c,u,47);s.leader(q,el,(85,el[1]),'R: ⌀10'if m!='wrong_R_d'else'R: ⌀11')
 c=D((-5,6));u=norm((-1,-1));q=plus(c,u,8);el=plus(c,u,47);s.leader(q,el,(575,el[1]),'L: ⌀8'if m!='wrong_L_d'else'L: ⌀9')
 # The view-direction arrows are derived from actual source normal and end projection, not dimension arrows.
 lens_mark(s,D((0,0)),norm((-5,-6)),norm((-6,5)),'А',m)
 lens_mark(s,T((0,0)),norm((-4,7)),norm((7,4)),'Б',m)
 for q,out,xy in[((416,62),(0,-1),(432,62)),((416,198),(0,1),(432,198))]:cut_mark(s,(q[0]+(4 if m=='wrong_cut_station'else 0),q[1]),out,(-1,0),'В',xy,m)
 # Actual blind floor depth dims: correct diametrical sections through bore axes.
 yl=300-2*(math.sqrt(61)+4);yr=300+2*(math.sqrt(65)+5)
 s.hd(120,148,239,yl,yl,'14'if m!='wrong_L_depth'else'15');s.hd(589,617,371,yr,yr,'14'if m!='wrong_R_depth'else'13')
 c=VV((0,0));s.center((c[0]-55,c[1]),(c[0]+55,c[1]),anchors=[c],solid=m=='solid_axis');s.center((c[0],c[1]-45),(c[0],c[1]+55),anchors=[c],solid=m=='solid_axis')
 s.vd(250,437,477,180+2*math.sqrt(176),180,'20'if m!='wrong_flat'else'21')
 # Independent source table of true stations and separate poles, plus eccentric coordinates and finite flat.
 s.text(670,230,'P: R=19+5((Z-30)/12)²'if m!='wrong_P_function'else'P: R=19-5((Z-30)/12)²',3.5,False);s.text(670,239,'Q: R=27-3((Z-66)/12)²',3.5,False)
 table(s,(670,712,764,825),247,[('Пояс','Z','R'),('P','18','24'),('P','30','19'if m!='wrong_P_station'else'14'),('P','42','24'),('Q','54','24'),('Q','66','27'if m!='wrong_Q_station'else'30'),('Q','78','24')],dy=9)
 s.text(670,318,'Полюса P (Z; R), не точки кривой:',3.5,False);s.text(670,327,'(18;24), (30;14), (42;24).',3.5,False)
 s.text(670,337,'Полюса Q (Z; R), не точки кривой:',3.5,False);s.text(670,346,'(54;24), (66;30), (78;24).'if m!='wrong_Q_pole'else'(54;24), (66;27), (78;24).',3.5,False)
 s.text(670,365,'Прочие участки цилиндрические.',3.5,False)
 s.text(390,410,'Координаты центров отверстий, мм',3.5,False)
 table(s,(390,430,480,530,585),419,[('Эл.','X','Y','Z'),('L','6','-5','0'),('R','-7','4'if m!='wrong_R_addr'else'5','96')])
 s.text(390,465,'F: плоскость X20, Z44–52, нормаль +X.'if m!='wrong_flat_z'else'F: плоскость X20, Z43–51, нормаль +X.',3.5,False)
 s.text(390,475,'Ось Z — от торца L; X вверх на главном',3.5,False)
 s.text(390,484,'виде, Y направлена к наблюдателю.',3.5,False)
 s.text(390,493,'Координаты и размеры, мм.',3.5,False)
 s.text(390,510,'P и Q — изломы уклона на концах.',3.5,False)
 notes=['1. P и Q — квадратичные поверхности','   вращения с различной кривизной.','2. Отверстия L и R не сообщаются.','3. Материал, допуски, шероховатость','   и технология не заданы.','4. Учебный лист. Не для производства.']
 if m=='wrong_note':notes[3]='3. Остальные поверхности Ra 3,2.'
 for i,tx in enumerate(notes):s.text(652,455+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А1',designation=R['designation'],name='',scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True);s.text=old
 for i,tx in enumerate(['Образец учебный','с двумя криволинейными','поясами']):s.text(751,555+8*i,tx,3.5)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0380.step',ROOT/'SPURV-0380.pdf')
