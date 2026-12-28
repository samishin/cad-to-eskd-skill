from terminal_tick import draw_tick
from geometry import ROOT,validate_authority,views
import math,cadquery as cq
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
F=lambda q:(65+2*q[0],145-2*q[1]);T=lambda q:(65+2*q[0],335-2*q[1]);G=lambda q:(465+2*q[0],145-2*q[1]);A=lambda q:(355+2*q[0],320-2*q[1]);B=lambda q:(650+2*q[0],320-2*q[1]);C=lambda q:(112+2*q[0],505-2*q[1])
t=math.radians(35);u=(math.cos(t),math.sin(t));n=(-math.sin(t),math.cos(t));cc=(89/math.hypot(89,40),-40/math.hypot(89,40));nc=(cc[1],-cc[0]);dot=lambda x,y:sum(a*b for a,b in zip(x,y))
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
 sg=(-1 if q[1]<250 else 1) if t=='А' else ((-1 if q[1]>260 else 1) if t=='Б' else (-1 if q[0]<100 else 1))
 if t=='В' and sg==-1 and m not in ('terminal_old','relocation_missing_shift'):
  q=(q[0]-3*axis[0],q[1]-3*axis[1])
  if m=='relocation_wrong_station':q=(q[0]+axis[1],q[1]-axis[0])
 draw_tick(s,q,(sg*axis[0],sg*axis[1]),5,m,first=(t=='А' and sg==-1),width=.8,first_vector=(-axis[0],-axis[1]));s.line((q[0]-12*d[0],q[1]-12*d[1]),q,.30);big(s,q,d);s.text(*xy,t,7)
def table(s,xs,y0,rows):
 dy=12
 for i in range(len(rows)+1):s.line((xs[0],y0+dy*i),(xs[-1],y0+dy*i),.60 if i in (0,len(rows)) else .30)
 for x in xs:s.line((x,y0),(x,y0+dy*len(rows)),.60 if x in(xs[0],xs[-1])else .30)
 for i,row in enumerate(rows):
  for j,tt in enumerate(row):s.text((xs[j]+xs[j+1])/2,y0+8+dy*i,tt,3.5)
