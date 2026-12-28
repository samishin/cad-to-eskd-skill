"""A2, actual HLR and two longitudinal cuts; thread as explicit conventional symbol."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops,hlr
from sheet_style import S,U,CAP
from form1_layout import form1
from roughness_symbol import draw_parameter_symbol
def F(p):return (238+2*p[0],91-2*p[1])
def E(p):return (110+2*p[0],91-2*p[1])
def L(p):return (476+2*p[0],91-2*p[1])
def A(p):return (65+2*p[0],231-2*p[1])
def B(p):return (315+2*p[0],231-2*p[1])
def C(p):return (70+p[0],355-p[1])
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
def add(a,b,m):return(a[0]+b[0]*m,a[1]+b[1]*m)
phi=math.atan2(-22,38)
c,si=math.cos(phi),math.sin(phi)
def local_y(y,z):return c*y+si*z
h1=(-20,8);h2=(18,-14)
def render(step,pdf,mutation=None):
    solid=cq.importers.importStep(str(step)).val();f,e,l,a,b,cv=views(solid);s=S(pdf)
    if mutation=='raw_polygonal_end':e=hlr(solid,(1,0,0),(0,1,0))
    s.c.setTitle('СПУРВ.0183 - Стакан фасонный')
    s.rect(20,5,589,415,.6);projection(s,f,F);projection(s,e,E);projection(s,l,L)
    cut(s,a,A,hatch=mutation!='no_hatch');cut(s,a if mutation=='swap_cut' else b,B);cut(s,cv,C)
    s.text(146,163,'А-А',3.5 if mutation=='small_label' else 7);s.text(380,163,'Б-Б' if mutation!='wrong_label' else 'А-А',7);s.text(100,315,'В-В (1:1)',7)
    for fn in (E,L):
        x,y=fn((0,0));s.center((x-70,y),(x+70,y),anchors=[(x,y)]);s.center((x,y-70),(x,y+70),anchors=[(x,y)])
    for fn in (F,A,B):s.center(fn((-5,0)),fn((67 if fn==B else 71,0)),anchors=[fn((0,0))])
    # Cutting traces A: y=0, observer -Y, B: z=0, observer +Z.
    for q in ((110,20),(110,162)):mark(s,q,(0,1),(1,0),'А')
    for q in ((39,91),(181,91)):
        if mutation!='missing_cut':mark(s,q,(1,0),(0,-1) if mutation=='wrong_cut_direction' else (0,1),'Б')
    # Third cut joins both noncentral blind axes on the left end.
    q1=L((-h1[0],h1[1]));q2=L((-h2[0],h2[1]))
    d=(-c,-si);n=(-si,c)
    for q in (add(q1,d,-31),add(q2,d,31)):
        s.line(add(q,d,-2.5),add(q,d,2.5),.65);s.line(add(q,n,-9),q,.22);s.arrow(*q,*n)
        s.text(*add(q,n,-21),'В',7)
    s.center(q1,q2,anchors=[q1,q2])
    for q,rad in ((q1,9),(q2,8)):
        if mutation!='missing_hole_axis' or q!=q2:
            s.center((q[0]-rad,q[1]),(q[0]+rad,q[1]),anchors=[q]);s.center((q[0],q[1]-rad),(q[0],q[1]+rad),anchors=[q])
    s.leader((q1[0]+6,q1[1]),(551,67),(578,67),'Н1',4.2)
    s.leader((q2[0]-5,q2[1]),(410,144),(390,144),'Н2' if mutation!='wrong_hole_label' else 'Н1',4.2)
    # Main overall diameters via true silhouette points; flange axial thickness.
    s.leader(F((3,32)),(224,16),(193,16),'⌀64±0,1' if mutation!='wrong_flange_dia' else '⌀65±0,1',3.5)
    s.leader(F((35,28)),(310,16),(349,16),'⌀56±0,1' if mutation!='wrong_body_dia' else '⌀57±0,1',3.5)
    s.hd(238,254,165,155,155,'8±0,1' if mutation!='wrong_flange_width' else '9±0,1',short=True)
    s.leader(F((60+.2*12,12)),(382,44),(411,44),'Т',4.2)
    # Bore and real channel dimensions (in table; addresses in two physical sections).
    s.leader(A((17,12)),(110,218),(128,218),'П1' if mutation!='wrong_pocket_label' else 'П2',4.2)
    s.leader(A((42,18)),(165,209),(184,209),'П2',4.2)
    rough(s,A((10,-4)),(37,278),'1,6' if mutation!='wrong_ra' else '3,2',mutation)
    # Channel wall y=20 appears as upper edge in B.
    s.leader(B((44,20)),(415,202),(432,202),'К',4.2)
    s.leader(C((7,local_y(*h1))),(146,386),(162,386),'Н1',3.5)
    s.leader(C((11,local_y(*h2))),(145,324),(162,324),'Н2',3.5)
    # Tables constrain actual X, bore diameters and independent channel geometry.
    cols=[457,493,524,555,587];yy=181
    rows=[('Элем.','X1','X2','⌀, мм'),('П1','10','32','24'),('П2','32','Т','36'),('К','20','Т','—')]
    if mutation=='wrong_bottom':rows[1]=('П1','11','32','24')
    if mutation=='wrong_step':rows[1]=('П1','10','33','24')
    if mutation=='wrong_small_bore':rows[1]=('П1','10','32','25')
    if mutation=='wrong_large_bore':rows[2]=('П2','32','Т','37')
    if mutation=='wrong_channel_start':rows[3]=('К','21','Т','—')
    def table(cols,y,rows):
        for x in cols:s.line((x,y),(x,y+10*len(rows)),.55 if x in (cols[0],cols[-1]) else .24)
        for j in range(len(rows)+1):s.line((cols[0],y+10*j),(cols[-1],y+10*j),.55 if j in (0,len(rows)) else .24)
        for j,row in enumerate(rows):
            for i,w in enumerate(row):s.text((cols[i]+cols[i+1])/2,y+7+10*j,w,3.3)
    s.text(522,177,'Осевые координаты, мм',3.5);table(cols,yy,rows)
    s.text(457,230,'К: Y=10...20 мм;' if mutation!='wrong_channel_y' else 'К: Y=10...21 мм;',3.3,False)
    s.text(457,238,'Z=-3...3 мм.' if mutation!='wrong_channel_z' else 'Z=-4...3 мм.',3.3,False)
    s.text(457,246,'Т: X=60+0,2·Z, мм.' if mutation!='wrong_mouth' else 'Т: X=60-0,2·Z, мм.',3.3,False)
    s.text(457,254,'Угол Т к торцу 11,31°*.',3.3,False)
    s.text(457,262,'Паз К совмещён с П1, П2.',3.3,False)
    cc=[168,209,249,289,329,369];rr=[('Элем.','Y, мм','Z, мм','⌀, мм','Глуб., мм'),('Н1','-20','8','6','7'),('Н2','18','-14','5','11')]
    if mutation=='wrong_blind1_pos':rr[1]=('Н1','-21','8','6','7')
    if mutation=='wrong_blind2_pos':rr[2]=('Н2','18','-13','5','11')
    if mutation=='wrong_blind1_depth':rr[1]=('Н1','-20','8','6','8')
    if mutation=='wrong_blind2_depth':rr[2]=('Н2','18','-14','5','12')
    if mutation=='wrong_blind_dia':rr[2]=('Н2','18','-14','6','11')
    s.text(268,304,'Глухие каналы от X=0',4.2);table(cc,310,rr)
    s.text(168,351,'Дно Н1, Н2 плоское.',3.5,False)
    s.text(168,361,'X от левого торца.',3.5,False)
    s.text(168,371,'Y вправо на виде справа,',3.5,False)
    s.text(168,381,'Z вверх на главном виде.',3.5,False)
    notes=['1. * Размеры для справок.',
           '2. Ra 1,6 на дне П1;',
           '   остальные поверхности не нормированы.',
           '3. Учебные отклонения ±0,1 мм, ±0,5°.',
           '4. Учебная геометрия. Не для производства.']
    if mutation=='wrong_tt':notes[3]='3. Учебные отклонения ±0,2 мм, ±0,5°.'
    for i,txt in enumerate(notes):s.text(405,322+8*i,txt,3.3,False)
    if mutation=='unapproved_general_ra':s.rough(530,23,'6,3')
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А2',revision='01',mass_display='')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0183.step',ROOT/'SPURV-0183.pdf')
