"""One A1, three orthogonal and two true auxiliary views, two full cuts."""
from geometry import *
from sheet_style import S as BaseS,U,CAP
class S(BaseS):
    def line(self,a,b,width=.24):super().line(a,b,max(.30,width))
    def arc(self,x,y,r,start,extent,w=.23):super().arc(x,y,r,start,extent,max(.30,w))
    def poly(self,pts,width=.42,fill=0):super().poly(pts,max(.30,width),fill)
import sys
sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
from paper_form1_layout import form1
from centerlines import draw_center
from roughness_symbol import draw_symbol
from reportlab.pdfbase import pdfmetrics
def F(p):return 185+p[0],150-p[1]
def T(p):return 185+p[0],310-p[1]
def L(p):return 55+p[0],150-p[1]
def A(p):return 478+2*p[0],170-2*p[1]
def B(p):return 478+2*p[0],365-2*p[1]
def C(p):return 55+p[0],515-p[1]
def D(p):return 210+p[0],560-p[1]
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def section(s,g,fn,omit=False,only=False):
    path=s.c.beginPath()
    for row in closed_loops(g['section']):
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    if not omit:
        s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
        for k in range(0,1450,4):s.line((k,0),(k-594,594),.22)
        s.c.restoreState()
    if only:
        for row in g['section']:
            for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
    else:outline(s,g['full'],fn)
def mark(s,x,y,t,direction):
    s.line((x-3,y),(x+3,y),.8);s.line((x,y-direction*9),(x,y),.22);s.arrow(x,y,0,direction);s.text(x,y-direction*17,t,7)
