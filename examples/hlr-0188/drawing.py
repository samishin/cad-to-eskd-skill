"""A2, actual HLR and two longitudinal cuts; square hole and open slot."""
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
    s.c.setTitle('СПУРВ.0188 - Палец ступенчатый')
    s.rect(20,5,589,415,.6);projection(s,f,F);projection(s,t,T)
    cut(s,a,A,hatch=mutation!='no_hatch');cut(s,a if mutation=='swap_cut' else b,B)
    s.text(429,36,'А-А',3.5 if mutation=='small_label' else 7);s.text(429,169,'Б-Б' if mutation!='wrong_label' else 'А-А',7)
    s.hd(65,213,24,52,68,'74*' if mutation!='wrong_length' else '75*')
    # Main shaft axes and cut directions. Opposed straight marks on each view.
    for fn in (F,T,A,B):s.center(fn((-9,0)),fn((83,0)),anchors=[fn((0,0)),fn((74,0))])
    if mutation!='missing_cut':
        for q in (T((-10,0)),T((100,0))):mark(s,q,(1,0),(0,1) if mutation=='wrong_cut_direction' else (0,-1),'А')
    for q in (F((-10,0)),F((84,0))):mark(s,q,(1,0),(0,1),'Б')
    # Square hole actual vertices in front projection; independent rotated axes.
    phi=math.radians(30);c,si=math.cos(phi),math.sin(phi);P=F((42,0))
    if mutation!='missing_square_axis':
        for u in ((c,-si),(-si,-c)):
            s.center((P[0]-10*u[0],P[1]-10*u[1]),(P[0]+10*u[0],P[1]+10*u[1]),anchors=[P])
    s.leader(F((42+3*c-3*si,3*si+3*c)),(160,54),(205,54),'Квадрат 6±0,1' if mutation!='wrong_square_side' else 'Квадрат 7±0,1',3.5)
    # Open end slot at right is visible on the top view.
    s.leader(T((60-2.5/math.sqrt(2),2.5/math.sqrt(2))),(170,177),(210,177),'R2,5*' if mutation!='wrong_slot_radius' else 'R3*',3.5)
    s.leader(T((67,-2.5)),(218,266),(248,266),'Паз',4.2)
    s.line((244,220),(213,220),.22);s.line((244,230),(213,230),.22);s.line((244,216),(244,234),.22)
    s.arrow(244,220,0,1);s.arrow(244,230,0,-1);s.dtext(242,225,'5±0,1' if mutation!='wrong_slot_width' else '6±0,1',True)
    # Bottom of the open slot is a real flat surface on A-A.
    rough(s,A((69,7)),(519,47),'1,6' if mutation!='wrong_ra' else '3,2',mutation)
    s.leader(A((61,7)),(480,134),(530,134),'Дно Z=7 мм' if mutation!='wrong_slot_floor' else 'Дно Z=8 мм',3.5)
    # Address the cross-hole section and nominal angle of front square.
    s.leader(B((42+3/math.cos(phi),4)),(462,177),(508,177),'К',4.2)
    cols=[32,96,142,188,234,290];yy=300
    rows=[('Участок','X1, мм','X2, мм','⌀, мм','Примеч.'),('Головка','0','8','40','—'),('Заплечик','8','22','28','—'),('Шейка','22','28','20','—'),('Проточка','28','31','16','—'),('Шейка','31','66','20','—'),('Конец','66','74','24','—')]
    if mutation=='wrong_head':rows[1]=('Головка','0','9','40','—')
    if mutation=='wrong_shoulder':rows[2]=('Заплечик','8','22','29','—')
    if mutation=='wrong_groove':rows[4]=('Проточка','28','31','17','—')
    if mutation=='wrong_groove_end':rows[4]=('Проточка','28','32','16','—')
    if mutation=='wrong_collar':rows[6]=('Конец','66','74','25','—')
    def table(cols,y,rows):
        for x in cols:s.line((x,y),(x,y+10*len(rows)),.55 if x in (cols[0],cols[-1]) else .24)
        for j in range(len(rows)+1):s.line((cols[0],y+10*j),(cols[-1],y+10*j),.55 if j in (0,len(rows)) else .24)
        for j,row in enumerate(rows):
            for i,w in enumerate(row):s.text((cols[i]+cols[i+1])/2,y+7+10*j,w,3.3)
    s.text(161,294,'Осевые координаты участков',4.2);table(cols,yy,rows)
    s.text(32,382,'К: квадратное отверстие сквозь Y;',3.5,False)
    s.text(32,392,'центр X=42 мм, Z=0;' if mutation!='wrong_hole_center' else 'центр X=43 мм, Z=0;',3.5,False)
    s.text(32,402,'сторона под углом 30° к +X.' if mutation!='wrong_hole_angle' else 'сторона под углом 35° к +X.',3.5,False)
    s.text(303,304,'Паз открыт на X=74 мм.',3.5,False)
    s.text(303,314,'Центр дуги X=60 мм, Y=0.' if mutation!='wrong_slot_center' else 'Центр дуги X=61 мм, Y=0.',3.5,False)
    s.text(303,324,'Дно Z=7 мм.',3.5,False)
    s.text(303,338,'X от левого торца.',3.5,False)
    s.text(303,348,'Z вверх на главном виде,',3.5,False)
    s.text(303,358,'Y вверх на виде сверху.',3.5,False)
    notes=['1. * Размеры для справок.',
           '2. Ra 1,6 на дне открытого паза;',
           '   остальные поверхности не нормированы.',
           '3. Учебные отклонения ±0,1 мм, ±0,5°.',
           '4. Учебная геометрия. Не для производства.']
    if mutation=='wrong_tt':notes[3]='3. Учебные отклонения ±0,2 мм, ±0,5°.'
    for i,txt in enumerate(notes):s.text(405,322+8*i,txt,3.3,False)
    if mutation=='unapproved_general_ra':s.rough(530,23,'6,3')
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А2',revision='01',mass_display='')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0188.step',ROOT/'SPURV-0188.pdf')
