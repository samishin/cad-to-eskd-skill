"""One A2 shaped flat washer; actual HLR, full cut and true removed section."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops,rotate
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from roughness_symbol import general_finish
def T(p):return (180+4*p[0],178-4*p[1])
def F(p):return (180+4*p[0],339-4*p[1])
def G(p):return (465+2*p[0],171-2*p[1])
def D(p):return (465+2*p[0],233-2*p[1])
def projection(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def cut(s,g,fn,full=False,mutation=None):
    for loop in closed_loops(g['section']):
        p=[fn(q) for q in loop];path=s.c.beginPath();path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close();s.c.saveState();s.c.clipPath(path,stroke=0,fill=0)
        for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
        s.c.restoreState()
        for a,b in zip(p,p[1:]):s.line(a,b,.6)
    if full:projection(s,g['full'],fn)
def mark(s,theta,r,label,reverse=False):
    a=math.radians(theta);u=(math.cos(a),-math.sin(a));v=(-math.sin(a),-math.cos(a))
    if reverse:v=(-v[0],-v[1])
    q=T(rotate((r,0),theta))
    s.line((q[0]-2.5*u[0],q[1]-2.5*u[1]),(q[0]+2.5*u[0],q[1]+2.5*u[1]),.65)
    s.line((q[0]-9*v[0],q[1]-9*v[1]),q,.22);s.arrow(*q,*v)
    s.text(q[0]-15*v[0],q[1]-15*v[1],label,5.85 if label=="Д" else 7)
def diameter(s,r,angle,text,mutation=None):
    # One arrow, actual circular contour. Dimension line continues past centre.
    a=math.radians(angle);u=(math.cos(a),-math.sin(a));tip=T(rotate((r,0),angle))
    st=T(rotate((-4 if mutation!='diameter_at_center' else 0,0),angle))
    s.line(st,tip,.22);s.arrow(*tip,*u)
    q=T(rotate((14,0),angle));s.c.saveState();s.c.translate(*s.p(q[0]+1.6*u[1],q[1]-1.6*u[0]))
    s.c.rotate(angle);s.c.setFont('Drawing',3.5*U/CAP);s.c.drawCentredString(0,0,text);s.c.restoreState()
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0086','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def render(step,pdf,mutation=None):
    solid=cq.importers.importStep(str(step)).val();top,front,g,d=views(solid);s=S(pdf);s.c.setTitle('СПУРВ.0086 - Шайба фасонная разрезная')
    s.rect(20,5,589,415,.6)
    projection(s,top,T);projection(s,front,F)
    cut(s,g,G,full=mutation!='G_section_only')
    cut(s,d,D,full=mutation=='wrong_removed_section')
    s.text(450,147,'Г-Г',7);s.text(479,147,'(2:1)',3.5)
    s.text(450,210,'Д-Д' if mutation!='wrong_section_ref' else 'Г-Г',5.85 if mutation!='wrong_section_ref' else 7);s.text(479,210,'(2:1)',3.5)
    cx,cy=T((0,0))
    # Centre lines meet at O on long strokes; angle zero = positive slit ray.
    s.center((50,cy),(307,cy),anchors=[(cx,cy)])
    s.center((cx,17),(cx,298),anchors=[(cx,cy),(cx,207)])
    s.text(309,cy-9,'X',4);s.text(cx+8,22,'Y',4);s.text(cx+5,cy+6,'O',3.5)
    # Radial tab axes are thin dash-dot, directed through O by declared geometry.
    for angle,rr in ((210,35),(315,33)):
        s.center(T(rotate((18,0),angle)),T(rotate((rr+2,0),angle)),anchors=[T(rotate((31.5,0),angle))] if angle==210 else [])
    diameter(s,28,40,'⌀56±0,1',mutation)
    # Gap width actual two parallel walls, one coordinated face per side.
    xx=180+4*math.sqrt(28**2-1.5**2)
    s.vd(318,172,184,xx,xx,'3±0,1')
    # Inner tongue width and center-to-tip distance in the true plane.
    s.vd(151,166,190,122,122,'6±0,1')
    s.line((130,178),(130,209),.22)
    s.line((130,207),(180,207),.22);s.arrow(130,207,-1,0);s.arrow(180,207,1,0);s.dtext(155,205,'12,5±0,1')
    tip=T((-13.3+.8/math.sqrt(2),2.2+.8/math.sqrt(2)))
    s.leader(tip,(109,146),(87,146),'R0,8±0,1');s.text(99,152,'2 скругления',3.1)
    # Three distinct feature identifiers, attached to actual flat tip centres.
    for i,angle,L,bend,end in [('1',90,37,(205,21),(220,21)),('2',210,35,(38,270),(54,270)),('3',315,33,(296,280),(315,280))]:
        tip=T(rotate((L,0),angle if mutation!='swapped_tab_leader' or i!='3' else 210))
        s.leader(tip,bend,end,i,4.2)
    # True registration hole: circular centreline cross in global axes.
    hx,hy=T(rotate((31.5,0),210))
    # Radial centre line was already drawn at 210; add its perpendicular local axis.
    v=(math.cos(math.radians(300)),-math.sin(math.radians(300)))
    s.center((hx-10*v[0],hy-10*v[1]),(hx+10*v[0],hy+10*v[1]),anchors=[(hx,hy)])
    tip=(hx+6.4/math.sqrt(2),hy-6.4/math.sqrt(2))
    s.line(tip,(101,253),.22);s.line((101,253),(138,253),.22)
    dx,dy=tip[0]-101,tip[1]-253;s.arrow(*tip,dx/math.hypot(dx,dy),dy/math.hypot(dx,dy));s.dtext(119,251.5,'⌀3,2',dev=('+0,1',''))
    # Hole radial address is in table and local view, not inferred from screenshot.
    # Cutting traces at genuine planes, arrows show direction of view.
    for rr in (-35,40):mark(s,0,rr,'Г',reverse=mutation=='reverse_cut')
    for rr in (-39,39):mark(s,210,rr,'Д')
    # Real full cut through split and tongue: retained rear contour visible, its material unhatched.
    s.leader(G((-28,1)),(402,184),(431,184),'',arrow=True);s.rough(402,184,'6,3')
    # True removed section through registration-hole axis and washer centre.
    # Inner diameter through actual two bore intersections, not across the split.
    s.hd(431,499,249,233,233,'⌀34±0,1')
    # Side view confirms uniform flat thickness. Narrow size with exterior arrows.
    x=326;ya,yb=331,339
    s.line((xx,ya),(x+2,ya),.22);s.line((xx,yb),(x+2,yb),.22)
    s.line((x,ya-8),(x,yb+8),.22);s.arrow(x,ya,0,1);s.arrow(x,yb,0,-1);s.text(334,327,'2±0,1',3.5)
    # Removed projection direction for the side view, not an inverted first-angle arrangement.
    s.line((230,297),(230,287),.22);s.arrow(230,287,0,-1);s.text(239,296,'Е',7);s.text(180,324,'Е',7)
    # Feature-coordinate table, all independent author values with explicit angular reference.
    s.text(463,37,'Координаты и размеры лепестков',4.2)
    cols=[350,366,414,455,493,533,580];ys=[42,53,64,75,86]
    for x0 in cols:s.line((x0,ys[0]),(x0,ys[-1]),.6 if x0 in (cols[0],cols[-1]) else .22)
    for yy in ys:s.line((cols[0],yy),(cols[-1],yy),.6 if yy in (ys[0],ys[-1]) else .22)
    rows=[('Поз.','Роль','φ, град','b, мм','L, мм','Rк, мм'),
          ('1','Ориентир.','90°±0,5°','8±0,1','37±0,1','2±0,1'),
          ('2','Регистратор','210°±0,5°' if mutation!='wrong_angle_table' else '315°±0,5°','12±0,1','35±0,1','3±0,1'),
          ('3','Отличит.','315°±0,5°','6±0,1','33±0,1','1±0,1')]
    for j,row in enumerate(rows):
        for i,v in enumerate(row):s.text((cols[i]+cols[i+1])/2,ys[j]+7.8,v,3.2)
    for yy,txt in [(94,'φ — от луча OX против часовой стрелки.'),(101,'b — ширина поперёк оси; L — до плоского торца по оси.'),
                   (108,'Rк — два скругления на свободном конце каждого лепестка.'),
                   (115,'Отверстие лепестка 2: L = 31,5±0,1 мм; поперёк оси ±0,1 мм.' if mutation!='wrong_hole_position' else 'Отверстие лепестка 2: L = 32,5±0,1 мм; поперёк оси ±0,1 мм.'),(122,'Внутренний выступ по лучу φ = 180°±0,5°.')]:
        s.text(350,yy,txt,3.1,False)
    # General planar surface finish; cut edges have separate addressed requirement.
    general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra 3,2' if mutation!='rough_wrong_value' else 'Ra 9,9',brackets=(565,586,17),main_scale=1. if mutation=='rough_general_unscaled' else 1.5,bracket_scale=1.5 if mutation=='rough_bracket_oversized' else 1.)
    # TT immediately above the stamp; no header (one requirements block).
    for yy,txt in [(295,'1. Ra 6,3 на всех кромках реза. Кромки притупить до 0,1 мм.'),
                   (303,'2. Шайба нестандартизованная, учебная номинальная форма.'),
                   (311,'    Материал задан автором. Термообработка не назначена.'),
                   (319,'3. Упругие свойства и работоспособность не подтверждены.'),
                   (327,'    Роли лепестков — только адресные учебные названия.'),
                   (335,'4. Учебное задание. Не для производства.')]:
        s.text(405,yy,txt,3.2,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Шайба фасонная разрезная',material=R['material'],scale='4:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    if mutation=='bad_stamp_line':s.line((559,400),(559,415),.30)
    if mutation=='fake_org':old(574,409.5,'Учебный образец',2.8)
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0086.step',ROOT/'SPURV-0086.pdf')
