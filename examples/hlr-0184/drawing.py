import math,hashlib
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from roughness_symbol import general_finish
from reportlab.pdfbase import pdfmetrics
def F(p):return (45+2*p[0],110-2*p[1])
def T(p):return (45+2*p[0],235-2*p[1])
def A(p):return (335+2.5*p[0],108-2.5*p[1])
def B(p):return (274+2.5*p[0],237-2.5*p[1])
def G(p):return (453+2.5*p[0],238-2.5*p[1])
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
def mass_contract(s):return {'designation':R['designation'],'revision':'01','stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0184','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def cut_mark(s,p,t,d):
 x,y=p;dx,dy=d;s.line((x+3*dy,y-3*dx),(x-3*dy,y+3*dx),.65);s.line((x-8*dx,y-8*dy),(x,y),.22);s.arrow(x,y,dx,dy);s.text(x-12*dx,y-12*dy+2,t,7)
def rough_lead(s,tip,bend,ra):
 s.line(bend,tip,.22);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);s.rough(*bend,ra)
def scaled_heading(s,x,y,t,suffix):
 a=pdfmetrics.stringWidth(t,'Drawing',7*U/CAP)/U;b=pdfmetrics.stringWidth(suffix,'Drawing',3.5*U/CAP)/U;l=x-(a+b+2)/2
 s.text(l,y,t,7,False);s.text(l+a+2,y,suffix,3.5,False)
def center(s,p,rx=12,ry=9):
 x,y=p;s.center((x-rx,y),(x+rx,y),anchors=[p]);s.center((x,y-ry),(x,y+ry),anchors=[p])
