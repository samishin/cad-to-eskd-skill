import math
from geometry import ROOT,R,views,closed_loops
import cadquery as cq
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from roughness_symbol import general_finish
from drawing_numbers import deviation_display

def front(p):return (53+2*p[0],143-2*p[1])
def top(p):return (53+2*p[0],333-2*p[1])
def A(p):return (335+2*p[0],143-2*p[1])
def B(p):return (344+2*p[0],273-2*p[1])
def outline(s,g,fn):
 for row in g['sharp']+g['silhouette']:
  for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
def cut(s,g,fn,only=False):
 loops=closed_loops(g['section']);path=s.c.beginPath()
 for row in loops:
  points=[fn(x) for x in row];path.moveTo(*s.p(*points[0]))
  for p in points[1:]:path.lineTo(*s.p(*p))
  path.close()
 s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
 for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
 s.c.restoreState()
 if only:
  for row in loops:
   for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
 else:outline(s,g['full'],fn)
def mark(s,x,y,t,direction):
 dx,dy=direction
 s.line((x+2.6*dy,y-2.6*dx),(x-2.6*dy,y+2.6*dx),.65)
 s.line((x-9*dx,y-9*dy),(x,y),.22);s.arrow(x,y,dx,dy)
 s.text(x-1,y-3,t,7) if t=="А" and x<100 else s.text(x-12*dx+5*dy+(10 if t=="А" and x>100 else 0),y-12*dy-3*dx,t,7)
def dev(hi):
 a=deviation_display(hi,0,with_fit=True);return a['upper'],a['lower']
