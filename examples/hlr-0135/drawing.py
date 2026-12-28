"""Civil educational insert-holder assembly and separate specification."""
import math,csv
from geometry import ROOT,R,views,read_occurrences,closed_loops,NAMES
from sheet_style import S,U,CAP
from form2_layout import form2
from form1_layout import form1
ROOTNAME='Держатель пластины'
def front(p):return (55+2*p[0],110-2*p[1])
def top(p):return (55+2*p[0],200-2*p[1])
def A(p):return (330+2*p[0],110-2*p[1])
def B(p):return (380+2*p[0],205-2*p[1])
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def hatching(s,g,direction,fn,spacing=4):
    loops=closed_loops(g['section']);path=s.c.beginPath()
    for row in loops:
        p=[fn(q) for q in row]
        path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    if direction>0:
        for k in range(0,1015,spacing):s.line((k,0),(k-420,420),.22)
    else:
        for k in range(-420,600,spacing):s.line((k,0),(k+420,420),.22)
    s.c.restoreState()
def mark(s,x,y,t,direction):
    s.line((x,y-2.5),(x,y+2.5),.65);q=(x-direction*9,y);s.line(q,(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*12,y-4,t,7)
def pos(s,anchor,elbow,end,n):
    s.line(anchor,elbow,.22);s.line(elbow,end,.22)
    s.c.circle(*s.p(*anchor),.60*U,stroke=0,fill=1)
    s.text((elbow[0]+end[0])/2,elbow[1]-1.5,str(n),5)
def mark_h(s,x,y,t,direction):
    s.line((x-2.5,y),(x+2.5,y),.65);q=(x,y-direction*9);s.line(q,(x,y),.22);s.arrow(x,y,0,direction);s.text(x-8 if x<45 else x+8,y-direction*7,t,7)
def D(p):return (100+10*(p[0]-63),393-10*(p[1]-4))
def mark(s,x,y,t,direction,horizontal,label):
    if horizontal:
        s.line((x-2.5,y),(x+2.5,y),.65);s.line((x,y-direction*9),(x,y),.22);s.arrow(x,y,0,direction);s.text(x,y-direction*17,t,label)
    else:
        s.line((x,y-2.5),(x,y+2.5),.65);s.line((x-direction*9,y),(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*15,y+2,t,label)
def detail(s,g,sa,m=None):
    xl,yb=D((63,4));xr,yt=D((75,18))
    s.c.saveState();s.c.clipPath(s.path([(xl,yt),(xr,yt),(xr,yb),(xl,yb)]),stroke=0,fill=0)
    if m!='detail_missing':
        for n,q in sa.items():hatching(s,q,1 if n==NAMES[0] else -1,D,4)
        outline(s,g,D)
    s.c.restoreState()
    # Thin actual crop boundary through the material, not a fabricated machined edge.
    pts=[(xl,D((63,17))[1]),(xl-.6,280),(xl+.6,310),(xl-.6,340),(xl+.6,370),(xl,yb),(120,yb-.7),(140,yb+.7),(160,yb-.7),(180,yb+.7),(200,yb-.7),(xr,yb),(xr-.6,370),(xr+.6,340),(xr-.6,310),(xr+.6,280),(xr,D((75,17))[1])]
    for a,b in zip(pts,pts[1:]):s.line(a,b,.22)
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0135 СБ - Держатель пластины')
    a,d=read_occurrences(step);f,t,ac,bc,sa,sb=views(a,d)
    s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top)
    for n,g in sa.items():
        if mutation!='no_holder_hatch' or n!=NAMES[0]:hatching(s,g,1 if n==NAMES[0] else (-1 if mutation!='same_hatch' else 1),A,4)
    for n,g in sb.items():
        if mutation!='no_insert_hatch' or n!=NAMES[1]:hatching(s,g,1 if n==NAMES[0] else -1,B,4)
    outline(s,ac,A);outline(s,bc,B)
    label=5 if mutation=='small_label' else 7
    s.text(413,58,'А-А',label);s.text(400,157,'А-А' if mutation=='wrong_caption' else 'Б-Б',label)
    s.text(160,240,'В',label);s.text(174,240,'(10:1)',3.5)
    X=lambda x:55+2*x;Z=lambda z:110-2*z;T=lambda y:200-2*y
    # Only assembly reference dimensions; component processing drawings have not been released.
    s.hd(X(0),X(83),130,Z(0),Z(12),'83*' if mutation!='wrong_length' else '84*')
    s.vd(37,Z(17),Z(0),X(58),X(0),'17*')
    s.vd(35,T(20),T(0),X(0),X(0),'20*')
    s.hd(X(0),X(58),214,T(0),T(5),'58*' if mutation!='wrong_insert_x' else '59*')
    s.hd(X(0),X(69),228,T(0),T(10),'69*' if mutation!='wrong_screw_x' else '70*')
    s.vd(250,T(10),T(0),X(69),X(80),'10*')
    s.hd(X(80),X(83),142,Z(16),Z(12),'3*',short=True)
    s.center((X(69)-13,T(10)),(X(69)+13,T(10)),anchors=[(X(69),T(10))])
    s.center((X(69),T(10)-13),(X(69),T(10)+13),anchors=[(X(69),T(10))])
    s.center((468,70),(468,102),anchors=[(468,86)])
    s.center((400,165),(400,209),anchors=[(400,188)])
    # Cut marks through actual screw axis, full sections retain fastener uncut by convention.
    for xx in (47,262):mark(s,xx,T(10),'А',1 if mutation=='reverse_A' else -1,True,label)
    for yy in (72,117):mark(s,X(69),yy,'Б',-1,False,label)
    pos(s,(95,94),(73,65),(52,65),1)
    pos(s,(205,188),(222,157),(240,157),2 if mutation!='wrong_position_insert' else 3)
    pos(s,(195,176),(170,147),(153,147),3 if mutation!='wrong_position_screw' else 2)
    if mutation=='wrong_position_anchor':
        # Overlay an extra false marker, rejected by exact marker count.
        pos(s,(100,94),(115,68),(132,68),1)
    cx,cy=A((69,11));r=20;s.circle(cx,cy,r,.22);q=(cx+r/math.sqrt(2),cy+r/math.sqrt(2));s.leader(q,(495,132),(513,132),'В',label,False)
    detail(s,ac,sa,mutation)
    # Nominal bottom clearance of conditional fastener, explicitly reference only.
    s.vd(235,D((71,6))[1],D((71,5))[1],D((71,6))[0],D((71.1,5))[0],'1*' if mutation!='wrong_clearance' else '2*')
    s.center((160,253),(160,383),anchors=[(160,323)])
    if mutation=='old_tt_header':s.text(405,314,'Технические требования',3.3,False)
    for y,txt in [(316,'* Размеры для справок.'),(322,'1. Глухое отв. поз. 1: ⌀4,2*, глубина 7*.'),(328,'2. Отв. поз. 2: ⌀4,4*; цековка ⌀8,2*, гл. 2,5*.'),(334,'3. Винт условный; резьба не задана.'),(340,'4. Номинальные контакты; зазоры не утверждены.'),(346,'5. Деталировки и материалы не подтверждены.'),(352,'6. Не для производства.')]:
        s.text(405,y,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['drawing_designation'],name=ROOTNAME,material='',scale='2:1',page_format='А2',revision='01',mass_display='')
    s.finish()

COLS=(20,26,32,40,110,173,183,205)
def specification(path,mutation=None):
    s=S(path);s.w,s.h=210,297;s.c.setPageSize((210*U,297*U))
    s.c.setTitle('СПУРВ.0135 - Спецификация');s.rect(20,5,205,292,.5)
    for x in COLS[1:-1]:s.line((x,5),(x,252),.24)
    levels=[20]+list(range(28,253,8))
    for y in levels:s.line((20,y),(205,y),.24 if y>20 else .5)
    for x,t,k in ((23,'Ф-т',2.2),(29,'Зона',2.1),(36,'Поз.',2.4),(75,'Обозначение',3.2),(141.5,'Наименование',3.2),(178,'Кол.',2.5),(194,'Примечание',2.5)):s.text(x,14,t,k)
    def heading(y,t):
        s.text(112,y,t,3.5,False);fs=3.5*U/CAP;w=s.c.stringWidth(t,'Drawing',fs)/U;s.line((112,y+.6),(112+w,y+.6),.22)
    heading(33.6,'Документация')
    s.text(23,41.6,'А2',2.7);s.text(42,41.6,R['drawing_designation'],3.3,False);s.text(112,41.6,'Сборочный чертёж',3.3,False)
    heading(57.6,'Детали')
    for i,row in enumerate(R['parts']):
        y=65.6+8*i
        s.text(36,y,str(row['position']),3.4);s.text(42,y,row['designation'],3.3,False);s.text(112,y,'Державка' if mutation=='wrong_name' and i==1 else row['name'],3.3,False);s.text(178,y,'2' if mutation=='wrong_quantity' and i==1 else str(row['quantity']),3.4)
        s.text(184,y,'Не выпущ.',2.4,False)
    form2(s,R['designation'],ROOTNAME,mutation)
    s.finish()
def spec_csv(path):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'))
        w.writerows([p['position'],p['section'],p['designation'],p['name'],p['quantity']] for p in R['parts'])
if __name__=='__main__':
    render(ROOT/'SPURV-0135.step',ROOT/'SPURV-0135.pdf')
    specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv')
