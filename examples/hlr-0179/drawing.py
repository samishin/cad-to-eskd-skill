"""A2, actual HLR and two longitudinal cuts; thread as explicit conventional symbol."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops,pol
from sheet_style import S,U,CAP
from form1_layout import form1
from roughness_symbol import draw_parameter_symbol
def F(p):return (62+5*p[0],154-5*p[1])
def A(p):return (315+5*p[0],105-5*p[1])
def B(p):return (315+5*p[0],235-5*p[1])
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
def polar(r,phi):p=pol(r,phi);return (p.x,p.y)
def add(a,b,m):return(a[0]+b[0]*m,a[1]+b[1]*m)
def render(step,pdf,mutation=None):
    f,a,b=views(cq.importers.importStep(str(step)).val());s=S(pdf)
    s.c.setTitle('СПУРВ.0179 - Сектор фасонный')
    s.rect(20,5,589,415,.6);projection(s,f,F)
    cut(s,a,A,hatch=mutation!='no_hatch');cut(s,a if mutation=='swap_cut' else b,B)
    s.text(445,33,'А-А',3.5 if mutation=='small_label' else 7);s.text(445,163,'Б-Б' if mutation!='wrong_label' else 'А-А',7)
    O=F((0,0));s.center((45,154),(277,154),anchors=[O]);s.center((62,143),(62,165),anchors=[O])
    s.text(54,149,'О',4.2);s.text(284,152,'X',4.2)
    for phi,label in ((0,'А'),(30,'Б')):
        rad=math.radians(phi);d=(math.cos(rad),-math.sin(rad));n=(-math.sin(rad),-math.cos(rad))
        if phi:s.center(add(O,d,0),add(O,d,205),anchors=[O])
        if mutation=='missing_cut' and label=='А':continue
        for r in (9,42):
            q=add(O,d,5*r);s.line(add(q,d,-2.5),add(q,d,2.5),.65);s.line(add(q,n,-9),q,.22)
            nn=(-n[0],-n[1]) if mutation=='wrong_cut_direction' and label=='Б' else n
            s.arrow(*q,*nn);s.text(*add(q,n,-23),label,7)
    # Three exact radius leaders, sector theoretical center O.
    s.leader(F(polar(16,-20)),(88,203),(34,203),'R16±0,1' if mutation!='wrong_inner' else 'R17±0,1',3.5)
    s.leader(F(polar(32,7.5)),(276,126),(309,126),'R32±0,1' if mutation!='wrong_root' else 'R33±0,1',3.5)
    s.leader(F(polar(38,-15)),(273,220),(308,220),'R38±0,1' if mutation!='wrong_tip' else 'R39±0,1',3.5)
    h1=polar(24,-30);h2=polar(24,30)
    for center,rad in ((F(h1),13),(F(h2),23)):
        if mutation!='missing_hole_axis' or center!=F(h2):
            s.center((center[0]-rad,center[1]),(center[0]+rad,center[1]),anchors=[center])
            s.center((center[0],center[1]-rad),(center[0],center[1]+rad),anchors=[center])
    s.center((435,169),(435,242),anchors=[(435,205)])
    s.leader(F((h1[0]-2,h1[1])),(112,250),(66,250),'Н1',4.2)
    s.leader(F((h2[0]-4,h2[1])),(93,64),(39,64),'Н2' if mutation!='wrong_hole_label' else 'Н1',4.2)
    # Thickness directly measurable on axial section; depth is named at floor of CB.
    s.vd(525,45,105,505,505,'12±0,1' if mutation!='wrong_thickness' else '13±0,1')
    rough(s,B((27,9)),(482,264),'1,6' if mutation!='wrong_ra' else '3,2',mutation)
    s.leader(B((21,9)),(374,249),(324,249),'Глубина 3±0,1' if mutation!='wrong_cb_depth' else 'Глубина 4±0,1',3.5)
    # The flank recipe defines every one of 14 straight sides and all crest/root arcs.
    cols=[32,142,220,310];yy=300
    rows=[('Параметр','Значение','Ед.'),('Начало сектора','-55','град'),('Конец сектора','55','град'),('Углы центров','-45...45','град'),('Шаг углов','15','град'),('Полуугол основания','5','град'),('Полуугол вершины','2,5','град')]
    if mutation=='wrong_start':rows[1]=('Начало сектора','-54','град')
    if mutation=='wrong_end':rows[2]=('Конец сектора','54','град')
    if mutation=='wrong_tooth_angle':rows[3]=('Углы центров','-44...45','град')
    if mutation=='wrong_step':rows[4]=('Шаг углов','16','град')
    if mutation=='wrong_root_half':rows[5]=('Полуугол основания','4','град')
    if mutation=='wrong_tip_half':rows[6]=('Полуугол вершины','3','град')
    def table(cols,y,rows):
        for x in cols:s.line((x,y),(x,y+10*len(rows)),.55 if x in (cols[0],cols[-1]) else .24)
        for j in range(len(rows)+1):s.line((cols[0],y+10*j),(cols[-1],y+10*j),.55 if j in (0,len(rows)) else .24)
        for j,row in enumerate(rows):
            for i,w in enumerate(row):s.text((cols[i]+cols[i+1])/2,y+7+10*j,w,3.3)
    s.text(32,294,'Параметры фасонного контура',4.2,False);table(cols,yy,rows)
    s.text(32,382,'Углы от +X относительно О, против часовой стрелки.',3.5,False)
    s.text(32,392,'Семь зубьев: вершины R38, впадины R32.',3.5,False)
    s.text(32,402,'Боковые стороны — прямые хорды между точками.',3.5,False)
    cc=[324,363,412,462,511,583];rr=[('Элемент','r, мм','φ, град','⌀, мм','Цековка ⌀'),('Н1','24','-30','4','—'),('Н2','24','30','5','8')]
    if mutation=='wrong_hole1':rr[1]=('Н1','24','-29','4','—')
    if mutation=='wrong_hole2':rr[2]=('Н2','25','30','5','8')
    if mutation=='wrong_hole_dia':rr[2]=('Н2','24','30','6','8')
    if mutation=='wrong_cb_dia':rr[2]=('Н2','24','30','5','9')
    s.text(453,278,'Отверстия сквозные',4.2);table(cc,283,rr)
    notes=['1. Контур неэвольвентный, ненормативный.',
           '2. Ra 1,6 на дне цековки Н2;',
           '   остальные поверхности не нормированы.',
           '3. Учебные отклонения ±0,1 мм, ±0,5°.',
           '4. Учебная геометрия. Не для производства.']
    if mutation=='wrong_tt':notes[3]='3. Учебные отклонения ±0,2 мм, ±0,5°.'
    for i,txt in enumerate(notes):s.text(405,322+8*i,txt,3.3,False)
    if mutation=='unapproved_general_ra':s.rough(530,23,'6,3')
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=R['name'],material='',scale='5:1',page_format='А2',revision='01',mass_display='')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0179.step',ROOT/'SPURV-0179.pdf')
