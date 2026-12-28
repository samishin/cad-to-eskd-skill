from geometry import ROOT,validate_authority,views
import math,cadquery as cq
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
F=lambda q:(155+2*q[0],70-2*q[1]);T=lambda q:(155+2*q[0],190-2*q[1]);D=lambda q:(410+2*q[0],190-2*q[1]);A=lambda q:(650+2*q[0],130-2*q[1]);B=lambda q:(650+2*q[0],320-2*q[1]);G=lambda q:(360+5*(q[0]-42),430-5*(q[1]-8))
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
def render(step,pdf,m=None,authority_path=ROOT/'requirements.json'):
 R=validate_authority(authority_path);s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.60)
 solid=cq.importers.importStep(str(step)).val();f,t,d,a,b=views(solid);outline(s,f,F);outline(s,t,T);outline(s,d,D);section(s,a,A,m,'A');section(s,b,(lambda q:(650+3*q[0],320-3*q[1]))if m=='wrong_scale_B'else B,m,'B')
 for x,y,lab in [(650,70,'А-А'),(650,260,'Б-Б'),(410,78,'Г')]:s.text(x,y,lab if m!='wrong_caption'or lab!='Б-Б'else'А-А',7)
 s.vd(280,22,70,255,255,'24'if m!='wrong_thickness'else'25')
 # Actual opposite end observation, from underside of longitudinal view.
 q=(275,76);s.line((275,88),q,.30);big(s,q,(0,1)if m=='reverse_Г'else(0,-1));s.text(292,85,'Г',7)
 for q,out,xy in[((40,172),(-1,0),(37,156)),((270,172),(1,0),(285,156))]:cut_mark(s,q,out,(0,1),'А',xy,m)
 # B plane azimuth 177.5, seen from normal +90° (267.5). Rear projection reverses Y.
 aa=math.radians(177.5);u=(math.cos(aa),math.sin(aa));direction=(-math.sin(aa),math.cos(aa)) # look 87.5° in world, rear view downwards: reverse sign below
 direction=(-direction[0],-direction[1])
 for k in(1,-1):
  out=(k*u[0],k*u[1]);q=(410+120*out[0],190+120*out[1]);cut_mark(s,q,out,direction,'Б',(q[0]+(-9 if k==1 else 12),q[1]-12),m)
 # Central true axes, actual P centre; no normative pitch-circle symbol (root and centre locus coincide).
 for c in((155,190),(410,190)):
  s.center((c[0]-107,c[1]),(c[0]+107,c[1]),anchors=[c],solid=m=='solid_axis');s.center((c[0],c[1]-102),(c[0],c[1]+102),anchors=[c],solid=m=='solid_axis')
 # Individual lobe centres shown by thin crosses, not a normative gear pitch circle.
 for k in range(10):
  q=T(pt(42,k*36));s.center((q[0]-3,q[1]),(q[0]+3,q[1]),anchors=[q],solid=True);s.center((q[0],q[1]-3),(q[0],q[1]+3),anchors=[q],solid=True)
 for k in(0,1):
  q=D(pt(42,-k*36));s.center((q[0]-3,q[1]),(q[0]+3,q[1]),anchors=[q],solid=True);s.center((q[0],q[1]-3),(q[0],q[1]+3),anchors=[q],solid=True)
 s.text(264,202,'X',4);s.text(162,88,'Y',4);s.text(243,199,'0',3.5);s.text(149,201,'O',3.5);s.text(355,212,'Q',4)
 q=T((15,9));s.center((q[0]-19,q[1]),(q[0]+19,q[1]),anchors=[q]);s.center((q[0],q[1]-19),(q[0],q[1]+19),anchors=[q]);s.text(190,149,'P',4)
 # Bore and blind front P diameter, independent actual addresses.
 rr=math.sqrt(.5);s.leader(T((-8*rr,-8*rr)),(55,290),(95,290),'⌀16'if m!='wrong_bore'else'⌀17');s.leader(T((15+8*rr,9+8*rr)),(235,122),(268,122),'⌀16'if m!='wrong_P_d'else'⌀18')
 s.leader(T(pt(42,198)),(43,247)if m=='wrong_radial_direction'else(155+118*math.cos(math.radians(198)),190-118*math.sin(math.radians(198))),(25,190-118*math.sin(math.radians(198))),'R42'if m!='wrong_root'else'R41')
 s.vd(620,82,92,636,636,'5'if m!='wrong_P_depth'else'6')
 # Actual rear Q sector on D. Right-side angular station for uniformly repeated circular centres.
 cc=(410,190);p0=lambda r,t:D(pt(r,-t)) # screen mirrored true +Z angular data
 # More explicit directional definition: D maps (x,-y), hence +Z CCW appears clockwise on rear.
 ray=lambda r,t:D((r*math.cos(math.radians(t)),-r*math.sin(math.radians(t))))
 # 36° between two true lobe centres; source arrows lie on rays to centres, radius44 on rear inside disk.
 for deg in(0,36):s.line(ray(22,deg),ray(42,deg),.30)
 angular(s,cc,44,-36,36,'36°'if m!='wrong_increment'else'35°',55)
 # Distinct Q boundaries and angles. 150° from +X, width55°; rear projection reverses sense.
 for deg in(150,205):s.line(ray(32,deg),ray(39,deg),.30)
 s.line(ray(18,150),ray(24,150),.30);s.line(cc,ray(18,0),.30)
 angular(s,cc,36,-150,150,'150°'if m!='wrong_Q_start'else'155°',43)
 angular(s,cc,72,-205,55,'55°'if m!='wrong_Q_sweep'else'60°',82,10)
 s.leader(ray(32,165),(410+94*math.cos(math.radians(165)),190+94*math.sin(math.radians(165))),(295,190+94*math.sin(math.radians(165))),'R32'if m!='wrong_Q_outer'else'R33');s.leader(ray(24,195),(410+98*math.cos(math.radians(195)),190+98*math.sin(math.radians(195))),(293,190+98*math.sin(math.radians(195))),'R24'if m!='wrong_Q_inner'else'R23')
 s.vd(594,306,320,602,602,'7'if m!='wrong_Q_depth'else'8')
 # Actual source circle and a separately clipped true 5:1 detail of a root/lobe junction.
 src=T((42,8));s.circle(*src,18,.30)
 if m!='missing_detail_mark':s.leader((src[0]+18*rr,src[1]-18*rr),(265,139),(293,139),'В',7,arrow=False)
 s.c.saveState();clip=s.c.beginPath();clip.circle(*s.p(360,430),45*U);s.c.clipPath(clip,stroke=0,fill=0) if m!='missing_detail_clip'else None;outline(s,t,(lambda q:(360+4*(q[0]-42),430-4*(q[1]-8)))if m=='wrong_detail_scale'else G);s.c.restoreState()
 title(s,360,374,'В','(5:1)'if m!='wrong_detail_caption'else'(3:1)')
 p=G((42+8*.5,8*math.sqrt(3)/2));s.leader(p,(360+85*.5,470-85*math.sqrt(3)/2),(448,470-85*math.sqrt(3)/2),'R8 (10 мест)'if m!='wrong_lobe_R'else'R7 (10 мест)')
 # Geometry-only coordinate addresses; no fictitious datums or tooth design data.
 cols=(45,105,155,205,265);rows=[('Элемент','X','Y','Глубина'),('P','15','9','см.А-А'),('Q','0','0','см.Б-Б')];y0=375;dy=11
 if m=='wrong_P_coord':rows[1]=('P','15','8','см.А-А')
 s.text(45,365,'Координаты от центра O, мм',3.5,False)
 for i in range(len(rows)+1):s.line((cols[0],y0+dy*i),(cols[-1],y0+dy*i),.30)
 for x in cols:s.line((x,y0),(x,y0+len(rows)*dy),.30)
 for i,row in enumerate(rows):
  for j,tx in enumerate(row):s.text((cols[j]+cols[j+1])/2,y0+8+dy*i,tx,3.5)
 s.text(45,421,'X — луч через центр выступа 0.',3.5,False);s.text(45,431,'Y — против часовой при взгляде с +Z.',3.5,False);s.text(45,441,'10 центров на окружности корня R42.',3.5,False);s.text(45,451,'На виде Г направление углов зеркально.',3.5,False);s.text(45,461,'А-А также пересекает часть Q.',3.5,False)
 notes=['1. 10 круговых выступов; шаг угла 36°.', '   Стыки с корнем не касательны.','2. P — передний, Q — задний карман.','3. Материал, допуски, шероховатость','   и технология не заданы.','4. Учебный лист. Не для производства.']
 if m=='wrong_note':notes[3]='3. Остальные поверхности Ra 3,2.'
 for i,tx in enumerate(notes):s.text(652,450+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А1',designation=R['designation'],name='',scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True);s.text=old
 for i,tx in enumerate(['Диск учебный','с криволинейными','выступами']):s.text(751,555+8*i,tx,3.5)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0362.step',ROOT/'SPURV-0362.pdf')
