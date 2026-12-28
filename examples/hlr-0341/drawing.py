from geometry import ROOT,validate_authority,views
import math,cadquery as cq
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
F=lambda q:(145+2*q[0],90-2*q[1]);T=lambda q:(145+2*q[0],240-2*q[1]);D=lambda q:(395+2*q[0],240-2*q[1]);A=lambda q:(460+2*q[0],90-2*q[1]);B=lambda q:(700+2*q[0],260-2*q[1])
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
def render(step,pdf,m=None,authority_path=ROOT/'requirements.json'):
 R=validate_authority(authority_path);s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.60)
 solid=cq.importers.importStep(str(step)).val();f,t,d,a,b=views(solid)
 outline(s,f,F);outline(s,t,T);outline(s,d,D);section(s,a,(lambda q:(460+3*q[0],90-3*q[1]))if m=='wrong_scale_A'else A,m,'A');section(s,b,B,m,'B')
 for x,y,lab in [(395,132,'В'),(510,34,'А-А'),(700,198,'Б-Б')]:s.text(x,y,lab if m!='wrong_caption' or lab!='Б-Б'else'А-А',7)
 s.vd(48,54,90,67,67,'18'if m!='wrong_body_height'else'19')
 # Top and opposite true end view. Cut station A Y=-5 on top, B X=-17.5 on top.
 for q,xy in [((54,250),(42,236)),((250,250),(263,236))]:mark(s,q,(0,1),(1,0),'А',xy,m)
 for q,xy in [((110,139),(123,117)),((110,339),(98,351))]:mark(s,q,(1,0),(0,1),'Б',xy,m)
 q=(245,108);s.line((245,121),q,.30);big(s,q,(0,1)if m=='reverse_В'else(0,-1));s.text(258,115,'В',7)
 # Both independent axis systems, including backside (world Y reversed).
 for fn in(T,D):
  q0=fn((0,0));q1=fn((8,-5 if fn is T else 5));s.center((q0[0]-97,q0[1]),(q0[0]+97,q0[1]),anchors=[q0],solid=m=='solid_axis');s.center((q0[0],q0[1]-97),(q0[0],q0[1]+97),anchors=[q0],solid=m=='solid_axis');s.center((q1[0]-41,q1[1]),(q1[0]+41,q1[1]),anchors=[q1],solid=m=='solid_axis');s.center((q1[0],q1[1]-41),(q1[0],q1[1]+41),anchors=[q1],solid=m=='solid_axis')
 rt=math.sqrt(2);s.leader(T((-46/rt,46/rt)),(55,142),(31,142),'⌀92±0,2'if m!='wrong_outer_tol'else'⌀92±0,3');s.leader(T((8-18/rt,-5-18/rt)),(85,365),(42,365),'⌀36±0,1'if m!='wrong_bore_tol'else'⌀36±0,2')
 s.hd(67,145,126,191.2148,143,'39'if m!='wrong_F1'else'38')
 s.hd(145,161,365,337,291,'8±0,1'if m!='wrong_X'else'7±0,1',short=True)
 # Y offset of actual second axis, external arrows, label on free continuation.
 s.line((242,240),(281,240),.30);s.line((202,250),(281,250),.30);s.line((279,235),(279,262),.30);s.arrow(279,240,0,1);s.arrow(279,250,0,-1);s.dtext(277,258,'5±0,1'if m!='wrong_Y'else'6±0,1',True)
 # A radii independently addressed to the eccentric centre, angle limits explicitly measured on actual rays.
 def pt(r,aa):a0=math.radians(aa);return T((8+r*math.cos(a0),-5+r*math.sin(a0)))
 s.leader(pt(32,45),(260,172),(299,172),'R32'if m!='wrong_A_ro'else'R33');s.leader(pt(24,10),(263,198),(299,198),'R24'if m!='wrong_A_ri'else'R23')
 q=(161,250);r0=72;r1=87;a0=math.radians(-30);a1=math.radians(90);start=lambda r:(q[0]+r*math.cos(a0),q[1]-r*math.sin(a0));end=lambda r:(q[0]+r*math.cos(a1),q[1]-r*math.sin(a1));s.line(q,(q[0]+r0+7,q[1]),.30);s.line(pt(32,-30),start(r1+7),.30);s.line(pt(32,90),end(r1+7),.30)
 s.arc(*q,r0,-30,30,.30);s.arrow(*start(r0),math.sin(a0),math.cos(a0));s.arrow(q[0]+r0,q[1],0,-1);s.text(q[0]+80*math.cos(math.radians(-15)),q[1]-80*math.sin(math.radians(-15)),'30°'if m!='wrong_A_start'else'25°',3.5)
 s.arc(*q,r1,-30,120,.30);s.arrow(*start(r1),math.sin(a0),math.cos(a0));s.arrow(*end(r1),-1,0);s.text(q[0]+95*math.cos(math.radians(30)),q[1]-95*math.sin(math.radians(30)),'120°'if m!='wrong_A_sweep'else'110°',3.5)
 # Rear rounded rectangle: true radius and bounds; coordinate origin explicitly stated below.
 s.hd(341,379,316,296,296,'19'if m!='wrong_B_width'else'20');s.vd(329,270,302,347,347,'16'if m!='wrong_B_heightplan'else'15');s.leader(D((-24-3/rt,-18+3/rt)),(345,346),(315,346),'R3 (4 места)'if m!='wrong_B_radius'else'R2 (4 места)')
 s.vd(515,240,320,492,395,'40'if m!='wrong_F2'else'41')
 # Actual separate axial height requirements and local F2 length; tiny spans external arrows.
 s.line((380,50),(358,50),.30);s.line((380,54),(358,54),.30);s.line((360,44),(360,60),.30);s.arrow(360,50,0,1);s.arrow(360,54,0,-1);s.text(344,43,'2±0,1'if m!='wrong_A_h'else'3±0,1',3.5)
 s.vd(585,242,260,620,620,'9'if m!='wrong_F2_length'else'8')
 s.line((638,260),(605,260),.30);s.line((638,264),(605,264),.30);s.line((607,255),(607,271),.30);s.arrow(607,260,0,1);s.arrow(607,264,0,-1);s.text(588,279,'2±0,1'if m!='wrong_B_h'else'3±0,1',3.5)
 # Local roughness: actual physical face pointer, no general symbol and no method inferred for B/bore.
 av,bv,cv='Ra 0,8','Ra 3,2','Ra 1,6';method='Шлифовать';remove=True
 if m=='swap_Ra':av,bv=bv,av
 if m=='wrong_A_Ra':av='Ra 1,6'
 if m=='grind_missing':method=None
 if m=='A_removal_missing':remove=False;method=None
 if m=='grind_wrong_face':method=None
 ap=A((-36,20)) if m!='A_wrong_pointer'else A((-36,18));bp=B((-23,-2))if m!='B_wrong_pointer'else B((-23,0));cp=A((10,9))if m!='bore_wrong_pointer'else A((39,9))
 rough(s,ap,(383,29),(430,29),av,remove,method)
 rough(s,bp,(660,310),(688,310),bv,m in('B_false_removal','grind_wrong_face'),'Шлифовать'if m=='grind_wrong_face'else None)
 rough(s,cp,(540,115),(560,115),cv,m=='bore_false_removal')
 if m=='general_Ra':rough(s,(785,40),(790,40),(798,40),'Ra 3,2')
 s.text(320,388,'B: X начала = -27 мм; Y начала = 15 мм.',3.5,False);s.text(320,398,'Координаты от оси наружной окружности.',3.5,False);s.text(320,408,'Y вверх на виде сверху, вниз на виде В.',3.5,False);s.text(320,418,'Сектор A от оси отверстия, углы против часовой.',3.5,False)
 notes=['1. A — торцевая площадка на стороне +Z.','   Шлифование задано только для A.top.', '2. B — отдельная обратная площадка.','3. Неуказанные Ra и допуски не заданы.','4. Материал, посадки и технология','   не определены.','5. Учебный лист. Не для производства.']
 if m=='wrong_note':notes[1]='   Шлифование всех поверхностей.'
 # Method is printed on the symbol shelf only; explanatory note must not repeat method word or imply scope.
 if m!='wrong_note':notes[1]='   Требование относится лишь к её торцу.'
 for i,tx in enumerate(notes):s.text(652,450+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А1',designation=R['designation'],name='',scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True);s.text=old
 for i,tx in enumerate(['Кольцо со смещённым','отверстием и торцевыми','площадками']):s.text(751,555+8*i,tx,3.5)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0341.step',ROOT/'SPURV-0341.pdf')
