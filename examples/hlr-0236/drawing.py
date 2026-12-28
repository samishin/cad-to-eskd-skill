from geometry import *
from sheet_style import S,U,CAP
from form1_layout import form1
from centerlines import draw_center
from roughness_symbol import draw_parameter_symbol,SymbolStyle
def F(p):return (110+p[0],91-p[1])
def P(p):return (110+p[0],170-p[1])
def A(p):return (282+p[0],91-p[1])
def ordinary_entry(row):return len(row)>4 and all(abs(math.hypot(*p)-8.4175)<1e-4 for p in row)
def outline(s,g,fn,suppress=False):
    for line in g['sharp']+g['silhouette']:
        if suppress and ordinary_entry(line):continue
        for a,b in zip(line,line[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def cut(s,g,fn,hatch=True):
    path=s.c.beginPath()
    for loop in closed_loops(g['section']):
        p=[fn(q) for q in loop];path.moveTo(*s.p(*p[0]))
        for z in p[1:]:path.lineTo(*s.p(*z))
        path.close()
    if hatch:
        s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
        for k in range(-400,1100,4):s.line((k,0),(k-420,420),.22)
        s.c.restoreState()
    outline(s,g['full'],fn)
def mark(s,x,mut):
    y=170;d=1 if mut=='wrong_cut_direction' else -1
    s.line((x-2.5,y),(x+2.5,y),.6);s.line((x,y-d*7),(x,y),.22);s.arrow(x,y,0,d);s.text(x+(-6 if x<110 else 6),y-d*11,'А',7) if mut=='old_section_labels' else s.text(x,y-d*18,'А',7)
def rough(s,tip,val,el):
    s.line(tip,el,.22);dx,dy=tip[0]-el[0],tip[1]-el[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m)
    draw_parameter_symbol(s,el,value=val,style=SymbolStyle(width=.3))
def short_v(s,x,a,b,xa,xb,t):
    for y,q in [(a,xa),(b,xb)]:s.line((q,y),(x+(-2 if x<q else 2),y),.22)
    s.line((x,a-5),(x,b+5),.22);s.arrow(x,a,0,1);s.arrow(x,b,0,-1)
    s.dtext(x-1.8,b+4,t,True)
def render(step,pdf,mut=None):
    solid=cq.importers.importStep(str(step)).val();f,p,a=views(solid);s=S(pdf)
    s.c.setTitle('СПУРВ.0236 Гайка-барашек асимметричная')
    s.rect(20,5,415,292,.6)
    outline(s,f,F);outline(s,p,P,mut!='show_entry_circle');cut(s,a,A,mut!='missing_hatch')
    # Main front size dimensions, individually addressed to left and right wings.
    draw_center(s,(110,61),(110,113),anchors=[(110,91)])
    s.hd(82,110,108,87,91,'28' if mut!='wrong_left_reach' else '29')
    s.hd(110,144,108,91,87,'34')
    s.vd(55,70,91,87,98,'21' if mut!='wrong_left_height' else '25')
    s.vd(168,66,91,137,122,'25')
    short_v(s,69,87,91,82,98,'4')
    short_v(s,154,87,91,144,122,'4')
    # root plane spacing and left-root location, no redundant second 9; notch center from common axis.
    s.line((101,70),(101,42),.22);s.line((119,66),(119,42),.22)
    s.line((101,44),(119,44),.22);s.arrow(101,44,-1,0);s.arrow(119,44,1,0);s.dtext(115,42.4,'18')
    s.hd(101,110,33,70,61,'9')
    s.hd(110,130,22,61,66,'20' if mut!='wrong_notch_center' else '21')
    # External rounded corners and local notch: true arc radial anchors and external shelves.
    root2=math.sqrt(.5)
    s.leader(F((-23-5*root2,16+5*root2)),F((-23-14*root2,16+14*root2)),(60,65.1),'R5' if mut!='swap_external_radii' else 'R7')
    s.leader(F((27+7*root2,18+7*root2)),F((27+13*root2,18+13*root2)),(163,63.8),'R7' if mut!='swap_external_radii' else 'R5')
    s.leader(F((20-3*root2,25-3*root2)),F((20+13*root2,25+13*root2)),(158,56.8),'R3' if mut!='wrong_notch_radius' else 'R4')
    # Top true geometry + conditional thread with thin major-diameter incomplete arc.
    if mut!='missing_thread_arc':
        s.arc(110,170,6.9175 if mut=='wrong_thread_arc_radius' else 8,40,360 if mut=='full_thread_arc' else 270,.6 if mut=='wrong_thread_thickness' else .22)
    draw_center(s,(76,170),(151,170),anchors=[(110,170)])
    draw_center(s,(110,154),(110,186),anchors=[(110,170)])
    # Wing widths on plan and circular hub diameter in section instead of conflicting projection.
    s.vd(66,165,175,82,82,'10' if mut!='swap_widths' else '14')
    s.vd(160,163,177,144,144,'14' if mut!='swap_widths' else '10')
    if mut!='missing_section_mark':
        mark(s,74,mut);mark(s,150,mut)
    # Local planar flank Ra; TT establishes each applies to the two parallel flanks of its own wing.
    rough(s,P((-19,-5)),'Ra 3,2' if mut!='wrong_left_ra' else 'Ra 1,6',(91,196))
    rough(s,P((25,7)),'Ra 1,6' if mut!='wrong_right_ra' else 'Ra 3,2',(140,153))
    # Full section thread: actual cone/inner-diameter boundaries; nominal D line to cone intersection.
    s.text(282,26,'А-А',7)
    zz=1.5-(8-6.9175)
    for x in (-8,8):
        if mut!='missing_thread_line' or x<0:s.line(A((x if mut!='wrong_thread_anchor' else x*.865,zz)),A((x if mut!='wrong_thread_anchor' else x*.865,18-zz)),.22)
    draw_center(s,(282,62),(282,99),anchors=[(282,91)])
    s.hd(274,290,43,91-(18-zz),91-(18-zz),'M16-6H' if mut!='wrong_thread_class' else 'M16-6g',short=True)
    s.vd(236,73,91,273,270,'18')
    # Actual diameter of hub on section, between lower cylindrical faces (not wing reaches).
    s.hd(270,294,112,91,91,'⌀24')
    s.leader(A((7.6675,.75)),(319,107),(377,107),'2 фаски 1,5×45°' if mut!='wrong_chamfer_value' else '2 фаски 2×45°')
    rough(s,A((-10,0)),'Ra 1,6' if mut!='wrong_hub_ra' else 'Ra 3,2',(258,123))
    rough(s,A((20,22)),'Ra 3,2' if mut!='wrong_notch_ra' else 'Ra 1,6',(314,55))
    # TT through-bore semantics only; no actual cutting/drilling claims.
    notes=['1. Резьба правая, сквозная, изображена условно.','2. Боковые плоскости каждого ушка симметричны','    относительно плоскости А-А; Ra — обе плоскости.','3. Ra торца ступицы — для обоих торцов.','4. Неуказанные предельные отклонения','    линейных размеров ±0,2 мм, углов ±1°.','5. Материал, технология не заданы. Не для производства.']
    if mut=='wrong_symmetry_note':notes[1]='2. Оба ушка геометрически одинаковы.'
    for j,t in enumerate(notes):s.text(233,187+7*j,t,3.5,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,page_format='А3',designation=R['designation'],name=R['name'],scale='1:1',material='',revision='01',auxiliary_start_override=78 if mut=='old_aux_left_position' else None)
    s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0236.step',ROOT/'SPURV-0236.pdf')
