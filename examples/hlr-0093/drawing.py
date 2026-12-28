"""One-sheet A2 real section and toroidal groove profile detail (not standardized belt profile)."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from drawing_numbers import deviation_display
NAME='Шкив двухручьевой';SC=2
def A(p):return (175+2*p[0],132-2*p[1])
def top(p):return (175+2*p[0],270-2*p[1])
def detail(p):return (450+5*(p[0]-60),140-5*(p[1]-17))
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def section(s,g,fn,wrong=False):
    loops=closed_loops(g['section']);path=s.c.beginPath()
    for row in loops:
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    if wrong:path.rect(*s.p(158,129),30*U,15*U)
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState();outline(s,g['full'],fn)
def mark(s,x,y,t,direction):
    s.line((x-2.5,y),(x+2.5,y),.65);q=(x,y-direction*9);s.line(q,(x,y),.22);s.arrow(x,y,0,direction);s.text(x-4,y-direction*13,t,7)
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0093','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def rough_lead(s,tip,bend,ra):
    s.line(bend,tip,.22);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);s.rough(*bend,ra)
def dev(hi):a=deviation_display(hi,0,with_fit=True);return a['upper'],a['lower']
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0093 - '+NAME)
    solid=cq.importers.importStep(str(step)).val();f,t,a=views(solid)
    s.rect(20,5,589,415,.6);section(s,a,A,wrong=mutation=='wrong_hatch');outline(s,t,top)
    s.text(175,28,'А-А',4 if mutation=='small_label' else 7)
    s.center((175,57),(175,139))
    X=lambda x:175+2*x;Z=lambda z:132-2*z
    s.vd(38,Z(34),Z(0),X(-59),X(-59),'34±0,1')
    # Root diameter dimensions span actual root cylinders. Text fits wholly inside bore.
    for r,z,v in [(52,10,'⌀104±0,1' if mutation!='wrong_root1' else '⌀105±0,1'),(56,24,'⌀112±0,1')]:
        y=Z(z);x0,x1=X(-r),X(r)
        if mutation=='root_off_surface' and r==52:x1+=2
        s.line((x0,y),(x1,y),.22);s.arrow(x0,y,-1,0);s.arrow(x1,y,1,0);s.dtext(158,y-1.6,v)
    # Face Ra and external chamfers on an uncut annulus.
    rough_lead(s,A((-39,34)),(80,51),'3,2')
    s.leader(A((-59.5,.5)),(82,153),(28,153),'2 фаски 1±0,1×45°',3.5)
    s.leader(A((-16.25,.25)),(134,148),(224,148),'2 фаски 0,5±0,1×45°',3.5)
    # Detail boundary around both real groove transitions, enlarged 5:1.
    cx,cy=A((59,17));s.circle(cx,cy,37,.22);s.line((cx+31,cy-20),(346,64),.22);s.line((346,64),(361,64),.22);s.text(353.5,61.5,'Б',7)
    s.text(445,30,'Б (5:1)',7)
    s.c.saveState();path=s.c.beginPath();path.circle(*s.p(445,140),92.5*U);s.c.clipPath(path,stroke=0,fill=0);section(s,a,detail);s.c.restoreState()
    D=lambda z:detail((60,z))[1]
    # Axial position from lower end, groove mouth width, and groove root width.
    # Root widths are separately addressed to the two root endpoints; use external arrows.
    for r,lo,hi,tx in [(52,8,12,'4±0,1'),(56,21,27,'6±0,1')]:
        x=420 if r==52 else 443;ya,yb=D(hi),D(lo);px=detail((r,0))[0]
        s.line((px,ya),(x+2,ya),.22);s.line((px,yb),(x+2,yb),.22);s.line((x,ya),(x,yb),.22);s.arrow(x,ya,0,-1);s.arrow(x,yb,0,1);s.dtext(x-2,(ya+yb)/2,tx,True)
    s.vd(478,D(16),D(4),450,450,'12±0,1' if mutation!='wrong_mouth' else '13±0,1')
    s.vd(478,D(29),D(19),450,450,'10±0,1')
    s.vd(502,D(4),D(0),450,445,'4±0,1')
    s.vd(526,D(19),D(0),450,445,'19±0,1')
    rough_lead(s,detail((56,6)),(467,216),'3,2')
    rough_lead(s,detail((58,28)),(470,65),'3,2' if mutation!='wrong_ra' else '6,3')
    # The true end projection retains the keyway discontinuity.
    s.center((50,270),(300,270),anchors=[(175,270)]);s.center((175,145),(175,395),anchors=[(175,270)])
    for xx in (45,305):mark(s,xx,270,'А',1 if mutation=='reverse_cut' else -1)
    s.hd(55,295,404,270,270,'⌀120±0,2')
    # Bore diameter vertical endpoint witnesses; exact bore radius (not chamfer).
    s.vd(130,238,302,175,175,'⌀32H7',dev(.025 if mutation!='wrong_fit' else .031))
    # Keyway width and floor depth across actual projected edges.
    s.vd(232,260,280,213,213,'10±0,05' if mutation!='wrong_key' else '11±0,05')
    s.line((143,270),(143,323),.22);s.line((213,280),(213,323),.22);s.line((143,321),(213,321),.22);s.arrow(143,321,-1,0);s.arrow(213,321,1,0);s.dtext(193,319.4,'35±0,1')
    rough_lead(s,(213,268),(244,249),'3,2')
    # Bore Ra points to cylindrical wall in main section below the upper end.
    rough_lead(s,A((-16,18)),(95,165),'1,6')
    # Datum V assigns bore-derived axis via extension of bore size line.
    s.poly([(130,302),(128.3,305.1),(131.7,305.1)],fill=1);s.line((130,305.1),(130,310),.22);s.rect(126,310,134,317,.24);s.text(130,315.5,'В',3.5)
    # Rim runout relative to bore-derived axis; explicit addressed leader.
    x,y=318,165;s.rect(x,y,x+29,y+7,.24);s.line((x+7,y),(x+7,y+7));s.line((x+22,y),(x+22,y+7));s.line((x+1.6,y+5.4),(x+5.5,y+1.6),.25);s.arrow(x+5.5,y+1.6,.707,-.707);s.text(x+14.5,y+5.35,'0,1',3.3);s.text(x+25.5,y+5.35,'В',3.3)
    tip=A((60,1.8));bend=(313,139);s.line((318,168.5),bend,.22);s.line(bend,tip,.22);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n)
    s.rough(540,31,'6,3');s.text(568,26,'(',4.0);s.text(587,26,')',4.0);s.line((572,23),(575,28),.22);s.line((575,28),(581,17),.22)
    tt=[(268,'1. Профили обеих канавок симметричны'),(276,'    относительно средних плоскостей.'),(284,'2. Общие допуски по ГОСТ 30893.1-2002 - m.'),(292,'3. Заусенцы удалить.'),(300,'4. Смещение средней плоскости паза от оси'),(308,'    отверстия не более 0,05 мм.'),(316,'5. Канавки нестандартные; ремни и балансировка'),(324,'    требуют отдельного согласования.'),(332,'6. Обе торцевые и все поверхности канавок'),(340,'    и шпоночного паза: Ra 3,2.'),(348,'7. Учебное задание. Не для производства.')]
    for yy,txt in tt:s.text(409,yy,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=NAME,material=R['material'],scale='2:1',page_format='А2',revision='01',blank_organization=True,mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0093.step',ROOT/'SPURV-0093.pdf')
