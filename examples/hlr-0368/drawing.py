from geometry import ROOT,validate_authority,views
import math,cadquery as cq
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
F=lambda q:(210+2*q[0],150-2*q[1]);T=lambda q:(210+2*q[0],255-2*q[1]);D=lambda q:(450+2*q[0],150-2*q[1]);A=lambda q:(210+2*q[0],450-2*q[1]);B=lambda q:(450+2*q[0],450-2*q[1])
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
 solid=cq.importers.importStep(str(step)).val();f,t,d,a,b=views(solid);outline(s,f,F);outline(s,t,T);outline(s,d,D);section(s,a,A,m,'A');section(s,b,(lambda q:(450+3*q[0],450-3*q[1]))if m=='wrong_scale_B'else B,m,'B')
 s.text(210,348,'А-А',7);s.text(450,375,'Б-Б'if m!='wrong_caption'else'А-А',7)
 # True pair of ellipses common spring plane and symmetry axis; no R substituted.
 s.center((210,67),(210,158),anchors=[(210,130)],solid=m=='solid_axis')
 s.center((98,130),(322,130),anchors=[(210,130)],solid=m=='solid_axis')
 s.text(204,123,'O',4)
 s.hd(210,314,44,66,130,'52'if m!='wrong_outer_a'else'51')
 s.hd(130,210,165,150,158,'40'if m!='wrong_inner_a'else'39')
 s.vd(350,66,130,210,314,'32'if m!='wrong_outer_b'else'33')
 s.vd(55,90,130,210,106,'20'if m!='wrong_inner_b'else'21')
 s.vd(375,130,150,314,338,'10'if m!='wrong_center_z'else'11')
 # Pad heights and true arch width in standard left-side projection.
 s.vd(81,138,150,90,90,'6'if m!='wrong_L_height'else'7')
 s.vd(345,142,150,338,338,'4'if m!='wrong_R_height'else'5')
 s.hd(436,464,48,66,66,'14'if m!='wrong_arch_width'else'16')
 # True Y=0 and X=-46 sectional traces on plan, role-specific ends.
 for q,out,xy in[((76,255),(-1,0),(71,239)),((354,255),(1,0),(366,249))]:cut_mark(s,q,out,(0,1),'А',xy,m)
 for q,out,xy in[((118,213),(0,-1),(105,209)),((118,297),(0,1),(129,305))]:cut_mark(s,q,out,(-1,0),'Б',xy,m)
 # Actual pad extent dimensions in plan; distinct hole addresses.
 s.hd(90,138,320,283,283,'24'if m!='wrong_L_x'else'23');s.hd(282,338,320,275,275,'28'if m!='wrong_R_x'else'27')
 s.vd(55,227,283,90,90,'28'if m!='wrong_L_y'else'27');s.vd(390,235,275,338,338,'20'if m!='wrong_R_y'else'21')
 for x,y,r in[(-56,0,2.5),(-46,10,2),(59,0,3)]:
  q=T((x,y));sz=2*r+3;s.center((q[0]-sz,q[1]),(q[0]+sz,q[1]),anchors=[q],solid=m=='solid_axis');s.center((q[0],q[1]-sz),(q[0],q[1]+sz),anchors=[q],solid=m=='solid_axis')
 for x,y,rad,a0,rad2,ex,lab in[(-56,0,5,-145,30,60,'L1 ⌀5'if m!='wrong_L1_d'else'L1 ⌀6'),(-46,10,4,55,26,165,'L2 ⌀4'if m!='wrong_L2_d'else'L2 ⌀5'),(59,0,6,-25,32,378,'R1 ⌀6'if m!='wrong_R1_d'else'R1 ⌀5')]:
  c=T((x,y));v=(math.cos(math.radians(a0)),-math.sin(math.radians(a0)));q=plus(c,v,rad);el=plus(c,v,rad2);s.leader(q,el,(ex,el[1]),lab)
 s.text(129,279,'L',4);s.text(294,268,'R',4)
 s.center((210,216),(210,294),anchors=[(210,255)],solid=m=='solid_axis');s.center((148,255),(272,255),anchors=[(210,255)],solid=m=='solid_axis')
 s.text(217,276,'O',4);s.text(257,263,'X',4);s.text(217,225,'Y',4)
 # Coordinate table with no duplicate diameters or invented functional datum.
 cols=(535,575,620,665,810);rows=[('Эл.','X','Y','Адрес'),('L','-60','0','Левый край площадки'),('R','36','0','Левый край площадки'),('L1','-56','0','Сквозное, L'),('L2','-46','10'if m!='wrong_L2_coord'else'-10','Сквозное, L'),('R1','59','0','Сквозное, R')];y=60;dy=11
 s.text(535,50,'Геометрические координаты от O, мм',3.5,False)
 for i in range(len(rows)+1):s.line((cols[0],y+i*dy),(cols[-1],y+i*dy),.30)
 for x in cols:s.line((x,y),(x,y+dy*len(rows)),.30)
 for i,row in enumerate(rows):
  for j,tx in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+8+dy*i,tx,3.5)
 s.text(535,143,'X — вдоль пролёта; Y — от середины.',3.5,False);s.text(535,153,'Площадки L, R симметричны по Y.',3.5,False)
 s.text(535,163,'O на проекциях — геометрическая ось отсчёта.',3.5,False)
 notes=['1. Верхние дуги — полуэллипсы.', '   Общий центр на уровне Z10.', '   Размеры 52, 32 и 40, 20 — полуоси.', '2. Толщина переменная; низ открыт.', '3. Материал, допуски, шероховатость','   и технология не заданы.','4. Учебный лист. Не для производства.']
 if m=='wrong_wall_claim':notes[3]='2. Толщина постоянная.'
 if m=='wrong_note':notes[4]='3. Остальные поверхности Ra 3,2.'
 for i,tx in enumerate(notes):s.text(652,439+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А1',designation=R['designation'],name='',scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True);s.text=old
 for i,tx in enumerate(['Декоративная','дуговая скоба']):s.text(751,558+9*i,tx,3.5)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0368.step',ROOT/'SPURV-0368.pdf')
