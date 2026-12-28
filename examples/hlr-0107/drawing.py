"""One A2 civil wedge fixture: genuine HLR and two sectioned projections."""
import math,cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from drawing_numbers import deviation_display
def dev(hi,lo=0,fit=False):
    a=deviation_display(hi,lo,with_fit=fit);return a['upper'],a['lower']
def front(p):return (55+p[0],100-p[1])
def top(p):return (55+p[0],195-p[1])
def A(p):return (55+2*p[0],385-2*p[1])
def B(p):return (517+2*p[0],310-2*p[1])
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
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0107','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':'7850','display_unit':'кг','decimal_places':3}
def C(p):return (467+2*p[0],145-2*p[1])
def D(p):return (230+2*(p[0]-100/13),145-2*p[1])
def view_arrow(s,tail,tip,legacy=False):
    dx,dy=tip[0]-tail[0],tip[1]-tail[1];m=math.hypot(dx,dy);ux,uy=dx/m,dy/m
    s.line(tail,tip,.22)
    if legacy:s.arrow(*tip,ux,uy);return
    head=5.5;half=head*math.tan(math.radians(17.5/2));bx,by=tip[0]-head*ux,tip[1]-head*uy
    s.poly([tip,(bx-half*uy,by+half*ux),(bx+half*uy,by-half*ux)],fill=1)
