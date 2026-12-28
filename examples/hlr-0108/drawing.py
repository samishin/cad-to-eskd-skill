"""One-sheet A2, true HLR and actual axial cut; symbolic internal thread only."""
from pathlib import Path
import math
from terminal_tick import draw_tick
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from dimension_deviation_layout import draw_dimension_text
NAME=R['name']
X=lambda x:145+2*x
Y=lambda z:112-2*z
Z=lambda z:240-2*z
front=lambda p:(X(p[0]),Y(p[1]))
section=lambda p:(X(p[0]),Z(p[1]))
end=lambda p:(72+2*p[0],112-2*p[1])
detail=lambda p:(438+5*(p[0]-61),224-5*(p[1]-8))
DIM_X=[156,194,224,251,280,301]
CIRC=(65,112)
def mass_contract(s):return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0108','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def simple(line):
    if len(line)<3:return line
    a,b=line[0],line[-1];dx,dy=b[0]-a[0],b[1]-a[1];l=math.hypot(dx,dy)
    if l>1e-8 and all(abs(dx*(p[1]-a[1])-dy*(p[0]-a[0]))/l<1e-6 for p in line):return [a,b]
    return line
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(simple(line),simple(line)[1:]):
            if math.dist(a,b)>1e-7:s.line(fn(a),fn(b),.6)
def hatching(s,loops,fn,box=None):
    if box:
        path=s.c.beginPath();path.rect(*s.p(box[0],box[3]),(box[2]-box[0])*U,(box[3]-box[1])*U)
        s.c.saveState();s.c.clipPath(path,stroke=0,fill=0)
    path=s.c.beginPath()
    for row in loops:
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState()
    if box:s.c.restoreState()
def cut_mark(s,y,mutation=None):
    x=72
    draw_tick(s,(x,y),(0,-1 if y<112 else 1),4,mutation,first=y==70)
    d=-1 if mutation!='reverse_cut' else 1
    s.line((x-d*10,y),(x,y),.22);s.arrow(x,y,d,0)
    s.text(x-d*14,y-3 if y<112 else y+10,'А',7)
def crop_seg(a,b,box=(61,8,75,15)):
    # Exact line clipping in model coordinates, not guessed detail profile.
    x0,z0,x1,z1=box;dx=b[0]-a[0];dy=b[1]-a[1];lo,hi=0.,1.
    for p,q in ((-dx,a[0]-x0),(dx,x1-a[0]),(-dy,a[1]-z0),(dy,z1-a[1])):
        if abs(p)<1e-10:
            if q<0:return None
            continue
        r=q/p
        if p<0:lo=max(lo,r)
        else:hi=min(hi,r)
    if hi-lo<1e-6:return None
    return ((a[0]+lo*dx,a[1]+lo*dy),(a[0]+hi*dx,a[1]+hi*dy))
def detail_lines(g):
    out=[]
    for row in g['section']:
        r=simple(row)
        for a,b in zip(r,r[1:]):
            v=crop_seg(a,b)
            if v:out.append(v)
    return out
def local_ra(s,target,b,end,t):
    s.leader(target,b,end,'')
    s.rough(end[0]-22,end[1],t)