def mass_contract(s):return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0084','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def render(step,pdf,mutation=None):
 legacy_datum=isinstance(mutation,str) and mutation.startswith('legacy_datum:')
 if legacy_datum:mutation=mutation.split(':',1)[1]
 legacy_glyphs=isinstance(mutation,str) and mutation.startswith('legacy_glyphs:')
 if legacy_glyphs:mutation=mutation.split(':',1)[1]
 s=S(pdf);s.c.setTitle('СПУРВ.0084 - Опора вильчатая');solid=cq.importers.importStep(str(step)).val();f,t,a,b=views(solid)
 s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top);cut(s,a,A,mutation=='removed_A');cut(s,b,B,mutation=='removed_B')
 s.text(435,18,'А-А',7);s.text(408,203,'Б-Б' if mutation!='caption' else 'В-В',7)
 X=lambda x:53+2*x;Z=lambda z:143-2*z;T=lambda y:333-2*y;AX=lambda x:335+2*x;BX=lambda y:344+2*y;BZ=lambda z:273-2*z
 # Front: ears and base, with one independent dimensional chain.
 s.hd(X(0),X(100),173,Z(0),Z(0),'100±0,2')
 s.hd(X(0),X(22),26,Z(12),Z(56),'22±0,1')
 s.hd(X(22),X(42),26,Z(56),Z(56),'20±0,1')
 s.hd(X(42),X(58),26,Z(56),Z(56),'16±0,1' if mutation!='gap' else '17±0,1')
 s.hd(X(58),X(78),26,Z(56),Z(56),'20±0,1')
 s.vd(33,Z(56),Z(0),X(22),X(0),'56±0,2')
 s.vd(268,Z(12),Z(0),X(100),X(100),'12±0,1')
 # Top: bolt hole independently chained coordinates; ears width and origin.
 s.vd(31,T(64),T(0),X(0),X(0),'64±0,2')
 s.vd(44,T(51),T(13),X(22),X(22),'38±0,1')
 s.vd(44,T(13),T(0),X(22),X(0),'13±0,1')
 for x in (10,90):
  for y in (12,52):
   cx,cy=top((x,y));s.center((cx-17,cy),(cx+17,cy),anchors=[(cx,cy)]);s.center((cx,cy-17),(cx,cy+17),anchors=[(cx,cy)])
 s.hd(X(0),X(10),347,T(0),T(12),'10±0,1',short=True)
 s.hd(X(10),X(90),347,T(12),T(12),'80±0,1')
 s.vd(274,T(52),T(12),X(90),X(90),'40±0,1',text_center=None if legacy_glyphs or mutation in ('glyph_old_40','glyph_old_all') else 250)
 s.vd(274,T(12),T(0),X(90),X(100),'12±0,1')
 # Common centre ordinate from front edge, in the actual top view.
 s.center((X(22)-4,T(32)),(X(78)+4,T(32)))
 s.vd(285,T(32),T(0),X(78),X(100),'32±0,1')
 # Actual plane trace ends on source view. A looks +Y, B looks -X.
 for xx in (50,260):mark(s,xx,T(32),'А',(0,1) if mutation=='reverse_A' else (0,-1))
 for yy in (193,340):mark(s,X(10),yy,'Б',(-1,0))
 # A-A: bore centres drawn as shared axis; diameter labels at their own addresses.
 if legacy_glyphs or mutation in ('glyph_old_fit','glyph_old_all'):
  s.center((AX(22)-8,Z(40)),(AX(78)+8,Z(40)))
 else:
  # GOST 2.307-2011 5.31: suppress only local axis ink behind addressed diameter text.
  from centerlines import center_segments
  for p,q in center_segments((AX(22)-8,Z(40)),(AX(78)+8,Z(40))):
   if q[0]<=426.9 or p[0]>=432.4:s.line(p,q,.2)
   else:
    if p[0]<426.9:s.line(p,(426.9,p[1]),.2)
    if q[0]>432.4:s.line((432.4,q[1]),q,.2)
 s.vd(319,Z(40),Z(0),AX(22),AX(0),'40±0,1')
 s.vd(433,Z(48),Z(32),AX(42),AX(42),'⌀16H7' if mutation!='swap_fit' else '⌀20H8',dev(.018 if mutation!='left_fit' else .027))
 s.vd(557,Z(50),Z(30),AX(74),AX(74),'⌀20H8' if mutation!='swap_fit' else '⌀16H7',dev(.033))
 s.vd(578,Z(52),Z(28),AX(78),AX(78),'⌀24±0,1')
 s.hd(AX(74),AX(78),22,Z(52),Z(52),'4±0,1' if mutation!='step_depth' else '5±0,1',short=True)
 # Chamfer leader exact point on left external chamfer; other mouths listed separately below.
 s.leader(A((22.25,48.25)),(357,31),(405,31),'0,5±0,1×45°' if mutation!='chamfer_size' else '0,8±0,1×45°')
 # Local Ra: preserve the exact left-bore point, approach it from the bore void.
 # ГОСТ 2.309-73 §2.1/2.3: sign upright on free horizontal leader shelf.
 if mutation!='roughness_blank_all':
  if mutation=='roughness_old_overlap':
   s.leader(A((34,32)),(417,104),(443,104),'',arrow=True);s.rough(417,104,'1,6')
  else:
   tip=A((65,50)) if mutation=='roughness_wrong_surface' else A((34,32))
   elbow=(373,72.5);end=(345,72.5)
   s.leader(tip,elbow,end,'',arrow=mutation!='roughness_reverse_arrow')
   if mutation=='roughness_reverse_arrow':
    dx,dy=elbow[0]-tip[0],elbow[1]-tip[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m)
   s.rough(345,72.5,'1,6' if mutation!='left_ra' else '3,2')
  s.leader(A((65,50)),(516,61),(543,61),'',arrow=True);s.rough(516,61,'1,6')
  s.leader(A((75,28)),(515,115),(544,115),'',arrow=True);s.rough(515,115,'3,2')
 # A is the base face: triangle base on contour, apex toward unchanged stem.
 s.poly([(511,143),(509.3,146.1),(512.7,146.1)] if legacy_datum or mutation=='datum_old_orientation' else [(509.3,143),(512.7,143),(511,146.1)],fill=1);s.line((511,146.1),(511,151),.22);s.rect(507,151,515,158,.24);s.text(511,156.5,'А',3.5)
 # Upper base surface parallel to the datum face (explicitly shown).
 s.rect(280,75,309,82,.24);s.line((287,75),(287,82));s.line((302,75),(302,82));s.line((282,80),(284,77),.24);s.line((284.5,80),(286.5,77),.24);s.text(294.5,80.35,'0,05',3.3);s.text(305.5,80.35,'А',3.3)
 s.line((280,78.5),(270,78.5),.22);s.line((270,78.5),(245,119),.22);m=math.hypot(25,40.5);s.arrow(245,119,-25/m,40.5/m)
 # Derived datum axis В from the Ø16 dimension extension; coaxiality of right Ø20.
 s.line((433,47),(433,42),.22);s.poly([(431.3,42),(434.7,42),(433,39)],fill=1);s.line((433,39),(433,34),.22);s.rect(429,27,437,34,.24);s.text(433,32.5,'В',3.5)
 s.rect(541,151,573,158,.24);s.line((548,151),(548,158));s.line((566,151),(566,158));s.circle(544.5,154.5,2,.22);s.circle(544.5,154.5,.9,.22);s.text(557,156.4,'⌀0,05',3.3);s.text(569.5,156.4,'В' if mutation!='wrong_datum' else 'А',3.3)
 s.line((557,151),(557,83),.22);s.arrow(557,83,0,-1)
 # B-B section: base thickness cut through the two countersunk mounting holes.
 for y in (12,52):s.center((BX(y),BZ(12)-5),(BX(y),BZ(0)+6))
 s.hd(BX(7.5) if mutation!='glyph_wrong_mount_address' else BX(8.5),BX(16.5),287,BZ(0),BZ(0),'4 отв. ⌀9±0,1' if mutation!='mount_dia' else '4 отв. ⌀8±0,1',text_center=None if legacy_glyphs or mutation in ('glyph_old_mount','glyph_old_all') else 397,text_end=None if legacy_glyphs or mutation in ('glyph_old_mount','glyph_old_all') else 412)
 s.leader(B((52+7,12)),(488,229),(571,229),'4 зенковки ⌀14±0,1×90°±1°')
 # General requirements: no synthetic inference of physical tolerances from STEP.
 s.text(405,312,'1. Неуказанные предельные отклонения: линейных ±0,2 мм, углов ±1°.',3.1,False)
 s.text(405,321,'2. Фаска 0,5×45°: оба торца ⌀16, внутренний торец ⌀20,',3.1,False)
 s.text(405,328,'     наружный торец ⌀24. Заусенцы удалить.',3.1,False)
 s.text(405,337,'3. Боковые поверхности прорези и основания Ra 3,2.',3.1,False)
 s.text(405,346,'4. Соосность ⌀24 относительно оси ⌀20: ⌀0,05 мм.',3.1,False)
 s.text(405,353,'5. Учебное задание. Не для производства.',3.1,False)
 general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra 3,2' if mutation=='general_wrong_value' else 'Ra 6,3',brackets=(565,586,17),
                main_scale=1 if mutation=='general_unscaled' else 1.5,bracket_scale=1.5 if mutation=='bracket_oversized' else 1.)
 old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
 form1(s,designation=R['designation'],name='Опора вильчатая',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
 if mutation=='stamp_divider':s.line((559,400),(559,415),.30)
 if mutation=='stamp_org':s.text(570,410,'Учебный образец',2.8)
 s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0084.step',ROOT/'SPURV-0084.pdf')
