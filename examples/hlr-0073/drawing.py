"""One-sheet A2 for a fixture screw, actual HLR and explicit symbolic thread."""
from geometry import ROOT,R,views
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from roughness_symbol import general_finish
from drawing_numbers import deviation_display
import cadquery as cq
import math
def front(q):return (152+5*q[0],172-5*q[1])
def right(q):return (87+5*q[0],172-5*q[1])
def left(q):return (515+5*q[0],172-5*q[1])
def is_end_chamfer(row):
    # GOST 2.311-68 cl.3: ordinary thread end chamfer not depicted on end view.
    return len(row)>20 and all(abs(math.hypot(*p)-7)<1e-5 for p in row)
def outline(s,g,fn,suppress_end=False,mutation=None):
    for line in g['sharp']+g['silhouette']:
        if suppress_end and is_end_chamfer(line) and mutation!='show_wrong_chamfer_circle':continue
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0073','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0073 - Болт специальный')
    solid=cq.importers.importStep(str(step)).val();f,r,l=views(solid)
    s.rect(20,5,589,415,.6)
    outline(s,f,front);outline(s,r,right,suppress_end=True,mutation=mutation);outline(s,l,left)
    # First-angle arrangement: right view (thread end) left; left view (head) right.
    X=lambda x:152+5*x;Y=lambda z:172-5*z
    s.center((X(0)-5,172),(X(56)+5,172))
    for cx in (87,515):
        s.center((cx-65,172),(cx+65,172),anchors=[(cx,172)])
        s.center((cx,97),(cx,247),anchors=[(cx,172)])
    # External thread: major contour from BRep, minor diameter only symbolic.
    # Continuous thin major-axis graphics begin at the full-thread boundary,
    # including the ordinary chamfer. Do not equate this drawing radius to a limit size.
    gap=5.5 if mutation=='thread_gap_bad' else 1.2
    rminor=8-gap/5
    if mutation!='thread_arc_missing':s.arc(87,172,40-gap,35,360 if mutation=='thread_arc_full' else 270,.22)
    # Intersect the actual sloping chamfer, not the void beyond its edge.
    xend=min(56,63-rminor)
    for z in (-rminor,rminor):
        s.line((X(31),Y(z)),(X(55 if mutation=='thread_line_short' else xend),Y(z)),.22)
    # Full depth thread boundary at x=31 is also a real radial step; exact thick line extracted from HLR.
    # Controlled lengths. Under-head length is derived, hence starred.
    s.hd(X(0),X(10),80,Y(12.7017059),Y(13.85640646),'10±0,1')
    s.hd(X(10),X(28),80,Y(13.85640646),Y(9),'18±0,1')
    s.hd(X(31),X(55) if mutation=='thread_length_from_chamfer' else X(56),80,Y(8),Y(8) if mutation=='thread_length_from_chamfer' else Y(7),'24±0,1' if mutation=='thread_length_from_chamfer' else '25±0,2')
    s.hd(X(10),X(56),269,Y(-13.85640646),Y(-7),'46*')
    # Across flats measured in the end view, not over hex corners.
    s.hd(455,575,85,172-5*6.92820323,172-5*6.92820323,'24±0,1' if mutation!='wrong_AF' else '27,7±0,1')
    # Shaft seat diameter with explicit lower deviation; upper zero omitted.
    # Keep text off the axis: locate label in the upper half of the vertical line.
    s.line((237,Y(9)),(237,Y(-9)),.22);s.arrow(237,Y(9),0,-1);s.arrow(237,Y(-9),0,1)
    dev=deviation_display(0,-.02 if mutation=='wrong_fit' else -.011,with_fit=True)
    s.dtext(235.2,147,'⌀18h6',vert=True,dev=(dev['upper'],dev['lower']))
    # Axial datum A attaches to continuation of shaft diameter line.
    s.line((237,Y(-9)),(237,221),.22)
    s.poly([(237,221),(235.3,224.1),(238.7,224.1)],fill=1)
    s.line((237,224.1),(237,229),.22);s.rect(233,229,241,236,.24);s.text(237,234.5,'А',3.5)
    # Groove diameter. Put diameter label above centre to avoid centreline collision.
    xx=X(29.5);s.line((xx,Y(7)),(xx,Y(-7)),.22);s.arrow(xx,Y(7),0,-1);s.arrow(xx,Y(-7),0,1)
    s.dtext(xx-1.8,192,'⌀14±0,1',vert=True)
    label='M16×1,5-6g' if mutation!='wrong_pitch_label' else 'M16×2-6g'
    if mutation=='wrong_thread_leader':s.leader((X(44),Y(8)),(391,111),(429,111),label)
    else:
        xx=372;s.line((xx,Y(8)),(xx,Y(-8)),.22);s.arrow(xx,Y(8),0,-1)
        if mutation!='thread_second_arrow_missing':s.arrow(xx,Y(-8),0,1)
        s.dtext(xx-1.8,150,label,vert=True)
    # Uppermost silhouette line on the projected chamfer is not the true bevel angle.
    # 1×45 specifies the true bevel in the plane normal to each flat.
    for a,b,y,ya,yb,lo,hi,tx,label in [(152,157,253,Y(-12.7017059),Y(-13.85640646),145,197,178,'6 фасок 1±0,1×45°'),(427,432,240,Y(-8),Y(-7),401,447,412,'1±0,1×45°')]:
        s.line((a,ya),(a,y+2),.22);s.line((b,yb),(b,y+2),.22)
        s.line((lo,y),(hi,y),.22);s.arrow(a,y,1,0);s.arrow(b,y,-1,0);s.dtext(tx,y-1.6,label)
    s.rough(252,Y(9),'3,2' if mutation=='wrong_ra' else '1,6')
    s.leader((202,112),(217,104),(241,104),'',arrow=True)
    s.rough(217,104,'3,2')
    s.frame(248,242,'0,05',(202,230),(218,244),kind='perp')
    # Actual cutout of the side view, enlarged (no section, no artificial outline).
    # I marks the top groove transition only; diameter remains in the side view.
    s.circle(299.5,135,13,.22);s.leader((308.7,125.8),(324,110),(341,110),'Б',7,False)
    s.text(297,282,'Б (10:1)',7)
    dt=lambda p:(297+10*(p[0]-29.5),334-10*(p[1]-7))
    s.c.saveState();cp=s.c.beginPath();cp.rect(*s.p(252,345),90*U,42*U);s.c.clipPath(cp,stroke=0,fill=0)
    if mutation!='missing_detail':outline(s,f,dt)
    # Symbolic line is not material but belongs in this enlarged thread projection.
    if mutation!='missing_detail':s.line(dt((31,7.88)),dt((34,7.88)),.22)
    s.c.restoreState()
    s.hd(282,312,296,314,324,'3±0,1',short=False)
    general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra 3,2' if mutation=='general_wrong_value' else 'Ra 6,3',brackets=(565,586,17),
                   main_scale=1 if mutation=='general_unscaled' else 1.5,bracket_scale=1.5 if mutation=='bracket_oversized' else 1.)
    # Technical requirements directly above the title block, no redundant heading.
    for y,t in [(295,'1. Неуказанные предельные отклонения:'),
                (302,'    линейных ±0,2 мм, углов ±1°.'),
                (309,'2. Резьба правая, изображение условное.'),
                (316,'    Длина резьбы от торца до границы.'),
                (323,'3. * Размер для справок.'),
                (330,'4. Заусенцы удалить.'),
                (337,'5. Масса по условной модели резьбы.'),
                (344,'6. Учебное задание. Не для производства.')]:
        s.text(405,y,t,3.5,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Болт специальный',material=R['material'],scale='5:1',page_format='А2',revision=R['revision'],mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0073.step',ROOT/'SPURV-0073.pdf')
