from geometry import *
from sheet_style import S,U,CAP
from form1_layout import form1
from centerlines import draw_center
from roughness_symbol import draw_parameter_symbol,SymbolStyle
K=2; CY=135; XT=125; XB=475; SZ=262
def T(p):return XT+K*p[0],CY-K*p[1]
def B(p):return XB+K*p[0],CY-K*p[1]
def A(p):return SZ+K*p[0],CY-K*p[1]
def outline(s,g,fn):
    for row in g['sharp']+g['silhouette']:
        for a,b in zip(row,row[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def cut(s,g,mut):
    if mut!='no_hatch':
        path=s.c.beginPath()
        for loop in closed_loops(g['section']):
            p=[A(z) for z in loop];path.moveTo(*s.p(*p[0]))
            for z in p[1:]:path.lineTo(*s.p(*z))
            path.close()
        s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
        for k in range(0,1200,4):s.line((k,0),(k-420,420),.22)
        s.c.restoreState()
    outline(s,g['full'],A)
def rough(s,a,b,v):
    s.line(a,b,.22);d=math.dist(a,b);s.arrow(*a,(a[0]-b[0])/d,(a[1]-b[1])/d)
    draw_parameter_symbol(s,b,value='Ra '+v,style=SymbolStyle(width=.3))
def cutmark(s,mut):
    for y in (39,231):
        s.line((125,y-3),(125,y+3),.6)
        d=-1 if mut=='wrong_cut_direction' else 1
        s.line((125-d*12,y),(125,y),.22);s.arrow(125,y,d,0)
        s.text(104 if d==1 else 146,y+1.5,'А',7)
def render(step,pdf,mut=None):
    s=S(pdf);solid=cq.importers.importStep(str(step)).val();t,b,a=views(solid)
    s.c.setTitle('СПУРВ.0241 Втулка с двумя профилями канала');s.rect(20,5,589,415,.6)
    outline(s,t,T);outline(s,b,B);cut(s,a,mut)
    for x in (XT,XB):
        draw_center(s,(x-96,CY),(x+96,CY),anchors=[(x,CY)])
        draw_center(s,(x,39),(x,231),anchors=[(x,CY)])
    if mut!='missing_cut_mark':cutmark(s,mut)
    s.text(298,25,'А-А',7)
    draw_center(s,(SZ-7,CY),(SZ+80,CY),anchors=[(SZ,CY)])
    # True ellipse at the left torce (bottom view of original axis); axes are lengths, NOT diameters.
    s.hd(457,493,29,135,135,'18±0,1' if mut!='ellipse_wrong_minor' else '19±0,1')
    s.vd(582,107,163,475,475,'28±0,1' if mut!='ellipse_wrong_major' else '29±0,1')
    # Section: total length and local transition depth, both from z=0.
    s.hd(262,334,250,225,225,'36' if mut!='length_wrong' else '35')
    s.hd(262,294,239,225,169,'16' if mut!='depth_wrong' else '17')
    s.vd(247,45,225,262,262,'⌀90±0,1' if mut!='outer_wrong' else '⌀89±0,1')
    # Keep circle diameter away from relief, drawn at true circular section aperture on torce view.
    s.hd(91,159,18,135,135,'⌀34±0,05' if mut!='circle_wrong' else '⌀35±0,05')
    # True sphere center C=(z40,-x30), mapped to (342,195); radial dimension arrow at z32.9,x30-7.1.
    cx,cy=342,195
    s.line((cx-3,cy),(cx+3,cy),.22);s.line((cx,cy-3),(cx,cy+3),.22)
    # center offset from part axis is 30; axial center 4 beyond z36. Short arrows outside.
    s.vd(354,135,195,334,cx,'30' if mut!='sphere_offset_wrong' else '29')
    for x,q in ((334,225),(342,195)):s.line((x,q),(x,236),.22)
    s.line((329,234),(347,234),.22);s.arrow(334,234,1,0);s.arrow(342,234,-1,0);s.dtext(348,232,'4' if mut!='sphere_height_wrong' else '5')
    # True radial dimension through C and the spherical cavity floor; text clear of offset dimension.
    p=(322,195);el=(364,195);end=(398,195)
    s.line(p,(342,195),.22);s.line((342,195),el,.22);s.line(el,end,.22);s.arrow(*p,-1,0)
    s.text(381,192,'Сфера R10±0,1' if mut!='sphere_radius_wrong' else 'Сфера R11±0,1',3.5)
    # Local Ra linked to real surfaces: ellipse inner on bottom end, circular bore on upper end, sphere in cap, OD section top.
    rough(s,(475+18,135),(520,120),'3,2' if mut!='ellipse_ra_wrong' else '1,6')
    rough(s,(125+34,135),(170,110),'1,6' if mut!='circle_ra_wrong' else '3,2')
    # Spherical floor bottom of cap at x30,z30 in section (322,195); choose another actual radial point.
    rough(s,(342-20/math.sqrt(2),195+20/math.sqrt(2)),(368,229),'1,6' if mut!='sphere_ra_wrong' else '3,2')
    rough(s,(296,45),(311,15),'3,2' if mut!='outer_ra_wrong' else '1,6')
    notes=['1. Большая ось эллипса лежит в плоскости А-А.','2. Центр сферической выемки лежит в плоскости А-А.','3. Неуказанные предельные отклонения','    линейных размеров ±0,2 мм, углов ±1°.','4. Материал, технология не заданы. Не для производства.']
    if mut=='orientation_wrong':notes[0]='1. Малая ось эллипса лежит в плоскости А-А.'
    for j,x in enumerate(notes):s.text(405,315+7*j,x,3.5,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,page_format='А2',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01')
    s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0241.step',ROOT/'SPURV-0241.pdf')
