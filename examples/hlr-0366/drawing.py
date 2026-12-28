from geometry import ROOT,validate_authority,views
import math,cadquery as cq
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
F=lambda q:(80+2*q[0],76-2*q[1]);T=lambda q:(80+2*q[0],284-2*q[1]);A=lambda q:(460+2*q[0],365-2*q[1]);B=lambda q:(570+2*q[0],265-2*q[1]);P=lambda q:(63+5*(q[0]+67),500-5*q[1]);Q=lambda q:(345+5*(q[0]+167),468-5*q[1])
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
 solid=cq.importers.importStep(str(step)).val();f,t,a,b=views(solid);outline(s,f,F);outline(s,t,T);section(s,a,A,m,'A');section(s,b,(lambda q:(570+3*q[0],265-3*q[1]))if m=='wrong_scale_B'else B,m,'B')
 s.text(270,335,'А-А',7);s.text(660,235,'Б-Б'if m!='wrong_caption'else'А-А',7)
 s.hd(80,460,44,74.5,74.5,'190'if m!='wrong_width'else'191');s.vd(55,112,284,80,80,'86'if m!='wrong_Y'else'85')
 for q,out,xy in[((66,248),(-1,0),(62,232)),((474,248),(1,0),(485,232))]:cut_mark(s,q,out,(0,1),'А',xy,m)
 for q,out,xy in[((256,98),(0,-1),(271,94)),((256,298),(0,1),(272,305))]:cut_mark(s,q,out,(-1,0),'Б',xy,m)
 # actual geometric axes of elliptical hole and semicircular notch in plan
 for x,y,rx,ry in[(88,42,11,6),(190,62,7,7)]:
  c=T((x,y));s.center((c[0]-2*rx-5,c[1]),(c[0]+2*rx+5,c[1]),anchors=[c],solid=m=='solid_axis');s.center((c[0],c[1]-2*ry-5),(c[0],c[1]+2*ry+5),anchors=[c],solid=m=='solid_axis')
 s.text(245,182,'E',4);s.text(448,133,'N',4)
 # True major and minor dimensions of ellipse, not a circular hole callout.
 s.hd(234,278,170,200,200,'22'if m!='wrong_ellipse_major'else'21');s.vd(298,188,212,256,256,'12'if m!='wrong_ellipse_minor'else'13')
 c=T((190,62));v=(-math.sqrt(.5),-math.sqrt(.5));q=plus(c,v,14);el=plus(c,v,31);s.leader(q,el,(398,el[1]),'R7'if m!='wrong_notch'else'R8')
 # Geometric location O; independent E/N coordinates.
 s.text(87,292,'O',4);s.line((80,294),(132,294),.30);s.arrow(132,294,1,0);s.text(140,296,'X',4)
 s.line((70,284),(70,267),.30);s.arrow(70,267,0,-1);s.text(70,262,'Y',4)
 s.text(520,42,'Геометрические координаты от O, мм',3.5,False)
 table_rows=[('Эл.','X','Y','Примечание'),('E','88','42','Центр эллипса'),('N','190','62'if m!='wrong_notch_addr'else'61','Центр открытой выемки'),('P','22','—','Начало профиля'),('Q','115','—','Начало профиля')]
 cols=(520,556,596,636,805);y=50;dy=11
 for i in range(len(table_rows)+1):s.line((cols[0],y+i*dy),(cols[-1],y+i*dy),.30)
 for x in cols:s.line((x,y),(x,y+dy*len(table_rows)),.30)
 for i,row in enumerate(table_rows):
  for j,tx in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+8+dy*i,tx,3.5)
 s.text(520,124,'P, Q открыты по двум торцам Y.',3.5,False)
 s.text(520,134,'E и N — на неизменённых плоских участках.',3.5,False)
 # closed rectangular source boundaries, two actual enlarged section details
 for box,q,el,end,lab in [((326,339,420.8,369),(326,339),(318,325),(303,325),'В'),((126,357.8,234,385.8),(126,385.8),(111,401),(95,401),'Г')]:
  s.rect(*box,.30);s.leader(q,el,end,lab,7,arrow=False)
 def detail(fn,box,lab):
  s.c.saveState();path=s.c.beginPath();path.moveTo(*s.p(box[0],box[1]));path.lineTo(*s.p(box[2],box[1]));path.lineTo(*s.p(box[2],box[3]));path.lineTo(*s.p(box[0],box[3]));path.close();s.c.clipPath(path,stroke=0,fill=0) if m!='missing_detail_clip'else None;section(s,a,fn,m,lab);s.c.restoreState()
 detail((lambda q:(63+4*(q[0]+67),500-4*q[1]))if m=='wrong_detail_scale'else P,(63,435,300,510),'P')
 detail(Q,(345,450,615,520),'Q')
 title(s,180,422,'В','(5:1)'if m!='wrong_detail_caption'else'(3:1)');title(s,480,422,'Г','(5:1)')
 # Detail geometry with actual nominal arc centres, true straight endpoints, and physical normal thickness.
 # P inner arc at x22 starts a positive circular bend; at mid-angle it is on upper face.
 def coord(x,z,fn):return fn((-x,z))
 def rad(fn,cx,cz,R,beta,elr,end,lab):
  ang=math.radians(beta);u=(math.sin(ang),math.cos(ang));ctr=coord(cx,cz,fn);q=plus(ctr,u,5*R);el=plus(ctr,u,elr);s.leader(q,el,(end,el[1]),lab)
 # screen offset vector for arc x22, C=(22,4.75), actual p=(22+4 sin th,4.75-4 cos th)
 # in reverse-X screen, this is u=(-sin th,+cos th); use beta negative.
 rad(P,22,4.75,4,-22.5,44,235,'R4 (4 места)'if m!='wrong_P_radius'else'R5,5')
 # Q start arc opens down, inner is lower: p=(115+6.5 sin30/2,-7.25+6.5 cos30/2), screen u=(-sin,-cos).
 rad(Q,115,-7.25,6.5,195,54,524,'R6,5 (4 места)'if m!='wrong_Q_radius'else'R8')
 # Actual upper plateau lengths dimension between tangent stations, scale 5:1.
 p1=coord(52.37436867076458,9.189339828220177,P);p2=coord(34.37436867076458,9.189339828220177,P)
 s.hd(p1[0],p2[0],p1[1]-14,p1[1],p2[1],'18'if m!='wrong_P_plateau'else'19')
 z=-8.192631645125638;q1=coord(147.77627944162882,z,Q);q2=coord(131.77627944162882,z,Q)
 s.hd(q1[0],q2[0],q1[1]+17,q1[1],q2[1],'16'if m!='wrong_Q_plateau'else'17')
 # Ramp lengths are normal-offset-invariant straight lengths; diagonal extensions and physical arrows.
 for fn,x0,z0,x1,z1,sg,lab in [(P,25.3587572106361,1.3912427893638992,31.01561146012848,7.0480970388562785,1,'8'),(Q,118.625,-.9713158225628193,128.15127944162882,-6.4713158225628185,-1,'11')]:
  a=coord(x0,z0,fn);b=coord(x1,z1,fn);theta=math.atan2(b[1]-a[1],b[0]-a[0]);nn=(math.sin(theta),-math.cos(theta));off=3.75
  # Choose outside surface and extend in same true normal direction.
  if sg==1:nn=(-nn[0],-nn[1])
  a,b=plus(a,nn,off),plus(b,nn,off);aligned(s,a,b,nn,18,lab)
 # Thickness across exact P ramp normal, short dimension externally via two actual parallel endpoints.
 th=math.radians(45);c=coord((55.73312588140068+61.389980130893065)/2,(7.0480970388562785+1.3912427893638992)/2,P);nn=(math.sin(th),math.cos(th));a0=plus(c,nn,-3.75);b0=plus(c,nn,3.75)
 # true normal at one station; place dimension along tangent on separate polyline outside transition
 aligned(s,a0,b0,(-math.cos(th),math.sin(th)),45,'1,5'if m!='wrong_thickness'else'1,6')
 s.text(63,545,'P: угол наклонного участка 45°.',3.5,False)
 s.text(345,545,'Q: угол наклонного участка 30°.',3.5,False)
 notes=['1. Толщина 1,5 задана по нормали.','2. P и Q — раздельные профили.','   Дуги и прямые участки касательны.','3. Материал, допуски, шероховатость','   и технология не заданы.','4. Учебный лист. Не для производства.']
 if m=='wrong_note':notes[3]='3. Остальные поверхности Ra 3,2.'
 for i,tx in enumerate(notes):s.text(652,439+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А1',designation=R['designation'],name='',scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True);s.text=old
 for i,tx in enumerate(['Панель декоративная','двухстороннего','профиля']):s.text(751,555+8*i,tx,3.5)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0366.step',ROOT/'SPURV-0366.pdf')
