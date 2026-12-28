"""One-sheet A2 real HLR and two cuts for an exact tangent-arc cam disk."""
import math
from geometry import ROOT,R,views,closed_loops
import cadquery as cq
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from dimension_deviation_layout import draw_dimension_text
NAME='Кулачок регулировочный'
def front(p):return (130+2*p[0],82-2*p[1])
def top(p):return (130+2*p[0],182-2*p[1])
def A(p):return (425+2*p[0],125-2*p[1])
def B(p):return (425+2*p[0],236-2*p[1])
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
def mass_contract(s):return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0078','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def mark(s,x,y,t,direction):
    s.line((x-2.5,y),(x+2.5,y),.65)
    s.line((x,y-direction*9),(x,y),.22);s.arrow(x,y,0,direction)
    s.text(x-4 if x<100 else x+5,y-direction*11,t,7)
def fit_hd(s,a,b,y,ya,yb,nom,upper,short=False):
    for x,q in [(a,ya),(b,yb)]:s.line((x,q),(x,y+(-2 if y<q else 2)),.22)
    if short:
        s.line((a-5,y),(b+5,y),.22);s.arrow(a,y,1,0);s.arrow(b,y,-1,0)
    else:
        s.line((a,y),(b,y),.22);s.arrow(a,y,-1,0);s.arrow(b,y,1,0)
    draw_dimension_text(s.c,(a+b)/2,s.h-y+1.6,nom,upper,0,font='Drawing',cap_ratio=CAP,fit='H7' in nom)
def short_vd(s,x,a,b,xa,xb,label,text_top=True):
    # Short dimension, outward arrow stems and label outside the interval.
    for y,q in [(a,xa),(b,xb)]:s.line((q,y),(x+(-2 if x<q else 2),y),.22)
    s.line((x,a-22 if text_top else a-5),(x,b+5 if text_top else b+22),.22)
    s.arrow(x,a,0,1);s.arrow(x,b,0,-1)
    s.dtext(x-1.6,a-13 if text_top else b+13,label,vert=True)
