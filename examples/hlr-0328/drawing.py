"""One educational A1 from physical STEP projections and true full cuts."""
from geometry import *
from sheet_style import S as BaseS,U,CAP
from paper_form1_layout import form1
from centerlines import draw_center
class S(BaseS):
    def line(self,a,b,width=.24):super().line(a,b,max(.30,width))
    def poly(self,pts,width=.42,fill=0):super().poly(pts,max(.30,width),fill)
    def circle(self,x,y,r,w=.6,dash=None):super().circle(x,y,r,max(.30,w),dash=dash)
    def arc(self,x,y,r,start,extent,w=.23):super().arc(x,y,r,start,extent,max(.30,w))
def F(q):return 250+2*q[0],165-2*q[1]
def T(q):return 250+2*q[0],350-2*q[1]
def A(q):return 630+2*q[0],165-2*q[1]
def B(q):return 630+2*q[0],365-2*q[1]
def C(q):return 460+2*q[0],550-2*q[1]
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
def cut(s,g,fn,mut):
    from section_geometry import closed_loops
    if mut!='no_hatch':
        p=s.c.beginPath()
        for row in closed_loops(g['section']):
            row=[fn(v) for v in row];p.moveTo(*s.p(*row[0]))
            for v in row[1:]:p.lineTo(*s.p(*v))
            p.close()
        s.c.saveState();s.c.clipPath(p,stroke=0,fill=0,fillMode=0)
        for k in range(0,1450,4):s.line((k,0),(k-594,594),.30)
        s.c.restoreState()
    if mut=='removed_sections':
        for row in g['section']:
            for a,b in zip(row,row[1:]):
                if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
    else:outline(s,g['full'],fn)
def mark(s,q,d,label):
    x,y=q;dx,dy=d;s.line((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8)
    s.line((x-12*dx,y-12*dy),(x,y),.30);a,b=x-5.5*dx,y-5.5*dy;w=5.5*math.tan(math.radians(17.5));s.poly([(x,y),(a-w*dy,b+w*dx),(a+w*dy,b-w*dx)],fill=1)
    s.text(x-18*dx,y-18*dy,label,7)
def radial(s,r,cx,y,towards_center,txt,mut=None):
    side=1 if cx<0 else -1
    x=cx+side*math.sqrt(r*r-y*y);pt=T((x,y));dx,dy=(cx-x)/r,y/r
    sign=1 if towards_center else -1
    el=(pt[0]+28*dx*sign,pt[1]+28*dy*sign)
    end=(el[0]+(23 if dx*sign>0 else -23),el[1])
    s.leader(pt,el,end,txt,3.5)
def render(step,pdf,mut=None):
    s=S(pdf);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.60)
    m=read(step);f,t,a,b,c=views(m);outline(s,f,F);outline(s,t,T);cut(s,a,A,mut);cut(s,b,B,mut);cut(s,c,C,mut)
    s.text(630,48,'А-А',7);s.text(630,246,'Б-Б',7);s.text(460,435,'В-В',7)
    s.hd(110,390,187,165,165,'140' if mut!='wrong_length' else '141')
    s.vd(404,77,165,390,390,'44' if mut!='wrong_height' else '45')
    s.vd(91,270,430,110,110,'80')
    s.hd(110,126,445,430,410,'8')
    s.hd(374,390,445,410,430,'8')
    s.vd(104,270,290,110,126,'10')
    s.vd(104,410,430,126,110,'10')
    # Actual pocket depths from the upper contour down to each distinct floor.
    for x,z,top,label in [(526,8,506,'36'),(630,16,590,'28'),(730,24,682,'20')]:
        xx=x
        s.vd(xx,77,165-2*z,top,xx+9,label if mut!='wrong_depth' or z!=16 else '27')
    # A/Y0, B/Y16, C/X−23. Actual C observer +X points left on plan.
    for x in (100,400):
        mark(s,(x,350 if mut!='wrong_A_station' else 352),(0,1) if mut=='reverse_A' else (0,-1),'А')
        mark(s,(x,318 if mut!='wrong_B_station' else 320),(0,-1) if mut=='reverse_B' else (0,1),'Б')
    for y in (260,440):
        mark(s,(204 if mut!='wrong_C_station' else 206,y),(1,0) if mut=='reverse_C' else (-1,0),'В')
    # Radial leader lies on actual radius; the shorter segment is inside the adjacent void.
    radial(s,78,-104,20,True,'R78' if mut!='wrong_radius' else 'R79')
    radial(s,84,-104,-20,False,'R84')
    radial(s,84,104,20,False,'R84')
    radial(s,78,104,-20,True,'R78')
    # Distinct surveyed floor/cavity labels in plan; no asserted tolerance.
    for x,t0 in [(155,'К1'),(250,'К2'),(345,'К3')]:s.text(x,352,t0,5)
    # Actual window silhouette on C section, its 10x10 projection.
    s.hd(450,470,455,490,490,'10' if mut!='wrong_window_width' else '11')
    s.vd(548,490,510,470,470,'10' if mut!='wrong_window_height' else '11')
    # Table of radius centres and window position, from the left/front/lower outer corner.
    rows=[('Положение','X','Y','Z'),('Центр левой кривизны','-34','40','—'),('Центр правой кривизны','174','40','—'),('Передняя нижняя кромка окна','—','35','20'),('Секущая А-А','—','40','—'),('Секущая Б-Б','—','56','—'),('Секущая В-В','47','—','—')]
    if mut=='wrong_centres':rows[1]=('Центр левой кривизны','-33','40','—')
    if mut=='wrong_window_offset':rows[3]=('Передняя нижняя кромка окна','—','36','20')
    cols=(34,181,218,255,292);yy=470
    s.text(163,yy-6,'Координаты, мм',4)
    for x in cols:s.line((x,yy),(x,yy+8*len(rows)),.30)
    for i in range(len(rows)+1):s.line((cols[0],yy+i*8),(cols[-1],yy+i*8),.30)
    for i,row in enumerate(rows):
        for j,q in enumerate(row):s.text((cols[j]+cols[j+1])/2,yy+5.8+i*8,q,3.5)
    notes=['1. X, Y, Z от левого переднего нижнего угла.','2. К1, К2 и К3 — три открытые ячейки.','3. Окно соединяет К1 и К2; К3 отделена.','4. Материал, допуски, шероховатость, нагрузки','    и технология не заданы.','5. Учебная геометрия. Не для производства.']
    if mut=='false_authority':notes[4]='    Технология литья утверждена.'
    for i,q in enumerate(notes):s.text(650,462+11*i,q,3.2,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True,mass_display='',paper_mode=True)
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0328.step',ROOT/'SPURV-0328.pdf')
