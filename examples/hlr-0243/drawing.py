from geometry import *
from sheet_style import S,U,CAP,FONT
from form1_layout import form1
from roughness_symbol import draw_parameter_symbol,SymbolStyle,general_finish
from reportlab.pdfbase import pdfmetrics
class Sheet(S):pass
def F(p):return (90+2*p[0],190-2*p[1])
def P(p):return (90+2*p[0],340-2*p[1])
def L(p):return (350+2*p[0],190-2*p[1])
def Vv(p):return (470+2*p[0],190-2*p[1])
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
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
        for k in range(-400,1100,4):s.line((k,0),(k-420,420),.22)
        s.c.restoreState()
    projection(s,g['full'],fn)
def datum(s,bc,tangent,normal,label,mut=None):
    h=3.5;half=h/math.sqrt(3);a=add(bc,tangent,-half);b=add(bc,tangent,half);ap=add(bc,normal,h)
    if mut=='tip':a=add(ap,tangent,-half);b=add(ap,tangent,half);ap=bc
    if mut=='small':ap=add(bc,normal,2.7)
    s.poly([a,b,ap],fill=1)
    fixed_ap=add(bc,normal,h)
    # straight stem starts at apex; sloped datum uses vertical stem as figure 27.
    d=1 if normal[1]>0 else -1
    end=(fixed_ap[0],fixed_ap[1]+6*d)
    s.line((fixed_ap[0],fixed_ap[1]+(1*d if mut=='gap' else 0)),end,.22)
    x,y=end;top=y if d==1 else y-7
    s.rect(x-3.5,top,x+3.5,top+7,.24);s.text(x,top+5.25,label,3.5)
def ted_h(s,a,b,y,ya,yb,t,mut=None):
    for x,q in ((a,ya),(b,yb)):s.line((x,q),(x,y+2),.22)
    s.line((a,y),(b,y),.22);s.arrow(a,y,-1,0);s.arrow(b,y,1,0)
    s.dtext((a+b)/2,y-2.2,t,box=mut!='unboxed')
def pol(c,r,a):a=math.radians(a);return (c[0]+r*math.cos(a),c[1]-r*math.sin(a))
def ted_ang(s,c,mut):
    s.line(c,pol(c,36,-45),.22);s.arc(*c,29,-45,45,.22)
    for th,sgn in ((-45,-1),(0,1)):
        a=math.radians(th);s.arrow(*pol(c,29,th),-sgn*math.sin(a),-sgn*math.cos(a))
    # Baseline on concave side, tangent to dimension arc. TED frame follows baseline.
    s.c.saveState();s.c.translate(*s.p(*pol(c,24.5,-22.5)));s.c.rotate(67.5)
    t='40°' if mut=='wrong_angle' else '45°';fs=3.5*U/CAP;s.c.setFont('Drawing',fs)
    w=pdfmetrics.stringWidth(t,'Drawing',fs);s.c.drawCentredString(0,0,t)
    if mut!='angle_unboxed':s.c.setLineWidth(.2*U);s.c.rect(-w/2-1.1*U,-1*U,w+2.2*U,5.4*U)
    s.c.restoreState()
def gdt(s,tip,n,frame_x,frame_y,kind,base,mut=None):
    el=add(tip,n,24)
    if mut=='bad_direction':el=add(el,(0,1),8)
    s.line(tip,el,.22);s.arrow(*tip,-(el[0]-tip[0])/math.dist(tip,el),-(el[1]-tip[1])/math.dist(tip,el))
    # Frame bottom-left corner aligns to elbow height; connection to middle left.
    x,y=frame_x,frame_y;s.line(el,(x,y+3.5),.22)
    s.rect(x,y,x+29,y+7,.24);s.line((x+7,y),(x+7,y+7),.24);s.line((x+22,y),(x+22,y+7),.24)
    if kind=='ang':
        s.line((x+.7,y+5.25),(x+6.3,y+5.25),.25);s.line((x+.7,y+5.25),(x+.7+3.5/math.tan(math.pi/6),y+1.75),.25)
    else:
        s.line((x+.7,y+5.25),(x+6.3,y+5.25),.25);s.line((x+3.5,y+1.75),(x+3.5,y+5.25),.25)
    s.text(x+14.5,y+5.25,'0,05',3.5);s.text(x+25.5,y+5.25,base,3.5)
