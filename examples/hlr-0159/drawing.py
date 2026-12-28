"""One A2 civil spindle: genuine HLR and two sectioned projections."""
import math,cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from drawing_numbers import deviation_display
def dev(hi,lo=0,fit=False):
    a=deviation_display(hi,lo,with_fit=fit);return a['upper'],a['lower']
def front(p):return (175+2*p[0],105-2*p[1])
def top(p):return (175+2*p[0],245-2*p[1])
def Right(p):return (90+2*p[0],105-2*p[1])
def A(p):return (432+2*p[0],105-2*p[1])
def B(p):return (432+2*p[0],235-2*p[1])
def C(p):return (60+p[0],225-p[1])
def D(p):return (140+p[0],310-p[1])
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
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState()
def cut(s,g,fn,mut=False):
    if not mut:hatching(s,g,fn)
    outline(s,g['full'],fn)
def mark(s,x,y,t,direction,horizontal,label):
    if horizontal:
        s.line((x-2.5,y),(x+2.5,y),.65);s.line((x,y-direction*9),(x,y),.22);s.arrow(x,y,0,direction);s.text(x,y-direction*17,t,label)
    else:
        s.line((x,y-2.5),(x,y+2.5),.65);s.line((x-direction*9,y),(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*15,y+2,t,label)
def rough(s,x,y,val):
    s.rough(x,y,val);s.line((x-2.5,y-4),(x+2.3,y-4),.22)
def rough_lead(s,tip,end,val):
    x,y=end;b=(x+30,y) if tip[0]>x else (x-9,y);s.line(b,tip,.22);s.line(b,end,.22)
    d=(tip[0]-b[0],tip[1]-b[1]);m=math.hypot(*d);s.arrow(*tip,d[0]/m,d[1]/m);rough(s,*end,val)
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0159','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def general_ra(s,mutation=None):
    k=1 if mutation=='wrong_general_ra_scale' else 1.5
    w=.22 if mutation=='wrong_general_ra_width' else .22*k
    x,y=519,20
    def p(a,b):return (x+k*a,y-k*b)
    for a,b in [((-2.5,4),(0,0)),((0,0),(4.5,7.8)),((4.5,7.8),(24,7.8))]:s.line(p(*a),p(*b),w)
    s.text(x+5*k,y-2.7*k,'Ra 6,3',3.5*k,False)
    s.text(563,17,'(',4.5);s.text(581,17,')',4.5)
    k=1.5 if mutation=='wrong_bracket_ra_scale' else 1
    x,y=570,20
    def q(a,b):return (x+k*a,y-k*b)
    for a,b in [((-2.5,4),(0,0)),((0,0),(4.5,7.8))]:s.line(q(*a),q(*b),.22*k)
def section_only(s,g,fn,mut=False):
    if not mut:hatching(s,g,fn)
    for row in closed_loops(g['section']):
        for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0159 - Адаптер многогранный')
    solid=cq.importers.importStep(str(step)).val();f,t,right,a,b,c,d=views(solid)
    s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top);outline(s,right,Right)
    cut(s,a,A,mutation=='no_A_hatch')
    if mutation=='B_full_cut':cut(s,b,B)
    else:section_only(s,b,B,mutation=='no_B_hatch')
    cut(s,c,C,mutation=='no_C_hatch');cut(s,d,D,mutation=='no_D_hatch')
    label=5 if mutation=='small_labels' else 7
    s.text(432,43,'А-А',label);s.text(432,184,'Б-Б',label)
    s.text(100,190,'В-В',label);s.text(121,190,'(1:1)',3.5)
    s.text(100,275,'Г-Г',label);s.text(121,275,'(1:1)',3.5)
    X=lambda x:175+2*x;Z=lambda z:105-2*z;T=lambda y:245-2*y
    s.hd(X(0),X(80),27,Z(24),Z(15),'80±0,2')
    s.hd(X(0),X(16),40,Z(24),Z(24),'16±0,1' if mutation!='wrong_flange_length' else '17±0,1')
    s.hd(X(60),X(80),40,Z(18),Z(15),'20±0,1' if mutation!='wrong_step_x' else '21±0,1')
    s.line((X(60),Z(18)),(349,Z(18)),.22);s.line((X(80),Z(15)),(349,Z(15)),.22)
    s.line((347,60),(347,81),.22);s.arrow(347,Z(18),0,1);s.arrow(347,Z(15),0,-1);s.line((347,60),(367,60),.22);s.text(357,58,'3±0,1' if mutation!='wrong_step_z' else '4±0,1')
    # Two independent transverse openings, each labeled on its own true perpendicular view.
    cx,cy=front((32,2));s.center((cx-11,cy),(cx+11,cy),anchors=[(cx,cy)]);s.center((cx,cy-11),(cx,cy+11),anchors=[(cx,cy)])
    tip=front((32+3.5/math.sqrt(2),2+3.5/math.sqrt(2)));s.leader(tip,(257,84),(286,84),'К1 ⌀7±0,1' if mutation!='wrong_channel1_d' else 'К1 ⌀8±0,1')
    rough_lead(s,front((32-3.5/math.sqrt(2),2-3.5/math.sqrt(2))),(250,124),'1,6' if mutation!='wrong_channel1_ra' else '3,2')
    cx,cy=top((50,-4));s.center((cx-12,cy),(cx+12,cy),anchors=[(cx,cy)]);s.center((cx,cy-12),(cx,cy+12),anchors=[(cx,cy)])
    tip=top((50+4/math.sqrt(2),-4+4/math.sqrt(2)));s.leader(tip,(294,236),(323,236),'К2 ⌀8±0,1' if mutation!='wrong_channel2_d' else 'К2 ⌀9±0,1')
    rough_lead(s,top((50+4/math.sqrt(2),-4-4/math.sqrt(2))),(252,277),'3,2' if mutation!='wrong_channel2_ra' else '6,3')
    # Opposite mounts have their own diameters, depth and center addresses.
    cx,cy=Right((12,-6));s.center((cx-16,cy),(cx+16,cy),anchors=[(cx,cy)]);s.center((cx,cy-16),(cx,cy+16),anchors=[(cx,cy)])
    s.leader(Right((12-6/math.sqrt(2),-6+6/math.sqrt(2))),(85,85),(55,85),'2 ⌀12±0,1' if mutation!='wrong_cb_d' else '2 ⌀13±0,1')
    s.leader(Right((12-4/math.sqrt(2),-6-4/math.sqrt(2))),(85,125),(56,125),'⌀8±0,1' if mutation!='wrong_mount2_d' else '⌀9±0,1')
    s.center((33,105),(155,105),anchors=[(90,105)]);s.center((90,52),(90,150),anchors=[(90,105)])
    cx,cy=A((-12,-8));s.center((cx-10,cy),(cx+10,cy),anchors=[(cx,cy)]);s.center((cx,cy-10),(cx,cy+10),anchors=[(cx,cy)])
    s.leader(A((-12+3/math.sqrt(2),-8-3/math.sqrt(2))),(429,154),(469,154),'1 ⌀6±0,1' if mutation!='wrong_mount1_d' else '1 ⌀7±0,1')
    for fn,cy,ys in [(A,105,(52,150)),(B,235,(194,270))]:
        s.center((fn((0,0))[0]-60,cy),(fn((0,0))[0]+65,cy),anchors=[fn((0,0))]);s.center((fn((0,0))[0],ys[0]),(fn((0,0))[0],ys[1]),anchors=[fn((0,0))])
    # Source marks for two isolated transverse sections, and two full longitudinal cuts.
    for yy in (179,303):mark(s,X(8),yy,'А',1 if mutation=='reverse_A' else -1,False,label)
    for yy in (62,140):mark(s,X(50),yy,'Б',-1,False,label)
    for xx in (165,345):mark(s,xx,T(-12),'В',-1,True,label)
    for xx in (165,345):mark(s,xx,T(12),'Г',1,True,label)
    # The true blind floors, and the counterbore shoulder, are the dimensional addresses.
    s.hd(60,72,255,236,236,'12±0,1' if mutation!='wrong_mount1_depth' else '13±0,1')
    s.hd(60,74,337,322,320,'14±0,1' if mutation!='wrong_mount2_depth' else '15±0,1')
    s.hd(60,64,348,322,322,'4±0,1' if mutation!='wrong_cb_depth' else '5±0,1',short=True)
    s.center((55,233),(77,233),anchors=[(66,233)]);s.center((55,316),(79,316),anchors=[(67,316)])
    # Real seven-corner flange and body sections. Vertex labels uniquely address the table.
    for fn,key,prefix in [(A,'flange','Ф'),(B,'body','Т')]:
        for i,(y,z) in enumerate(R[key]['vertices_yz']):
            x0,y0=fn((y,z));m=math.hypot(y,z);off=4.5 if prefix=='Ф' and i in (2,3) else 6.5;s.text(x0+off*y/m,y0-off*z/m+1.5,prefix+str(i+1),3.2)
    s.text(502,49,'Координаты вершин, мм',3.3,False)
    cols=[501,515,532,549,566,585];ys=[54,64,74,84,94,104,114,124,134]
    for x in cols:s.line((x,ys[0]),(x,ys[-1]),.22)
    for y in ys:s.line((cols[0],y),(cols[-1],y),.22)
    rows=[('№','Ф Y','Ф Z','Т Y','Т Z')]+[(str(i+1),str(y),str(z),str(yy),str(zz)) for i,((y,z),(yy,zz)) in enumerate(zip(R['flange']['vertices_yz'],R['body']['vertices_yz']))]
    if mutation=='wrong_flange_vertex':rows[3]=('3','31','-8','23','-5')
    if mutation=='wrong_body_vertex':rows[5]=('5','14','24','11','18')
    for j,row in enumerate(rows):
        for i,v in enumerate(row):s.text((cols[i]+cols[i+1])/2,ys[j]+7,v,3.2)
    s.text(502,141,'Отклонения координат ±0,1',3.3,False)
    # Independent addresses of four bores. End face stations are references, not extra offsets.
    s.text(25,356,'Координаты осей, мм',3.5,False)
    cols=[25,49,100,151,202,265,345];ys=[360,370,380,390,400,410]
    for x in cols:s.line((x,ys[0]),(x,ys[-1]),.22)
    for y in ys:s.line((cols[0],y),(cols[-1],y),.22)
    rows=[('Элем.','X±0,1','Y±0,1','Z±0,1','Направление','Тип'),('К1','32' if mutation!='wrong_channel1_x' else '33','—','2','Y','Сквозной'),('К2','50','-4' if mutation!='wrong_channel2_y' else '-5','—','Z','Сквозной'),('1','—','-12','-8','от X0','Глухое'),('2','—','12' if mutation!='wrong_mount2_y' else '13','-6','от X80','Глухое')]
    for j,row in enumerate(rows):
        for i,v in enumerate(row):s.text((cols[i]+cols[i+1])/2,ys[j]+7,v,3.2)
    general_ra(s,mutation)
    if mutation=='old_tt_header':s.text(405,304,'Технические требования',3.3,False)
    for y,txt in [(310,'1. Неуказанные предельные отклонения:'),(316,'   линейных ±0,2 мм, углов ±1°.'),(322,'2. X вправо от левого торца на главном виде.'),(328,'   Y вправо, Z вверх от пересечения осей А-А и Б-Б.'),(334,'3. Вершины соединены прямыми по порядку.'),(340,'4. Каналы К1, К2 независимые, сквозные.'),(346,'5. Заусенцы удалить.'),(352,'6. Не для производства.')]:
        s.text(405,y,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Адаптер многогранный',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0159.step',ROOT/'SPURV-0159.pdf')
