from terminal_tick import draw_tick
from geometry import ROOT,validate_authority,views
import math,json,cadquery as cq
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
F=lambda q:(145+2*q[0],85-2*q[1]);T=lambda q:(145+2*q[0],220-2*q[1]);D=lambda q:(400+2*q[0],85-2*q[1]);A=lambda q:(460+2*q[0],162-2*q[1]);B=lambda q:(460+2*q[0],285-2*q[1]);C=lambda q:(700+2*q[0],285-2*q[1])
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
   pp=[fn(p) for p in row];path.moveTo(*s.p(*pp[0]))
   for q in pp[1:]:path.lineTo(*s.p(*q))
   path.close()
  s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
  for k in range(0,1450,4):s.line((k,0),(k-594,594),.30)
  s.c.restoreState()
 lines(s,g['section'],fn)
def big(s,q,d):
 x,y=q;dx,dy=d;u=(x-5.5*dx,y-5.5*dy);s.poly([q,(u[0]-.85*dy,u[1]+.85*dx),(u[0]+.85*dy,u[1]-.85*dx)],fill=1)
def mark(s,q,d,u,t,xy,m):
 if m=='reverse_'+t:d=(-d[0],-d[1])
 draw_tick(s,q,(0,(-1 if q[1]==147 else 1)) if t=='А' else ((-1 if q[0]==68 else 1),0),5,m,first=(t=='А' and q[1]==147),width=.8,first_vector=(-u[0],-u[1]));s.line((q[0]-12*d[0],q[1]-12*d[1]),q,.30);big(s,q,d);s.text(*xy,t,7)
def table(s,xs,y0,rows):
 dy=12
 for i in range(len(rows)+1):s.line((xs[0],y0+dy*i),(xs[-1],y0+dy*i),.60 if i in (0,len(rows)) else .30)
 for xx in xs:s.line((xx,y0),(xx,y0+dy*len(rows)),.60 if xx in(xs[0],xs[-1]) else .30)
 for i,row in enumerate(rows):
  for j,tt in enumerate(row):s.text((xs[j]+xs[j+1])/2,y0+8+dy*i,tt,3.5)
