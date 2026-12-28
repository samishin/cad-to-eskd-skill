import math,hashlib
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from roughness_symbol import general_finish
def F(p):return (45+2*p[0],90-2*p[1])
def T(p):return (45+2*p[0],235-2*p[1])
def A(p):return (340+2*p[0],105-2*p[1])
def B(p):return (100+2*p[0],360-2*p[1])
def C(p):return (340+2*p[0],258-2*p[1])
th=math.pi/9;si,co=math.sin(th),math.cos(th)
def outline(s,g,fn):
 for l in g['sharp']+g['silhouette']:
  for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
 for l in g['smooth']:
  for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.22)
def hatch(s,g,fn,skip=False):
 loops=closed_loops(g['section']);path=s.c.beginPath()
 for l in loops:
  p=[fn(q) for q in l];path.moveTo(*s.p(*p[0]))
  for q in p[1:]:path.lineTo(*s.p(*q))
  path.close()
 s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
 if not skip:
  for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
 s.c.restoreState()
 for l in loops:
  for a,b in zip(l,l[1:]):s.line(fn(a),fn(b),.6)
def mass_contract(s):return {'designation':R['designation'],'revision':'01','stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0174','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def cut_mark(s,p,t,d):
 x,y=p;dx,dy=d;s.line((x+3*dy,y-3*dx),(x-3*dy,y+3*dx),.65);s.line((x-8*dx,y-8*dy),(x,y),.22);s.arrow(x,y,dx,dy);s.text(x-12*dx,y-12*dy+2,t,7)
def rough_lead(s,tip,bend,ra):
 s.line(bend,tip,.22);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);s.rough(*bend,ra)
def aligned(s,a,b,offset,t):
 dx,dy=b[0]-a[0],b[1]-a[1];m=math.hypot(dx,dy);dx/=m;dy/=m;n=(dy,-dx);q=(a[0]+offset*n[0],a[1]+offset*n[1]);r=(b[0]+offset*n[0],b[1]+offset*n[1])
 for p,v in ((a,q),(b,r)):s.line(p,(v[0]+2*n[0],v[1]+2*n[1]),.22)
 s.line(q,r,.22);s.arrow(*q,-dx,-dy);s.arrow(*r,dx,dy)
 s.c.saveState();s.c.translate(*s.p((q[0]+r[0])/2+1.6*n[0],(q[1]+r[1])/2+1.6*n[1]));s.c.rotate(math.degrees(math.atan2(-dy,dx)));s.c.setFont('Drawing',3.5*U/CAP);s.c.drawCentredString(0,0,t);s.c.restoreState()
