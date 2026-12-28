"""One A2. Authentic front HLR and two actual cuts."""
import math,hashlib
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
def F(p):return(65+10*p[1],105-10*p[0])
def A(p):return(65+10*p[1],275-10*p[0])
def T(p):return(460+10*p[0],105-10*p[1])
def D(p):return(460+20*(p[1]-18),260-20*(p[0]+4.5))
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def cut(s,g,fn,wrong=False):
    loops=closed_loops(g['section']);path=s.c.beginPath()
    for i,row in enumerate(loops):
        if wrong and i==1:continue
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState()
    for row in loops:
        for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
def mass_contract(s,volume_mm3=None):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0131','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{(s.Volume(1e-10) if volume_mm3 is None else volume_mm3):.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def cut_mark(s,x,y,t,direction):
    s.line((x,y-2.5),(x,y+2.5),.65);s.line((x-direction*9,y),(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*14,y-2,t,7)
def ax_mark(s,x,y,t,direction):
    s.line((x-2.5,y),(x+2.5,y),.65);s.line((x,y-direction*9),(x,y),.22);s.arrow(x,y,0,direction);s.text(x-4,y-direction*11,t,7)
def detail(s,g,fn,center,radius):
    cx,cy=center
    loops=closed_loops(g['section']);path=s.c.beginPath()
    for row in loops:
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    s.c.saveState();cp=s.c.beginPath();cp.circle(*s.p(*fn(center)),radius*20*U);s.c.clipPath(cp,stroke=0,fill=0)
    s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState()
    for row in loops:
        for a,b in zip(row,row[1:]):
            px,py=a[0]-cx,a[1]-cy;dx,dy=b[0]-a[0],b[1]-a[1];C=px*px+py*py-radius*radius;Q=dx*dx+dy*dy
            if Q<1e-20:continue
            L=2*(px*dx+py*dy);disc=L*L-4*Q*C
            if disc<0:continue
            sq=math.sqrt(max(0,disc));lo=max(0,(-L-sq)/(2*Q));hi=min(1,(-L+sq)/(2*Q))
            if hi-lo>1e-9:s.line(fn((a[0]+lo*dx,a[1]+lo*dy)),fn((a[0]+hi*dx,a[1]+hi*dy)),.6)
_CACHE={}
def data(step):
    h=hashlib.sha256(step.read_bytes()).hexdigest()
    if h not in _CACHE:
        solid=cq.importers.importStep(str(step)).val();_CACHE[h]=(solid,views(solid),mass_contract(solid))
    return _CACHE[h]
def render(step,pdf,mutation=None):
    solid,(f,t,a),mass=data(step);s=S(pdf);s.c.setTitle('СПУРВ.0131 - Заклёпка полупустотелая')
    wrong=lambda key,default,alt:alt if key==mutation else default
    s.rect(20,5,589,415,.6);outline(s,f,F);outline(s,t,T);outline(s,a['full'],A);cut(s,a,A)
    s.hd(65,295,24,75,105,wrong('overall','23*','24*'))
    s.hd(65,185,37,75,70,wrong('stem_length','12±0,1','13±0,1'))
    s.hd(185,245,37,60,38.856,wrong('neck_length','6±0,1','7±0,1'))
    s.vd(48,70,140,70,70,wrong('stem_dia','⌀7±0,05','⌀8±0,05'))
    s.vd(215,60,150,215,215,'⌀9',dev=('+0,04' if mutation!='neck_tol' else '+0,06',''))
    s.hd(245,260,184,171.144,171.144,wrong('rim_height','1,5±0,05','2,5±0,05'),short=True)
    s.hd(260,295,197,171.144,105,wrong('cap_height','3,5±0,05','4,5±0,05'))
    s.center((59,105),(304,105))
    s.leader(F((3.25,.25)),(88,54),(124,54),'0,5±0,05×45°')
    s.leader(F((3.9-.4/math.sqrt(2),11.6+.4/math.sqrt(2))),(164,55),(133,55),wrong('shoulder_radius','R0,4±0,05','R0,6±0,05'))
    s.leader(F((4,15+8*math.sqrt(3)/2)),(320,44.378),(374,44.378),wrong('head_radius','Сфера R8±0,1','Сфера R9±0,1'))
    # Genuine end view (left), view indicated by arrow; A-A observer -Y.
    s.text(460,26,'В',7);s.line((53,98),(62,98),.22);s.arrow(62,98,1,0);s.text(57,92,'В',7)
    s.center((384,105),(536,105),anchors=[(460,105)]);s.center((460,29),(460,181),anchors=[(460,105)])
    ax_mark(s,380,105,'А',1);ax_mark(s,540,105,'А',1 if mutation!='wrong_section_direction' else -1)
    s.hd(460-10*math.sqrt(43.75),460+10*math.sqrt(43.75),188,105,105,'⌀13,23*')
    s.text(42,219,'А-А',4 if mutation=='small_label' else 7)
    s.center((58,275),(304,275))
    s.hd(65,150,215,240,254,wrong('hole_depth','8,5±0,1','9,5±0,1'))
    s.vd(105,254,296,105,105,'⌀4,2',dev=('+0,05' if mutation!='hole_tol' else '+0,07',''))
    s.leader(A((2.3,.2)),(90,229),(129,229),'0,4±0,05×45°')
    # Radius is reference, determined by half the bore diameter, and actual spherical bottom.
    s.leader(A((-2.1/math.sqrt(2),8.5+2.1/math.sqrt(2))),(207,332),(165,332),wrong('bottom_radius','Сфера R2,1*','Сфера R2,5*'))
    s.rough(121,296,'3,2')
    s.rough(213,230,'1,6')
    # Actual enlarged underhead transition (not a decorative arc).
    s.circle(245,320,18,.22);s.line((257,333.416),(272,347),.22);s.line((272,347),(294,347),.22);s.text(283,345,'Б',7)
    s.text(460,210,'Б (20:1)',7);detail(s,a,D,(-4.5,18),2.2)
    s.leader(D((-5.3+.8/math.sqrt(2),17.2+.8/math.sqrt(2))),(420,300),(382,300),wrong('underhead_radius','R0,8±0,05','R1,0±0,05'))
    s.rough(540,20,'6,3');s.text(567,16,'(',4);s.text(586,16,')',4);s.line((572,13),(575,18),.22);s.line((575,18),(581,7),.22)
    notes=[(311,'* Размеры для справок.'),
           (318,'1. Геометрия до расклёпывания. Головка - сферический'),
           (325,'    сегмент; диаметр цилиндрического пояска справочный.'),
           (332,'2. Дно глухого отверстия полусферическое, касательное'),
           (339,'    к его цилиндрической стенке. Ra 3,2 - стенка отверстия.'),
           (346,'3. Состояние поставки и пригодность не подтверждены.'),
           (353,'4. Учебное задание. Не для производства.')]
    for y,tt in notes:s.text(404,y,tt,3.0,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Заклёпка полупустотелая',material=R['material'],scale='10:1',page_format='А2',revision='01',mass_display=check_mass(mass,designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0131.step',ROOT/'SPURV-0131.pdf')
