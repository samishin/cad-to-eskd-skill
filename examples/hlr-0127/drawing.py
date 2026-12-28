"""One A2. Authentic front HLR and two actual cuts."""
import math,hashlib
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
def F(p):return(65+4*p[1],110-4*p[0])
def A(p):return(65+4*p[1],280-4*p[0])
def T(p):return(420+2*p[0],68-2*p[1])
def V(p):return(385+2*p[1],159-2*p[0])
def D(p):return(430+10*(p[1]-16),254-10*(p[0]+16))
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def cut(s,g,fn,wrong=False):
    loops=closed_loops(g['section']);path=s.c.beginPath()
    for i,row in enumerate(loops):
        if wrong and i==1:continue
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState()
    for row in loops:
        for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
def mass_contract(s,volume_mm3=None):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0127','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{(s.Volume(1e-8) if volume_mm3 is None else volume_mm3):.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def cut_mark(s,x,y,t,direction):
    s.line((x,y-2.5),(x,y+2.5),.65);s.line((x-direction*9,y),(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*14,y-2,t,7)
def ax_mark(s,x,y,t,direction):
    s.line((x-2.5,y),(x+2.5,y),.65);s.line((x,y-direction*9),(x,y),.22);s.arrow(x,y,0,direction);s.text(x-4,y-direction*11,t,7)
def detail(s,g,fn,center,radius):
    cx,cy=center
    loops=closed_loops(g['section']);path=s.c.beginPath()
    for row in loops:
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    s.c.saveState();cp=s.c.beginPath();cp.circle(*s.p(*fn(center)),radius*10*U);s.c.clipPath(cp,stroke=0,fill=0)
    s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState()
    for row in loops:
        for a,b in zip(row,row[1:]):
            px,py=a[0]-cx,a[1]-cy;dx,dy=b[0]-a[0],b[1]-a[1];C=px*px+py*py-radius*radius;Q=dx*dx+dy*dy
            if Q<1e-20:continue
            L=2*(px*dx+py*dy);disc=L*L-4*Q*C
            if disc<0:continue
            sq=math.sqrt(max(0,disc));lo=max(0,(-L-sq)/(2*Q));hi=min(1,(-L+sq)/(2*Q))
            if hi-lo>1e-9:s.line(fn((a[0]+lo*dx,a[1]+lo*dy)),fn((a[0]+hi*dx,a[1]+hi*dy)),.6)
_CACHE={}
def data(step):
    h=hashlib.sha256(step.read_bytes()).hexdigest()
    if h not in _CACHE:
        solid=cq.importers.importStep(str(step)).val();_CACHE[h]=(solid,views(solid),mass_contract(solid))
    return _CACHE[h]
def render(step,pdf,mutation=None):
    solid,(f,t,a,back),mass=data(step);s=S(pdf);s.c.setTitle('СПУРВ.0127 - Втулка с винтовой канавкой')
    wrong=lambda key,default,alt:alt if key==mutation else default
    s.rect(20,5,589,415,.6);outline(s,f,F);outline(s,t,T);outline(s,back,V);outline(s,a['full'],A);cut(s,a,A)
    s.hd(65,265,24,46,54,wrong('overall','50±0,1','51±0,1'))
    s.hd(65,209,36,46,46,wrong('body_length','36±0,1','37±0,1'))
    s.vd(48,46,174,65,65,wrong('body_dia','⌀32±0,1','⌀33±0,1'))
    s.vd(282,54,166,265,265,'⌀28h6',dev=('','(-0,013)' if mutation!='fit' else '(-0,016)'))
    s.center((59,110),(273,110))
    s.rough(233,54,'0,8')
    # End view and genuine A-A: arrows from end-view y=0 trace look +Y.
    s.text(420,25,'Г (2:1)',7);s.line((53,98),(62,98),.22);s.arrow(62,98,1,0);s.text(57,92,'Г',7)
    s.center((382,68),(458,68),anchors=[(420,68)]);s.center((420,30),(420,106),anchors=[(420,68)])
    ax_mark(s,380,68,'А',1);ax_mark(s,460,68,'А',1 if mutation!='wrong_section_direction' else -1)
    s.line((420,119),(420,106),.22);s.arrow(420,106,0,-1);s.text(431,117,'В',7)
    s.text(490,120,'В (2:1)',7);s.center((378,159),(491,159))
    s.text(45,207,'А-А',4 if mutation=='small_label' else 7)
    s.center((59,280),(273,280))
    s.vd(241,244,316,241,241,'⌀18H7',dev=('+0,018' if mutation!='bore_fit' else '+0,021',''))
    s.hd(156,166,203,216,216,wrong('hole_dia','⌀2,5±0,05','⌀3,5±0,05'),short=True)
    s.hd(65,161,190,216,216,wrong('hole_z','24±0,1','25±0,1'))
    s.rough(195,316,'1,6')
    # Actual enlarged part of the oblique axial cut, not a fictional normal circle.
    s.circle(129,344,16,.22);s.line((141,354.58),(159,361),.22);s.line((159,361),(178,361),.22);s.text(168.5,359,'Б',7)
    s.text(430,203,'Б (10:1)',7);detail(s,a,D,(-16,16),4)
    s.line((430,242),(480,242),.22);s.line((449,254),(480,254),.22);s.line((478,220),(478,260),.22);s.arrow(478,242,0,1);s.arrow(478,254,0,-1);s.dtext(476.2,230,wrong('groove_depth','1,2±0,05','1,4±0,05'),True)
    # Reference trace of the centreline only, not a flat replacement of the actual groove.
    # x is cylindrical arclength, y is axial Z directed up, 1:1.
    C=32*math.pi;x0=220;y0=403
    s.text(270,349,'Схема осевой линии канавки (1:1)*',3.5)
    s.rect(x0,y0-36,x0+C,y0,.22)
    s.line((x0,y0-8),(x0+C,y0-24),.4);s.line((x0,y0-24),(x0+C/2,y0-32),.4)
    s.circle(x0,y0-8,.7,.22);s.circle(x0+C/2,y0-32,.7,.22)
    s.text(x0-3,y0-7,'8',3.1)
    s.text(x0-4,y0-23,'24',3.1)
    s.text(x0+C/2+6,y0-30,'32',3.1)
    s.text(x0,y0+5,'0°',3.1);s.text(x0+C/2,y0+5,'180°',3.1);s.text(x0+C,y0+5,'360°',3.1)
    s.text(270,360,'Развёртка только осевой линии',3.1)
    s.rough(540,20,'6,3');s.text(567,16,'(',4);s.text(586,16,')',4);s.line((572,13),(575,18),.22);s.line((575,18),(581,7),.22)
    notes=[(311,'* Схема и размеры для справок; границы не развёрнуты.'),
           (318,wrong('pitch','1. Канавка винтовая правая, шаг 16±0,1 мм, 1,5 витка; не резьба.','1. Канавка винтовая правая, шаг 17±0,1 мм, 1,5 витка; не резьба.')),
           (325,wrong('groove_start','2. Начало: Z=8±0,1 мм, угол 0°±1°; конец: Z=32* мм,','2. Начало: Z=9±0,1 мм, угол 0°±1°; конец: Z=32* мм,')),
           (332,wrong('groove_end','    угол 180°*. Z от левого торца; 0° справа на виде Г,','    угол 90°*. Z от левого торца; 0° справа на виде Г,')),
           (336,'    положительный угол по часовой стрелке на виде Г.'),
           (342,wrong('groove_radius','3. Профиль в нормальном сечении R1,2±0,05 мм.','3. Профиль в нормальном сечении R1,5±0,05 мм.')),
           (348,'    Отверстие соединяет канавку и осевой проход.'),
           (354,'4. Учебное задание. Не для производства.')]
    for y,tt in notes:s.text(404,y,tt,3.0,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Втулка с винтовой канавкой',material=R['material'],scale='4:1',page_format='А2',revision='01',mass_display=check_mass(mass,designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0127.step',ROOT/'SPURV-0127.pdf')
