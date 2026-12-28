"""A2, actual HLR and two longitudinal cuts; thread as explicit conventional symbol."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from roughness_symbol import draw_parameter_symbol
def F(p):return (65+2*p[0],92-2*p[1])
def T(p):return (65+2*p[0],225-2*p[1])
def A(p):return (355+2*p[0],92-2*p[1])
def B(p):return (355+2*p[0],225-2*p[1])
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
    s.text(q[0]-14*n[0],q[1]-14*n[1]-1+(5 if n[1]<0 else 0),t,7)
def rough(s,tip,el,v,mutation=None):
    s.line(tip,el,.22);dx,dy=tip[0]-el[0],tip[1]-el[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m)
    if mutation in ('bad_local_scale','bad_local_stroke'):draw_parameter_symbol(s,el,value='Ra '+v,scale=1.5 if mutation=='bad_local_scale' else 1.,stroke_override=.33 if mutation=='bad_local_stroke' else None)
    else:s.rough(*el,v)
def render(step,pdf,mutation=None):
    f,t,a,b=views(cq.importers.importStep(str(step)).val());s=S(pdf)
    s.c.setTitle('СПУРВ.0169 - Вал конический')
    s.rect(20,5,589,415,.6);projection(s,f,F);projection(s,t,T)
    cut(s,a,A,hatch=mutation!='no_hatch');cut(s,a if mutation=='swap_cut' else b,B)
    s.text(435,36,'А-А',3.5 if mutation=='small_label' else 7);s.text(435,169,'Б-Б' if mutation!='wrong_label' else 'А-А',7)
    s.hd(65,225,24,56,60,'80*' if mutation!='wrong_length' else '81*')
    for fn in (F,T,A,B):s.center(fn((-9,0)),fn((89,0)),anchors=[fn((0,0)),fn((80,0))])
    if mutation!='missing_axis':
        for q in (T((-18.5,0)),T((90,0))):mark(s,q,(1,0),(0,1) if mutation=='wrong_cut_direction' else (0,-1),'А')
    for q in (F((-10,0)),F((90,0))):mark(s,q,(1,0),(0,1),'Б')
    # Slot is open left; top view actual semicircle at center X10.
    s.leader(T((10+4/math.sqrt(2),4/math.sqrt(2))),(112,175),(158,175),'R4*' if mutation!='wrong_slot_radius' else 'R5*',3.5)
    s.hd(65,93,278,233,225,'14*')
    # Direct slot width between side walls, offset to left of part.
    s.line((37,217),(65,217),.22);s.line((37,233),(65,233),.22);s.line((37,217),(37,233),.22)
    s.arrow(37,217,0,-1);s.arrow(37,233,0,1);s.dtext(35,225,'8±0,1' if mutation!='wrong_slot_width' else '9±0,1',True)
    # Cones are nonidentical and actually opposite-facing; angles are reference, measured from axis.
    s.leader(F((26,14)),(130,42),(164,42),'К1',4.2)
    s.leader(F((57,13)),(191,42),(224,42),'К2',4.2)
    rough(s,A((26,14)),(393,35),'1,6' if mutation!='wrong_cone1_ra' else '3,2',mutation)
    rough(s,A((57,-13)),(485,155),'3,2' if mutation!='wrong_cone2_ra' else '1,6')
    # Dimensions use a table of stations and diameters defining both cone endpoints.
    cols=[32,77,116,155,194,233,290];y0=300
    rows=[('Участок','X1, мм','X2, мм','⌀1, мм','⌀2, мм','α*, град'),
          ('Шейка','0','18','36','36','—'),('К1','18','34','36','20','26,565'),
          ('Шейка','34','52','20','20','—'),('К2','52','62','20','32','30,964'),
          ('Проточка','62','66','24','24','—'),('Шейка','66','80','32','32','—')]
    if mutation=='wrong_cone1_angle':rows[2]=(*rows[2][:-1],'25')
    if mutation=='wrong_cone2_angle':rows[4]=(*rows[4][:-1],'26,565')
    if mutation=='wrong_cone1_dia':rows[2]=('К1','18','34','35','20','26,565')
    if mutation=='wrong_cone2_end':rows[4]=('К2','52','63','20','32','30,964')
    if mutation=='wrong_relief':rows[5]=('Проточка','62','66','25','25','—')
    for x in cols:s.line((x,y0),(x,y0+70),.55 if x in (cols[0],cols[-1]) else .24)
    for j in range(8):s.line((cols[0],y0+10*j),(cols[-1],y0+10*j),.55 if j in (0,7) else .24)
    for j,row in enumerate(rows):
        for i,v in enumerate(row):s.text((cols[i]+cols[i+1])/2,y0+7+10*j,v,3.3)
    s.text(161,294,'Координаты и диаметры участков',4.2)
    # Slot location with mathematically sufficient coordinates.
    s.text(32,382,'Паз: центр дуги X=10 мм; Y=0.',3.5,False)
    s.text(32,392,'Дно Z=13 мм; открытый торец X=0.' if mutation!='wrong_slot_depth' else 'Дно Z=14 мм; открытый торец X=0.',3.5,False)
    s.text(32,402,'X от левого торца; ось вала Y=Z=0.',3.5,False)
    notes=['1. * Размеры для справок.',
           '2. α — угол образующей конуса к оси.',
           '3. Ra 1,6 на К1; Ra 3,2 на К2.',
           '    Остальные поверхности не нормированы.',
           '4. Учебные отклонения ±0,1 мм.',
           '5. Учебная геометрия. Не для производства.']
    if mutation=='wrong_tt':notes[4]='4. Учебные отклонения ±0,2 мм.'
    for i,txt in enumerate(notes):s.text(405,314+8*i,txt,3.3,False)
    if mutation=='unapproved_general_ra':s.rough(530,23,'6,3')
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А2',revision='01',mass_display='')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0169.step',ROOT/'SPURV-0169.pdf')
