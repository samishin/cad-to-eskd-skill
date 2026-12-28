"""A2, actual HLR and two longitudinal cuts; thread as explicit conventional symbol."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from roughness_symbol import draw_parameter_symbol
def F(p):return (65+2*p[0],95-2*p[1])
def E(p):return (310+2*p[0],95-2*p[1])
def A(p):return (65+2*p[0],231-2*p[1])
def B(p):return (385+2*p[0],231-2*p[1])
def projection(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def cut(s,g,fn,hatch=True):
    path=s.c.beginPath()
    for loop in closed_loops(g['section']):
        p=[fn(q) for q in loop];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    if hatch:
        s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
        for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
        s.c.restoreState()
    projection(s,g['full'],fn)
def mark(s,q,u,n,t):
    s.line((q[0]-2.5*u[0],q[1]-2.5*u[1]),(q[0]+2.5*u[0],q[1]+2.5*u[1]),.65)
    s.line((q[0]-9*n[0],q[1]-9*n[1]),q,.22);s.arrow(*q,*n)
    s.text(q[0]-14*n[0],q[1]-14*n[1]-1,t,7)
def rough(s,tip,el,v,mutation=None):
    s.line(tip,el,.22);dx,dy=tip[0]-el[0],tip[1]-el[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m)
    if mutation in ('bad_local_scale','bad_local_stroke'):draw_parameter_symbol(s,el,value='Ra '+v,scale=1.5 if mutation=='bad_local_scale' else 1.,stroke_override=.33 if mutation=='bad_local_stroke' else None)
    else:s.rough(*el,v)
def thread(s,fn,mutation=None):
    # ГОСТ 2.311: thin inner-diameter lines, symbolic paper gap 1.2 mm.
    # Chamfer intersection x=55.6, not a measured minor diameter.
    rr=9.4 if mutation!='wrong_thread_gap' else 9.8
    for sign in (-1,1):
        if mutation!='missing_thread_line' or sign!=1:
            s.line(fn((34,sign*rr)),fn((55.6 if mutation!='wrong_thread_extent' else 54,sign*rr)),.22)
        if mutation!='missing_thread_boundary':s.line(fn((34,sign*rr)),fn((34,sign*10)),.6)
def render(step,pdf,mutation=None):
    solid=cq.importers.importStep(str(step)).val();f,e,a,b=views(solid);s=S(pdf)
    s.c.setTitle('СПУРВ.0161 - Винт сферический')
    s.rect(20,5,589,415,.6);projection(s,f,F);projection(s,e,E)
    cut(s,a,A,hatch=mutation!='no_hatch');cut(s,a if mutation=='swap_cut' else b,B)
    for fn in (F,A,B):thread(s,fn,mutation)
    s.text(310,31,'В',7);s.text(141,178,'А-А',3.5 if mutation=='small_label' else 7);s.text(461,178,'Б-Б' if mutation!='wrong_label' else 'А-А',7)
    s.hd(65,217,24,59,95,'76*' if mutation!='wrong_length' else '75*')
    s.hd(133,177,49,75,77,'22*')
    # Thread nominal designation always on a diameter dimension line.
    s.line((153,75),(153,115),.22);s.arrow(153,75,0,-1);s.arrow(153,115,0,1)
    s.dtext(151,95,'M20×1,5' if mutation!='wrong_thread_pitch' else 'M20×2',True)
    # Main shaft centerline interrupted around the diameter annotation.
    for l,r in ((55,145),(160,227)):s.center((l,95),(r,95))
    for fn in (A,B):s.center(fn((-5,0)),fn((81,0)),anchors=[fn((0,0)),fn((76,0))])
    s.line((37,95),(52,95),.22);s.arrow(52,95,1,0);s.text(39,90,'В',7)
    s.center((269,95),(351,95),anchors=[(310,95)])
    if mutation!='missing_axis':s.center((310,54),(310,136),anchors=[(310,95)])
    # On end view from left: A-A is vertical section through Z, looking +Y;
    # B-B horizontal through Y, looking -Z. Distinct axes and cuts.
    for y in (50,140):mark(s,(310,y),(0,1),(-1,0),'А')
    for x in (264,356):mark(s,(x,95),(1,0),(0,1),'Б')
    # Torцевой захват branches explicitly addressable in end view.
    s.leader(E((-10,0)),(277,144),(253,144),'П1',4.2)
    s.leader(E((0,7)),(344,54),(366,54),'П2' if mutation!='wrong_recess_label' else 'П1',4.2)
    # Spherical tip radius at a real arc, no functional claim.
    q=A((68+8/math.sqrt(2),8/math.sqrt(2)))
    s.leader(q,(232,199),(277,199),'Сфера R8±0,1' if mutation!='wrong_sphere_radius' else 'Сфера R9±0,1',3.5)
    rough(s,A((68+8/math.sqrt(2),-8/math.sqrt(2))),(240,263),'1,6' if mutation!='wrong_sphere_ra' else '3,2',mutation)
    # Separate groove-bottom roughness; both floors specified by author.
    rough(s,F((24,11)),(108,43),'3,2' if mutation!='wrong_groove_ra' else '1,6')
    # Actual chamfer on right of the threaded region, length includes chamfer.
    # ГОСТ 2.307-2011, п.5.44, рис.56: depicted chamfer has 2 mm
    # paper span; use its actual axial endpoints, independent of thread length.
    label='1±0,1×45°±0,5°' if mutation!='wrong_chamfer' else '2±0,1×45°±0,5°'
    if mutation=='chamfer_legacy_leader':
        s.leader(A((55.5,9.5)),(181,187),(222,187),label,3.5)
    else:
        xa,xb,ya,yb=175,177,211,213
        if mutation=='chamfer_wrong_span':xb=178
        if mutation=='chamfer_wrong_witness':yb=215
        s.line((xa,ya),(xa,185),.22)
        if mutation!='chamfer_missing_witness':s.line((xb,yb),(xb,185),.22)
        s.line((164,187),(222,187),.6 if mutation=='chamfer_wrong_stroke' else .22)
        s.arrow(xa,187,-1 if mutation=='chamfer_wrong_arrow' else 1,0)
        if mutation!='chamfer_missing_arrow':s.arrow(xb,187,-1,0)
        if mutation!='chamfer_missing_number':s.text(176 if mutation=='chamfer_wrong_text_position' else 201,184.8,label,2.5 if mutation=='chamfer_wrong_font' else 3.5)
    # Interval and diameter table; thread field not invented.
    s.text(161,294,'Осевые координаты участков',4.2)
    cols=[32,96,142,188,234,290];y0=300
    for x in cols:s.line((x,y0),(x,y0+90),.55 if x in (cols[0],cols[-1]) else .24)
    for j in range(10):s.line((cols[0],y0+10*j),(cols[-1],y0+10*j),.55 if j in (0,9) else .24)
    rows=[('Участок','X1, мм','X2, мм','⌀, мм','Примеч.'),('Головка','0','16','36','—'),
          ('Шейка','16','22','26','—'),('Проточка 1','22','26','22','—'),('Шейка','26','34','26','—'),
          ('Резьба','34','56','20*','Условно'),('Проточка 2','56','59','14','—'),('Шейка','59','68','16','—'),
          ('Полусфера','68','76','16*','R8*')]
    if mutation=='wrong_groove1':rows[3]=('Проточка 1','22','27','22','—')
    if mutation=='wrong_groove2':rows[6]=('Проточка 2','56','59','15','—')
    if mutation=='wrong_thread_length':rows[5]=('Резьба','34','55','20*','Условно')
    if mutation=='wrong_sphere_center':rows[8]=('Полусфера','69','76','16*','R8*')
    for j,row in enumerate(rows):
        for i,txt in enumerate(row):s.text((cols[i]+cols[i+1])/2,y0+7+10*j,txt,3.3)
    # Special cross recess is visible on end view and both actual cuts.
    s.text(346,294,'Торцевой захват',4.2)
    cc=[300,325,360,394];yy=300
    for x in cc:s.line((x,yy),(x,yy+30),.55 if x in (cc[0],cc[-1]) else .24)
    for j in range(4):s.line((cc[0],yy+10*j),(cc[-1],yy+10*j),.55 if j in (0,3) else .24)
    rr=[('Паз','L, мм','b, мм'),('П1','20','5'),('П2','14','7')]
    if mutation=='wrong_recess_width':rr[2]=('П2','14','8')
    for j,row in enumerate(rr):
        for i,txt in enumerate(row):s.text((cc[i]+cc[i+1])/2,yy+7+10*j,txt,3.3)
    s.text(300,338,'Глубина П1: 3 мм;' if mutation!='wrong_recess_depth' else 'Глубина П1: 4 мм;',3.3,False)
    s.text(300,346,'глубина П2: 5 мм.',3.3,False)
    s.text(300,354,'П1 вдоль Y, П2 вдоль Z.',3.3,False)
    s.text(300,362,'Центры на общей оси.',3.3,False)
    s.text(32,400,'X от левого торца; Z вверх на главном виде.',3.5,False)
    s.text(32,408,'+Y влево, +Z вверх на виде В.',3.5,False)
    notes=['1. * Размеры для справок.',
           '2. M20×1,5 условно: цилиндр X=34...55;',
           '    длина 22 мм до торца фаски X=56.',
           '    Поле допуска, профиль витков не заданы.',
           '    STEP: винтовых поверхностей нет.',
           '3. Ra 1,6 на сфере; Ra 3,2 на дне проточек.',
           '    Остальные поверхности не нормированы.',
           '4. Учебные отклонения ±0,1 мм, углов ±0,5°.',
           '5. Учебная геометрия. Не для производства.']
    if mutation=='wrong_thread_field':notes[3]='    Поле допуска 6g, профиль витков не заданы.'
    if mutation=='wrong_tt':notes[7]='4. Учебные отклонения ±0,2 мм, углов ±0,5°.'
    for i,txt in enumerate(notes):s.text(405,294+8*i,txt,3.3,False)
    if mutation=='unapproved_general_ra':s.rough(530,23,'6,3')
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А2',revision='01',mass_display='')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0161.step',ROOT/'SPURV-0161.pdf')
