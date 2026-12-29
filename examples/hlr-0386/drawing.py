from geometry import ROOT,validate_authority,views
import math,cadquery as cq
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
T=lambda q:(90+2*q[0],240-2*q[1]);L=lambda q:(460+2*q[0],105-2*q[1]);H=lambda q:(820+2*q[0],105-2*q[1]);R=lambda q:(350+2*q[0],230-2*q[1]);A=lambda q:(500+2*q[0],230-2*q[1]);B=lambda q:(820+2*q[0],345-2*q[1]);VV=lambda q:(90+2*q[0],365-2*q[1]);G=lambda q:(330+2*q[0],365-2*q[1]);D=lambda q:(90+2*q[0],510-2*q[1])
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
def arc_profile(s,g,fn,c,r,m,tag,cut=False):
 h=g['full']if cut else g
 def hit(row):return len(row)>20 and all(abs(math.hypot(a-c[0],b-c[1])-r)<.01 for a,b in row)
 rr=h['sharp']+h['silhouette'];assert sum(hit(r0)for r0 in rr)==1
 if m!='missing_rear_'+tag:lines(s,[r0 for r0 in rr if not hit(r0)],fn)
 if cut:
  if m!='missing_hatch_'+tag:
   path=s.c.beginPath()
   for row in closed_loops(g['section']):
    pp=[fn(p)for p in row];path.moveTo(*s.p(*pp[0]))
    for q in pp[1:]:path.lineTo(*s.p(*q))
    path.close()
   s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
   for k in range(0,1450,4):s.line((k,0),(k-594,594),.30)
   s.c.restoreState()
  assert sum(hit(r0)for r0 in g['section'])==1
  lines(s,[r0 for r0 in g['section']if not hit(r0)],fn)
 if m=='polygon_'+tag:lines(s,[r0 for r0 in rr if hit(r0)],fn)
 elif r==4:s.circle(*fn(c),2*r,.60)
 else:s.arc(*fn(c),2*r,180,180,.60)
def sight(s,q,d,lab,xy,m):
 if m=='reverse_sight_'+lab:d=(-d[0],-d[1])
 s.line(plus(q,d,-13),q,.60);big(s,q,d);s.text(*xy,lab,7)
