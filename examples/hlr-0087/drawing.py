"""One-sheet A2 analytical spherical washer; true HLR and cut detail."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from drawing_numbers import deviation_display
NAME='Шайба опорная сферическая';SC=2.5

def dev(hi,lo=0,fit=False):
    a=deviation_display(hi,lo,with_fit=fit);assert a['layout']=='stack';return a['upper'],a['lower']
def A(p):return (160+SC*p[0],140-SC*p[1])
def top(p):return (160+SC*p[0],265-SC*p[1])
def detail(p):return (420+10*(p[0]-13.5),130-10*(p[1]-13))
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def section(s,g,fn,wrong=False,spacing=4):
    loops=closed_loops(g['section']);path=s.c.beginPath()
    for row in loops:
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    if wrong:path.rect(*s.p(140,126),30*U,15*U)
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    for k in range(0,1015,spacing):s.line((k,0),(k-420,420),.22)
    s.c.restoreState();outline(s,g['full'],fn)
def mark(s,x,y,t,direction):
    s.line((x-2.5,y),(x+2.5,y),.65);q=(x,y-direction*9);s.line(q,(x,y),.22);s.arrow(x,y,0,direction);s.text(x-4,y-direction*13,t,7)
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0087','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def rough_lead(s,tip,bend,ra):
    s.line(bend,tip,.22);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);s.rough(*bend,ra)
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0087 - '+NAME)
    solid=cq.importers.importStep(str(step)).val();f,t,a=views(solid)
    s.rect(20,5,589,415,.6)
    section(s,a,A,wrong=mutation=='wrong_hatch');outline(s,t,top)
    s.text(160,28,'А-А',4 if mutation=='small_label' else 7)
    X=lambda x:160+SC*x;Z=lambda z:140-SC*z
    # True axial section is the main view. Independent axial datum dimension.
    s.vd(64,Z(14),Z(0),X(-14),X(-29.2),'14±0,1' if mutation!='wrong_height' else '13±0,1')
    s.vd(47,Z(6),Z(0),X(-30),X(-29.2),'6*')
    s.center((160,98),(160,147))
    # Sphere radius leader is radial to the *actual* analytical surface.
    r=-25;z=-34+math.sqrt(50**2-r*r);tip=A((r,z));bend=(tip[0]+22*r/50,tip[1]-22*(z+34)/50)
    if mutation=='radius_off_sphere':tip=A((-25,9.0))
    s.leader(tip,bend,(33,bend[1]),'Сфера R50±0,1' if mutation!='wrong_radius' else 'Сфера R49±0,1',3.5)
    # Spherical roughness at a second direct witness on analytic arc.
    r=23;z=-34+math.sqrt(50**2-r*r);rough_lead(s,A((r,z)),(251,105),'0,8' if mutation!='wrong_sphere_ra' else '1,6')
    # Bottom external 0.8 chamfer, leader on actual 45-degree face.
    s.leader(A((-29.6,.4)),(56,163),(25,163),'0,8±0,1×45°',3.5)
    # The H7 fit is the actual cylindrical through bore, not the mouth.
    s.hd(X(-11) if mutation!='wrong_fit_anchor' else X(-12),X(11) if mutation!='wrong_fit_anchor' else X(12),156,Z(8),Z(8),'⌀22H7',dev(.021 if mutation!='wrong_fit' else .025,0,True))
    s.hd(X(-15),X(15),173,Z(2),Z(2),'⌀30±0,1' if mutation!='wrong_counter' else '⌀31±0,1')
    # Counterbore depth: short outside arrows, inside void away from centreline.
    x=171;y0,y1=Z(4),Z(0)
    s.line((X(15),y0),(x-2,y0),.22);s.line((X(15.5),y1),(x-2,y1),.22);s.line((x,y0-7),(x,y1+4),.22);s.arrow(x,y0,0,1);s.arrow(x,y1,0,-1)
    s.line((x,y0-7),(x+14,y0-7),.22);s.text(x+7,y0-8.5,'4±0,1' if mutation!='wrong_depth' else '5±0,1',3.5)
    # Lower entry chamfer addressed on the actual cone.
    s.leader(A((15.25,.25)),(237,164),(280,164),'0,5±0,1×45°',3.5)
    # Base В and bottom Ra: separate address on actual annular underside.
    dx,dy=231,140;s.poly(([(dx,dy),(dx-1.7,dy+3.1),(dx+1.7,dy+3.1)] if mutation=='old_planar_datum' else [(dx-1.7,dy),(dx+1.7,dy),(dx,dy+3.1)]),fill=1);s.line((dx,dy+3.1),(dx,dy+8),.22);s.rect(dx-4,dy+8,dx+4,dy+15,.24);s.text(dx,dy+13.5,'В',3.5)
    rough_lead(s,(106,140),(81,178),'3,2')
    # Detail reference on actual section: circled upper chamfer/flat/sphere junction.
    cx,cy=A((13.5,13));s.circle(cx,cy,11.25,.22);s.line((cx+8,cy-8),(247,64),.22);s.line((247,64),(262,64),.22);s.text(254.5,61.5,'Б',7)
    # Top projection and axial cutting plane; first-angle arrangement.
    s.center((80,265),(240,265),anchors=[(160,265)]);s.center((160,185),(160,345),anchors=[(160,265)])
    for xx in (75,245):mark(s,xx,265,'А',1 if mutation=='reverse_cut' else -1)
    s.hd(X(-30),X(30),356,265,265,'⌀60±0,15' if mutation!='wrong_outer' else '⌀59±0,15')
    # Diameter of the upper truncation circle. Leader goes in radial direction.
    tip=top((14/math.sqrt(2),14/math.sqrt(2)))
    s.leader(tip,(245,180),(282,180),'⌀28±0,1' if mutation!='wrong_boundary' else '⌀29±0,1',3.5)
    # Detail Б: true enlarged cut, not a diagram, actual clipping radius 45 mm.
    s.text(420,55,'Б (10:1)',7)
    s.c.saveState();path=s.c.beginPath();path.circle(*s.p(420,130),45*U);s.c.clipPath(path,stroke=0,fill=0)
    section(s,a,detail,spacing=4);s.c.restoreState()
    # Upper chamfer and bore roughness on actual cut geometry.
    s.leader(detail((11.5,13.5)),(366,73),(331,73),'1±0,1×45°',3.5)
    s.rough(*detail((11,10)), '1,6' if mutation!='wrong_bore_ra' else '3,2',rot=90)
    # Parallelism frame applies to actual upper flat annulus, base В below.
    x,y=505,75;s.rect(x,y,x+29,y+7,.24);s.line((x+7,y),(x+7,y+7));s.line((x+22,y),(x+22,y+7));s.line((x+1.8,y+5.4),(x+4.0,y+1.6),.25);s.line((x+3.7,y+5.4),(x+5.9,y+1.6),.25);s.text(x+14.5,y+5.35,'0,05',3.3);s.text(x+25.5,y+5.35,'В',3.3)
    tip=detail((13,14));bend=(482,77);s.line((505,78.5),bend,.22);s.line(bend,tip,.22);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n)
    s.rough(540,31,'6,3');s.text(568,26,'(',4.0);s.text(587,26,')',4.0);s.line((572,23),(575,28),.22);s.line((575,28),(581,17),.22)
    if mutation=='TT_heading':s.text(409,295,'Технические требования',3.5,False)
    tt=[(303,'1. * Размер для справок.'),(311,'2. Общие допуски по ГОСТ 30893.1-2002 - m.'),(319,'3. Смещение центра сферы от оси отверстия'),(327,'    не более 0,05 мм.' if mutation!='wrong_center_note' else '    не более 0,5 мм.'),(335,'4. Заусенцы удалить.'),(343,'5. Учебное задание. Не для производства.')]
    for yy,txt in tt:s.text(409,yy,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=NAME,material=R['material'],scale='2,5:1',page_format='А2',revision='01',blank_organization=True,mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0087.step',ROOT/'SPURV-0087.pdf')
