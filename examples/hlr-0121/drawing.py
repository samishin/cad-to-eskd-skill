"""Assembly and separate specification: circular positioning base."""
import math,csv
from geometry import ROOT,R,views,read_occurrences,closed_loops,NAMES
from sheet_style import S,U,CAP
from form2_layout import form2
from form1_layout import form1
ROOTNAME='База поворотная'
def front(p):return (55+2*p[0],120-2*p[1])
def top(p):return (55+2*p[0],380-2*p[1])
def A(p):return (320+2*p[0],125-2*p[1])
def B(p):return (560+2*p[0],270-2*p[1])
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
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0121 СБ - База поворотная')
    a,d=read_occurrences(step);f,t,ac,bc,sa,sb=views(a,d)
    s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top)
    for n,g in sa.items():
        if mutation!='missing_bush_hatch' or n!=NAMES[2]:hatching(s,g,-1 if n.startswith(('P2','P4')) else 1,A,3 if n.startswith('P4') else 4)
    if mutation=='hatched_pin':
        from geometry import cut_projection
        hatching(s,cut_projection(d[NAMES[4]].Solids()[0],1,50,-1,(1,0,0)),1,A)
    for n,g in sb.items():hatching(s,g,-1 if n.startswith(('P2','P4')) else 1,B,3 if n.startswith('P4') else 4)
    outline(s,ac,A);outline(s,bc,B)
    s.text(440,15,'А-А',7);s.text(460,183,'Б-Б' if mutation!='wrong_section_ref' else 'А-А',7 if mutation!='wrong_section_size' else 3.5)
    s.hd(55,295,24,100,100,'120*' if mutation!='wrong_length' else '119*')
    s.vd(30,48,120,139,55,'36*')
    s.hd(85,265,139,88,88,'⌀90±0,1')
    s.vd(27,180,380,55,55,'100*')
    s.leader((275+7/math.sqrt(2),360+7/math.sqrt(2)),(304,347),(347,347),'4 отв. ⌀7±0,1',3.3)
    from geometry import index_xy
    for x,y in R['base']['mount_xy']:
        xx,yy=top((x,y));s.center((xx-10,yy),(xx+10,yy),anchors=[(xx,yy)]);s.center((xx,yy-10),(xx,yy+10),anchors=[(xx,yy)])
    for x,y in index_xy():
        xx,yy=top((x,y))
        if abs(y-50)>1e-6:s.center((xx-8,yy),(xx+8,yy),anchors=[(xx,yy)])
        s.center((xx,yy-8),(xx,yy+8),anchors=[(xx,yy)])
    for x,y in R['pins']['xy']:
        xx,yy=top((x,y));s.center((xx,yy-12),(xx,yy+12),anchors=[(xx,yy)])
    s.center((80,280),(270,280),anchors=[(105,280),(139,280),(175,280),(211,280),(245,280)]);s.center((175,185),(175,375),anchors=[(175,280)])
    s.center((175,42),(175,124));s.center((440,45),(440,129));s.center((460,193),(460,276))
    for xx in (43,303):mark_h(s,xx,280,'А',-1 if mutation!='reverse_cut' else 1)
    for yy in (167,384):
        s.line((175,yy-2.5),(175,yy+2.5),.65);s.line((166,yy),(175,yy),.22);s.arrow(175,yy,1,0);s.text(186,yy-4 if yy==167 else yy+4,'Б',7)
    pos(s,(340,115),(310,137),(296,137),1)
    pos(s,(380,85),(365,45),(351,45),2)
    pos(s,(424,85),(414,143),(400,143),3)
    pos(s,(420,67),(437,33),(451,33),4)
    pos(s,(404,57),(396,27),(382,27),5)
    pos(s,(476,57),(489,27),(503,27),2 if mutation=='wrong_position' else 5)
    lines=['1. * Размеры для справок.', '2. Ось диска: 60 мм от левой и 50 мм от передней грани.', '3. Установочные оси: 10 и 110 мм от левой;', '    10 и 90 мм от передней грани.', '4. 6 отв. ⌀5 на ⌀70, через 60°;', '    два из них на продольной оси.', '5. Угловая фиксация и посадки не заданы.', '6. Материал, масса и нагрузки не заданы.', '7. Деталировки не выпущены.', '8. Учебное задание. Не для производства.']
    if mutation=='wrong_note':lines[4]='4. 6 отв. ⌀5 на ⌀72, через 60°;'
    for i,txt in enumerate(lines):s.text(405,289+5.9*i,txt,3.0,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['drawing_designation'],name=ROOTNAME,material='',scale='2:1',page_format='А2',revision='01',mass_display='')
    s.finish()

COLS=(20,26,32,40,110,173,183,205)
def specification(path,mutation=None):
    s=S(path);s.w,s.h=210,297;s.c.setPageSize((210*U,297*U))
    s.c.setTitle('СПУРВ.0121 - Спецификация');s.rect(20,5,205,292,.5)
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
        s.text(36,y,str(row['position']),3.4);s.text(42,y,row['designation'],3.3,False);s.text(112,y,'Вал' if mutation=='wrong_name' and i==1 else row['name'],3.3,False);s.text(178,y,'1' if mutation=='wrong_quantity' and i==4 else str(row['quantity']),3.4)
        s.text(184,y,'Не выпущ.',2.4,False)
    form2(s,R['designation'],ROOTNAME,mutation)
    s.finish()
def spec_csv(path):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'))
        w.writerows([p['position'],p['section'],p['designation'],p['name']+(' '+p['standard'] if 'standard'in p else ''),p['quantity']] for p in R['parts'])
if __name__=='__main__':
    render(ROOT/'SPURV-0121.step',ROOT/'SPURV-0121.pdf')
    specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv')
