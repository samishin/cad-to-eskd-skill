"""One-sheet A2, first-angle views, actual Z=0 full cut with unequal end slots."""
import math
from terminal_tick import draw_tick
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from dimension_deviation_layout import draw_dimension_text
NAME=R['name']
X=lambda x:242+2*x
Y=lambda y:113-2*y
Z=lambda y:252-2*y
F=lambda q:(X(q[0]),Y(q[1]))
A=lambda q:(X(q[0]),Z(q[1]))
E1=lambda q:(95+2*q[0],113-2*q[1])
E2=lambda q:(425+2*q[0],113-2*q[1])
def mass_contract(s):return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0114','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def simple(line):
    if len(line)<3:return line
    a,b=line[0],line[-1];dx,dy=b[0]-a[0],b[1]-a[1];l=math.hypot(dx,dy)
    if l>1e-8 and all(abs(dx*(p[1]-a[1])-dy*(p[0]-a[0]))/l<1e-6 for p in line):return [a,b]
    return line
def outline(s,g,fn,end=False,mutation=None):
    for line in g['sharp']+g['silhouette']:
        if end and len(line)>4 and all(abs(math.hypot(*p)-13.25)<1e-5 for p in line) and mutation!='bevel_ring':continue
        row=simple(line)
        for a,b in zip(row,row[1:]):
            if math.dist(a,b)>1e-7:s.line(fn(a),fn(b),.6)
