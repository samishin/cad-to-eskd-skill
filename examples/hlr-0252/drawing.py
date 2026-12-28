from geometry import *
from sheet_style import S,U,CAP,FONT
from form1_layout import form1
from roughness_symbol import draw_parameter_symbol,SymbolStyle,general_finish
from centerlines import draw_center
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
class Sheet(S):
    def __init__(self,path):
        self.w,self.h=841,594;pdfmetrics.registerFont(TTFont("Drawing",str(FONT)))
        self.c=canvas.Canvas(str(path),pagesize=(self.w*U,self.h*U),invariant=True,initialFontName="Drawing");self.c.setAuthor("СПУРВ");self.events=[]
def F(q):return(145+2*q[0],140-2*q[1])
def G(q):return(145+2*q[0],390-2*q[1])
def Vv(q):return(350+2*q[0],240-2*q[1])
def A(q):return(610+2*q[0],140-2*q[1])
def B(q):return(610+2*q[0],365-2*q[1])
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def unit(a):m=math.hypot(*a);return tuple(v/m for v in a)
def pol(c,r,a):a=math.radians(a);return(c[0]+r*math.cos(a),c[1]-r*math.sin(a))
def projection(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def cut(s,g,fn,mut):
    loops=closed_loops(g['section']);path=s.c.beginPath()
    for loop in loops:
        p=[fn(q) for q in loop];path.moveTo(*s.p(*p[0]))
        for z in p[1:]:path.lineTo(*s.p(*z))
        path.close()
    if mut!='no_hatch':
        s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
        for k in range(-400,1800,4):s.line((k,0),(k-594,594),.22)
        s.c.restoreState()
    projection(s,g['full'],fn)
def axes(s,c):
    x,y=c;draw_center(s,(x-86,y),(x+67,y),anchors=[c]);draw_center(s,(x,y-86),(x,y+86),anchors=[c])
def mark(s,x,y,t,n):
    s.line((x-3,y),(x+3,y),.8);s.line((x,y-9*n),(x,y),.22);s.arrow(x,y,0,n);s.text(x,y-20*n,t,7)
def rough(s,tip,el,val):
    s.line(tip,el,.22);s.arrow(*tip,*unit(sub(tip,el)));draw_parameter_symbol(s,el,value=val,style=SymbolStyle(width=.22))
def leader_dot(s,tip,el,end,t,size=3.5):
    s.line(tip,el,.22);s.line(el,end,.22)
    s.c.circle(*s.p(*tip),.58*U,stroke=0,fill=1)
    s.text((el[0]+end[0])/2,el[1]-1.5,t,size)
def intervals(L):
    n=max(1,round((L-10)/15.3));k=L/(10+n*15.3);t=0;out=[]
    for i in range(n):
        out.extend(((t,t+10*k),(t+12*k,t+13.3*k)));t+=15.3*k
    out.append((t,L));return out
def dash_line(s,a,b,mut=''):
    L=math.dist(a,b);n=unit(sub(b,a))
    if mut=='solid_zone':s.line(a,b,.4);return
    for u,v in intervals(L):s.line(add(a,n,u),add(a,n,v),.22 if mut=='thin_zone' else .4)
def dash_arc(s,c,r,a,b,mut=''):
    L=r*math.radians(b-a)
    if mut=='solid_zone':s.arc(*c,r,a,b-a,.4);return
    for u,v in intervals(L):s.arc(*c,r,a+math.degrees(u/r),math.degrees((v-u)/r),.22 if mut=='thin_zone' else .4)
def arc_target(c,r,a,b,wanted):
    L=r*math.radians(b-a);angs=[a+math.degrees((u+v)/2/r) for u,v in intervals(L) if v-u>3]
    th=min(angs,key=lambda q:abs(q-wanted));return pol(c,r,th),th
def zoneA(s,c,mut):
    a,b=40,320
    if mut=='rotate_A':a,b=220,500
    ri,ro=28,62;stroke=mut if mut in ('thin_zone','solid_zone') else ''
    for rr in (ri,ro):
        if not (mut=='missing_A_arc' and rr==ro):dash_arc(s,c,rr,a,b,stroke)
    for ang in (a,b):dash_line(s,pol(c,ri,ang),pol(c,ro,ang),stroke)
    tip,th=arc_target(c,ro,a,b,125)
    el=pol(c,90,th);s.leader(tip,el,(el[0]-35,el[1]),'R31±0,2')
    tip,th=arc_target(c,ri,a,b,240)
    el=pol(c,47,th);s.leader(tip,el,(el[0]+(29 if mut=='old_text_overlap' else 16),el[1]),'R14±0,2')
    for th in (-40,40):s.line(pol(c,62,th),pol(c,98,th),.22)
    s.arc(*c,90,-40,80,.22)
    for th,sgn in ((-40,-1),(40,1)):
        z=math.radians(th);s.arrow(*pol(c,90,th),-sgn*math.sin(z),-sgn*math.cos(z))
    s.c.saveState();s.c.translate(*s.p(*pol(c,87,0)));s.c.rotate(90);s.c.setFont('Drawing',3.5*U/CAP);s.c.drawCentredString(0,0,'80°±1°');s.c.restoreState()
    tip=pol(c,47,150) if mut!='A_tip_mask' else pol(c,47,0)
    leader_dot(s,tip,(552,90),(532,90),'Б' if mut=='swap_letters' else 'А',5)
def zoneB(s,c,mut):
    x,y=c;xm,xp=x-54,x-30;ym,yp=y-24,y+32;mask=(x-42,y+4)
    if mut=='B_shift':xm+=8;xp+=8;mask=(mask[0]+8,mask[1])
    if mut=='B_mirror':ym,yp=y-32,y+24;mask=(mask[0],y-4)
    if mut=='mask_shift':mask=(mask[0]+4,mask[1])
    rect=[(xm,ym),(xp,ym),(xp,yp),(xm,yp)]
    for i,(a,b) in enumerate(zip(rect,rect[1:]+rect[:1])):
        if not (mut=='missing_B_edge' and i==1):dash_line(s,a,b)
    if mut!='missing_mask':
        dash_arc(s,mask,6,0,180);dash_arc(s,mask,6,180,360)
    s.hd(xm,xp,y-95,ym,ym,'12±0,2');s.hd(xp,x,y-95,ym,y-86,'15±0,2')
    s.vd(x-94,ym,y,xm,x-86,'12±0,2');s.vd(x-109,ym,yp,xm,xm,'28±0,2')
    s.hd(xm,mask[0],y+46,yp,mask[1]+6,'6±0,2' if mut!='wrong_mask_dims' else '7±0,2',short=True)
    s.vd(x-71,ym,mask[1],xm,mask[0],'14±0,2')
    tip,th=arc_target(mask,6,0,180,45)
    other=pol(mask,6,th+180);n=unit(sub(tip,other))
    s.line(add(other,n,-4),add(tip,n,8),.22);s.arrow(*other,*n);s.arrow(*tip,*tuple(-v for v in n))
    el=add(tip,n,8);end=(el[0]+22,el[1]) if mut=='old_text_overlap' else (555,el[1]);s.line(el,end,.22);s.text((el[0]+end[0])/2,el[1]-1.5,'⌀6±0,2',3.5)
    tip=(xm+4,ym+9) if mut!='B_tip_mask' else mask
    leader_dot(s,tip,(538,315),(521,315),'А' if mut=='swap_letters' else 'Б',5)
    leader_dot(s,mask,(635,408) if mut=='old_text_overlap' else (684,408),(684,408) if mut=='old_text_overlap' else (729,408),'Без покрытия')
def render(step,pdf,mut=None):
    shape=cq.importers.importStep(str(step)).val();f,g,v=views(shape);s=Sheet(pdf);s.c.setTitle('СПУРВ.0252 Диск измерительный учебный')
    s.rect(20,5,836,589,.6)
    for fn,data in ((F,f),(G,g),(A,f),(B,g if mut!='wrong_rear_scheme' else f)):projection(s,data,fn)
    cut(s,v,Vv,mut)
    for c in (F((0,0)),G((0,0)),A((0,0)),B((0,0))):axes(s,c)
    for x in (59,211):mark(s,x,140,'В',1 if mut=='wrong_cut' else -1)
    s.text(350,165,'В-В',7);s.text(145,290,'Г',7)
    s.text(610,38,'Схема покрытия А',5);s.text(610,254,'Схема покрытия Б (вид Г)',5)
    s.leader(pol(F((0,0)),80,135),(65,48),(30,48),'⌀80±0,1')
    s.hd(145,205,245,226,140+2*math.sqrt(700),'30±0,1')
    s.line((334,209),(334,193),.22);s.line((366,209),(366,175),.22)
    s.line((334,195),(366,195),.22);s.arrow(334,195,-1,0);s.arrow(366,195,1,0)
    s.dtext(350,193.4,'⌀16±0,05')
    s.vd(255,208,240,270,270,'16±0,1')
    s.hd(324,376,266,240,240,'⌀26±0,1')
    for y,x in ((234,366),(240,376)):s.line((x,y),(358,y),.22)
    s.line((360,226),(360,246),.22);s.arrow(360,234,0,1);s.arrow(360,240,0,-1)
    s.line((360,246),(397,246),.22);s.text(374.5 if mut=='old_text_overlap' else 386.5,244.5,'3±0,1',3.5)
    if mut=='old_chamfer_leader':s.leader(Vv((8.25,15.75)),(388,186),(439,186),'0,5±0,1×45°±1°')
    else:
        s.line((367,208),(367,175),.22)
        s.line((357,177),(422,177),.22);s.arrow(366,177,1,0);s.arrow(367,177,-1,0)
        s.text(394,175.4,'0,5±0,1×45°±1°',3.5)
    rough(s,Vv((24,16)),(422,201),'Ra 3,2')
    rough(s,Vv((-28,0)),(277,263),'Ra 1,6')
    s.line((400,257),(400,240),.22);s.arrow(400,240,0,-1);s.text(400,266,'Г',7)
    general_finish(s,tip=(765,29),bracket_tip=(821,27),value='Ra 6,3',brackets=(809,834,24))
    zoneA(s,A((0,0)),mut)
    zoneB(s,B((0,0)),mut)
    notes=['1. Покрытие поверхности А — Нб15,','    поверхности Б — Ц9 по ГОСТ 9.306-85.','2. Покрывать только участки схем А и Б.','    Остальные поверхности и зона Ø6','    на схеме Б — без покрытия.','    Клин 80° симметричен оси к лыске.','3. Размеры и шероховатость — до покрытия.','4. Материал, технология не заданы.','5. Учебный лист. Не для производства.']
    if mut=='swap_codes':notes[0]='1. Покрытие поверхности А — Ц9,';notes[1]='    поверхности Б — Нб15 по ГОСТ 9.306-85.'
    if mut=='wrong_stage':notes[6]='3. Размеры и шероховатость — после покрытия.'
    for j,t in enumerate(notes):s.text(654,458+9*j,t,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',revision=R['revision'],page_format='А1')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0252.step',ROOT/'SPURV-0252.pdf')
