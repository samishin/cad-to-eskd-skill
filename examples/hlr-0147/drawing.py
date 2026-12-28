"""One A2, actual two-direction sections and top/bottom HLR."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from roughness_symbol import general_finish
from form1_mass import check_mass
def F(p):return(155+4*p[0],105-4*p[1])
def A(p):return(155+2*p[0],260-2*p[1])
def B(p):return(450+5*p[0],120-5*p[1])
def T(p):return(450+2*p[0],265-2*p[1])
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
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0147','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume(1e-10):.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def ax(s,x,y,t,direction):
    s.line((x-2.5,y),(x+2.5,y),.65);s.line((x,y-direction*9),(x,y),.22);s.arrow(x,y,0,direction);s.text(x-4,y-direction*11,t,7)
def hax(s,x,y,t,direction):
    s.line((x,y-2.5),(x,y+2.5),.65);s.line((x-direction*9,y),(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*14,y-2,t,7)
def bottom(s,g):
    # ГОСТ 2.311-68 §9, fig.16: non-functional entry chamfer is not drawn
    # on the view perpendicular to the threaded axis.
    for line in g['sharp']+g['silhouette']:
        if len(line)>2 and max(abs(math.hypot(*p)-9.25) for p in line)<1e-5:continue
        for a,b in zip(line,line[1:]):s.line(T(a),T(b),.6)
def angular(s,c,r,angle,wrong=False,wrong_direction=False):
    a=math.radians(angle);s.arc(*c,r,0,angle,.22)
    P=(c[0]+r,c[1]);Q=(c[0]+r*math.cos(a),c[1]-r*math.sin(a))
    s.arrow(*P,0,1);s.arrow(*Q,-math.sin(a),-math.cos(a))
    # dimension text rotated to the tangent of arc, kept readable.
    mid=a/2; x=c[0]+(r+3)*math.cos(mid);y=c[1]-(r+3)*math.sin(mid)
    s.c.saveState();s.c.translate(*s.p(x,y));s.c.rotate(60 if wrong_direction else -60);s.c.setFont('Drawing',3.5*U/CAP);s.c.drawCentredString(0,0,'61°±0,5°' if wrong else '60°±0,5°');s.c.restoreState()
def render(step,pdf,mutation=None):
    solid=cq.importers.importStep(str(step)).val();f,a,b,t=views(solid);s=S(pdf);s.c.setTitle('СПУРВ.0147 - Гайка корончатая')
    w=lambda key,default,alt:alt if key==mutation else default
    s.rect(20,5,589,415,.6)
    outline(s,f,F);outline(s,a['full'],A);cut(s,a,A,mutation=='hatch_A');cut(s,b,B,mutation=='hatch_B');(outline(s,t,T) if mutation=='thread_chamfer_drawn' else bottom(s,t))
    # True top view: hex and entire crown. Phase of +X slot relative to nut flats.
    s.hd(95,215,22,70,70,w('hex_s','30±0,1','31±0,1'))
    s.center((87,105),(224,105),anchors=[(155,105)])
    s.center((155,28),(155,178),anchors=[(155,105)])
    for x in (88,222):ax(s,x,105,'А',-1 if mutation!='cut_direction' else 1)
    # Crown diameter in top view; line points to a true cylindrical segment away from slots.
    r=12.5;th=math.radians(30)
    s.leader(F((r*math.cos(th),r*math.sin(th))),(231,60),(264,60),w('crown_d','⌀25±0,1','⌀26±0,1'))
    # Axial section A-A 2:1, through diametrically opposed slots.
    s.text(155,190,'А-А (2:1)',4 if mutation=='small_label' else 7)
    s.center((155,205),(155,268),anchors=[(155,232),(155,260)])
    s.vd(106,212,260,180,125,w('height','24±0,1','25±0,1'))
    s.vd(117,234,260,125,125,w('hex_h','13±0,05','14±0,05'))
    if mutation=='old_short_depth_overlap':s.vd(202,212,224,180,180,w('slot_depth','6±0,05','7±0,05'))
    else:
        s.line((180,212),(204,212),.22);s.line((180,224),(204,224),.22);s.line((202,207),(202,230),.22);s.arrow(202,212,0,1);s.arrow(202,224,0,-1);s.line((202,230),(232,230),.22);s.text(217,228.5,w('slot_depth','6±0,05','7±0,05'),3.5)
    s.vd(215,232,260,174.5,185,w('step_z','14±0,05','15±0,05'))
    s.hd(135.5,174.5,201,232,232,w('clearance','⌀19,5±0,05','⌀20,5±0,05'))
    # Full-profile boundary z13, internal thread: thin outside; thick at minor.
    # From chamfer interface z0.25 to full-thread boundary z13.
    end=234 if mutation!='thread_length' else 236
    for side in (-1,1):
        xm=155+side*18;xi=155+side*16.5
        s.line((xm,259.5),(xm,end),.22 if mutation!='thread_thick' else .6)
    s.line((137,end),(173,end),.6)
    s.vd(233,234,260,173,173,w('thread_size','13','14'))
    s.hd(137,173,285,249,249,w('thread','M18×1,5','M18×2'))
    s.leader(A((-8.75,.5)),(114,271),(85,271),w('chamfer','1×45°','2×45°'))
    s.line((180,260),(191,273),.22);s.rough(191,273,'1,6')
    # B-B cutting plane z21: six separate crown material islands; true full cut per §7.10.
    if mutation!='b_section_only':outline(s,b['full'],B)
    for x in (118,192):ax(s,x,218,'Б',1)
    s.text(450,31,'Б-Б (5:1)',7)
    for j in range(3):
        ang=math.radians(60*j);left=80 if j==0 else 92;right=99 if j in (0,1) else 92;s.center((450-left*math.cos(ang),120+left*math.sin(ang)),(450+right*math.cos(ang),120-right*math.sin(ang)),anchors=[(450,120)])
    # Width measured across actual two faces of one slot.
    s.vd(367,110,130,388.31,388.31,w('slot_width','4±0,05','5±0,05'))
    # Angle between actual radial slot axes; outward arc clear of contour.
    angular(s,(450,120),94,60,mutation=='angle',mutation=='angle_direction')
    # Opposite end view, represented as ГОСТ 2.311-68 thread, no entry chamfer.
    s.line((125,292),(125,278),.22);s.arrow(125,278,0,-1);s.text(115,291,'В',7)
    s.text(450,218,'В (2:1)',7)
    s.center((413,265),(487,265),anchors=[(450,265)])
    s.center((450,224),(450,306),anchors=[(450,265)])
    s.arc(450,265,18,40,360 if mutation=='thread_circle' else 270,.22)
    general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra 6,3',brackets=(565,586,17),main_scale=1.0 if mutation=='rough_main_1x' else 1.5,bracket_scale=1.5 if mutation=='rough_bracket_1_5x' else 1.0)
    for y,tt in [(327,'1. Шесть пазов через 60°; ось одного паза'),
                 (333,'    перпендикулярна грани шестигранника.'),
                 (339,'2. Полный профиль резьбы после фаски до 13 мм'),
                 (345,'    от торца. Поле допуска и сбег не назначены.'),
                 (351,'3. Кромки притупить до 0,2 мм. Учебное задание.'),
                 (357,'    Не для производства. Назначение не подтверждено.')]:
        s.text(404,y,tt,3.0,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Гайка корончатая',material=R['material'],scale='4:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0147.step',ROOT/'SPURV-0147.pdf')