def render(step,pdf,mutation=None):
    solid=cq.importers.importStep(str(step)).val();f,e,a=views(solid); loops=closed_loops(a['section'])
    s=S(pdf);s.c.setTitle(R['designation']+' — '+NAME);s.rect(20,5,589,415,.6)
    outline(s,f,front)
    # End view from thread mouth: omit ordinary bore-entry chamfer in thread representation.
    for row in e['sharp']+e['silhouette']:
        r=math.hypot(*row[0])
        if all(abs(math.hypot(*p)-r)<1e-5 for p in row):
            if abs(r-6.1)<1e-5 and mutation!='bevel_ring':continue
            s.circle(72,112,2*r,.6)
        else:
            for p,q in zip(row,row[1:]):s.line(end(p),end(q),.6)
    s.center((33,112),(111,112),anchors=[(72,112)])
    s.center((72,73),(72,151),anchors=[(72,112)])
    for y in (70,154):cut_mark(s,y,mutation)
    if mutation!='arc_missing':s.arc(72,112,12 if mutation!='arc_minor' else 10.2,38,360 if mutation=='arc_full' else 270,.22)
    # Axial section with hatch up to actual bore wall and actual flat bottom.
    if mutation!='no_hatch':hatching(s,loops,section)
    outline(s,a['full'],section)
    s.center((140,240),(318,240))
    s.text(229,190,'А–А' if mutation!='wrong_section_label' else 'Б–Б',4 if mutation=='small_heading' else 7)
    for z in (-6,6):
        s.line(section((0.1,z)),section((18 if mutation!='thread_short' else 17,z)),.22)
        if mutation!='thread_end_missing':s.line(section((18,z)),section((18,math.copysign(5.1,z))),.6)
    # Extents: five directly placed dimensions and the second groove width at detail B.
    s.hd(X(0),X(84),34,Y(16),Y(11),'84*')
    for lo,hi,rl,rh,t,y in [(0,16,16,17,'16±0,1',54),(16,38,17,14,'22±0,1',54),(38,41,14,13,'3±0,1',42),(41,65,13,13,'24±0,1',54),(70,84,12,11,'14±0,1',54)]:
        s.hd(X(lo),X(hi),y,Y(rl),Y(rh),t if mutation!='groove1_width_label' or lo!=38 else '4±0,1',short=lo==38)
    # Diameters physically bound to outer contour across its two actual generatrices.
    vals=[('⌀34±0,15',17),('⌀28',14),('⌀22±0,1',11),('⌀26',13),('⌀20±0,1',10),('⌀24±0,1',12)]
    # The centre line is interrupted only at actual dimension text addresses, not under contours.
    start=140
    for x in DIM_X:
        if x-7>start:s.center((start,112),(x-7,112))
        start=x+3
    if start<318:s.center((start,112),(318,112))
    for j,(x,(t,rad)) in enumerate(zip(DIM_X,vals)):
        if mutation=='swap_groove_labels' and j in (2,4):t=vals[6-j][0]
        s.line((x,Y(rad)),(x,Y(-rad)),.22)
        s.arrow(x,Y(rad),0,-1);s.arrow(x,Y(-rad),0,1)
        if j in (2,4):
            sy=160 if j==2 else 158;endx=x-33 if j==2 else x+37
            s.line((x,Y(-rad)),(x,sy),.22);s.line((x,sy),(endx,sy),.22)
            s.text((x+endx)/2,sy-1.6,t,3.5)
        elif j in (1,3):
            lower=-.02 if j==1 else -.03
            draw_dimension_text(s.c,x-1.6,s.h-112,t,0,lower if mutation!='wrong_seat_deviation' or j!=1 else -.04,font='Drawing',cap_ratio=CAP,rotation=90)
        else:s.dtext(x-1.8,112,t,True)
    # Outer chamfers: true cones at each end, own leaders.
    s.leader(front((.5,16.5)),(125,69),(90,69),'1±0,1×45°±1°',3.5)
    s.leader(front((83.5,11.5)),(329,76),(372,76),'1±0,1×45°±1°',3.5)
    # Local Ra on two primary bearing surfaces, away from diametric callouts.
    s.rough(*front((19,14)),'0,8' if mutation!='wrong_ra' else '1,6')
    s.rough(*front((43,13)),'1,6')
    # Both groove floors are explicitly scoped by TT; detail B has the local sign.
    # Thread bore dimensions are on the actual section, separate from nominal thread designation.
    s.hd(X(0),X(18),202,Z(6),Z(6),'18±0,1' if mutation!='thread_length_label' else '19±0,1')
    s.hd(X(0),X(23),178,Z(16),Z(5.1),'23±0,1' if mutation!='bore_depth_label' else '22±0,1')
    s.leader(section((8,6)),(107,211),(49,211),'M12×1,75-6H' if mutation!='wrong_pitch' else 'M12×1,5-6H')
    # Mouth chamfer visible on the actual axial section.
    s.leader(section((.5,-5.6)),(107,270),(54,270),'1±0,1×45°±1°',3.5)
    bx=X(20.5)
    s.line((bx,Z(5.1)),(bx,Z(-5.1)),.22);s.arrow(bx,Z(5.1),0,-1);s.arrow(bx,Z(-5.1),0,1)
    s.line((bx,Z(-5.1)),(bx,287),.22);s.line((bx,287),(243,287),.22)
    draw_dimension_text(s.c,220,s.h-285.5,'⌀10,2',.1,0,font='Drawing',cap_ratio=CAP)
    # Detail B: crop only actual section, one enlarged groove.
    s.c.setLineWidth(.23*U);s.c.ellipse(*s.p(X(62),Z(8)),*s.p(X(73),Z(14.5)))
    s.line(section((71,12)),(328,215),.22);s.line((328,215),(345,215),.22);s.text(336,213.5,'Б',7)
    s.text(473,151,'Б (5:1)',7)
    if mutation!='detail_no_hatch':hatching(s,loops,detail,(438,189,508,224))
    for p,q in detail_lines(a):
        if mutation=='detail_floor_shift' and abs(p[1]-10)<1e-5 and abs(q[1]-10)<1e-5:
            p=(p[0],9.5);q=(q[0],9.5)
        s.line(detail(p),detail(q),.6)
    # Thin local break boundary, not a closed solid contour.
    bpoints=[(438,199),(437,209),(439,217),(438,224),(451,223),(463,225),(475,223),(486,225),(499,223),(508,224),(507,215),(509,207),(508,204)]
    for p,q in zip(bpoints,bpoints[1:]):s.line(p,q,.22)
    s.hd(detail((65,13))[0],detail((70,12))[0],174,detail((65,13))[1],detail((70,12))[1],'5±0,1' if mutation!='detail_width' else '4±0,1')
    local_ra(s,detail((67.5,10)),(527,240),(562,240),'3,2')
    s.rough(534,16,'6,3');s.text(560,12,'(',4.5);s.text(580,12,')',4.5);s.line((565,9),(568,14),.22);s.line((568,14),(573,6),.22)
    notes=[
      '1. Неуказанные предельные отклонения: линейных ±0,2 мм, угловых ±1°.',
      '2. Резьба правая; 18 мм — длина полного профиля от торца.',
      '3. Глухое отверстие: дно плоское, глубина 23 мм от торца.',
      '4. Резьба изображена условно; ⌀10,2 — отверстие под резьбу в STEP.' if mutation!='false_thread_model' else '4. Резьба в STEP смоделирована полным профилем.',
      '5. Дно обеих проточек: Ra 3,2 мкм. * Размер для справок.',
      '6. Радиусы у дна проточек не более 0,15 мм; заусенцы удалить.',
      'Прочие острые кромки притупить не более 0,15 мм.',
      '7. Масса по условной модели резьбы.',
      'Учебное задание. Не для производства.'
    ]
    for j,t in enumerate(notes):s.text(28 if mutation=='tt_left' else 406,291+j*8,t,3.5,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=NAME,material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0108.step',ROOT/'SPURV-0108.pdf')
