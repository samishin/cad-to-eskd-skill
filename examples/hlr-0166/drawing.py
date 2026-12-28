"""One A2 civil spindle: genuine HLR and two sectioned projections."""
import math,cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from drawing_numbers import deviation_display
def dev(hi,lo=0,fit=False):
    a=deviation_display(hi,lo,with_fit=fit);return a['upper'],a['lower']
def front(p):return (180+2*p[0],100-2*p[1])
def Right(p):return (90+2*p[0],100-2*p[1])
def Left(p):return (400+2*p[0],90-2*p[1])
def A(p):return (382+2*p[0],235-2*p[1])
def B(p):return (250+2*p[0],235-2*p[1])
def G(p):return (72+2*p[0],235-2*p[1])
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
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
def cut(s,g,fn,mut=False):
    if not mut:hatching(s,g,fn)
    outline(s,g['full'],fn)
def mark(s,x,y,t,direction,horizontal,label):
    if horizontal:
        s.line((x-2.5,y),(x+2.5,y),.65);s.line((x,y-direction*9),(x,y),.22);s.arrow(x,y,0,direction);s.text(x,y-direction*17,t,label)
    else:
        s.line((x,y-2.5),(x,y+2.5),.65);s.line((x-direction*9,y),(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*15,y+2,t,label)
def rough(s,x,y,val):
    s.rough(x,y,val);s.line((x-2.5,y-4),(x+2.3,y-4),.22)
def rough_lead(s,tip,end,val,bend=None):
    x,y=end;b=bend or ((x+30,y) if tip[0]>x else (x-9,y));s.line(b,tip,.22);s.line(b,end,.22)
    d=(tip[0]-b[0],tip[1]-b[1]);m=math.hypot(*d);s.arrow(*tip,d[0]/m,d[1]/m);rough(s,*end,val)
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0166','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def general_ra(s,mutation=None):
    k=1 if mutation=='wrong_general_ra_scale' else 1.5
    w=.22 if mutation=='wrong_general_ra_width' else .22*k
    x,y=519,20
    def p(a,b):return (x+k*a,y-k*b)
    for a,b in [((-2.5,4),(0,0)),((0,0),(4.5,7.8)),((4.5,7.8),(24,7.8))]:s.line(p(*a),p(*b),w)
    s.text(x+5*k,y-2.7*k,'Ra 6,3',3.5*k,False)
    s.text(563,17,'(',4.5);s.text(581,17,')',4.5)
    k=1.5 if mutation=='wrong_bracket_ra_scale' else 1
    x,y=570,20
    def q(a,b):return (x+k*a,y-k*b)
    for a,b in [((-2.5,4),(0,0)),((0,0),(4.5,7.8))]:s.line(q(*a),q(*b),.22*k)
def section_only(s,g,fn,mut=False):
    if not mut:hatching(s,g,fn)
    for row in closed_loops(g['section']):
        for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)