def render(step,pdf,m=None,authority_path=ROOT/'requirements.json'):
 R=validate_authority(authority_path);s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.60)
 solid=cq.importers.importStep(str(step)).val();f,t,d,a,b,c=views(solid)
 outline(s,f,F);outline(s,t,T);outline(s,d,D)
 section(s,a,(lambda q:(460+3*q[0],162-3*q[1])) if m=='scale_A_wrong' else A,m,'A');section(s,b,B,m,'B');section(s,c,C,m,'C')
 if m=='wrong_scale_caption':s.text(486,117,'(3:1)',3.5)
 for x,y,lab in [(400,45,'Г'),(460,117,'А-А'),(460,241,'Б-Б'),(700,241,'В-В')]:s.text(x,y,lab if m!='wrong_caption' or lab!='В-В' else 'Б-Б',7)
 # Main front and orthogonal top; auxiliary opposite view shows upper counterbore entry.
 s.vd(65,57,85,81,81,'14' if m!='wrong_t' else '15')
 s.center((307,71),(337,71),anchors=[(322,71)],solid=m=='solid_axis');s.center((322,56),(322,86),anchors=[(322,71)],solid=m=='solid_axis')
 q=(250,135);s.line((250,122),q,.30);big(s,q,(0,1) if m!='reverse_Г' else (0,-1));s.text(264,126,'Г',7)
 # Ring cylindrical axis (not a datum). Both diameters attach to the actual circular boundary.
 s.center((75,220),(251,220),anchors=[(145,220)],solid=m=='solid_axis');s.center((145,150),(145,290),anchors=[(145,220)],solid=m=='solid_axis')
 rt=math.sqrt(2)
 s.leader(T((-32/rt,32/rt)),(72,146),(42,146),'⌀64' if m!='wrong_outer' else '⌀66')
 s.leader(T((-20/rt,-20/rt)),(68,290),(42,290),'⌀40' if m!='wrong_inner' else '⌀42')
 # Actual independent cut positions: A x39, B y15, C y-8 (observers +X, -Y,+Y).
 for q,xy in [((223,147),(237,140)),((223,297),(238,309))]:mark(s,q,(-1,0),(0,1),'А',xy,m)
 for q,xy in [((68,190),(53,208)),((285,190),(299,208))]:mark(s,q,(0,-1),(1,0),'Б',xy,m)
 for q,xy in [((68,236),(53,226)),((285,236),(299,228))]:mark(s,q,(0,1),(1,0),'В',xy,m)
 # The measured opening on the end faces and actual axis address in X; no duplicated chain.
 s.vd(260,214,226,235,243,'6' if m!='wrong_gap' else '5')
 s.hd(145,223,324,290,302,'39' if m!='wrong_axis_x' else '38')
 s.leader(T((45,15)),(260,155),(304,155),'E1' if m!='swap_ears' else 'E2')
 s.leader(T((49,-16)),(260,290),(304,290),'E2' if m!='swap_ears' else 'E1')
 # Section A shows a true opening at E1 and the independent closed blind floor E2.
 s.center((390,148),(530,148),anchors=[(460,148)],solid=m=='solid_axis')
 s.vd(376,148,162,390,396,'7' if m!='wrong_axis_z' else '8')
 s.hd(486,494,180,158,158,'4' if m!='wrong_cbore_depth' else '5',short=True)
 s.hd(432,454,194,153,153,'11' if m!='wrong_blind_depth' else '12')
 s.leader(A((8,10)),(520,110),(560,110),'P1 ⌀6' if m!='swap_bores' else 'P2 ⌀5')
 # B-B and C-C show real normal circles of counterbore and independent blind passage.
 b0=B((39,7));c0=C((-39,7))
 for fn,q,r in [(B,b0,10),(C,c0,5)]:
  s.center((q[0]-r-5,q[1]),(q[0]+r+5,q[1]),anchors=[q],solid=m=='solid_axis');s.center((q[0],q[1]-r-5),(q[0],q[1]+r+5),anchors=[q],solid=m=='solid_axis')
 s.leader(B((39+5/rt,7+5/rt)),(567,251),(599,251),'⌀10' if m!='wrong_cbore_d' else '⌀11')
 s.leader(C((-39+2.5/rt,7+2.5/rt)),(650,251),(686,251),'P2 ⌀5' if m!='swap_bores' else 'P1 ⌀6')
 # Independent nominal outline coordinates from ring axis, two physical faces addressed E1/E2.
 xs=[380,430,503,585];rows=[('Ушко','X торца','Y наружн.'),('E1','45','17'),('E2','49','-19')]
 if m=='wrong_table':rows[2]=('E2','45','-19')
 s.text(380,350,'Координаты от оси кольца, мм',3.5,False);table(s,xs,359,rows)
 s.text(380,409,'X вправо, Y вверх на виде сверху.',3.5,False)
 s.text(380,419,'E1: проход P1 из наружного торца.',3.5,False)
 s.text(380,429,'E2: глухое P2 со стороны щели.',3.5,False)
 s.text(380,439,'Ось P1 и P2 общая.' if m!='wrong_note' else 'Оси P1 и P2 различны.',3.5,False)
 s.text(380,449,'Б-Б: Y = 15 мм; В-В: Y = -8 мм.',3.5,False)
 # Above stamp; no invented material, functional properties or mounting hardware.
 notes=['1. P1 — сквозное отверстие с цековкой.','2. P2 — глухое отверстие; дно плоское.','3. Щель сквозная; симметрична оси X.','4. Материал, Ra, допуски и технология','   не заданы. Резьба не предусмотрена.','5. Учебный лист. Не для производства.']
 for i,tx in enumerate(notes):s.text(652,465+9*i,tx,3.5,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True)
 s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0334.step',ROOT/'SPURV-0334.pdf')