def cap(s,x,y,t,label,scale='2:1'):
    s.text(x,y,t,label);s.text(x+19 if '-' in t else x+12,y,'('+scale+')',3.5)
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0107 - Опора клиновая')
    solid=cq.importers.importStep(str(step)).val();f,t,d,a,b,c=views(solid)
    s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top)
    if mutation!='missing_D':outline(s,d,D)
    cut(s,a,A,mutation=='no_A_hatch');cut(s,b,B,mutation=='no_B_hatch');cut(s,c,C,mutation=='no_C_hatch')
    label=5 if mutation=='small_labels' else 7
    cap(s,151,248,'А-А',label);cap(s,474,180,'А-А' if mutation=='wrong_caption' else 'Б-Б',label);cap(s,518,28,'Г-Г',label);cap(s,327,18,'В',label)
    X=lambda x:55+x;Z=lambda z:100-z;T=lambda y:195-y
    s.hd(X(0),X(96),111,Z(0),Z(0),'96±0,2')
    s.vd(38,Z(20),Z(0),X(0),X(0),'20±0,1')
    s.vd(174,Z(60),Z(0),X(96),X(96),'60±0,1' if mutation!='wrong_right_height' else '61±0,1')
    s.vd(32,T(60),T(0),X(0),X(0),'60±0,1')
    # True additional view normal to the inclined locating face.
    tip=(74,66);tail=(74-14*5/13,66-14*12/13)
    view_arrow(s,tail,tip,mutation=='small_view_arrow');s.text(64,49,'В',label)
    # Plan source marks: two opposed longitudinal cuts.
    for xx in (47,159):
        mark(s,xx,T(14),'А',1 if mutation=='reverse_A' else -1,True,label)
        mark(s,xx,T(42),'Б',1,True,label)
    # Transverse section through lower step and the actual normal through-hole.
    for yy in (29,120):mark(s,X(82),yy,'Г',-1,False,label)
    # Window true horizontal dimensions in top view.
    s.hd(X(0),X(38),211,T(0),T(23),'38±0,1')
    s.hd(X(38),X(54),223,T(23),T(23),'16±0,1' if mutation!='wrong_window_len' else '15±0,1')
    s.vd(186,T(23),T(0),X(54),X(96),'23±0,1')
    s.vd(174,T(37),T(23),X(54),X(54),'14±0,1' if mutation!='wrong_window_width' else '15±0,1')
    # Normal-view circles: coordinate table uses actual local origin at left/front inclined-face corner.
    for i,(h,bd,ed,angle) in enumerate(zip(R['holes'],[(255,92),(401,38)],[(241,92),(421,38)],[140,34]),1):
        cx,cy=D((100/13+h['u'],h['v']));r=h['diameter']
        ext=r+4;s.center((cx-ext,cy),(cx+ext,cy),anchors=[(cx,cy)]);s.center((cx,cy-ext),(cx,cy+ext),anchors=[(cx,cy)])
        ang=math.radians(angle);tip=(cx+r*math.cos(ang),cy-r*math.sin(ang))
        s.leader(tip,bd,ed,str(i),4)
    s.text(335,153,'Координаты центров от левого и переднего рёбер наклонной грани',3.5)
    cols=[235,255,293,331,379,435];ys=[157,167,177,187]
    for x in cols:s.line((x,ys[0]),(x,ys[-1]),.22)
    for y in ys:s.line((cols[0],y),(cols[-1],y),.22)
    rows=[('Поз.','u±0,1','v±0,1','Диаметр','Глубина'),('1','26','14','⌀10H7','12±0,1' if mutation!='wrong_depth' else '13±0,1'),('2','71,5' if mutation!='wrong_hole_u' else '72,5','42' if mutation!='wrong_hole_v' else '43','⌀8H7','сквозное' if mutation!='wrong_through' else 'глухое')]
    for j,row in enumerate(rows):
        for i,v in enumerate(row):
            x=(cols[i]+cols[i+1])/2;y=ys[j]+7
            if j and i==3:s.dtext(x,y,v,dev=dev(.018 if mutation=='wrong_fit' and j==2 else .015,0,True))
            else:s.text(x,y,v,3.2)
    s.text(235,195,'Глубина по нормали к наклонной поверхности.',3.5,False)
    s.text(235,201,'u — вдоль уклона, v — по ширине.',3.5,False)
    # Independent step coordinates: A section sees actual partial-width relief; C shows its width.
    xa=lambda x:55+2*x;za=lambda z:385-2*z
    s.hd(xa(68),xa(96),406,za(6),za(6),'28±0,1' if mutation!='wrong_step_len' else '29±0,1')
    s.vd(267,za(6),za(0),xa(96),xa(68),'6±0,1' if mutation!='wrong_step_depth' else '7±0,1')
    s.hd(C((0,0))[0],C((32,0))[0],160,C((0,6))[1],C((32,0))[1],'32±0,1' if mutation!='wrong_step_width' else '33±0,1')
    # Hole addresses in real opposing sections, IDs not duplicated diameter data.
    # Position 1 cylindrical opening edge along true tangent, u+5.
    q=R['holes'][0]['u']+5;x=12*q/13;z=20+5*q/13
    s.leader(A((x,z)),(136,289),(149,289),'1')
    q=R['holes'][1]['u']+4;x=12*q/13;z=20+5*q/13
    s.leader(B((-x,z)),(388,196),(405,196),'2')
    rough_lead(s,A((13,0)),(113,402),'1,6' if mutation!='wrong_base_ra' else '3,2')
    rough_lead(s,A((54,20+54*5/12)),(188,260),'3,2' if mutation!='wrong_incline_ra' else '6,3')
    rough_lead(s,A((76,6)),(228,384),'3,2')
    # Flatness of lower base on actual bottom plane, no datum.
    fx,fy=351,322
    s.rect(fx,fy,fx+22,fy+7,.24);s.line((fx+7,fy),(fx+7,fy+7),.24)
    s.poly([(fx+1.2,fy+4.8),(fx+5.0,fy+4.8),(fx+6.0,fy+2.2),(fx+2.2,fy+2.2)],.22);s.text(fx+14.5,fy+5.35,'0,04',3.3)
    p=B((-65,0));bend=(381,325.5);s.line((fx+22,fy+3.5),bend,.22);s.line(bend,p,.22);dd=(p[0]-bend[0],p[1]-bend[1]);m=math.hypot(*dd);s.arrow(*p,dd[0]/m,dd[1]/m)
    s.rough(535,20,'6,3');s.text(562,15,'(',4.5);s.text(581,15,')',4.5);s.line((567,12),(570,17),.22);s.line((570,17),(575,9),.22)
    if mutation=='old_tt_header':s.text(405,314,'Технические требования',3.3,False)
    for y,txt in [(322,'1. Неуказанные предельные отклонения:'),(328,'   линейных ±0,2 мм, углов ±1°.'),(334,'2. Отверстия 1 и 2 перпендикулярны наклонной грани.'),(340,'3. Поверхности отверстий 1 и 2: Ra 1,6.'),(346,'4. Окно сквозное; дно отверстия 1 плоское.'),(352,'5. Заусенцы удалить. Не для производства.')]:
        s.text(405,y,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Опора клиновая',material=R['material'],scale='1:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0107.step',ROOT/'SPURV-0107.pdf')
