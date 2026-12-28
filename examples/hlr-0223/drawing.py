from geometry import *
from sheet_style import S,U,CAP
from form1_layout import form1
from roughness_symbol import draw_parameter_symbol,SymbolStyle
from centerlines import draw_center
from reportlab.pdfbase import pdfmetrics
import math
def F(p):return (90+2*p[0],112-2*p[1])
def P(p):return (90+2*p[0],270-2*p[1])
def A(p):return (365+2*p[0],132-2*p[1])
def B(p):return (365+2*p[0],272-2*p[1])
def projection(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def cut(s,g,fn,mut=None):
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
def mark(s,q,n,t,shift):
    s.line((q[0]-3,q[1]),(q[0]+3,q[1]),.6)
    s.line((q[0],q[1]-6*n),q,.22);s.arrow(*q,0,n)
    s.text(q[0]+shift,q[1]+9,t,5)
def rough(s,tip,val,el=None):
    if el is None:el=tip
    else:
        s.line(tip,el,.22);dx,dy=tip[0]-el[0],tip[1]-el[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m)
    draw_parameter_symbol(s,el,value=val,style=SymbolStyle(width=.3))
def rottext(s,x,y,t,angle):
    s.c.saveState();s.c.translate(*s.p(x,y));s.c.rotate(angle);s.c.setFont('Drawing',3.5*U/CAP);s.c.drawCentredString(0,0,t);s.c.restoreState()
def bore_dim(s,fn,topx,theta,sign,rad,p0,label,dev,mut,tag):
    a=math.radians(theta);v=(sign*math.sin(a),math.cos(a));n=(math.cos(a),-sign*math.sin(a));top=fn((topx,26))
    def pt(t,q=0):return (top[0]+t*v[0]+q*n[0],top[1]+t*v[1]+q*n[1])
    c=pt(p0);end=52/math.cos(a)
    if tag=='A':
        draw_center(s,pt(-38),pt(p0-8));draw_center(s,pt(p0+8),pt(end+7))
        if mut=='axis_through_'+tag:s.line(pt(p0-8),pt(p0+8),.22)
    else:
        draw_center(s,pt(-38),pt(end+7),anchors=[pt(0),pt(p0)])
    # Arc angle from vertical, outside the body. The axis is only a witness.
    s.line(top,(top[0],top[1]-30),.22)
    start,extent=(90,30) if sign==1 else (45,45)
    def pol(r,t):
        th=math.radians(t);return (top[0]+r*math.cos(th),top[1]-r*math.sin(th))
    s.arc(*top,26,start,extent,.22)
    for th,d in ((start,-1),(start+extent,1)):
        t=math.radians(th);s.arrow(*pol(26,th),-d*math.sin(t),-d*math.cos(t))
    text='30°±30\'' if tag=='A' else '45°±30\''
    if mut=='wrong_angle_'+tag:text='30°±1°' if tag=='A' else '45°±1°'
    mid=start+extent/2;rottext(s,*pol(28,mid),text,mid-90)
    # Diameter measured normal to bore axis, independent of the centreline.
    q1,q2=pt(p0,-rad),pt(p0,rad)
    if mut=='dia_on_axis_'+tag:q1,q2=pt(p0-rad),pt(p0+rad)
    s.line(q1,q2,.22);s.arrow(*q1,-n[0],-n[1]);s.arrow(*q2,n[0],n[1])
    # B bore: nominal+numerical fit annotation is wider than physical Ø10
    # at 2:1, so put it on the separate dimension continuation outside
    # the material rather than intersecting the walls/hatching (5.30).
    if tag=='B' and mut!='crowded_B_fit':
        s.line(q2,pt(p0,70),.22)
        x,y=pt(p0-1.6,58)
    else:x,y=pt(p0-1.6)
    s.c.saveState();s.c.translate(*s.p(x,y));s.c.rotate(sign*theta)
    fs=3.5*U/CAP;small=2.5*U/CAP
    if mut=='wrong_fit_'+tag:label=label.replace('H7','H8')
    tw=pdfmetrics.stringWidth(label,'Drawing',fs);dw=pdfmetrics.stringWidth(dev,'Drawing',small)
    startx=-(tw+dw+.6*U)/2
    s.c.setFont('Drawing',fs);s.c.drawString(startx,0,label)
    s.c.setFont('Drawing',small);s.c.drawString(startx+tw+.6*U,2.1*U,dev)
    s.c.restoreState()
    if tag=='A':rough(s,pt(44,-rad),'Ra 0,8' if mut!='swap_ra' else 'Ra 1,6',(448,147))
    else:rough(s,pt(50,-rad),'Ra 1,6' if mut!='swap_ra' else 'Ra 0,8',(450,290))
def render(step,pdf,mut=None):
    solid=cq.importers.importStep(str(step)).val();f,p,a,b=views(solid);s=S(pdf)
    s.c.setTitle('СПУРВ.0223 Колодка направляющая')
    s.rect(20,5,589,415,.6)
    projection(s,f,F);projection(s,p,P);cut(s,a,A,'no_hatch' if mut=='no_hatch_A' else None);cut(s,b,B,'no_hatch' if mut=='no_hatch_B' else None)
    s.text(455,35,'А-А',7);s.text(455,175,'Б-Б',7)
    s.hd(90,270,27,62,60,'90')
    s.vd(70,60,112,92,90,'26')
    # Visible 1 mm chamfer at scale 2:1, outer witness shared with length.
    s.line((92,60),(92,43),.22);s.line((78,45),(97,45),.22);s.arrow(90,45,1,0);s.arrow(92,45,-1,0);s.text(82,43.4,'1×45°' if mut!='wrong_chamfer' else '2×45°')
    rough(s,F((45,26)),'Ra 3,2')
    rough(s,F((30,0)),'Ra 3,2',(145,145))
    # Top-centre dimension origin on top plane. Ellipse axes only witnesses, never the dimension.
    s.vd(48,174,270,90,90,'48')
    for x,y0,y1 in ((138,242,270),(226,202,270)):
        draw_center(s,(x,y0-20),(x,y1),anchors=[(x,y0)])
    draw_center(s,(90,242),(156,242),anchors=[(138,242)])
    draw_center(s,(210,202),(270,202),anchors=[(226,202)])
    for x,y0,y1 in ((90,270,306),(138,270,292),(226,270,306)):s.line((x,y0),(x,y1),.22)
    for x1,y,t in ((138,290,'24±0,1'),(226,304,'68±0,1' if mut!='wrong_x_tol' else '68±0,2')):
        s.line((90,y),(x1,y),.22);s.arrow(90,y,-1,0);s.arrow(x1,y,1,0);s.dtext((90+x1)/2,y-1.6,t)
    s.line((90,242),(67,242),.22);s.line((90,270),(67,270),.22);s.line((69,242),(69,270),.22);s.arrow(69,242,0,-1);s.arrow(69,270,0,1);s.dtext(67.2,256,'14±0,1',True)
    s.line((270,202),(304,202),.22);s.line((270,270),(304,270),.22);s.line((302,202),(302,270),.22);s.arrow(302,202,0,-1);s.arrow(302,270,0,1);s.dtext(300.2,236,'34±0,1' if mut!='wrong_y_tol' else '34±0,2',True)
    if mut!='missing_cut_mark':
        for x,shift in ((58,-3),(278,5)):mark(s,(x,242),-1 if mut!='wrong_cut_direction' else 1,'А',shift)
    for x,shift in ((82,-4),(315,5)):mark(s,(x,202),-1,'Б',shift)
    bore_dim(s,A,24,30,1,12,28,'⌀12H7','(+0,018)',mut,'A')
    bore_dim(s,B,68,45,-1,10,34,'⌀10H7','(+0,015)',mut,'B')
    notes=['1. Неуказанные предельные отклонения','    линейных размеров ±0,2 мм, углов ±1°.', '2. Координаты отверстий заданы по центрам','    эллиптических входов на верхней плоскости.', '3. Материал, сопряжения и технология не заданы.', '4. Остальные поверхности не нормированы.', '5. Учебная геометрия. Не для производства.']
    if mut=='wrong_tt':notes[3]='    эллиптических выходов на нижней плоскости.'
    for j,t in enumerate(notes):s.text(363 if mut=='old_tt' else 407,311+7*j,t,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А2',revision='01',mass_display='')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0223.step',ROOT/'SPURV-0223.pdf')
