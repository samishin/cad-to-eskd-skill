"""A2, actual HLR and two longitudinal cuts; thread as explicit conventional symbol."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from roughness_symbol import draw_parameter_symbol
def F(p):return (145+2*p[0],124-2*p[1])
def T(p):return (145+2*p[0],253-2*p[1])
def A(p):return (433+2*p[0],110-2*p[1])
def B(p):return (433+2*p[0],225-2*p[1])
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
phi=math.radians(25);C=F((5,-3));u=(math.cos(phi),-math.sin(phi));v=(-math.sin(phi),-math.cos(phi))
def pt(p,d,k):return(p[0]+d[0]*k,p[1]+d[1]*k)
def render(step,pdf,mutation=None):
    f,t,a,b=views(cq.importers.importStep(str(step)).val());s=S(pdf)
    s.c.setTitle('СПУРВ.0175 - Кулачок дисковый')
    s.rect(20,5,589,415,.6);projection(s,f,F);projection(s,t,T)
    cut(s,a,A,hatch=mutation!='no_hatch');cut(s,a if mutation=='swap_cut' else b,B)
    s.text(433,51,'А-А',3.5 if mutation=='small_label' else 7);s.text(433,166,'Б-Б' if mutation!='wrong_label' else 'А-А',7)
    O=F((0,0))
    s.center((51,O[1]),(239,O[1]),anchors=[O]);s.center((O[0],30),(O[0],218),anchors=[O])
    s.text(243,122,'X',4.2);s.text(149,29,'Y',4.2)
    s.text(139,118,'О',3.5)
    s.text(C[0]+5,C[1]+1,'С',4.2)
    # Ellipse axes denote the exact same inclined cutting planes.
    for d,n,label in ((u,v,'А'),(v,(-u[0],-u[1]),'Б')):
        # Each line through C; bounded endpoints outside material.
        s.center(pt(C,d,-100),pt(C,d,100),anchors=[C])
        if mutation=='missing_cut' and label=='А':continue
        for sign in (-1,1):
            q=pt(C,d,108*sign);tail=pt(q,n,-9)
            s.line(pt(q,d,-2.5),pt(q,d,2.5),.65);s.line(tail,q,.22)
            nn=(-n[0],-n[1]) if mutation=='wrong_cut_direction' and label=='А' else n
            s.arrow(*q,*nn);label_pt=pt(q,n,-18);s.text(*label_pt,label,7)
    # Actual diameter and hole addresses on the plan.
    s.leader(F((-44/math.sqrt(2),-44/math.sqrt(2))),(42,220),(100,220),'⌀88±0,1' if mutation!='wrong_dia' else '⌀89±0,1',3.5)
    s.leader(F((6/math.sqrt(2),6/math.sqrt(2))),(180,70),(219,70),'⌀12±0,1' if mutation!='wrong_bore' else '⌀13±0,1',3.5)
    s.leader(F((-36.5,13)),(43,83),(30,83),'Н1',4.2)
    s.leader(F((32,-27)),(236,212),(265,212),'Н2' if mutation!='wrong_hole_label' else 'Н1',4.2)
    s.vd(245,253,281,233,233,'14±0,1' if mutation!='wrong_thickness' else '15±0,1')
    s.center((145,247),(145,287),anchors=[(145,267)])
    # Groove floor on A-A, true major-axis floor spans u=24..30.
    rough(s,A((27,10)),(510,140),'1,6' if mutation!='wrong_ra' else '3,2',mutation)
    # Width variable by direction; depth is independent of ellipse semiaxes.
    s.leader(B((18,10)),(490,260),(567,260),'Глубина 4±0,1' if mutation!='wrong_depth' else 'Глубина 5±0,1',3.5)
    s.text(433,280,'Дно паза Z=10 мм*',3.5)
    # Face geometry fully constrained by two ellipses sharing C and axes.
    cols=[32,90,145,200,255,310];yy=300
    rows=[('Граница','a, мм','b, мм','Центр','φ, град'),('Наружная','30','21','С','25'),('Внутренняя','24','15','С','25')]
    if mutation=='wrong_outer_a':rows[1]=('Наружная','31','21','С','25')
    if mutation=='wrong_outer_b':rows[1]=('Наружная','30','22','С','25')
    if mutation=='wrong_inner_a':rows[2]=('Внутренняя','25','15','С','25')
    if mutation=='wrong_inner_b':rows[2]=('Внутренняя','24','16','С','25')
    if mutation=='wrong_phi':rows[2]=('Внутренняя','24','15','С','20')
    def table(cols,y,rows):
        for x in cols:s.line((x,y),(x,y+10*len(rows)),.55 if x in (cols[0],cols[-1]) else .24)
        for j in range(len(rows)+1):s.line((cols[0],y+10*j),(cols[-1],y+10*j),.55 if j in (0,len(rows)) else .24)
        for j,row in enumerate(rows):
            for i,w in enumerate(row):s.text((cols[i]+cols[i+1])/2,y+7+10*j,w,3.3)
    s.text(171,294,'Параметры эллиптических границ',4.2);table(cols,yy,rows)
    cc=[32,86,142,198,254,310];rr=[('Элемент','X, мм','Y, мм','⌀, мм','Глубина'),('С','5','-3','—','—'),('Н1','-34','13','5','Сквоз.'),('Н2','29','-27','6','Сквоз.')]
    if mutation=='wrong_C':rr[1]=('С','6','-3','—','—')
    if mutation=='wrong_hole1':rr[2]=('Н1','-33','13','5','Сквоз.')
    if mutation=='wrong_hole2':rr[3]=('Н2','29','-26','6','Сквоз.')
    if mutation=='wrong_hole_dia':rr[3]=('Н2','29','-27','5','Сквоз.')
    s.text(171,339,'Координаты центров от О',4.2);table(cc,345,rr)
    s.text(32,398,'a, b — полуоси эллипса; φ от +X к +Y.',3.5,False)
    s.text(32,408,'Z от нижнего торца; О — ось диска.',3.5,False)
    notes=['1. * Размеры для справок.',
           '2. Дорожка — между двумя эллипсами.',
           '   Нормальная ширина не постоянна.',
           '3. Ra 1,6 на дне паза; остальные',
           '   поверхности не нормированы.',
           '4. Учебные отклонения ±0,1 мм, ±0,5°.',
           '5. Учебная геометрия. Не для производства.']
    if mutation=='wrong_tt':notes[5]='4. Учебные отклонения ±0,2 мм, ±0,5°.'
    for i,txt in enumerate(notes):s.text(405,304+8*i,txt,3.3,False)
    if mutation=='unapproved_general_ra':s.rough(530,23,'6,3')
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А2',revision='01',mass_display='')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0175.step',ROOT/'SPURV-0175.pdf')