def hatching(s,loops):
    path=s.c.beginPath()
    for row in loops:
        p=[A(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState()
def cut_mark(s,x,mutation=None):
    y=113;direction=1 if mutation!='reverse_cut' else -1
    draw_tick(s,(x,y),(-1 if x<425 else 1,0),4,mutation,first=x==365)
    s.line((x,y-direction*10),(x,y),.22);s.arrow(x,y,0,direction)
    s.text(x,y-direction*14,'А',7)
def rough_lead(s,tip,bend,value):
    dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy)
    s.line(tip,bend,.22);s.arrow(*tip,dx/m,dy/m);s.rough(*bend,value)
def render(step,pdf,mutation=None):
    solid=cq.importers.importStep(str(step)).val();f,r,l,a=views(solid)
    s=S(pdf);s.c.setTitle(R['designation']+' — '+NAME);s.rect(20,5,589,415,.6)
    outline(s,f,F);outline(s,r,E1,True,mutation);outline(s,l,E2,True,mutation)
    # Right and left views in first-angle projection, actual interrupted slot arcs.
    for cx in (95,425):
        if mutation!='missing_arc' or cx==95:
            s.arc(cx,113,26 if mutation!='arc_minor' else 24.5,225,360 if mutation=='full_arc' else 270,.22)
        s.center((cx-57,113),(cx+57,113),anchors=[(cx,113)])
        s.center((cx,64),(cx,162),anchors=[(cx,113)])
    # Keep horizontal centre line off the diameter text and arrow line.
    s.center((237,113),(263,113));s.center((273,113),(304,113))
    for x in (365,485):cut_mark(s,x,mutation)
    s.text(95,174,'Вид справа',3.5);s.text(425,174,'Вид слева',3.5)
    # Outer diameter witness from actual full-radius generatrices at mid-height.
    s.hd(X(0),X(28),40,Y(25.826343),Y(26),'28±0,1')
    s.line((270,Y(26)),(270,Y(-26)),.22)
    s.arrow(270,Y(26),0,-1);s.arrow(270,Y(-26),0,1)
    s.dtext(268.2,113,'⌀52±0,15' if mutation!='wrong_dia_label' else '⌀51±0,15',True)
    # Slot width: address each distinct slot on its actual end view.
    rad9=math.sqrt(26**2-4.5**2);rad6=math.sqrt(26**2-3**2)
    s.vd(33,104,122,95-2*rad9,95-2*rad9,'9±0,1' if mutation!='swap_width_labels' else '6±0,1')
    s.vd(348,107,119,425-2*rad6,425-2*rad6,'6±0,1' if mutation!='swap_width_labels' else '9±0,1')
    # Across flats on left end view: actual flat/circle intersection at z=±22.
    k=2*math.sqrt(26**2-22**2)
    s.vd(501,69,157,425+k,425+k,'44±0,1' if mutation!='wrong_flats_label' else '43±0,1')
    s.rough(108,69,'3,2' if mutation!='wrong_ra' else '6,3')
    # Real full axial section through both slots, z=0. Top and bottom loops are disjoint.
    if mutation!='no_hatch':hatching(s,closed_loops(a['section']))
    outline(s,a['full'],A)
    s.text(270,183,'А–А' if mutation!='wrong_section_label' else 'Б–Б',4 if mutation=='small_heading' else 7)
    s.center((237,252),(304,252))
    # Thin nominal major lines only where material remains: each slot truncates its side.
    s.line(A((5,13)),A((27.75 if mutation!='wrong_thread_extent' else 26.75,13)),.22)
    s.line(A((.25,-13)),A((21,-13)),.22)
    # Lead from actual nominal major line in material; through thread designation from author.
    label='M26×1,5-6H' if mutation!='wrong_pitch' else 'M26×2-6H'
    if mutation=='thread_old_leader':s.leader(A((12,13)),(191,211),(131,211),label)
    else:
        # ГОСТ 2.311-68 п.12, черт.22: размер наружного тонкого диаметра на торцовом виде.
        cx,cy=425,113;rr=24.5 if mutation=='thread_minor_target' else 26
        dx,dy=.5,-math.sqrt(3)/2
        a,b=(cx+rr*dx,cy+rr*dy),(cx-rr*dx,cy-rr*dy)
        q,e=(455,cy-30*math.sqrt(3)),(490,cy-30*math.sqrt(3))
        s.line(a,b,.22);s.arrow(*a,dx,dy)
        if mutation!='thread_missing_opposite_arrow':s.arrow(*b,-dx,-dy)
        s.line(a,q,.22);s.line(q,e,.22);s.text((q[0]+e[0])/2,q[1]-1.5,label,3.5)
    # Width and axial depths independently constrained; depths measured from their own torc faces.
    s.hd(X(0),X(5),190,Z(26),Z(26),'5±0,1' if mutation!='swap_depth_labels' else '7±0,1',short=True)
    s.hd(X(21),X(28),322,Z(-26),Z(-26),'7±0,1' if mutation!='swap_depth_labels' else '5±0,1')
    # Diameter of the modeled pilot before thread cutting: explicitly separated from thread designation.
    x=272
    s.line((x,Z(12.25)),(x,Z(-12.25)),.22);s.arrow(x,Z(12.25),0,-1);s.arrow(x,Z(-12.25),0,1)
    s.line((x,Z(-12.25)),(x,333),.22);s.line((x,333),(208,333),.22)
    draw_dimension_text(s.c,238,s.h-331.5,'⌀24,5',.1 if mutation!='wrong_pilot_deviation' else .2,0,font='Drawing',cap_ratio=CAP)
    # Two actual internal entry bevels, one labelled with quantity (other side same geometry).
    s.leader(A((27.5,12.75)),(326,217),(385,217),'2 фаски 1±0,1×45°±1°',3.5)
    # End faces and slot floors are addressed both by local graphics and exact technical requirements.
    rough_lead(s,A((0,-20)),(208,296),'1,6')
    rough_lead(s,A((5,20)),(215,192),'3,2')
    s.rough(534,16,'6,3');s.text(560,12,'(',4.5);s.text(580,12,')',4.5);s.line((565,9),(568,14),.22);s.line((568,14),(573,6),.22)
    notes=[
      '1. Неуказанные предельные отклонения: линейных ±0,2 мм, угловых ±1°.',
      '2. Пазы на противоположных торцах и с противоположных сторон.',
      'Оси пазов лежат в плоскости А–А, параллельной лыскам.',
      'Смещение середины каждого паза от А–А не более 0,10 мм.',
      'Смещение средней плоскости лысок от оси отверстия не более 0,05 мм.',
      '3. Оба паза открыты от наружной поверхности до отверстия.',
      '4. Резьба правая, сквозная. ⌀24,5 — отверстие под резьбу в STEP.',
      '5. Ra обеих лысок и дна каждого паза — 3,2 мкм; торцов — 1,6 мкм.',
      '6. Радиусы у дна пазов не более 0,15 мм. Заусенцы удалить.',
      'Прочие острые кромки притупить не более 0,15 мм.',
      '7. Масса по условной модели резьбы. Учебное задание.'
    ]
    if mutation=='false_thread_model':notes[6]='4. Резьба полностью смоделирована винтовым профилем.'
    for j,t in enumerate(notes):s.text(28 if mutation=='tt_left' else 406,267+j*8,t,3.5,False)
    s.text(406,355,'Не для производства.',3.5,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=NAME,material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0114.step',ROOT/'SPURV-0114.pdf')
