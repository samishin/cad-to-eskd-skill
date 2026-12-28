"""A1, two orthogonal views, actual A-A full cut, end V and symbolic external thread."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops,hlr
from sheet_style import S,U
from form1_layout import form1
from roughness_symbol import draw_symbol,general_finish
from centerlines import draw_center
def F(p):return (75+2*p[0],170-2*p[1])
def T(p):return (75+2*p[0],355-2*p[1])
def A(p):return (470+2*p[0],170-2*p[1])
def E(p):return (530+2*p[0],355-2*p[1])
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
    for k in range(0,1450,4):s.line((k,0),(k-594,594),.22)
    s.c.restoreState()
def cut(s,g,fn,removed=False,omit_hatch=False):
    if not omit_hatch:hatching(s,g,fn)
    if removed:
        for line in g['section']:
            for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
    else:outline(s,g['full'],fn)
def mark(s,x,y,t,direction):
    s.line((x-3,y),(x+3,y),.8);s.line((x,y-direction*9),(x,y),.22);s.arrow(x,y,0,direction);s.text(x,y-direction*17,t,7)
def rough(s,tip,bend,value):
    s.line(bend,tip,.22);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);draw_symbol(s,bend,value='Ra '+value)
def diam(s,x,r,c,text):
    y0,y1=c-2*r,c+2*r;s.line((x,y0),(x,y1),.22);s.arrow(x,y0,0,-1);s.arrow(x,y1,0,1);s.dtext(x-1.6,c,text,True)
def thread(s,fn,mutation=None):
    gap=.6 if mutation!='wrong_thread_gap' else .2
    # True chamfer intersection x=.4 (r=9.4); this line is an ESKD graph, not a measured minor diameter.
    for sign in (-1,1):
        if mutation!='missing_thread_line' or sign!=1:
            s.line(fn((1-gap,sign*(10-gap))),fn((42 if mutation!='wrong_thread_extent' else 41,sign*(10-gap))),.22)
def render(step,pdf,mutation=None,*,view_data=None):
    s=S(pdf);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' - '+R['name'])
    if view_data is None:body=cq.importers.importStep(str(step)).val();view_data=views(body)
    f,t,a,e=view_data
    if mutation=='raw_end_chamfer':e=hlr(cq.importers.importStep(str(step)).val(),(-1,0,0),(0,-1,0))
    s.rect(20,5,836,589,.6)
    outline(s,f,F);outline(s,t,T);cut(s,a,A,removed=mutation=='A_section_only',omit_hatch=mutation=='A_unhatched');outline(s,e,E)
    for fn in (F,T,A):thread(s,fn,mutation)
    if mutation!='missing_end_arc':s.arc(*E((0,0)),19.5 if mutation=='wrong_arc_gap' else 18.8,30,360 if mutation=='wrong_arc_extent' else 270,.22)
    # First-angle top view beneath main view, full A-A along Z=0.
    draw_center(s,(70,170),(340,170),break_boxes=[(x-10,153,x+.6,186) for x in (111,165.8,180,199.8,218,295)])
    draw_center(s,(295,124),(295,216),break_boxes=[(285,152,296,187)])
    draw_center(s,(70,355),(340,355),break_boxes=[(218,337,226,373)])
    draw_center(s,(465,170),(735,170))
    draw_center(s,(493,355),(567,355));draw_center(s,(530,309),(530,401))
    # Baseline from the left tip; overall is a reference because center+R define end.
    for x,y,z,tv in [(159,107,150,'42±0,2'),(193,94,150,'59±0,1'),(219,81,146,'72±0,1'),(235,68,146,'80±0,1'),(295,55,130,'110±0,1')]:
        s.hd(75,x,y,152,z,tv if not(mutation=='wrong_thread_length' and x==159) else '41±0,2')
    s.hd(75,335,42,152,170,'130*' if mutation!='wrong_overall' else '131*')
    # Thread designation addresses the real major diameter; 6g, pitch, length
    # and hand are separately authored, not measured from the STEP envelope.
    diam(s,111,10,170,'M20×2-6g' if mutation=='wrong_pitch' else 'M20×1,5-6h' if mutation=='wrong_field' else 'M20×1,5-6g-LH' if mutation=='wrong_thread_hand' else 'M20×1,5-6g')
    # ГОСТ 2.309-73 §2.11, fig.17e: shared continuation of the thread dimension.
    s.line((111,150),(111,130),.22)
    draw_symbol(s,(111 if mutation!='detached_thread_ra' else 114,130),value='Ra 3,2' if mutation!='wrong_thread_ra' else 'Ra 6,3')
    # Both grooves and plain lands: separate physical dimension addresses.
    diam(s,165.8,8,170,'⌀16±0,1' if mutation!='wrong_relief_d' else '⌀17±0,1')
    diam(s,180,10,170,'⌀20±0,1')
    diam(s,199.8,8.5,170,'⌀17±0,1' if mutation!='wrong_groove_d' else '⌀16±0,1')
    diam(s,225,12,355,'⌀24±0,1')
    # Neck width defined at the shoulder plane; dimension extension lines are explicit.
    s.vd(218,154,186,235,235,'16±0,1')
    # Groove widths short: external arrows and text on continuation.
    for x1,x2,yy,ya,tv in [(159,167,210,186,'4±0,1'),(193,201,229,187,'4±0,1')]:
        for x in (x1,x2):s.line((x,ya),(x,yy+2),.22)
        s.line((x1-5,yy),(x2+25,yy),.22);s.arrow(x1,yy,1,0);s.arrow(x2,yy,-1,0)
        s.dtext(x2+13,yy-1.6,'5±0,1' if mutation=='wrong_groove_width' and x1==193 else tv)
    # Actual 1x45 entry chamfer: short dimension with two outward-positioned arrows.
    s.line((75,188),(75,211),.22);s.line((77,190),(77,211),.22)
    s.line((49,209),(83,209),.22);s.arrow(75,209,1,0);s.arrow(77,209,-1 if mutation!='wrong_chamfer_arrow' else 1,0)
    s.dtext(61,207.4,'1×45°' if mutation!='wrong_chamfer' else '2×45°')
    rough(s,(179,335),(180,310),'1,6' if mutation!='wrong_land_ra' else '3,2')
    # Eye circle radius and transverse Ø18; tangent branches dimensioned by
    # the neck width, center coordinate and radius (explicit TT geometry).
    diam(s,295,9,170,'⌀18±0,1' if mutation!='wrong_bore' else '⌀19±0,1')
    s.leader((315,170+20*math.sqrt(3)),(331,170+36*math.sqrt(3)),(373,170+36*math.sqrt(3)),'R20±0,1' if mutation!='wrong_radius' else 'R21±0,1')
    rough(s,(295-18/math.sqrt(2),170+18/math.sqrt(2)),(263,220),'1,6' if mutation!='wrong_bore_ra' else '3,2')
    # A-A full cut is viewed from +Z. End V from the left side, separate view.
    for x in (63,347):mark(s,x,170,'А',-1 if mutation=='wrong_cut_direction' else 1)
    s.line((48,142),(58,142),.22);s.arrow(58,142,1,0);s.text(48,137,'В',7)
    s.text(600,82,'А–А' if mutation!='wrong_A_label' else 'Б–Б',7)
    s.text(530,295,'В',7)
    # Actual cut shows base thickness and boss only on +Y side.
    s.hd(660,720,117,142,142,'⌀30±0,1' if mutation!='wrong_boss_d' else '⌀32±0,1')
    s.vd(755,154,186,730,730,'16±0,1' if mutation!='wrong_plate' else '17±0,1')
    s.vd(778,142,154,720,730,'6±0,1' if mutation!='wrong_boss_h' else '7±0,1')
    # Local drawing requirements; no implied functional service/load.
    notes=['1. * Размер для справок.',
           '2. Боковые прямые шейки касательны к R20; центр на оси.',
           '3. Указанный размер Ø20 с отклонением — для обоих поясков.',
           '4. Фаска: линейное отклонение ±0,1 мм; угловое ±1°.',
           '5. Ra 1,6 — два гладких пояска Ø20 и стенка Ø18.',
           '6. Остальные поверхности — по общему Ra.',
           '7. Резьба в STEP условная, полного профиля нет.',
           '8. Учебный лист. Не для производства.']
    if mutation=='wrong_scope':notes[4]='5. Ra 1,6 — только наружная поверхность проушины.'
    for i,line in enumerate(notes):s.text(652,473+i*8,line,3.5,False)
    if mutation!='missing_general':general_finish(s,tip=(760,30),bracket_tip=None if mutation=='missing_bracket' else (817,26),value='Ra 6,3',brackets=None if mutation=='missing_bracket' else (800,830,27))
    form1(s,designation=R['designation'],name=R['name'],material=R['material'],scale='2:1',page_format='А1',revision='01',mass_display='')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0231.step',ROOT/'SPURV-0231.pdf')