def render(step,pdf,m=None,authority_path=ROOT/'requirements.json'):
 r=validate_authority(authority_path);s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(r['designation']+' '+r['name']);s.rect(20,5,836,589,.60)
 solid=cq.importers.importStep(str(step)).val();t,l,h,r0,a,b,v,g,d=views(solid);outline(s,t,T)
 arc_profile(s,l,L,(-20,30),8,m,'L');arc_profile(s,h,H,(-75,30),10,m,'H');arc_profile(s,r0,R,(15,10),4,m,'R')
 arc_profile(s,a,A,(20,30),8,m,'A',True);arc_profile(s,b,(lambda q:(820+3*q[0],345-3*q[1]))if m=='wrong_scale_B'else B,(-75,30),10,m,'B',True)
 section0(s,v,VV,m,'V');section0(s,g,G,m,'G');section0(s,d,D,m,'D')
 for tx,x,y in [('Е',390,34),('Ж',720,34),('И',420,155),('А-А',570,155),('Б-Б'if m!='wrong_caption'else'А-А',720,249),('В-В',190,283),('Г-Г',400,283),('Д-Д',190,435)]:s.text(x,y,tx,7)
 # Explicit sight directions for displaced side views (no cutting stroke).
 sight(s,(48,160),(1,0),'Е',(36,150),m)
 sight(s,(322,160),(-1,0),'И',(336,150),m)
 sight(s,(180,74),(0,1),'Ж',(193,67),m)
 s.hd(90,290,274,240,240,'100'if m!='wrong_X'else'101');s.hd(350,490,253,230,230,'70'if m!='wrong_Y'else'71');s.vd(307,45,105,320,320,'30'if m!='wrong_Z'else'31')
 # Actual cut positions projected from full three-dimensional section.
 for xx,lab in[(130,'А'),(240,'Г')]:
  if m=='wrong_cut_station'and lab=='Г':xx+=4
  for q,out,xy in[((xx,86),(0,-1),(xx+17,80)),((xx,254),(0,1),(xx+17,265))]:cut_mark(s,q,out,(-1,0),lab,xy,m)
 for yy,lab,dd,off in[(130,'Б',(0,1),0),(200,'В',(0,-1),0),(210,'Д',(0,-1),14)]:
  for q,out,xy in[((76-off,yy),(-1,0),(63-off,yy+22 if lab=='Д'else yy-5 if lab=='В'else yy-16)),((304+off,yy),(1,0),(318 if lab=='Д'else 316,yy+22 if lab=='Д'else yy-5 if lab=='В'else yy-16))]:cut_mark(s,q,out,dd,lab,xy,m)
 # Actual radii on true semicircular cross sections, not top rectangle.
 c=A((20,30));u=(math.sqrt(.5),math.sqrt(.5));q=plus(c,u,16);el=plus(c,u,-25);s.leader(q,el,(490,el[1]),'R8'if m!='wrong_R8'else'R9')
 c=B((-75,30));u=(-math.sqrt(.5),math.sqrt(.5));q=plus(c,u,20);el=plus(c,u,-30);s.leader(q,el,(750,el[1]),'R10'if m!='wrong_R10'else'R11')
 c=R((15,10));u=(math.sqrt(.5),-math.sqrt(.5));q=plus(c,u,8);el=plus(c,u,45);s.leader(q,el,(450,el[1]),'C: ⌀8'if m!='wrong_C_d'else'C: ⌀9')
 for fn,xy,rr in[(L,(-20,30),8),(H,(-75,30),10),(R,(15,10),4),(A,(20,30),8),(B,(-75,30),10)]:
  c=fn(xy);sz=2*rr+5
  if rr==4:s.center((c[0]-sz,c[1]),(c[0]+sz,c[1]),anchors=[c],solid=m=='solid_axis')
  # Semicircle axis extends through open top and into material slightly; no line falsely closes mouth.
  s.center((c[0],c[1]-7),(c[0],c[1]+sz),anchors=[c],solid=m=='solid_axis')
 # Lengths measured on true longitudinal sections; distinct interior terminal planes.
 s.hd(90,160,290,321,305,'35'if m!='wrong_A_len'else'36');s.hd(420,470,290,305,325,'25'if m!='wrong_B_len'else'26')
 s.hd(270,290,532,498,498,'10'if m!='wrong_C_depth'else'11')
 s.text(430,420,'Координаты осей, мм',3.5,False)
 table(s,(430,470,520,570,620),429,[('Эл.','Ось','Коорд. 1','Z'),('A','X','Y20'if m!='wrong_A_addr'else'Y21','30'),('B','Y','X75'if m!='wrong_B_addr'else'X74','30'),('C','X','Y15'if m!='wrong_C_addr'else'Y16','10')])
 s.text(430,485,'A — открыта к X0 и верху.',3.5,False);s.text(430,494,'B — открыта к Y70 и верху.',3.5,False);s.text(430,503,'C — глухое с торца X100.',3.5,False)
 s.text(430,512,'X вправо, Y вверх на виде сверху.',3.5,False);s.text(430,521,'Начало — нижний левый угол,',3.5,False);s.text(430,530,'Z от нижней плоскости, мм.',3.5,False)
 s.text(129,182,'A',4);s.text(252,110,'B',4)
 notes=['1. A и B — полуцилиндрические','   выемки с плоскими окончаниями.','2. C — отдельное глухое отверстие.','3. Материал, допуски, шероховатость','   и технология не заданы.','4. Учебный лист. Не для производства.']
 if m=='wrong_note':notes[3]='3. Остальные поверхности Ra 3,2.'
 for i,tx in enumerate(notes):s.text(652,455+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А1',designation='СПУРВ.0386',name='',scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True);s.text=old
 for i,tx in enumerate(['Образец учебный','с двумя','полуцилиндрическими выемками']):s.text(751,555+8*i,tx,3.5)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0386.step',ROOT/'SPURV-0386.pdf')
