"""A2 educational annular sleeve with actual cut and two true enlarged details."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from drawing_numbers import deviation_display
NAME='Втулка лабиринтная';SC=2.5
def A(p):return (155+SC*p[0],155-SC*p[1])
def top(p):return (155+SC*p[0],280-SC*p[1])
def B(p):return (430+5*(p[0]-40),100-5*(p[1]-10))
def G(p):return (435+5*(p[0]-22),236-5*(p[1]-21))
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def section(s,g,fn,wrong=False):
    loops=closed_loops(g['section']);path=s.c.beginPath()
    for row in loops:
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    if wrong:path.rect(*s.p(146,145),20*U,15*U)
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState();outline(s,g['full'],fn)
def mark(s,x,y,t,direction):
    s.line((x-2.5,y),(x+2.5,y),.65);q=(x,y-direction*9);s.line(q,(x,y),.22);s.arrow(x,y,0,direction);s.text(x-4,y-direction*13,t,7)
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0096','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def rough_lead(s,tip,bend,ra):
    s.line(bend,tip,.22);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);s.rough(*bend,ra)
def dev(hi):a=deviation_display(hi,0,with_fit=True);return a['upper'],a['lower']
def draw_detail(s,a,fn,c,r):
    s.c.saveState();path=s.c.beginPath();path.circle(*s.p(*c),r*U);s.c.clipPath(path,stroke=0,fill=0);section(s,a,fn);s.c.restoreState()
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0096 - '+NAME)
    solid=cq.importers.importStep(str(step)).val();f,t,a=views(solid)
    s.rect(20,5,589,415,.6);section(s,a,A,wrong=mutation=='wrong_hatch');outline(s,t,top)
    s.text(155,24,'А-А',4 if mutation=='small_label' else 7)
    s.center((155,43),(155,162))
    X=lambda x:155+SC*x;Z=lambda z:155-SC*z
    s.vd(29,Z(42),Z(0),X(-34),X(-39),'42±0,1')
    s.vd(43,Z(22),Z(0),X(-40),X(-39),'22±0,1')
    s.hd(X(-35),X(35),36,Z(40),Z(40),'⌀70±0,1')
    s.vd(274,Z(42),Z(30),X(24.5),X(24),'12±0,1')
    # Every root diameter spans its actual two cylindrical walls in the axial cut.
    for r,z,v,tx in [(36,8.5,'⌀72±0,1' if mutation!='wrong_root1' else '⌀73±0,1',175),(35,17,'⌀70±0,1',174),(25,13.3,'⌀50±0,1',175),(26,23.5,'⌀52±0,1',175),(24,35,'⌀48±0,1',135)]:
        y=Z(z);x0,x1=X(-r),X(r)
        if mutation=='root_off_surface' and r==36:x1+=2
        s.line((x0,y),(x1,y),.22);s.arrow(x0,y,-1,0);s.arrow(x1,y,1,0);s.dtext(tx,y-1.6,v)
    # Face Ra and external/inner chamfers.
    rough_lead(s,A((30,0)),(264,174),'3,2')
    s.leader(A((-39.5,.5)),(82,174),(28,174),'2 фаски 1±0,1×45°',3.5)
    s.leader(A((-22.25,.25)),(134,165),(217,165),'2 фаски 0,5±0,1×45°',3.5)
    # True source circles select separate external and internal regions.
    cx,cy=A((39,10));s.circle(cx,cy,28,.22);s.line((cx+24,cy-14),(300,93),.22);s.line((300,93),(316,93),.22);s.text(308,90.5,'Б',7)
    cx,cy=A((-23,21));s.circle(cx,cy,28.5,.22);s.line((cx-22,cy-18),(53,74),.22);s.line((53,74),(68,74),.22);s.text(60.5,71.5,'Г',7)
    # Outer detail B: actual enlarged cut with toroidal fillet.
    s.text(430,29,'Б (5:1)',7);draw_detail(s,a,B,(425,100),56)
    D=lambda z:B((40,z))[1]
    s.vd(457,D(10),D(6),430,430,'4±0,1' if mutation!='wrong_width' else '5±0,1')
    s.vd(457,D(18),D(14),430,430,'4±0,1')
    s.vd(483,D(6),D(0),430,425,'6±0,1')
    s.vd(510,D(14),D(0),430,425,'14±0,1')
    x=37-1/math.sqrt(2);z=7-1/math.sqrt(2);tip=B((x,z));bend=(455,120)
    # Actual circular arc radius; radial leader through centre.
    bend=(tip[0]+14/math.sqrt(2),tip[1]-14/math.sqrt(2))
    if mutation=='radius_off':tip=B((36,7.5))
    s.leader(tip,bend,(452,bend[1]),'R1±0,1' if mutation!='wrong_radius' else 'R2±0,1',3.5)
    rough_lead(s,B((35,16)),(460,50),'3,2')
    # Internal detail shown on LEFT mirrored wall to match the source (x negative).
    # Main left wall points transform to right-side material after projection reversal? 
    # Use same orientation, x=-22 is left wall; material is to its left.
    def gfn(p):return (435+5*(p[0]+22),236-5*(p[1]-21))
    s.text(435,168,'Г (5:1)',7);draw_detail(s,a,gfn,(430,236),57)
    J=lambda z:gfn((-22,z))[1]
    s.vd(460,J(26),J(22),435,435,'4±0,1')
    s.vd(460,J(16),J(12),435,435,'4±0,1')
    # Distance from upper internal shoulder z30 to lower wall of each internal groove.
    s.vd(486,J(30),J(22),435,435,'8±0,1')
    s.vd(512,J(30),J(12),435,435,'18±0,1')
    rough_lead(s,gfn((-25,14)),(453,292),'3,2' if mutation!='wrong_ra' else '6,3')
    # Torus fillet Ra addressed by groove-wide TT.
    s.center((50,280),(260,280),anchors=[(155,280)]);s.center((155,175),(155,385),anchors=[(155,280)])
    for xx in (45,265):mark(s,xx,280,'А',1 if mutation=='reverse_cut' else -1)
    s.hd(55,255,398,280,280,'⌀80±0,1')
    s.vd(118,225,335,155,155,'⌀44H7',dev(.025 if mutation!='wrong_fit' else .031))
    # Datum symbol at lower extension of bore diameter; coordinate bore basis.
    s.poly([(118,335),(116.3,338.1),(119.7,338.1)],fill=1);s.line((118,338.1),(118,343),.22);s.rect(114,343,122,350,.24);s.text(118,348.5,'В',3.5)
    rough_lead(s,top((22/math.sqrt(2),-22/math.sqrt(2))),(172,301),'1,6')
    # Upper cylindrical step runout relative to bore axis.
    x,y=304,155;s.rect(x,y,x+29,y+7,.24);s.line((x+7,y),(x+7,y+7));s.line((x+22,y),(x+22,y+7));s.line((x+1.6,y+5.4),(x+5.5,y+1.6),.25);s.arrow(x+5.5,y+1.6,.707,-.707);s.text(x+14.5,y+5.35,'0,1',3.3);s.text(x+25.5,y+5.35,'В',3.3)
    tip=A((35,27));bend=(294,117);s.line((304,158.5),bend,.22);s.line(bend,tip,.22);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n)
    s.rough(540,31,'6,3');s.text(568,26,'(',4.0);s.text(587,26,')',4.0);s.line((572,23),(575,28),.22);s.line((575,28),(581,17),.22)
    tt=[(310,'1. Общие допуски по ГОСТ 30893.1-2002 - m.'),(318,'2. Заусенцы удалить.'),(326,'3. Все торцевые и поверхности канавок: Ra 3,2.'),(334,'4. Условная геометрия; герметичность'),(342,'    и зазоры сопряжения не подтверждены.'),(350,'5. Учебное задание. Не для производства.')]
    for yy,txt in tt:s.text(409,yy,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=NAME,material=R['material'],scale='2,5:1',page_format='А2',revision='01',blank_organization=True,mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0096.step',ROOT/'SPURV-0096.pdf')