def mark_side(s,x,y,t,direction):
    s.line((x,y-3),(x,y+3),.8);s.line((x-direction*9,y),(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*15,y+3,t,7)
def vd(s,x,a,b,xa,xb,t):
    if b-a>=25:s.vd(x,a,b,xa,xb,t)
    else:
        for y,q in ((a,xa),(b,xb)):s.line((q,y),(x+(-2 if x<q else 2),y),.22)
        s.line((x,a-(20 if b-a<13 else 5)),(x,b+5),.22);s.arrow(x,a,0,1);s.arrow(x,b,0,-1);s.dtext(x-1.8,a-10 if b-a<13 else (a+b)/2,t,True)
def hd(s,a,b,y,ya,yb,t):s.hd(a,b,y,ya,yb,t,short=(b-a<25))
def cross(s,c,r=5):
    draw_center(s,(c[0]-r-4,c[1]),(c[0]+r+4,c[1]),anchors=[c]);draw_center(s,(c[0],c[1]-r-4),(c[0],c[1]+r+4),anchors=[c])
def arrow_view(s,tip,u,label,wrong=False,reverse=False):
    ux,uy=u;ux,uy=(-ux,-uy) if reverse else (ux,uy);n=2.7 if wrong else 5.5;half=n*math.tan(math.radians(17.5/2))
    tail=(tip[0]-19.5*ux,tip[1]-19.5*uy);base=(tip[0]-n*ux,tip[1]-n*uy)
    s.line(tail,tip,.22);s.poly([tip,(base[0]-half*uy,base[1]+half*ux),(base[0]+half*uy,base[1]-half*ux)],fill=1)
    s.text(tail[0]-8*uy,tail[1]+8*ux+2,label,7)
def axis_dim(s,p,q,offset,txt):
    # Shift into the actual void, clear of the centreline; perpendicular witnesses.
    m=math.dist(p,q);u=((q[0]-p[0])/m,(q[1]-p[1])/m);n=(-u[1],u[0])
    a=(p[0]+offset*n[0],p[1]+offset*n[1]);b=(q[0]+offset*n[0],q[1]+offset*n[1])
    for c,e in ((p,a),(q,b)):s.line(c,(e[0]+math.copysign(1,offset)*n[0]*2,e[1]+math.copysign(1,offset)*n[1]*2),.22)
    s.line(a,b,.22);s.arrow(*a,-u[0],-u[1]);s.arrow(*b,*u)
    ang=math.degrees(math.atan2(-u[1],u[0]));ang=ang-180 if ang>90 else ang+180 if ang<-90 else ang
    t=((a[0]+b[0])/2+(-1.6 if u[0]>0 else 1.6)*n[0],(a[1]+b[1])/2+(-1.6 if u[0]>0 else 1.6)*n[1])
    s.c.saveState();s.c.translate(*s.p(*t));s.c.rotate(ang);s.c.setFont('Drawing',3.5*U/CAP);s.c.drawCentredString(0,0,txt);s.c.restoreState()
    return a,b,u
def angle(s,p,start,extent,r,txt,label):
    t0=math.radians(start);t1=math.radians(start+extent)
    def pt(t,l):return p[0]+l*math.cos(t),p[1]-l*math.sin(t)
    for t in (t0,t1):s.line(p,pt(t,r+3),.22)
    s.arc(*p,r,start,extent,.22)
    s.arrow(*pt(t0,r),math.sin(t0),math.cos(t0));s.arrow(*pt(t1,r),-math.sin(t1),-math.cos(t1))
    s.text(*label,txt)
def rough(s,tip,el,t):
    s.line(tip,el,.22);d=(tip[0]-el[0],tip[1]-el[1]);m=math.hypot(*d);s.arrow(*tip,d[0]/m,d[1]/m);draw_symbol(s,el,value=t)
def render(step,pdf,mutation=None):
    s=S(pdf);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' - '+R['name'])
    body=cq.importers.importStep(str(step)).val();f,t,l,a,b,c,d=views(body);s.rect(20,5,836,589,.6)
    outline(s,f,F);outline(s,t,T);outline(s,l,L);section(s,a,A,mutation=='no_hatch_A',mutation=='section_only_A');section(s,b,B,mutation=='no_hatch_B',mutation=='section_only_B')
    if mutation!='missing_C':outline(s,c,C)
    outline(s,d,D)
    s.text(558,49,'А–А' if mutation!='wrong_section_label' else 'Б–Б',7);s.text(575,49,'(2:1)',3.5,False)
    s.text(594,241,'Б–Б',7);s.text(611,241,'(2:1)',3.5,False)
    s.text(113,457,'В',7);s.text(250,433,'Г',7)
    # Master envelope and front/right ellipse-centre addresses.
    hd(s,185,301,174,150,150,'116±0,1' if mutation!='wrong_length' else '117±0,1')
    vd(s,325,106,150,301,301,'44±0,1')
    vd(s,161,230,310,185,185,'80±0,1')
    c1=F((45,17));c2=L((50,10))
    cross(s,c1,5);cross(s,c2,5)
    hd(s,185,c1[0],93,106,c1[1]-5,'45±0,1')
    vd(s,171,c1[1],150,c1[0]-8,185,'17±0,1')
    hd(s,55,c2[0],93,106,c2[1]-5,'50±0,1')
    vd(s,145,c2[1],150,c2[0]+8,135,'10±0,1')
    # Stadium centres and dimensions; the radius defines both equal ends.
    for x in (42,78):cross(s,T((x,48)),5)
    c0=T((42,48));c3=T((78,48))
    hd(s,185,c0[0],215,230,c0[1]-9,'42±0,1')
    hd(s,c0[0],c3[0],204,c0[1]-9,c3[1]-9,'36±0,1')
    vd(s,322,c0[1],310,c3[0]+9,301,'48±0,1')
    for x,dx in ((42,-1),(78,1)):
        tip=T((x+dx*10*math.sqrt(.5),48+10*math.sqrt(.5)))
        el=(tip[0]+dx*12,tip[1]-12);s.leader(tip,el,(el[0]+dx*22,el[1]),'R10±0,1')
    # Section traces outside body; A x45 looking from +X, B y50 from -Y.
    for y in (222,318):mark_side(s,230,y,'А',1 if mutation=='reverse_A' else -1)
    for x in (177,309):mark(s,x,260,'Б',1 if mutation=='reverse_B' else -1)
    # Exact section-specific axis dimensions and angles.
    p=A((0,17));q=A((36*math.cos(math.radians(30)),35));u=(math.cos(math.radians(30)),-.5)
    p2=B((116,10));q2=B((116-28*math.cos(math.radians(45)),10+28*math.sin(math.radians(45))));v=(-math.sqrt(.5),-math.sqrt(.5))
    for k,j in ((p,q),(p2,q2)):
        dx,dy=j[0]-k[0],j[1]-k[1];m=math.hypot(dx,dy);draw_center(s,(k[0]-7*dx/m,k[1]-7*dy/m),(j[0]+7*dx/m,j[1]+7*dy/m),anchors=[k,j])
    axis_dim(s,p,q,6,'36±0,1' if mutation!='wrong_depth_P1' else '31,2±0,1')
    axis_dim(s,p2,q2,-6,'28±0,1' if mutation!='wrong_depth_P2' else '19,8±0,1')
    angle(s,p,180,30,30,'30°±0,5°' if mutation!='wrong_angle' else '35°±0,5°',(432,153))
    angle(s,p2,315,45,29,'45°±0,5°',(752,363))
    # Dedicated viewing arrows lie on the true sight direction outside material.
    t1=(p[0]-49*u[0],p[1]-49*u[1]);t2=(p2[0]-49*v[0],p2[1]-49*v[1])
    arrow_view(s,t1,u,'В',mutation=='short_arrow',mutation=='reverse_view')
    arrow_view(s,t2,v,'Г',mutation=='short_arrow_G',False)
    # Chamber depth from actual top to floor, extension placed separately above cut.
    vd(s,650,82,114,638,594,'16±0,1' if mutation!='wrong_floor' else '17±0,1')
    rough(s,A((48,28)),(575,63),'Ra 3,2' if mutation!='wrong_ra_floor' else 'Ra 6,3')
    # Actual cylindrical wall points on axial section; avoid labelling the cap.
    theta=math.radians(30);rough(s,A((18*math.cos(theta)-4*math.sin(theta),17+18*math.sin(theta)+4*math.cos(theta))),(528,50),'Ra 1,6')
    theta=math.radians(45);rough(s,B((116-14*math.cos(theta)+3.5*math.sin(theta),10+14*math.sin(theta)+3.5*math.cos(theta))),(700,255),'Ra 3,2')
    # Axis-normal view: true circular HLR, address diameter at the circle.
    c4=C((45,17*math.cos(math.radians(30))));c5=D((50,(116+10)*math.sqrt(.5)))
    cross(s,c4,4);cross(s,c5,3.5)
    for cp,r,el,end,txt in ((c4,4,(130,487),(161,487),'⌀8±0,1'),(c5,3.5,(283,455),(314,455),'⌀7±0,1')):
        dx,dy=el[0]-cp[0],el[1]-cp[1];m=math.hypot(dx,dy);tip=(cp[0]+r*dx/m,cp[1]+r*dy/m)
        s.leader(tip,el,end,('⌀7±0,1' if r==4 else '⌀8±0,1') if mutation=='swap_diameter' else txt)
    notes=['1. Глубины 36 и 28 измерены вдоль собственных осей','    от пересечения оси с плоскостью входа до плоского дна.',
           '2. Полости и входы независимы, сообщения отсутствуют.',
           '3. В, Г — дополнительные виды вдоль осей цилиндров.',
           '4. Остальные поверхности не нормированы.',
           '5. Материал, назначение сопряжений и технология не утверждены.',
           '6. Учебная геометрия. Не для производства.']
    for i,line in enumerate(notes):s.text(646,446+i*10,line,3.5,False)
    form1(s,designation=R['designation'],name=R['name'],material='',scale='1:1',page_format='А1',revision='01',mass_display='',paper_mode=True)
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0242.step',ROOT/'SPURV-0242.pdf')
