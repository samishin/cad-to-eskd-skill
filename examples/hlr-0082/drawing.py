"""One-sheet A2 true orthographic views, axial cut, symbolic external thread."""
import math
from terminal_tick import draw_tick
from geometry import ROOT,R,views,closed_loops
import cadquery as cq
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from dimension_deviation_layout import draw_dimension_text
NAME='Винт плечевой'
def front(p):return (140+2*p[0],112-2*p[1])
def right(p):return (70+2*p[0],112-2*p[1])
def left(p):return (380+2*p[0],112-2*p[1])
def A(p):return (140+2*p[0],253-2*p[1])
def end_chamfer(row):
    # GOST 2.311-68 cl.9: ordinary thread end chamfer excluded on end projection.
    return len(row)>20 and all(abs(math.hypot(*p)-10)<1e-5 for p in row)
def outline(s,g,fn,suppress=False,mutation=None):
    for line in g['sharp']+g['silhouette']:
        if suppress and end_chamfer(line) and mutation!='show_wrong_chamfer_circle':continue
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def hatching(s,g,fn):
    path=s.c.beginPath()
    for row in closed_loops(g['section']):
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState()
def mass_contract(s):return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0082','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def cut_mark(s,x,y,t,direction,mutation=None):
    # Plane y=0 seen edge-on in the left view. Arrow from -Y is leftward.
    draw_tick(s,(x,y),(0,-1 if y<112 else 1),4,mutation,first=y==68)
    s.line((x-direction*9,y),(x,y),.22);s.arrow(x,y,direction,0)
    s.text(x-direction*12,y-4 if y<112 else y+10,t,7)