_cache=None
def render(step,pdf,mutation=None):
 global _cache
 key=(str(step),hashlib.sha256(open(step,'rb').read()).hexdigest())
 if not _cache or _cache[0]!=key:
  so=cq.importers.importStep(str(step)).val();_cache=(key,so,views(so))
 _,so,(f,t,a,b,c)=_cache;s=S(pdf);s.c.setTitle('СПУРВ.0174 - Ролик с восьмигранным буртом');w=lambda k,v,m:m if mutation==k else v
 s.rect(20,5,589,415,.6);outline(s,f,F);outline(s,t,T);outline(s,a['full'],A);hatch(s,a,A);hatch(s,b,B,mutation=='omit_B_hatch')
 if mutation=='B_full_view':outline(s,b['full'],B)
 outline(s,c['full'],C);hatch(s,c,C,mutation=='omit_C_hatch')
 s.text(420,38,'А-А',w('small_A',7,5));s.text(100,298,w('wrong_B','Б-Б','В-В'),7);s.text(420,176,'В-В',7)
 s.hd(45,205,22,56,60,w('length_dim','80±0,2','81±0,2'))
 # Outer contours: true cylinder diameter labels, not polygon circumdiameter.
 for tip,bend,end,label in [(F((7,17)),(38,40),(25,40),w('left_d','⌀34±0,1','⌀35±0,1')),(F((31,22)),(119,33),(145,33),w('track_d','⌀44±0,1','⌀45±0,1')),(F((40,-19)),(138,151),(164,151),w('groove_d','⌀38±0,1','⌀39±0,1')),(F((65,15)),(195,40),(222,40),w('right_d','⌀30±0,1','⌀31±0,1'))]:
  s.leader(tip,bend,end,label)
 for x,z,bend,end,label in [(14,-20.5,(63,154),(48,154),'П1'),(24,-23,(90,160),(109,160),'П2'),(38,20.5,(112,67),(94,67),'П3'),(42,20.5,(144,70),(161,70),'П4'),(56,-18.5,(183,155),(200,155),'П5')]:
  s.leader(F((x,z)),bend,end,w('swap_station',label,'П4' if label=='П3' else 'П3' if label=='П4' else label),3.2)
 # Three true trace definitions, not interchangeable with view/section.
 for x in (35,218):cut_mark(s,(x,235),'А',w('reverse_A',(0,-1),(0,1)))
 for y in (177,290):cut_mark(s,(74,y),'Б',(-1,0))
 for x in (35,218):cut_mark(s,(x,80),'В',(0,1))
 # Visible inclined bore entrance on the +Y octagon face, actual nominal entry x18.
 center=(81,187);s.center((74,187),(88,187),anchors=[center]);s.leader(T((20.5,24)),(104,199),(121,199),w('wrong_hole','3','2'))
 # Bore and real left counterbore dimensions from axial full section.
 s.vd(460,93,117,470,470,w('axial','⌀12±0,1','⌀13±0,1'))
 s.vd(325,87,123,340,340,w('cb','⌀18±0,1','⌀19±0,1'))
 s.hd(340,352,48,87,87,w('cb_depth','6±0,1','7±0,1'))
 s.leader(A((.5,16.5)),(319,56),(280,56),w('chamfer','2 фаски 1±0,1×45°','2 фаски 2±0,1×45°'))
 rough_lead(s,A((48,22)),(470,49),w('track_ra','1,6','3,2'))
 rough_lead(s,T((22,24)),(118,181),w('oct_ra','3,2','1,6'))
 # Actual octagonal removed cross-section only; across flats controls circumscribed radius.
 s.hd(52,148,306,340.1,340.1,w('AF','48±0,1','49±0,1'))
 s.center((45,360),(155,360),anchors=[(100,360)]);s.center((100,307),(100,413),anchors=[(100,360)])
 for line in (F,T,A,C):
  # Axial centerline runs over full view, not hidden outline.
  p0=line((0,0));p1=line((80,0));s.center((p0[0]-4,p0[1]),(p1[0]+4,p1[1]),anchors=[p0,p1])
 # Independent inclined blind hole true axial section in the horizontal plane Z=5.
 p=(18,24);end=(18+8*si,24-8*co);aligned(s,C(p),C(end),24,w('hole_depth','8±0,1','9±0,1'))
 s.center(C((18-4*si,24+4*co)),C((end[0]+4*si,end[1]-4*co)),anchors=[C(p),C(end)])
 # The backward extended inward normal and actual axis define 20 degrees in C.
 x,y=C(p);r=24;s.line((x,y),(x,y-r-4),.22);s.line((x,y),(x-(r+4)*si,y-(r+4)*co),.22);s.arc(x,y,r,90,20,.22)
 s.arrow(x,y-r,1,0);s.arrow(x-r*si,y-r*co,-co,si);s.text(351,183,w('hole_angle','20°±0,5°','25°±0,5°'),3.5)
 general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra 6,3',brackets=(565,586,17),main_scale=w('general_unscaled',1.5,1),bracket_scale=w('bracket_oversized',1,1.5))
 # Address stations and hole entry coordinates, angle/depth defined at actual cut.
 xs=[169,223,285];ys=[321+9*i for i in range(7)]
 for x in xs:s.line((x,ys[0]),(x,ys[-1]),.22)
 for y in ys:s.line((xs[0],y),(xs[-1],y),.22)
 rows=[('Уступ','X±0,1'),('П1','14'),('П2','24'),('П3','38'),('П4',w('station4','42','43')),('П5','56')]
 for j,row in enumerate(rows):
  for i,val in enumerate(row):s.text((xs[i]+xs[i+1])/2,ys[j+1]-2.1,val,3.2)
 xs=[169,203,241,274,318];ys=[382,392,402]
 for x in xs:s.line((x,ys[0]),(x,ys[-1]),.22)
 for y in ys:s.line((xs[0],y),(xs[-1],y),.22)
 rows=[('Отв.','X±0,1','Z±0,1','d±0,1'),('3',w('hole_x','18','19'),'5',w('hole_d','⌀5','⌀6'))]
 for j,row in enumerate(rows):
  for i,val in enumerate(row):s.text((xs[i]+xs[i+1])/2,ys[j+1]-2.3,val,3.2)
 for y,txt in [(313,'1. X от левого торца; Z вверх от общей оси.'),(321,'2. Бурт — правильный восьмигранник; одна грань параллельна XZ.'),(329,'3. Отв. 3 с грани +Y; ось наклонена к нормали в сторону +X.'),(337,'4. Отв. 3 глухое, дно плоское; глубина по собственной оси.'),(345,'5. Ra 1,6 на обеих цилиндрических дорожках; Ra 3,2 на 8 гранях.'),(353,'6. Неуказанные ±0,2 мм, углы ±1°. Учебное задание. Не для производства.')]:
  s.text(405,y,txt,3,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=R['title'],material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(so),designation=R['designation'],revision='01')['display']);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0174.step',ROOT/'SPURV-0174.pdf')
