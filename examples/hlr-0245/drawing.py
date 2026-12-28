from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from roughness_symbol import draw_parameter_symbol,SymbolStyle
K=2;FX=345;FY=180;TY=335;AX=635;AY=180;SX=130
L=.30

def F(q):return FX+2*q[0],FY-2*q[1]
def T(q):return FX+2*q[0],TY-2*q[1]
def A(q):return AX+2*q[0],AY-2*q[1]
def D(q):return SX+2*q[0],FY-2*q[1]
def outline(s,g,fn):
    for row in g['sharp']+g['silhouette']:
        for a,b in zip(row,row[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
def section(s,g,mut):
    if mut!='no_hatch':
        path=s.c.beginPath()
        for row in closed_loops(g['section']):
            p=[A(z) for z in row];path.moveTo(*s.p(*p[0]))
            for z in p[1:]:path.lineTo(*s.p(*z))
            path.close()
        s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
        for k in range(0,1450,4):s.line((k,0),(k-594,594),s.thin)
        s.c.restoreState()
    outline(s,g['full'],A)
def mark(s,y,mut):
    dy=1 if mut=='wrong_cut_direction' else -1
    for x in (232,458):
        s.line((x-3,y),(x+3,y),.8);s.line((x,y-dy*12),(x,y),s.thin);s.arrow(x,y,0,dy);s.text(x,y-dy*18,'А',7)
def rough(s,a,b,v):
    s.line(a,b,s.thin);d=math.dist(a,b);s.arrow(*a,(a[0]-b[0])/d,(a[1]-b[1])/d);draw_parameter_symbol(s,b,value='Ra '+v,style=SymbolStyle(width=s.thin))
def table(s,columns,y,rows,title,mut=None):
    s.text((columns[0]+columns[-1])/2,y-5,title,4.2)
    for x in columns:s.line((x,y),(x,y+9*len(rows)),s.thin)
    for i in range(len(rows)+1):s.line((columns[0],y+9*i),(columns[-1],y+9*i),s.thin)
    for i,row in enumerate(rows):
        for j,v in enumerate(row):s.text((columns[j]+columns[j+1])/2,y+6.5+9*i,v,3.5)
def render(step,pdf,mut=None):
    s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle('СПУРВ.0245 Корпус с треугольной камерой');s.rect(20,5,836,589,.60)
    if mut=='old_width':s.thin=.22
    solid=cq.importers.importStep(str(step)).val();f,t,a,d=views(solid);outline(s,f,F);outline(s,t,T);section(s,a,mut);outline(s,d,D)
    # Main, first-angle right view at left; plan below; displaced true section explicitly marked.
    s.text(635,72,'А-А',7)
    s.hd(245,445,207,180,180,'100' if mut!='base_wrong' else '101');s.hd(275,415,84,100,100,'70' if mut!='body_wrong' else '71');s.hd(245,275,195,180,100,'15')
    s.vd(225,164,180,245,245,'8' if mut!='base_height_wrong' else '9');s.vd(468,100,180,415,445,'40' if mut!='body_height_wrong' else '41')
    # Width and y offset measured on actual right side, not assumed symmetry.
    s.hd(50,210,207,180,180,'80' if mut!='width_wrong' else '81');s.hd(74,186,84,100,100,'56');s.hd(50,74,195,180,100,'12')
    # Axes of the custom coordinate table from FRONT-LEFT bottom corner of the actual base in plan.
    x0,y0=T((-50,-40));s.line((x0,y0+5),(x0,y0+23),s.thin);s.line((x0-5,y0),(x0-23,y0),s.thin)
    s.line((x0,y0+18),(x0+23,y0+18),s.thin);s.arrow(x0+23,y0+18,1,0);s.text(x0+27,y0+19.5,'X',3.5)
    s.line((x0-18,y0),(x0-18,y0-23),s.thin);s.arrow(x0-18,y0-23,0,-1);s.text(x0-18,y0-26,'Y',3.5);s.text(x0-11,y0+9,'0',3.5)
    if mut!='missing_cut_mark':mark(s,TY,mut)
    # Three upper and three lower true vertices - distinct explicit feature references.
    for xyz,bend,end,label in [((-24,-16),(303,387),(325,387),'В1'),((24,-16),(387,387),(365,387),'В2'),((-4,20),(324,272),(306,272),'В3'),((-15,-10),(325,340),(337,340),'В4'),((15,-10),(363,350),(351,350),'В5'),((-2.5,12.5),(357,312),(373,312),'В6')]:
        s.leader(T(xyz),bend,end,'В2' if mut=='vertex_label_swap' and label=='В1' else label)
    for xyz,bend,end,label in [((42,-17),(453,368),(480,368),'Р1'),((-42,16),(237,293),(215,293),'Р2'),((-16,-33),(299,426),(281,426),'П1'),((20,33),(397,239),(415,239),'П2')]:
        s.leader(T(xyz),bend,end,'Р2' if mut=='rib_label_swap' and label=='Р1' else label)
    # Actual cut shows both depth levels. Coordinates from the base bottom eliminate closing chains.
    # Y=0 triangle cross extents: upper x = -24+20*16/36 = -15.111, right =24-28*16/36=11.556.
    s.vd(521,120,180,A((-15.1111111111,30))[0],535,'30' if mut!='upper_depth_wrong' else '29')
    s.vd(748,148,180,A((7.2222222222,16))[0],735,'16' if mut!='lower_depth_wrong' else '15')
    # Four local address signs; two machined pad top surfaces and chamber walls/floor.
    rough(s,F((-16,14)),(307,139),'1,6' if mut!='pad1_ra_wrong' else '3,2')
    rough(s,D((33,17)),(204,119),'3,2' if mut!='pad2_ra_wrong' else '1,6')
    rough(s,A((-15.1111111111,35)),(615,90),'3,2' if mut!='wall_ra_wrong' else '1,6')
    rough(s,A((3,16)),(650,88),'1,6' if mut!='floor_ra_wrong' else '3,2')
    # Custom coordinate tables, not a standardized hole table. All X,Y from the actual two base edges, Z from underside.
    vertices=[('В1','26','24'),('В2','74','24'),('В3','46','60'),('В4','35','30'),('В5','65','30'),('В6','47,5','52,5')]
    if mut=='vertex_table_swap':vertices[0],vertices[1]=('В1','74','24'),('В2','26','24')
    table(s,[525,555,590,625],248,[('Верш.','X, мм','Y, мм')]+vertices,'Координаты вершин камеры')
    features=[('Р1','85','99','19','27','26'),('Р2','1','15','50','62','20'),('П1','23','45','1','12','14'),('П2','56','84','68','78','17')]
    if mut=='rib_table_swap':features[0]=('Р1','85','99','19','31','20')
    if mut=='pad_table_wrong':features[3]=('П2','56','84','68','78','18')
    table(s,[525,554,594,634,674,714,754],343,[('Поз.','X1, мм','X2, мм','Y1, мм','Y2, мм','Z, мм')]+features,'Координаты ребер и площадок')
    notes=['1. Координаты X, Y от кромок основания (вид сверху).','    Z от нижнего торца основания.','2. Р1 и Р2: Z в корне ребра; низ на плоскости основания.','    П1 и П2: Z верхних плоскостей площадок.','3. В1–В3 верхний профиль; В4–В6 нижний профиль.','4. Неуказанные предельные отклонения','    линейных размеров ±0,2 мм, углов ±1°.','5. Материал, технология не заданы. Не для производства.']
    if mut=='wrong_coordinate_note':notes[0]='1. Координаты X, Y от центра детали.'
    for i,x in enumerate(notes):s.text(652,465+i*8,x,3.5,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True)
    s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0245.step',ROOT/'SPURV-0245.pdf')