def thread_lines(s,fn,mutation=None):
    # Nominal outer envelope is thick HLR, lower diameter is a drawing symbol.
    # Gap 2 mm on the paper and 3/4 inner circle on the thread end.
    for z in (-10,10):
        s.line(fn((52,z)),fn((83 if mutation=='thread_line_short' else 84,z)),.22)
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle(R['designation']+' — '+NAME)
    solid=cq.importers.importStep(str(step)).val();f,r,l,a=views(solid)
    s.rect(20,5,589,415,.6)
    outline(s,f,front);outline(s,r,right,suppress=True,mutation=mutation);outline(s,l,left)
    if mutation!='no_hatch':hatching(s,a,A)
    outline(s,a['full'],A)
    s.text(224,201,'А-А' if mutation!='cut_ref' else 'Б-Б',5 if mutation=='small_cut_label' else 7)
    X=lambda x:140+2*x;Y=lambda z:112-2*z
    s.center((X(0)-5,112),(X(84)+5,112))
    s.center((X(0)-5,253),(X(84)+5,253))
    for cx in (70,380):
        s.center((cx-38,112),(cx+38,112),anchors=[(cx,112)])
        s.center((cx,74),(cx,150),anchors=[(cx,112)])
    for yy in (68,156):cut_mark(s,380,yy,'А',1 if mutation=='reverse_cut_arrow' else -1,mutation)
    if mutation!='thread_arc_missing':s.arc(70,112,20,35,360 if mutation=='thread_arc_full' else 270,.22)
    thread_lines(s,front,mutation);thread_lines(s,A,mutation)
    if mutation!='thread_boundary_missing':s.line(A((52,-9.2)),A((52,9.2)),.6)
    # GOST 2.311 Fig.9a: thread length without runout measured from end face
    # to full-profile boundary. The end chamfer remains a separate requirement.
    s.hd(X(0),X(18),57,Y(16),Y(17),'18±0,1')
    s.hd(X(18),X(48),57,Y(17),Y(12.5),'30±0,1')
    s.hd(X(48),X(52),43,Y(12.5),Y(11),'4±0,1',short=True)
    s.hd(X(52),X(84),57,Y(11),Y(10),'32±0,1' if mutation!='wrong_thread_length' else '31±0,1')
    s.hd(X(0),X(84),186,Y(-16),Y(-10),'84*')
    # Actual cylindrical shoulder diameter, with lower deviation and datum axis
    # attached to extension of its diameter line. The nominal label avoids axis.
    x=207;s.line((x,Y(12.5)),(x,Y(-12.5)),.22);s.arrow(x,Y(12.5),0,-1);s.arrow(x,Y(-12.5),0,1)
    draw_dimension_text(s.c,x-1.6,s.h-100,'⌀25h6',0,-.013 if mutation!='wrong_fit' else -.016,font='Drawing',cap_ratio=CAP,fit=True,rotation=90)
    s.line((x,Y(-12.5)),(x,142),.22);s.poly([(x,142),(x-1.7,145.1),(x+1.7,145.1)],fill=1)
    s.line((x,145.1),(x,150),.22);s.rect(x-4,150,x+4,157,.24);s.text(x,155.5,'А',3.5)
    # Groove diameter witness across actual floor; separate shelf outside profile.
    gx=240;y1=Y(9.2);y2=Y(-9.2)
    s.line((gx,y1),(gx,y2),.22);s.arrow(gx,y1,0,-1);s.arrow(gx,y2,0,1)
    s.line((gx,y2),(gx,159),.22);s.line((gx,159),(274,159),.22);s.text(257,157.4,'⌀18,4±0,1',3.5)
    label='M22×2-6g' if mutation!='wrong_pitch_label' else 'M22×1,5-6g'
    if mutation=='thread_old_leader':s.leader((X(65),Y(-11)),(314,167),(352,167),label)
    else:
        # ГОСТ 2.311-68 п.12, черт.21: наружный диаметр стержня, полка продолжает размерную линию.
        x=290;yt,yb=Y(11),Y(-11)
        if mutation=='thread_minor_target':yt,yb=Y(10),Y(-10)
        s.line((x,yt),(x,yb),.22);s.arrow(x,yt,0,-1)
        if mutation!='thread_missing_opposite_arrow':s.arrow(x,yb,0,1)
        s.line((x,yb),(x,167),.22);s.line((x,167),(245,167),.22)
        s.text(267.5,165.5,label,3.5)
    # Both external bevels separately addressed, actual true cone profiles.
    s.leader(front((.5,16.5)),(120,72),(86,72),'1±0,1×45°±1°')
    s.leader(A((83.5,10.5)),(330,214),(365,214),'1±0,1×45°±1°')
    # Head diameter and actual opposite wrench flats, both in left end view.
    s.vd(450,78,146,380,380,'⌀34±0,15')
    s.vd(429,100,124,380+2*6/math.sqrt(3),380+2*6/math.sqrt(3),'12±0,1' if mutation!='wrong_AF' else '13,9±0,1')
    # Roughness on shoulder surface; underhead seat (addressed through actual cut).
    s.rough(*front((25,12.5)),'3,2' if mutation=='wrong_ra' else '1,6')
    # Axial cut through opposing hex flats, actual blind bottom and six planar mouth chamfers.
    s.hd(140,160,209,239,241,'10±0,1' if mutation!='wrong_depth' else '11±0,1')
    s.leader(A((.5,6.5)),(109,222),(62,222),'6 фасок 1±0,1×45°±1°',3.5)
    s.leader(A((18,-15)),(155,303),(130,303),'',arrow=True);s.rough(130,303,'3,2')
    s.frame(189,304,'0,05',A((18,-15)),(181,296),kind='perp')
    # General roughness and conventional note: no implied thread root measurement.
    s.rough(535,16,'6,3');s.text(561,12,'(',4.5);s.text(580,12,')',4.5);s.line((566,9),(569,14),.22);s.line((569,14),(574,6),.22)
    for yy,txt in [(294,'1. Неуказанные предельные отклонения: линейных ±0,2 мм, угловых ±1°.'),(302,'2. Резьба правая, шаг 2 мм; изображение условное.'),(310,'32 — длина резьбы без сбега от торца до границы полного профиля.'),(318,'3. Размер 12 — между противолежащими гранями гнезда; дно плоское.'),(326,'4. * Размер для справок.'),(334,'5. Заусенцы удалить. Масса по условной модели резьбы.'),(342,'6. Учебное задание. Не для производства.')]:
        s.text(27 if mutation=='tt_wrong_place' else 406,yy,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=NAME,material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0082.step',ROOT/'SPURV-0082.pdf')
