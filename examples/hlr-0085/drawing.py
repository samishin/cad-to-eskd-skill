"""Assembly and separate specification, educational nominal state."""
import math,csv
from geometry import ROOT,R,views,read_occurrences,closed_loops,NAMES
from sheet_style import S,U,CAP
from form2_layout import form2
from form1_layout import form1
ROOTNAME='Опора винтовая'
def front(p):return (260+2*p[0],163-2*p[1])
def end(p):return (65+2*p[0],163-2*p[1])
def A(p):return (110+2*p[0],341-2*p[1])
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def hatching(s,g,direction):
    loops=closed_loops(g['section']);path=s.c.beginPath()
    for row in loops:
        p=[A(q) for q in row]
        path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    if direction>0:
        for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    else:
        for k in range(-420,600,4):s.line((k,0),(k+420,420),.22)
    s.c.restoreState()
def mark(s,x,y,t,direction):
    s.line((x,y-2.5),(x,y+2.5),.65);q=(x-direction*9,y);s.line(q,(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*12,y-4,t,7)
def pos(s,anchor,elbow,end,n):
    s.line(anchor,elbow,.22);s.line(elbow,end,.22)
    s.c.circle(*s.p(*anchor),.60*U,stroke=0,fill=1)
    s.text((elbow[0]+end[0])/2,elbow[1]-1.5,str(n),5)
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0085 СБ - Опора винтовая')
    a,d=read_occurrences(step);f,t,c,sec=views(a,d)
    s.rect(20,5,589,415,.6)
    outline(s,f,front);outline(s,t,end)
    hatching(s,sec[NAMES[0]],1)
    if mutation=='hatched_nut':hatching(s,sec[NAMES[2]],-1)
    hatching(s,sec[NAMES[3]],1)
    if mutation=='hatched_screw':hatching(s,sec[NAMES[1]],1)
    outline(s,c,A)
    s.text(189,211,'А-А',7)
    X=lambda x:260+2*x;Z=lambda z:163-2*z;Y=lambda y:65+2*y
    s.hd(X(0),X(79),181,Z(0),Z(10),'79*' if mutation!='wrong_length' else '78*')
    s.vd(245,Z(50),Z(0),X(0),X(0),'50*')
    s.hd(Y(0),Y(60),185,Z(0),Z(0),'60*')
    s.hd(Y(8),Y(52),197,Z(25),Z(25),'44±0,2')
    s.hd(Y(0),Y(8),209,Z(0),Z(25),'8±0,1')
    s.vd(202,Z(25),Z(0),Y(52),Y(60),'25±0,1')
    s.center((X(3)-7,Z(25)),(X(79)+7,Z(25)))
    for y,z in R['body']['mount_yz']:
        xx,yy=end((y,z))
        s.center((xx-10,yy),(xx+10,yy),anchors=[(xx,yy)])
        s.center((xx,yy-10),(xx,yy+10),anchors=[(xx,yy)])
    xx,yy=end((30,25))
    s.center((xx-40,yy),(xx+40,yy),anchors=[(xx,yy)])
    s.center((xx,yy-40),(xx,yy+40),anchors=[(xx,yy)])
    s.leader((Y(52)+7/math.sqrt(2),Z(25)-7/math.sqrt(2)),(198,53),(240,53),'2 отв. ⌀7±0,1',3.5)
    for yy in (57,175):mark(s,Y(30),yy,'А',-1 if mutation=='reverse_cut' else 1)
    s.center((A((0,25))[0]-6,A((0,25))[1]),(A((79,25))[0]+6,A((79,25))[1]))
    pos(s,(118,326),(95,353),(81,353),1)
    pos(s,(208,285),(223,225),(237,225),2)
    pos(s,(188,310),(194,363),(208,363),3 if mutation!='wrong_position' else 2)
    pos(s,(258,310),(288,348),(302,348),4)
    lines=['1. * Размеры для справок.','2. Зазор до дна отверстия 12 мм, справочно.',
     '3. Винт и резьбовые отверстия в STEP','    представлены номинальными цилиндрами.',
     '4. Резьбы, посадки и фиксация пяты','    не разработаны.',
     '5. Материал, масса, ход и нагрузки','    не назначены.',
     '6. Деталировки не входят в комплект.',
     '7. Учебное задание. Не для производства.']
    if mutation=='wrong_note':lines[9]='7. Допущено к производству.'
    for i,txt in enumerate(lines):s.text(405,258+9*i,txt,3.5,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['drawing_designation'],name=ROOTNAME,material='',scale='2:1',page_format='А2',revision='01',mass_display='')
    s.finish()

COLS=(20,26,32,40,110,173,183,205)
def specification(path,mutation=None):
    s=S(path);s.w,s.h=210,297;s.c.setPageSize((210*U,297*U))
    s.c.setTitle('СПУРВ.0085 - Спецификация');s.rect(20,5,205,292,.5)
    for x in COLS[1:-1]:s.line((x,5),(x,252),.24)
    levels=[20]+list(range(28,253,8))
    for y in levels:s.line((20,y),(205,y),.24 if y>20 else .5)
    for x,t,k in ((23,'Ф-т',2.2),(29,'Зона',2.1),(36,'Поз.',2.4),(75,'Обозначение',3.2),(141.5,'Наименование',3.2),(178,'Кол.',2.5),(194,'Примечание',2.5)):s.text(x,14,t,k)
    def heading(y,t):
        s.text(112,y,t,3.5,False);fs=3.5*U/CAP;w=s.c.stringWidth(t,'Drawing',fs)/U;s.line((112,y+.6),(112+w,y+.6),.22)
    heading(33.6,'Документация')
    s.text(23,41.6,'А2',2.7);s.text(42,41.6,R['drawing_designation'],3.3,False);s.text(112,41.6,'Сборочный чертёж',3.3,False)
    heading(57.6,'Детали')
    for i,row in enumerate(R['parts'][:4]):
        y=65.6+8*i
        s.text(36,y,str(row['position']),3.4);s.text(42,y,row['designation'],3.3,False);s.text(112,y,'Вал' if mutation=='wrong_name' and i==1 else row['name'],3.3,False);s.text(178,y,'2' if mutation=='wrong_quantity' and i==1 else '1',3.4)
        s.text(184,y,'Не выпущ.',2.4,False)
    form2(s,R['designation'],ROOTNAME,mutation)
    s.finish()
def spec_csv(path):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'))
        w.writerows([p['position'],p['section'],p['designation'],p['name']+(' '+p['standard'] if 'standard'in p else ''),p['quantity']] for p in R['parts'])
if __name__=='__main__':
    render(ROOT/'SPURV-0085.step',ROOT/'SPURV-0085.pdf')
    specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv')