def parallel_frame(s,x,y,tip,bend):
    s.rect(x,y,x+29,y+7,.24);s.line((x+7,y),(x+7,y+7));s.line((x+22,y),(x+22,y+7))
    s.line((x+1.5,y+5.5),(x+4.0,y+1.5),.25);s.line((x+3.1,y+5.5),(x+5.6,y+1.5),.25)
    s.text(x+14.5,y+5.35,'0,05',3.3);s.text(x+25.5,y+5.35,'А',3.3)
    p=(x+14.5,y+7);s.line(p,bend,.22);s.line(bend,tip,.22)
    dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m)
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle(R['designation']+' — '+NAME)
    solid=cq.importers.importStep(str(step)).val();f,t,a,b=views(solid)
    s.rect(20,5,589,415,.6)
    outline(s,f,front);outline(s,t,top)
    if mutation!='no_hatch':hatching(s,a,A);hatching(s,b,B)
    outline(s,a['full'],A);outline(s,b['full'],B)
    s.text(463,32,'А-А',7);s.text(463,178,'Б-Б' if mutation!='cut_ref' else 'А-А',7)
    X=lambda x:130+2*x;Y=lambda y:182-2*y
    s.vd(287,50,82,X(72),X(72),'16±0,1')
    # Centres of true circular arcs and their nominal concentric seats.
    s.center((X(-34)-5,Y(0)),(X(72)+5,Y(0)),anchors=[(X(0),Y(0)),(X(52),Y(0))])
    s.center((X(0),Y(34)-5),(X(0),Y(-34)+5),anchors=[(X(0),Y(0))])
    s.center((X(52),Y(20)-5),(X(52),Y(-20)+5),anchors=[(X(52),Y(0))])
    qx,qy=top((20,15));s.center((qx-11,qy),(qx+11,qy),anchors=[(qx,qy)]);s.center((qx,qy-11),(qx,qy+11),anchors=[(qx,qy)])
    # Exact radius dimensions outside the profile; leader ray extension
    # passes through its declared centre. Upper-left major arc, lower-right minor arc.
    def radius(cx,rad,angle,bendfar,shelf,label):
        th=math.radians(angle);v=(math.cos(th),math.sin(th))
        tip=top((cx+rad*v[0],rad*v[1]));bend=top((cx+bendfar*v[0],bendfar*v[1]))
        s.leader(tip,bend,(shelf,bend[1]),label,3.5)
    radius(0,34 if mutation!='wrong_radius_target' else 32,140,45,24,'R34±0,1' if mutation!='wrong_radius' else 'R33±0,1')
    radius(52,20,-30,32,325,'R20±0,1')
    s.hd(X(0),X(52),268,Y(-34)+5,Y(-20)+5,'52±0,05' if mutation!='wrong_ctr' else '53±0,05')
    # Position callout for off-axis double-level hole. Both cut traces are
    # drawn outside the outline, preserving the actual y=0 and y=15 address.
    s.leader((qx+6.5/math.sqrt(2),qy-6.5/math.sqrt(2)),(194,143),(210,143),'1',4)
    for x in (51,286):
        mark(s,x,Y(0),'А',1 if mutation=='reverse_cut_arrow' else -1)
        mark(s,x,Y(15),'Б',-1)
    # Datum and face parallelism, controlled plane shown in A-A.
    x,y=A((29,0));s.poly([(x,y),(x-1.7,y+3.1),(x+1.7,y+3.1)] if mutation=='inverted_planar_datum' else [(x,y+3.1),(x-1.7,y),(x+1.7,y)],fill=1)
    s.line((x,y+3.1),(x,y+8),.22);s.rect(x-4,y+8,x+4,y+15,.24);s.text(x,y+13.5,'А',3.5)
    parallel_frame(s,470,40,A((32,16)),(487,82))
    # Main pivot dimension and the two different-depth coaxial surfaces.
    # Top counterbore 36 and blind pin 8, both witnessed on top mouth in cut A.
    fit_hd(s,389,461,65,93,93,'⌀36',.2)
    fit_hd(s,521,537,65,93,93,'⌀8H7',.015)
    fit_hd(s,401,449,147,123.4,123.4,'⌀24H7',.021 if mutation!='wrong_fit' else .025)
    short_vd(s,380,93,99,389,389,'3±0,1')
    s.vd(580,93,113,537,537,'10±0,1' if mutation!='pin_depth_label' else '11±0,1')
    s.leader((449.8,124.2),(478,149),(519,149),'0,8±0,1×45°±1°',3.5)
    # Actual roughness addresses, wall and top face.
    s.leader(A((-12,7)),(379,135),(354,135),'',arrow=True)
    s.rough(354,135,'3,2' if mutation=='rough_swap' else '1,6')
    s.rough(*A((35,16)),'3,2')
    s.rough(*top((-14,math.sqrt(34**2-14**2))),'1,6',rot=math.degrees(math.asin(14/34)))
    # B-B off-axis hole cut: cylinder opens from top, underside cb from datum face.
    fit_hd(s,458.5,471.5,188,204,204,'⌀6,5',.15)
    fit_hd(s,453,477,254,236,236,'⌀12',.2)
    short_vd(s,490,228,236,477,477,'4±0,1' if mutation!='aux_depth_label' else '5±0,1',text_top=False)
    # Axis centre indication in real sections.
    for x in (0,52):s.center(A((x,-4)),A((x,20)))
    s.center(B((20,-4)),B((20,20)))
    # Other finish and complete coordinate/address legend.
    s.rough(535,16,'6,3');s.text(561,12,'(',4.5);s.text(580,12,')',4.5);s.line((566,9),(569,14),.22);s.line((569,14),(574,6),.22)
    s.text(157,291,'Координаты отверстия от оси ⌀24H7, мм',3.5)
    cols=[26,65,133,201,286];ys=[296,307,318]
    for x in cols:s.line((x,ys[0]),(x,ys[-1]),.22)
    for y in ys:s.line((cols[0],y),(cols[-1],y),.22)
    rows=[('Поз.','X±0,1','Y±0,1','Отверстие'),('1','20','15' if mutation!='wrong_coord' else '14','см. Б-Б')]
    for j,row in enumerate(rows):
        for i,v in enumerate(row):s.text((cols[i]+cols[i+1])/2,ys[j]+7,v,3.2)
    s.text(26,330,'X — к центру R20; Y — в верхнюю сторону вида.',3.5,False)
    for yy,txt in [(352,'1. Неуказанные предельные отклонения: линейных ±0,2 мм, угловых ±1°.'),(360,'2. Прямые контура — общие наружные касательные к наружным дугам.'),(368,'Центры R34 и R20 совпадают с номинальными осями ⌀24H7 и ⌀8H7.'),(376,'3. Ra 1,6 по всему наружному контуру; Ra 3,2 на обеих торцовых плоскостях.'),(384,'4. Дно глухого ⌀8H7 плоское; глубины от торцов, показанных размером.'),(392,'5. Заусенцы удалить.'),(400,'6. Учебное задание. Не для производства.')]:
        s.text(405,300+(yy-352),txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=NAME,material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0078.step',ROOT/'SPURV-0078.pdf')
