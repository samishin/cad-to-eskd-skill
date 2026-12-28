"""One A2 civil spindle: genuine HLR and two sectioned projections."""
import math,cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from drawing_numbers import deviation_display
def dev(hi,lo=0,fit=False):
    a=deviation_display(hi,lo,with_fit=fit);return a['upper'],a['lower']
def front(p):return (195+2*p[0],90-2*p[1])
def Right(p):return (98+2*p[0],90-2*p[1])
def Left(p):return (365+2*p[0],90-2*p[1])
def A(p):return (408+2*p[0],248-2*p[1])
def B(p):return (90+2*p[0],248-2*p[1])
def C(p):return (260+2*p[0],248-2*p[1])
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
def rough_lead(s,tip,end,val):
    x,y=end;b=(x+30,y) if tip[0]>x else (x-9,y);s.line(b,tip,.22);s.line(b,end,.22)
    d=(tip[0]-b[0],tip[1]-b[1]);m=math.hypot(*d);s.arrow(*tip,d[0]/m,d[1]/m);rough(s,*end,val)
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0170','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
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

def right_threaded(s,g,fn,mut=False):
    for line in g['sharp']+g['silhouette']:
        if not mut and len(line)>2 and max(abs(math.hypot(*p)-15) for p in line)<1e-5:continue
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def thread_axial(s,fn,mutation=None):
    for z in (-15,15):s.line(fn((0,z)),fn((28,z)),.6 if mutation=='thick_thread' else .22)
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0170 - Гайка фланцевая кольцевая')
    solid=cq.importers.importStep(str(step)).val();f,left,right,a,b,c=views(solid)
    s.rect(20,5,589,415,.6);outline(s,f,front);right_threaded(s,right,Right,mutation=='draw_chamfer_circle');outline(s,left,Left)
    cut(s,a,A,mutation=='no_A_hatch');cut(s,b,B,mutation=='no_B_hatch')
    if mutation=='C_full_cut':cut(s,c,C)
    else:section_only(s,c,C,mutation=='no_C_hatch')
    label=5 if mutation=='small_labels' else 7
    s.text(436,170,'А-А',label);s.text(118,174,'Б-Б',label);s.text(260,179,'В-В',label)
    s.hd(195,251,166,160,146,'28±0,2')
    s.hd(195,211,12.5,20,20,'8±0,1' if mutation!='wrong_flange_l' else '9±0,1',short=True)
    s.vd(181,20,160,195,195,'⌀70±0,1' if mutation!='wrong_flange_d' else '⌀71±0,1')
    s.vd(275,34,146,251,251,'⌀56±0,1' if mutation!='wrong_crown_d' else '⌀57±0,1')
    s.center((190,90),(259,90),anchors=[front((0,0)),front((28,0))])
    for fn,cx,cy,r in [(Right,98,90,75),(Left,365,90,75),(C,260,248,61)]:
        s.center((cx-r,cy),(cx+r,cy),anchors=[fn((0,0))]);s.center((cx,cy-r),(cx,cy+r),anchors=[fn((0,0))])
        s.arc(cx,cy,30,42,360 if mutation=='thread_circle' and fn==Right else 270,.22)
    # Source cutting direction marks.
    # Keep cutting-plane line and arrow exactly at the original geometrical address.
    # Upper section letter moved beside the arrow, outside auxiliary field 26.
    if mutation=='old_A_label' or mutation=='reverse_A':mark(s,98,16,'А',1 if mutation!='reverse_A' else -1,False,label)
    else:
        s.line((98,13.5),(98,18.5),.65);s.line((89 if mutation=='old_A_shaft' else 92,16),(98,16),.22);s.arrow(98,16,1,0)
        s.text(94,13.5,'А',label)
    mark(s,98,168,'А',1 if mutation!='reverse_A' else -1,False,label)
    s.line((20.5,90),(25.5,90),.65);s.line((23,81),(23,90),.22);s.arrow(23,90,0,1);s.text(26,73,'Б',label)
    mark(s,173,90,'Б',1,True,label)
    for y in (27,153):mark(s,245,y,'В',-1,False,label)
    thread_axial(s,A,mutation);thread_axial(s,B,mutation)
    for fn in (A,B):
        s.center((fn((0,0))[0]-6,248),(fn((28,0))[0]+6,248),anchors=[fn((0,0)),fn((28,0))])
    s.vd(488,218,278,464,464,'M30×2' if mutation!='wrong_thread' else 'M30×1,5')
    s.leader(A((27.5,14.5)),(476,200),(503,200),'1×45°' if mutation!='wrong_chamfer' else '2×45°')
    # Centre diameter of the face groove is not a thickness or duplicate radius.
    s.vd(392,200,296,408,408,'⌀48±0,1' if mutation!='wrong_groove_D' else '⌀49±0,1')
    tip=A((3/math.sqrt(2),24+3/math.sqrt(2)))
    s.leader(tip,(432,190),(461,190),'R3±0,1' if mutation!='wrong_groove_r' else 'R4±0,1')
    rough_lead(s,B((3/math.sqrt(2),-24-3/math.sqrt(2))),(46,294),'3,2' if mutation!='wrong_groove_ra' else '1,6')
    # Both slots are on the same end face and are independent of the bore.
    s.hd(136,146,180,192,210,'5±0,1' if mutation!='wrong_slot1_depth' else '6±0,1',short=True)
    s.hd(450,464,326,304,288,'7±0,1' if mutation!='wrong_slot2_depth' else '8±0,1',short=True)
    rough_lead(s,B((25.5,19)),(158,201),'3,2' if mutation!='wrong_slot1_ra' else '1,6')
    rough_lead(s,A((24.5,-20)),(472,310),'1,6' if mutation!='wrong_slot2_ra' else '3,2')
    # Notch widths and uniquely associated floor labels on true transverse section.
    x=260+2*math.sqrt(28**2-4**2)
    s.vd(333,240,256,x,x,'8±0,1' if mutation!='wrong_slot1_width' else '9±0,1')
    y=248+2*math.sqrt(28**2-3**2)
    s.hd(254,266,314,y,y,'6±0,1' if mutation!='wrong_slot2_width' else '7±0,1',short=True)
    s.leader(C((19,0)),(321,267),(350,267),'П1' if mutation!='wrong_slot1_id' else 'П2')
    s.leader(C((0,-20)),(288,293),(319,293),'П2' if mutation!='wrong_slot2_id' else 'П1')
    s.text(30,343,'Расстояние от оси до плоского дна, мм',3.5,False)
    cols=[30,79,148,243];ys=[348,360,372,384]
    for x in cols:s.line((x,ys[0]),(x,ys[-1]),.22)
    for y in ys:s.line((cols[0],y),(cols[-1],y),.22)
    rows=[('Паз','Размер','Направление на В-В'),('П1','19±0,1','Вправо'),('П2','20±0,1','Вниз')]
    if mutation=='wrong_floor1':rows[1]=('П1','18±0,1','Вправо')
    if mutation=='wrong_floor2':rows[2]=('П2','21±0,1','Вниз')
    for j,row in enumerate(rows):
        for i,v in enumerate(row):s.text((cols[i]+cols[i+1])/2,ys[j]+8,v,3.3)
    general_ra(s,mutation)
    if mutation=='old_tt_header':s.text(405,304,'Технические требования',3.3,False)
    for y,txt in [(334,'1. Неуказанные предельные отклонения:'),(340,'   линейных ±0,2 мм, углов ±1°.'),(346,'2. Резьба сквозная. Поле допуска не назначено.'),(352,'3. Не для производства.')]:s.text(405,y,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    # Real source mutations used only by the profile's negative tests.
    if mutation=='wrong_field26_angle':
        rotate=s.c.rotate;s.c.rotate=lambda deg:rotate(0 if deg==180 else deg)
    if mutation in ('wrong_field26_identity','field26_empty'):
        draw=s.c.drawCentredString;count=[0]
        def adverse(x,y,t,*args,**kwargs):
            if t==R['designation']:
                count[0]+=1
                if count[0]==2:
                    if mutation=='field26_empty':return
                    t='СПУРВ.0171'
            return draw(x,y,t,*args,**kwargs)
        s.c.drawCentredString=adverse
    form1(s,designation=R['designation'],name='Гайка фланцевая кольцевая',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0170.step',ROOT/'SPURV-0170.pdf')