def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0166 - Втулка фасонная')
    solid=cq.importers.importStep(str(step)).val();f,left,right,a,b,g=views(solid)
    s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,right,Right);outline(s,left,Left)
    cut(s,a,A,mutation=='no_A_hatch')
    if mutation=='B_full_cut':cut(s,b,B)
    else:section_only(s,b,B,mutation=='no_B_hatch')
    cut(s,g,G,mutation=='no_G_hatch')
    label=5 if mutation=='small_labels' else 7
    s.text(436,159,'А-А',label);s.text(250,174,'Б-Б',label);s.text(126,165,'Г-Г',label)
    s.hd(180,288,18,40,48,'54±0,2')
    s.hd(180,216,30,40,40,'18±0,1' if mutation!='wrong_step' else '19±0,1')
    s.vd(162,40,160,182,182,'⌀60±0,1' if mutation!='wrong_d1' else '⌀61±0,1')
    s.vd(313,48,152,288,288,'⌀52±0,1' if mutation!='wrong_d2' else '⌀53±0,1')
    s.leader(front((.5,29.5)),(191,67),(215,67),'1×45°' if mutation!='wrong_chamfer' else '2×45°')
    s.center((174,100),(296,100),anchors=[front((0,0)),front((18,0)),front((54,0))])
    for fn,cy,cx in [(Right,100,90),(Left,90,400),(B,235,250)]:
        s.center((cx-66,cy),(cx+66,cy),anchors=[fn((0,0))]);s.center((cx,cy-66),(cx,cy+66),anchors=[fn((0,0))])
    # Cut marks: right end y=0 axial, main x=51 section and z=7 offset longitudinal.
    for y in (32,168):mark(s,90,y,'А',1 if mutation!='reverse_A' else -1,False,label)
    for y in (37,165):mark(s,282,y,'Б',-1,False,label)
    for x in (172,298):mark(s,x,86,'Г',1,True,label)
    # End notch addresses (not diametrical; asymmetric positive side).
    # width z4..10 given on B-B, offset from axis.
    for z in (4,10):
        y=235-2*z;start=250+2*math.sqrt(26**2-z*z);s.line((start,y),(324,y),.22)
    s.line((322,209),(322,232),.22);s.arrow(322,215,0,1);s.arrow(322,227,0,-1)
    s.line((322,209),(345,209),.22);s.text(333.5,207,'6±0,1' if mutation!='wrong_slot_width' else '7±0,1')
    s.line((316,235),(345,235),.22);s.line((324,227),(345,227),.22)
    s.line((343,222),(343,241),.22);s.arrow(343,227,0,1);s.arrow(343,235,0,-1)
    s.line((343,241),(319,241),.22);s.text(331,239,'4±0,1' if mutation!='wrong_slot_offset' else '5±0,1')
    s.leader(Right((math.sqrt(26**2-10**2),10)),(130,20),(155,20),'П',4)
    s.text(322,266,'П — паз',3.5,False)
    # Actual axial bore step and internal torus center. Radius points on actual toroidal meridian.
    s.vd(364,211,259,382,382,'⌀24±0,1' if mutation!='wrong_bore1' else '⌀25±0,1')
    s.vd(513,203,267,490,490,'⌀32±0,1' if mutation!='wrong_bore2' else '⌀33±0,1')
    s.hd(382,450,304,295,287,'34±0,1' if mutation!='wrong_bore_step' else '35±0,1')
    s.hd(382,428,169,175,203,'23±0,1' if mutation!='wrong_groove_center' else '24±0,1')
    s.center((428,195),(428,275),anchors=[A((23,12)),A((23,-12)),A((23,0))])
    s.center((377,235),(495,235),anchors=[A((0,0)),A((23,0)),A((54,0))])
    tip=A((23+4*math.cos(math.radians(45)),12+4*math.sin(math.radians(45))))
    s.leader(tip,(445,219),(470,219),'R4±0,1' if mutation!='wrong_groove_r' else 'R5±0,1')
    rough_lead(s,A((8,12)),(390,229),'1,6' if mutation!='wrong_bore_ra' else '3,2',bend=(384,229))
    rough_lead(s,A((43,-16)),(460,254),'3,2')
    rough_lead(s,A((23-4*math.cos(.7),-12-4*math.sin(.7))),(390,252),'3,2' if mutation!='wrong_groove_ra' else '1,6',bend=(416,252))
    # Slot depth from right end at the actual floor shown by G-G.
    s.hd(168,180,170,235-2*math.sqrt(26**2-49),235-2*math.sqrt(16**2-49),'6±0,1' if mutation!='wrong_slot_depth' else '7±0,1')
    s.center((67,235),(185,235),anchors=[G((0,0)),G((54,0))])
    general_ra(s,mutation)
    if mutation=='old_tt_header':s.text(405,304,'Технические требования',3.3,False)
    for y,txt in [(316,'1. Неуказанные предельные отклонения:'),(322,'   линейных ±0,2 мм, углов ±1°.'),(328,'2. Кольцевая проточка задана дугой радиуса R4,'),(334,'   центр дуги на цилиндрической стенке ⌀24.'),(340,'3. Паз П открыт от отверстия до наружного края.'),(346,'4. Заусенцы удалить.'),(352,'5. Не для производства.')]:s.text(405,y,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Втулка фасонная',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0166.step',ROOT/'SPURV-0166.pdf')