def render(step,pdf,m=None,authority_path=ROOT/'requirements.json'):
 R=validate_authority(authority_path);s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.60)
 solid=cq.importers.importStep(str(step)).val();f,tt,g,a,b,c=views(solid)
 outline(s,f,F);outline(s,tt,T);outline(s,g,G);section(s,a,A,m,'A');section(s,b,(lambda q:(650+3*q[0],320-3*q[1]))if m=='wrong_scale_B' else B,m,'B');section(s,c,C,m,'C')
 for x,y,lab in [(590,35,'Г'),(415,178,'А-А'),(650,178,'Б-Б'),(180,390,'В-В')]:s.text(x,y,lab if m!='wrong_caption' or lab!='Б-Б' else 'А-А',7)
 # Main base dimensions, and round head radius on actual true front arc.
 s.vd(38,121,145,65,65,'12'if m!='wrong_thickness'else'13');s.hd(65,285,366,335,335,'110'if m!='wrong_length'else'111');s.vd(38,215,335,65,65,'60'if m!='wrong_width'else'61')
 rt=math.sqrt(2);s.leader(F((33-16/rt,32+16/rt)),(78,39),(42,39),'R16'if m!='wrong_R1'else'R15')
 uc=dot((84,38),u);s.leader(G((uc+12/rt,35+12/rt)),(680,42),(726,42),'R12'if m!='wrong_R2'else'R11')
 # Actual axes on normal views, independent source image positions.
 for q,r in [(F((33,32)),18),(G((uc,35)),12)]:s.center((q[0]-r-5,q[1]),(q[0]+r+5,q[1]),anchors=[q],solid=m=='solid_axis');s.center((q[0],q[1]-r-5),(q[0],q[1]+r+5),anchors=[q],solid=m=='solid_axis')
 # Top view: real cut-source stations. A vertical x33, B axis through E2 normal n, C line through mount centres.
 for q,xy in [((131,204),(145,197)),((131,343),(145,355))]:mark(s,q,(-1,0),(0,1),'А',xy,m)
 bs=[T((84+n[0]*v,38+n[1]*v))for v in(-51,32)];bd=(-u[0],u[1]);ba=(n[0],-n[1]);
 for q,xy in zip(bs,((317,338),(208,189))):mark(s,q,bd,ba,'Б',xy,m)
 cs=[T((x,47+(x-10)*(-40/89)))for x in(-2,125)];cd=(-nc[0],nc[1]);ca=(cc[0],-cc[1]);
 for q,xy in zip(cs,((51,249),(337,350))):mark(s,q,cd,ca,'В',xy,m)
 # Auxiliary view normal to E2 face, actual sight arrow (not small dimension arrow).
 q=(233-42*n[0],259+42*n[1]);direction=(n[0],-n[1]);s.line((q[0]-13*direction[0],q[1]-13*direction[1]),q,.30);big(s,q,(-direction[0],-direction[1])if m=='reverse_Г'else direction);s.text(275,288,'Г',7)
 for q0,r0 in [(T((10,47)),12),(T((99,7)),9)]:s.center((q0[0]-r0-4,q0[1]),(q0[0]+r0+4,q0[1]),anchors=[q0],solid=m=='solid_axis');s.center((q0[0],q0[1]-r0-4),(q0[0],q0[1]+r0+4),anchors=[q0],solid=m=='solid_axis')
 # Actual E1/E2/M1/M2 feature identification and G1 footprint. Coordinates in separately addressed table.
 e2=T((84+12*u[0],38+12*u[1]));s.leader(T((17,17)),(88,276),(51,276),'E1'if m!='swap_ears'else'E2');s.leader(e2,(290,236),(323,236),'E2'if m!='swap_ears'else'E1')
 s.leader(T((10+6/rt,47+6/rt)),(102,200),(120,200),'M1'if m!='swap_mount'else'M2');s.leader(T((99+4.5/rt,7-4.5/rt)),(287,352),(312,352),'M2'if m!='swap_mount'else'M1')
 s.leader(T((60,50)),(176,197),(190,197),'G1');
 # Orientation defined by true E2 horizontal direction relative X, measured by an explicit angular dimension.
 q=T((84,38));r=25;a0=(q[0]+r,q[1]);a1=(q[0]+r*u[0],q[1]-r*u[1]);s.line(q,(q[0]+34,q[1]),.30);s.line(q,(q[0]+34*u[0],q[1]-34*u[1]),.30);s.arc(q[0],q[1],r,0,35,.30);s.arrow(*a0,0,1);s.arrow(*a1,-u[1],-u[0]);s.text(q[0]+32*math.cos(t/2),q[1]-32*math.sin(t/2),'35°'if m!='wrong_angle'else'30°',3.5)
 # A: actual axial P1 diameter walls, different entry counterbore and 10 mm thickness.
 s.hd(379,399,190,224,224,'10'if m!='wrong_E1_t'else'11');s.line((379,238),(379,198),.30);s.line((385,238),(385,198),.30);s.line((374,200),(394,200),.30);s.arrow(379,200,1,0);s.arrow(385,200,-1,0);s.dtext(391,198,'3'if m!='wrong_P1_depth'else'4')
 s.leader(A((19,38)),(425,214),(463,214),'P1 ⌀12'if m!='swap_diameters'else'P2 ⌀10');s.leader(A((13,41)),(368,209),(335,209),'⌀18'if m!='wrong_P1_cbore'else'⌀19')
 # B: true local normal geometry and chamfer in the actual separate bore.
 nn=dot((84,38),n);x0=650+2*(nn-4);x1=650+2*(nn+4);s.hd(x0,x1,210,226,226,'8'if m!='wrong_E2_t'else'9');s.leader(B((nn+1,40)),(660,198),(697,198),'P2 ⌀10'if m!='swap_diameters'else'P1 ⌀12');s.leader(B((nn-3.5,40.5)),(593,191),(550,191),'1×45°'if m!='wrong_chamfer'else'2×45°')
 # C: true mount-hole axes and distinct through/counterbore, plus 3 mm pocket depth.
 c1=dot((10,47),cc);c2=dot((99,7),cc);x1=112+2*c1;x2=112+2*c2
 s.leader(C((c1-3.5,5)),(x1-25,465),(x1-50,465),'M1 ⌀7'if m!='wrong_M1_d'else'M1 ⌀8');s.leader(C((c1+6,10)),(x1+24,452),(x1+52,452),'⌀12'if m!='wrong_M1_cb'else'⌀13');s.vd(50,481,489,x1-12,x1-12,'4'if m!='wrong_M1_depth'else'5')
 s.leader(C((c2+4.5,6)),(x2+25,460),(x2+55,460),'M2 ⌀9'if m!='wrong_M2_d'else'M2 ⌀8')
 # Address table, no duplicate coordinate dimensions; pocket rectangle and depth from raw.
 xs=[380,430,490,550,610];rows=[('Адрес','X, мм','Y, мм','Z, мм'),('E1','33','17','32'),('E2','84','38','35'),('M1','10','47','—'),('M2','99','7','—')]
 if m=='wrong_table':rows[2]=('E2','82','38','35')
 s.text(380,365,'Координаты центров от угла основания',3.5,False);table(s,xs,374,rows);s.text(380,446,'G1: X от 54 до 66; Y от 10 до 50 мм.',3.5,False);s.text(380,456,'Глубина G1 — 3 мм.'if m!='wrong_G1_depth'else'Глубина G1 — 4 мм.',3.5,False)
 notes=['1. X вправо, Y вверх на виде сверху.','2. Z от нижнего торца основания.','3. Оси P1 и P2 раздельны по направлению','   и высоте; круглые входы.','4. Материал, Ra, допуски и технология','   не заданы. Резьба не предусмотрена.','5. Учебный лист. Не для производства.']
 if m=='wrong_note':notes[2]='3. Оси P1 и P2 соосны.'
 for i,tx in enumerate(notes):s.text(652,450+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center);form1(s,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True);s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0351.step',ROOT/'SPURV-0351.pdf')