def rough(s,tip,el,val):
    s.line(tip,el,.22);d=math.dist(tip,el);s.arrow(*tip,(tip[0]-el[0])/d,(tip[1]-el[1])/d)
    draw_parameter_symbol(s,el,value=val,style=SymbolStyle(width=.22))
def mark(s,q,tangent,normal,label,rev=False):
    a=add(q,tangent,-3);b=add(q,tangent,3);s.line(a,b,.8)
    if rev:normal=tuple(-v for v in normal)
    s.line(add(q,normal,-8),q,.22);s.arrow(*q,*normal)
    tx,ty=add(q,normal,-12);s.text(tx+4,ty+1,label,7)
def render(step,pdf,mut=None):
    shape=cq.importers.importStep(str(step)).val();f,p,l,b,v=views(shape)
    s=Sheet(pdf);s.c.setTitle('СПУРВ.0243 Опора измерительная учебная')
    s.rect(20,5,589,415,.6)
    for view,fn in ((f,F),(p,P),(l,L)):projection(s,view,fn)
    cut(s,v,Vv,mut)
    s.text(470,36,'В-В',7)
    # Section plane x+y=30 in the plan: endpoint trace diagonal, arrows looking -n.
    t=(1/math.sqrt(2),1/math.sqrt(2));n=(-t[0],t[1])
    for q in (add(P((0,30)),t,-5),add(P((30,0)),t,5)):
        if mut!='missing_cut_mark':mark(s,q,t,n,'В',mut=='reverse_cut')
    s.hd(90,190,245,190,190,'50±0,1' if mut!='wrong_length' else '51±0,1')
    s.vd(64,260,340,90,90,'40±0,1')
    # Heights from actual independent side plane addresses.
    s.vd(235,110,190,190,190,'40±0,1')
    s.vd(365,90,190,350,350,'50±0,1')
    s.vd(258,170,190,270,270,'10±0,1')
    # Figure 26a: limited part shown by a thick dash-dot line immediately outside the
    # actual bottom contour. No additional face in STEP, no hatch or false groove.
    # x=12..36; 48 paper mm. Explicit phase with a long dash under datum triangle.
    yy=193;xa,xb=114,162
    for a,b in ((114,125),(128,129),(132,143),(146,147),(150,162)):
        if mut!='missing_limited_dash':s.line((a,yy),(b,yy),.22 if mut=='thin_dash' else .4)
    datum(s,(119,yy),(1,0),(0,1),'А' if mut!='wrong_A' else 'Б','tip' if mut=='bad_A_tip' else 'gap' if mut=='bad_A_gap' else 'small' if mut=='small_datum' else None)
    ted_h(s,90,xa,232,190,yy,'12' if mut!='wrong_ted' else '13','unboxed' if mut=='unboxed_TED' else None)
    ted_h(s,xa,xb,232,yy,yy,'24','unboxed' if mut=='unboxed_TED' else None)
    # Angle of F1 is exact orientation of the plane relative to datum A.
    ted_ang(s,F((50,40)),mut)
    n1=(1/math.sqrt(2),-1/math.sqrt(2));t1=(1/math.sqrt(2),1/math.sqrt(2))
    datum(s,F((43,47)),t1,n1,'Б','tip' if mut=='bad_B_tip' else None)
    gdt(s,F((32,58)),n1,176,53,'ang','А' if mut!='swap_gdt' else 'Б', 'bad_direction' if mut=='bad_arrow' else None)
    rough(s,F((26,64)),(156,25),'Ra 1,6')
    n2=(math.sqrt(2/3),-1/math.sqrt(3))
    gdt(s,Vv((0,50)),n2,494,72,'perp','Б' if mut!='swap_gdt' else 'А')
    rough(s,Vv((10,50-10*math.sqrt(2))),(511,102),'Ra 1,6' if mut!='wrong_ra' else 'Ra 3,2')
    rough(s,F((46,0)),(218,222),'Ra 3,2')
    general_finish(s,tip=(520,25),bracket_tip=(574,23),value='Ra 6,3',brackets=(565,587,20))
    notes=['1. Неуказанные предельные отклонения','    линейных размеров ±0,1 мм, углов ±1°.',
           '2. База А: участок нижней плоскости','    по всей ширине детали.',
           '3. Материал и технология не заданы.','4. Учебная геометрия. Не для производства.']
    if mut=='wrong_extent':notes[3]='    только по середине ширины детали.'
    for j,t0 in enumerate(notes):s.text(407,304+8*j,t0,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',page_format='А2')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0243.step',ROOT/'SPURV-0243.pdf')