_cache=None
TT=[(313,'1. X от левого торца. О — общая ось цилиндров.'),(321,'2. Сечение Б-Б: вершина лежит в осевой плоскости.'),(329,'3. Три грани образуют равнобедренный треугольник.'),(337,'4. Отверстие соосное, глухое, плоское дно.'),(345,'5. Ra 1,6 на наружных цилиндрах, Ra 3,2 на трёх гранях.'),(353,'6. Неуказанные ±0,2 мм, углы ±1°. Учебное задание. Не для производства.')]
def render(step,pdf,mutation=None):
 global _cache
 key=(str(step),hashlib.sha256(open(step,'rb').read()).hexdigest())
 if not _cache or _cache[0]!=key:
  so=cq.importers.importStep(str(step)).val();_cache=(key,so,views(so))
 _,so,(f,t,a,b,g)=_cache;s=S(pdf);s.c.setTitle('СПУРВ.0184 - Вал с трёхгранной ступенью');w=lambda k,v,m:m if mutation==k else v
 s.rect(20,5,589,415,.6);outline(s,f,F);outline(s,t,T)
 afn=(lambda p:(335+3*p[0],108-3*p[1])) if mutation=='scale3_A' else A
 outline(s,a['full'],afn);hatch(s,a,afn,mutation=='omit_A_hatch');hatch(s,b,B,mutation=='omit_B_hatch')
 if mutation=='B_full_view':outline(s,b['full'],B)
 outline(s,g,G)
 scaled_heading(s,431,37,'А-А',w('scale_label','(2,5:1)','(3:1)'));scaled_heading(s,274,177,w('wrong_B','Б-Б','В-В'),'(2,5:1)');scaled_heading(s,453,177,'В','(2,5:1)')
 s.hd(45,201,30,84,86,w('length_dim','78±0,2','79±0,2'))
 s.hd(45,81,48,84,70,w('left_length','18±0,1','19±0,1'))
 s.hd(81,129,48,70,70,w('tri_length','24±0,1','25±0,1'))
 # Keep the contour target; place the diameter text between the two
 # length extension lines rather than letting x45 cross its glyphs.
 s.leader(F((8,14)),(60,64),(35 if mutation=='left_d_overlap' else 79,64),w('left_d','⌀28±0,1','⌀29±0,1'))
 s.leader(F((66,12)),(179,64),(208,64),w('right_d','⌀24±0,1','⌀25±0,1'))
 s.leader(F((.5,-13.5)),(34,147),(65,147),w('chamfer_left','1±0,1×45°','2±0,1×45°'))
 s.leader(F((77.5,-11.5)),(207,146),(240,146),w('chamfer_right','1±0,1×45°','2±0,1×45°'))
 rough_lead(s,F((30,-10)),(111,145),w('tri_ra','3,2','1,6'))
 rough_lead(s,F((65,-12)),(163,151),w('cyl_ra','1,6','3,2'))
 for fn in (F,A):
  p0=fn((0,0));p1=fn((78,0))
  if fn is F:s.center((p0[0]-7,p0[1]),(p1[0]+5,p1[1]),anchors=[p0,p1])
  else:
   from centerlines import center_segments
   # Only the existing A-A phase is trimmed at the vertical bore label.
   gaps=[] if mutation=='bore_axis_overlap' else [(484,494) if mutation=='bore_axis_excess' else (486.65,491.95)]
   for a,b in center_segments((p0[0]-7,p0[1]),(p1[0]+5,p1[1]),anchors=[p0,p1]):
    pieces=[(a[0],b[0])]
    for lo,hi in gaps:pieces=[v for x,y in pieces for v in ((x,min(y,lo)),(max(x,hi),y)) if v[1]-v[0]>1e-6]
    for x,y in pieces:s.line((x,p0[1]),(y,p0[1]),.2)
 s.center((38,235),(81,235),anchors=[(45,235)]);s.center((129,235),(206,235),anchors=[(201,235)])
 if mutation=='duplicate_axis':s.center((81,235),(129,235))
 for x in (35,208):cut_mark(s,(x,235),'А',w('reverse_A',(0,-1),(0,1)))
 for y in (190,278):cut_mark(s,(105,y),'Б',(-1,0))
 s.line((219,110),(206,110),.22);s.arrow(206,110,-1,0);s.text(226,106,'В',7)
 # Longitudinal section, two actual blind hole steps and groove.
 s.hd(457.5,467.5,59,83,83,w('groove_width','4±0,1','5±0,1'))
 s.hd(335,457.5,169,140.5,133,w('groove_x','49±0,1','50±0,1'))
 s.leader(A((51,10)),(475,67),(499,67),w('groove_d','⌀20±0,1','⌀21±0,1'))
 s.hd(480,530,155,120.5,135.5,w('blind_depth','20±0,1','21±0,1'))
 s.hd(517.5,530,48,88,80.5,w('cb_depth','5±0,1','6±0,1'))
 s.vd(492,95.5,120.5,480,480,w('blind_d','⌀10±0,1','⌀11±0,1'))
 s.leader(A((75,-8)),(547,134),(574,134),w('cb_d','⌀16±0,1','⌀17±0,1'))
 # true removed cross-section triangle, three independent geometric parameters.
 s.hd(234,314,281,262,262,w('tri_width','32±0,1','33±0,1'))
 s.vd(328,187,262,274,314,w('tri_height','30±0,1','31±0,1'))
 s.vd(220,237,262,234,234,w('tri_base','10±0,1','11±0,1'))
 s.center((235,237),(320,237),anchors=[(274,237)])
 # Preserve section B-B centre crossing and all strokes outside its width text.
 from centerlines import center_segments
 gaps=[] if mutation=='tri_axis_overlap' else [(272,284) if mutation=='tri_axis_excess' else (275.85,281.25)]
 for a,b in center_segments((274,183),(274,291),anchors=[(274,237)]):
  pieces=[(a[1],b[1])]
  for lo,hi in gaps:pieces=[v for x,y in pieces for v in ((x,min(y,lo)),(max(x,hi),y)) if v[1]-v[0]>1e-6]
  for x,y in pieces:s.line((274,x),(274,y),.2)
 s.text(279,233,'О',3.5)
 center(s,G((0,0)),48,55);s.text(458,234,'О',3.5)
 general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra 6,3',brackets=(565,586,17),main_scale=w('general_unscaled',1.5,1),bracket_scale=w('bracket_oversized',1,1.5))
 for y,t in TT:s.text(405,y,t,3,False)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name=R['title'],material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(so),designation=R['designation'],revision='01')['display']);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0184.step',ROOT/'SPURV-0184.pdf')
