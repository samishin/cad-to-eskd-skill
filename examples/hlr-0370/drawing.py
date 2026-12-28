from geometry import ROOT,validate_authority,views
import math,cadquery as cq
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
F=lambda q:(300+2*q[0],145-2*q[1]);T=lambda q:(300+2*q[0],300-2*q[1]);E=lambda q:(80+2*q[0],145-2*q[1]);L=lambda q:(650+2*q[0],145-2*q[1]);A=lambda q:(80+2*q[0],430-2*q[1]);B=lambda q:(330+2*q[0],430-2*q[1]);V=lambda q:(580+2*q[0],430-2*q[1])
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
 solid=cq.importers.importStep(str(step)).val();f,t,e,l,a,b,v=views(solid);outline(s,f,F);outline(s,t,T);outline(s,e,E);outline(s,l,L if m!='wrong_left_end'else (lambda q:(650-2*q[0],145-2*q[1])));section(s,a,A,m,'A');section(s,b,(lambda q:(330+3*q[0],430-3*q[1]))if m=='wrong_scale_B'else B,m,'B');section(s,v,V,m,'V')
 s.text(140,334,'А-А',7);s.text(390,334,'Б-Б'if m!='wrong_caption'else'А-А',7);s.text(640,334,'В-В',7)
 # Standard orthogonal projections and actual external pentagonal end: 60 wide, 42 high,
 # top sloped endpoint Y45 and right slope endpoint Z30 fully determine remaining vertices.
 s.hd(300,500,43,61,61,'100'if m!='wrong_length'else'101')
 s.hd(80,200,158,145,145,'60'if m!='wrong_width'else'61')
 s.vd(55,61,145,80,80,'42'if m!='wrong_height'else'41')
 s.hd(80,170,44,61,61,'45'if m!='wrong_slope_y'else'46')
 s.vd(222,85,145,200,200,'30'if m!='wrong_slope_z'else'31')
 # Actual A circular contour on right end at Y15/Z22, radial leader through centre.
 c=E((15,22));s.center((c[0]-19,c[1]),(c[0]+19,c[1]),anchors=[c],solid=m=='solid_axis');s.center((c[0],c[1]-19),(c[0],c[1]+19),anchors=[c],solid=m=='solid_axis')
 theta=math.radians(80);u=(math.cos(theta),-math.sin(theta));q=plus(c,u,14);el=plus(c,u,28);s.leader(q,el,(147,el[1]),'A ⌀14'if m!='wrong_A_d'else'A ⌀15')
 # B polygon distinct vertices on actual right end, not treated as diameter.
 for x,z,lab,off in[(30,9,'1',(-6,10)),(49,9,'2',(7,10)),(46,21,'3',(7,-7)),(32,21,'4',(-8,-7))]:
  q=E((x,z));s.text(q[0]+off[0],q[1]+off[1],lab,3.5)
 s.text(158,116,'B',4);s.text(89,153,'O',4)
 # Actual left end relief D: 23×18, lower left world position separately in table.
 s.hd(548,594,158,131,131,'23'if m!='wrong_D_w'else'22')
 s.vd(516,95,131,548,548,'18'if m!='wrong_D_h'else'17')
 s.leader((594,112),(603,78),(640,78),'D, глуб. 8 мм'if m!='wrong_D_depth'else'D, глуб. 9 мм')
 c=L((-15,22));s.center((c[0]-19,c[1]),(c[0]+19,c[1]),anchors=[c],solid=m=='solid_axis');s.center((c[0],c[1]-19),(c[0],c[1]+19),anchors=[c],solid=m=='solid_axis')
 # Three actual cut plane addresses on top view.
 for X,lab in[(4,'А'),(50,'Б'),(90,'В')]:
  xx=300+2*X
  if m=='wrong_cut_station'and lab=='Б':xx+=4
  for q,out,xy in[((xx,167),(0,-1),(xx+17,160)),((xx,313),(0,1),(xx+17,324))]:cut_mark(s,q,out,(-1,0),lab,xy,m)
 s.hd(300,324,219,218,230,'12'if m!='wrong_C_start'else'13')
 s.hd(324,464,219,230,230,'70'if m!='wrong_C_len'else'71')
 s.vd(510,230,252,464,464,'11'if m!='wrong_C_w'else'12')
 s.vd(525,252,300,464,500,'24'if m!='wrong_C_y'else'25')
 s.text(387,245,'C',4)
 # Depth C is an actual section dimension to true floor, not projection length.
 s.vd(465,346,358,400,400,'6'if m!='wrong_C_depth'else'7')
 # Independent A axes on three true sections; never confuse taper B with A.
 for fn in(A,B,V):
  q=fn((15,22));s.center((q[0]-19,q[1]),(q[0]+19,q[1]),anchors=[q],solid=m=='solid_axis');s.center((q[0],q[1]-19),(q[0],q[1]+19),anchors=[q],solid=m=='solid_axis')
 # Geometric table with exact five independent B/A addresses and D anchor.
 cols=(56,93,135,177,242);rows=[('Эл.','Y','Z','Адрес'),('A','15','22','Ось'),('B1','30','9','Вершина'),('B2','49','9','Вершина'),('B3','46'if m!='wrong_B_coord'else'47','21','Вершина'),('B4','32','21','Вершина'),('D','28','7','Угол')];y=188;dy=11
 s.text(56,178,'Координаты от O, мм',3.5,False)
 for i in range(len(rows)+1):s.line((cols[0],y+i*dy),(cols[-1],y+i*dy),.30)
 for x in cols:s.line((x,y),(x,y+dy*len(rows)),.30)
 for i,row in enumerate(rows):
  for j,tx in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+8+dy*i,tx,3.5)
 s.text(56,278,'O — нижний левый угол правого торца.',3.5,False)
 s.text(56,288,'Y вправо; Z вверх на правом торце.',3.5,False)
 # Longitudinal X locations distinct from coordinates; cut intervals not production dimensions.
 s.text(565,190,'Разрезы по X от левого торца, мм:',3.5,False)
 s.text(565,201,'А-А: 4; Б-Б: 50; В-В: 90.',3.5,False)
 s.text(565,222,'D открыта с левого торца; длина вдоль X.',3.5,False)
 s.text(565,233,'C открыта сверху; оба торца C закрыты.',3.5,False)
 notes=['1. A и B — отдельные сквозные полости.', '2. D расширяет B на левом торце.', '   C не сообщается с A, B и D.', '3. Материал, допуски, шероховатость','   и технология не заданы.','4. Учебный лист. Не для производства.']
 if m=='wrong_note':notes[3]='3. Остальные поверхности Ra 3,2.'
 for i,tx in enumerate(notes):s.text(652,455+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А1',designation=R['designation'],name='',scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True);s.text=old
 for i,tx in enumerate(['Профиль учебный','с двумя продольными','полостями']):s.text(751,555+8*i,tx,3.5)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0370.step',ROOT/'SPURV-0370.pdf')
