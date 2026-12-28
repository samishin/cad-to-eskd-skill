"""A1, two true orthogonal views, actual full A-A and separate removed B-B."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U
from form1_layout import form1
from roughness_symbol import draw_symbol,general_finish
from centerlines import draw_center
def F(p):return (65+2*p[0],150-2*p[1])
def T(p):return (65+2*p[0],355-2*p[1])
def A(p):return (468+2*p[0],130-2*p[1])
def B(p):return (530+2*p[0],345-2*p[1])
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
    # horizontal cut trace endpoints, arrows vertical
    s.line((x-3,y),(x+3,y),.8);s.line((x,y-direction*9),(x,y),.22);s.arrow(x,y,0,direction);s.text(x,y-direction*17,t,7)
def mark_side(s,x,y,t,direction):
    s.line((x,y-3),(x,y+3),.8);s.line((x-direction*9,y),(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*15,y+3,t,7)
def rough(s,tip,bend,value):
    s.line(bend,tip,.22);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);draw_symbol(s,bend,value='Ra '+value)
# Exact expected dimensions are independently addressed in check.py.
def diam(s,x,r,c,text,offset=1.6):
    y0,y1=c-2*r,c+2*r
    s.line((x,y0),(x,y1),.22);s.arrow(x,y0,0,-1);s.arrow(x,y1,0,1);s.dtext(x-offset,c,text,True)
def taper(s,tip,bend,end,label,smaller_right=True):
    s.leader(tip,bend,end,label)
    # ГОСТ 2.307-2011: вершина знака конусности в сторону вершины конуса.
    x,y=bend[0]+1,bend[1]-2
    pts=[(x,y-4),(x+8,y-2),(x,y)] if smaller_right else [(x+8,y-4),(x,y-2),(x+8,y)]
    s.poly(pts,.22)
def render(step,pdf,mutation=None,*,view_data=None):
    s=S(pdf);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' - '+R['name'])
    if view_data is None:body=cq.importers.importStep(str(step)).val();view_data=views(body)
    f,t,a,b=view_data;s.rect(20,5,836,589,.6)
    outline(s,f,F);outline(s,t,T);cut(s,a,A,removed=mutation=='A_section_only',omit_hatch=mutation=='A_unhatched')
    cut(s,b,B,removed=mutation!='B_full_cut',omit_hatch=mutation=='B_unhatched')
    dx=[(93,22,'⌀44±0,1'),(129,19,'⌀38±0,1'),(138 if mutation=='old_glyph_diameter' else 141,16,'⌀32±0,1'),(177,24,'⌀48±0,1'),(273,15,'⌀30±0,1'),(353,21,'⌀42±0,1')]
    draw_center(s,(60,150),(390,150),break_boxes=[(x-10,134,x+.6,166) for x,_,_ in dx])
    for i,(x,r,txt) in enumerate(dx):diam(s,x,r,150,'⌀46±0,1' if mutation=='wrong_outer_d' and i==0 else txt,offset=2.5 if i==2 and mutation!='old_glyph_diameter' else 1.6)
    draw_center(s,(60,355),(390,355))
    for x,y,z,tv in [(121,87,106,'28±0,1'),(169,74,112,'52±0,1'),(241,61,102,'88±0,1'),(329,48,112,'132±0,1')]:
        s.hd(65,x,y,106,z,tv)
    s.hd(65,385,35,106,108,'160±0,2' if mutation!='wrong_length' else '161±0,2')
    # Flat endpoints from left and separately measured length.
    s.hd(65,181,470,399,381.533,'58±0,1' if mutation!='wrong_flat_x' else '59±0,1')
    s.hd(181,233,453,381.533,381.533,'26±0,1' if mutation!='wrong_flat_l' else '27±0,1')
    # Outer groove axial dimensions in top view; short widths outside arrowheads.
    s.hd(65,133,285,311,317,'34±0,1' if mutation!='wrong_g1_x' else '35±0,1')
    s.hd(65,267,272,311,317,'101±0,1' if mutation!='wrong_g2_x' else '102±0,1')
    for x,z,w,txt in [(133,393,10,'5±0,1'),(267,393,12,'6±0,1')]:
        s.line((x,z),(x,430),.22);s.line((x+w,z),(x+w,430),.22)
        s.line((x-5,428),(x+w+26,428),.22);s.arrow(x,428,1,0);s.arrow(x+w,428,-1,0)
        s.dtext(x+w+14,426.4,'7±0,1' if mutation=='wrong_g_width' and x==133 else txt)
    # End openings and common through diameter, real longitudinal section.
    s.text(628,49,'А–А' if mutation!='wrong_A_label' else 'Б–Б',7)
    s.vd(451,98,162,468,468,'⌀32±0,1' if mutation!='wrong_left_d' else '⌀34±0,1')
    s.vd(806,102,158,788,788,'⌀28±0,1' if mutation!='wrong_right_d' else '⌀30±0,1')
    diam(s,568,6,130,'⌀12±0,1' if mutation!='wrong_bore' else '⌀14±0,1')
    draw_center(s,(463,130),(793,130),break_boxes=[(558,114,568.6,146)])
    s.hd(468,548,209,162,142,'40±0,1' if mutation!='wrong_left_l' else '41±0,1')
    s.hd(692,788,209,142,158,'48±0,1' if mutation!='wrong_right_l' else '49±0,1')
    s.hd(468,608,252,174,148,'70±0,1' if mutation!='wrong_g3_x' else '71±0,1')
    s.line((608,148),(608,235),.22);s.line((620,148),(620,235),.22)
    s.line((603,233),(646,233),.22);s.arrow(608,233,1,0);s.arrow(620,233,-1,0)
    s.dtext(636,231.4,'6±0,1' if mutation!='wrong_g3_w' else '7±0,1')
    taper(s,A((13,12.75)),(500,62),(553,62),'1:2*' if mutation!='wrong_left_ratio' else '1:3*',mutation!='reverse_left_taper')
    taper(s,A((149,12.1666666667)),(723,62),(780,62),'1:3*' if mutation!='wrong_right_ratio' else '1:2*',mutation=='reverse_right_taper')
    rough(s,A((24,-10)),(540 if mutation=='old_glyph_ra' else 521,191),'1,6' if mutation!='wrong_left_ra' else '3,2')
    rough(s,A((136,-10)),(714,191),'3,2' if mutation!='wrong_right_ra' else '1,6')
    # Actual cutting planes. B through flat and inner annular groove.
    for x in (52,398):mark(s,x,355,'А',1 if mutation=='reverse_A' else -1)
    for y in (95,205):mark_side(s,211,y,'Б',-1)
    s.text(530,286,'Б–Б',7)
    draw_center(s,(476,345),(584,345),break_boxes=[(520,329,530.6,361)])
    draw_center(s,(530,291),(530,327));draw_center(s,(530,363),(530,399))
    diam(s,530,9,345,'⌀18±0,1' if mutation!='wrong_g3_d' else '⌀20±0,1')
    s.vd(598,305,345,556.533,578,'20±0,1' if mutation!='wrong_flat_h' else '21±0,1')
    notes=['1. X — от левого торца, Z — от оси шпинделя.',
           '2. Размер Ø38 относится ко всем четырём пояскам Ø38.',
           '3. Ø12 — осевой канал и малые основания обоих конусов.',
           '4. Ra 1,6 — левый внутренний конус.',
           '    Ra 3,2 — правый внутренний конус.',
           '5. Остальные поверхности — по общему Ra.',
           '6. * Размеры для справок.',
           '7. Учебный лист. Не для производства.']
    if mutation=='wrong_scope':notes[2]='3. Ø12 — только осевой канал.'
    for i,line in enumerate(notes):s.text(440,447+i*8,line,3.5,False)
    if mutation!='missing_general':general_finish(s,tip=(760,30),bracket_tip=(817,26),value='Ra 6,3',brackets=(800,830,27))
    form1(s,designation=R['designation'],name=R['name'],material=R['material'],scale='2:1',page_format='А1',revision='01',mass_display='')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0235.step',ROOT/'SPURV-0235.pdf')
