"""A2 drawing of asymmetric bearing cup from actual STEP HLR and full cuts."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from roughness_symbol import general_finish
from drawing_numbers import deviation_display
def dev(hi,lo):
    a=deviation_display(hi,lo);assert a['layout']=='stack';return a['upper'],a['lower']
def front(p):return (48+2*p[0],120-2*p[1])
def top(p):return (48+2*p[0],290-2*p[1])
def A(p):return (335+2*p[0],100-2*p[1])
def B(p):return (335+2*p[0],210-2*p[1])
def C(p):return (335+2*p[0],310-2*p[1])
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def cut(s,g,fn,only=False):
    loops=closed_loops(g['section']);path=s.c.beginPath()
    for row in loops:
        p=[fn(q) for q in row]
        path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState()
    if only:
        for row in loops:
            for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
    else:outline(s,g['full'],fn)
def mark(s,x,y,t,direction):
    s.line((x-2.5,y),(x+2.5,y),.65);s.line((x,y-direction*9),(x,y),.22)
    s.arrow(x,y,0,direction);s.text(x-3.8 if x<100 else x+5,y-direction*11,t,7)
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0072','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def rough_lead(s,tip,end,v):
    # Roughness symbol attached by leader; actual coordinates independently checked.
    bx,by=end
    s.line(tip,(bx-9,by),.22);s.line((bx-9,by),end,.22)
    s.rough(*end,v)
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0072 - Стакан опоры ролика')
    solid=cq.importers.importStep(str(step)).val();f,t,a,b,c=views(solid)
    s.rect(20,5,589,415,.6)
    outline(s,f,front);outline(s,t,top)
    for g,fn,lab,y in [(a,A,'А-А',14),(b,B,'Б-Б',124),(c,C,'В-В',223)]:
        cut(s,g,fn,only=(mutation=='B_section_only' and lab=='Б-Б'));s.text(440,y,lab,7)
    X=lambda x:48+2*x;Z=lambda z:120-2*z;T=lambda y:290-2*y
    s.hd(X(0),X(100),132,Z(0),Z(0),'100±0,2')
    s.hd(X(20),X(66),29,Z(40),Z(40),'⌀46±0,1')
    s.vd(33,Z(40),Z(0),X(20),X(0),'40±0,1')
    s.vd(263,Z(14),Z(0),X(100),X(100),'14±0,1')
    s.center((X(43),Z(40)-4),(X(43),Z(0)+4))
    # Top nominal geometry and independently addressed coordinate table.
    s.vd(33,T(64),T(0),X(0),X(0),'64±0,2')
    for x,y,r in [(43,32,23),(84,12,4),(84,52,4)]:
        cx,cy=top((x,y));ext=2*r+4
        s.center((cx-ext,cy),(cx+ext,cy),anchors=[(cx,cy)])
        s.center((cx,cy-ext),(cx,cy+ext),anchors=[(cx,cy)])
    # Addresses outside slot/holes, no repeated numeric dimensions.
    s.leader(top((8,12)),(69,275),(96,275),'П1')
    s.leader(top((8,52)),(68,177),(95,177),'П2')
    s.leader(top((84+4/math.sqrt(2),12-4/math.sqrt(2))),(229,280),(243,280),'О1')
    s.leader(top((84+4/math.sqrt(2),52+4/math.sqrt(2))),(229,172),(243,172),'О2')
    for x in (43,255):
        for y,lab in [(32,'А'),(12,'Б'),(52,'В')]:mark(s,x,T(y),lab,1 if mutation=='reverse_cut_arrow' else -1)
    # A-A: blind counterbore, through bore and chamfer actual geometry.
    x=lambda q:335+2*q;z=lambda q:100-2*q
    s.center((x(43),z(40)-4),(x(43),z(0)+6))
    s.hd(x(25),x(61),17,z(40),z(40),'⌀36',dev(.1,0))
    s.hd(x(30),x(56),113,z(.8),z(.8),'⌀26',dev(.027 if mutation=='wrong_fit' else .021,0))
    s.vd(488,z(40),z(28),x(66),x(61),'12±0,1')
    s.leader((x(29.6),z(.4)),(377,112),(350,112),'0,8±0,1×45°',3)
    rough_lead(s,(x(30),z(12)),(355,54),'1,6' if mutation!='wrong_seat_ra' else '3,2')
    rough_lead(s,(x(61),z(34)),(530,47),'3,2')
    # Base datum A at right end, local top parallelism frame.
    dx,dy=509,100
    s.poly([(dx,dy),(dx-1.7,dy+3.1),(dx+1.7,dy+3.1)] if mutation=='old_datum_orientation' else [(dx,dy+3.1),(dx-1.7,dy),(dx+1.7,dy)],fill=1)
    s.line((dx,dy+3.1),(dx,dy+8),.22);s.rect(dx-4,dy+8,dx+4,dy+15,.24);s.text(dx,dy+13.5,'А',3.5)
    fx,fy=525,20
    s.rect(fx,fy,fx+29,fy+7,.24);s.line((fx+7,fy),(fx+7,fy+7),.24);s.line((fx+22,fy),(fx+22,fy+7),.24)
    for d in (0,1.8):s.line((fx+1.6+d,fy+5.4),(fx+4.4+d,fy+1.6),.25)
    s.text(fx+14.5,fy+5.35,'0,05',3.3);s.text(fx+25.5,fy+5.35,'А',3.3)
    tip,bend=(x(64),z(40)),(507,23.5)
    s.line((fx,fy+3.5),bend,.22);s.line(bend,tip,.22);dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m)
    # B-B and C-C: equal nominal bores with different requirements.
    for index,(fn,base,dep,fit,ra) in enumerate([(B,210,4,.015,'1,6'),(C,310,6,.2,'3,2')]):
        W=lambda q:base-2*q
        s.center((x(84),W(14)-6),(x(84),W(0)+7))
        s.vd(321,W(14),W(14-dep),x(8),x(8),f'{dep if mutation!="wrong_depth" or index else 5}±0,1')
        s.hd(x(80),x(88),base+14,W(0),W(0),'⌀8',dev((.2 if index==0 else .015) if mutation=='swap_mount_fits' else fit,0),short=False)
        rough_lead(s,(x(88),W(7)),(552,W(7)-3),('3,2' if index==0 else '1,6') if mutation=='swap_mount_ra' else ra)
        # Slot-floor roughness by registered feature (B and V have equal width, different depth).
        rough_lead(s,(x(14),W(14-dep)),(370,W(14-dep)-16),'3,2' if index==0 else '6,3')
    # Table of positions and rectangular slots measured from left/front edges.
    s.text(151,307,'Координаты от левого и переднего торцов',3.6)
    cx=[26,55,99,142,194,249];ys=[312,321,330,339,348,357,366]
    for v in cx:s.line((v,ys[0]),(v,ys[-1]),.22)
    for v in ys:s.line((cx[0],v),(cx[-1],v),.22)
    rows=[('Поз.','X±0,1','Y±0,1','Длина','Ширина'),('Ст.','43','32','—','—'),('О1','84','12','—','—'),('О2','84','52','—','—'),('П1','8','8','14±0,1','8+0,05'),('П2','8','48' if mutation!='wrong_table' else '47','18±0,1','8+0,1')]
    for j,row in enumerate(rows):
        for i,v in enumerate(row):
            if i==4 and j in (4,5):s.dtext((cx[i]+cx[i+1])/2,ys[j]+6.5,'8',dev=dev(.05 if j==4 else .1,0))
            else:s.text((cx[i]+cx[i+1])/2,ys[j]+6.5,v,3.2)
    for yy,txt in [(383,'1. Неуказанные предельные отклонения: линейных ±0,2 мм, углов ±1°.'),(391,'2. Ст. — ось стакана; координаты пазов от их левого переднего угла.'),(399,'3. Заусенцы удалить. Кромки притупить.'),(407,'4. Учебное задание. Не для производства.')]:
        s.text(405,330+(yy-383),txt,3.3,False)
    # General Ra indication and datum bottom roughness outside dense views.
    rough_lead(s,(x(30),310),(292,322),'3,2')
    general_finish(s,tip=(523, 20.5),bracket_tip=(574, 17),value='Ra 3,2' if mutation=='general_wrong_value' else 'Ra 6,3',brackets=(565, 586, 14),
                   main_scale=1 if mutation=='general_unscaled' else 1.5,bracket_scale=1.5 if mutation=='bracket_oversized' else 1.)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Стакан опоры ролика',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0072.step',ROOT/'SPURV-0072.pdf')
