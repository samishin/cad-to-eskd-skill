"""Educational A2 assembly and separate A4 Form2 specification."""
import math,csv
from geometry import ROOT,R,views,read_occurrences,closed_loops,NAMES
from sheet_style import S,U,CAP
from form2_layout import form2
from form1_layout import form1
ROOTNAME='Планка роликовая'
def front(p):return (48+2*p[0],112-2*p[1])
def top(p):return (48+2*p[0],342-2*p[1])
def A(p):return (530+2*p[0],112-2*p[1])
def B(p):return (300+2*p[0],253-2*p[1])
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def hatching(s,g,direction,fn,spacing=4):
    loops=closed_loops(g['section']);path=s.c.beginPath()
    for row in loops:
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    if direction>0:
        for k in range(0,1015,spacing):s.line((k,0),(k-420,420),.22)
    else:
        for k in range(-420,600,spacing):s.line((k,0),(k+420,420),.22)
    s.c.restoreState()
def pos(s,anchor,elbow,end,n):
    s.line(anchor,elbow,.22);s.line(elbow,end,.22);s.c.circle(*s.p(*anchor),.60*U,stroke=0,fill=1)
    s.text((elbow[0]+end[0])/2,elbow[1]-1.5,str(n),5)


POS=[('T',(132,286),(140,322),(154,322),1),('A',(476,66),(444,64),(430,64),2),
 ('B',(488,197),(531,190),(545,190),3),('A',(482,86),(440,91),(426,91),4),
 ('B',(480,224),(527,235),(541,235),5),('A',(498,48),(546,41),(560,41),6),
 ('B',(468,175),(528,167),(542,167),7)]
NOTES=['1. * Размеры для справок; все номиналы справочные.',
       '2. Планка: толщина 10 мм; вершины плана (x; y):',
       '    (0; 0), (100; 50), (100; 86), (0; 36) мм.',
       '3. Оси роликов (x; y): (18; 27) и (82; 59) мм.',
       '    Ось отверстия ⌀9: (50; 43) мм.',
       '    Отсчёт x, y от нижней левой вершины плана.',
       '4. Отверстия планки под оси: ⌀10,2 и ⌀12,2 мм.',
       '    Высота роликов 14 и 18; отверстия ⌀10,6 и ⌀12,6 мм.',
       '    Втулки ⌀16×6 и ⌀20×9; отверстия ⌀10,4 и ⌀12,4 мм.',
       '    Оси ⌀10 и ⌀12; головки ⌀16×4 и ⌀20×4 мм.',
       '5. Посадки, крепление, удержание, материал, Ra,',
       '    масса и допустимые нагрузки не назначены.',
       '6. Деталировки не выпущены.',
       '7. Учебное задание. Не для производства.']
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle(R['drawing_designation']+' - '+ROOTNAME)
    a,d=read_occurrences(step);f,t,ac,bc,sa,sb=views(a,d)
    s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top)
    for n,g in sa.items():
        if mutation=='missing_small_hatch' and n==NAMES[3]:continue
        dr=-1 if n==NAMES[3] else 1
        if mutation=='same_hatch' and n==NAMES[3]:dr=1
        hatching(s,g,dr,A,4)
    for n,g in sb.items():
        hatching(s,g,-1 if n==NAMES[4] else 1,B,4)
    if mutation=='hatched_pin':
        from geometry import cut_projection
        hatching(s,cut_projection(d[NAMES[5]].Solids()[0],1,27,1,(-1,0,0)),1,A,3)
    outline(s,ac,A);outline(s,bc,B)
    s.text(494,14,'А–А' if mutation!='wrong_section_ref' else 'Б–Б',7 if mutation!='wrong_section_size' else 3.5)
    s.text(464,126,'Б–Б',7)
    s.hd(48,250,134,112,74,'101*' if mutation!='wrong_length' else '100*')
    s.vd(265,30,112,212,248,'41*')
    s.vd(270,170,342,248,48,'86*')
    s.hd(464,524,25,52,52,'⌀30*' if mutation!='wrong_roller' else '⌀38*')
    s.hd(426,502,137,179,179,'⌀38*' if mutation!='wrong_roller' else '⌀30*')
    s.leader((148+9/math.sqrt(2),256-9/math.sqrt(2)),(147,233),(169,233),'⌀9*',3.5)
    for x,y,d0 in ((18,27,30),(82,59,38),(50,43,9)):
        cx,cy=top((x,y));r=d0+4
        s.center((cx-r,cy),(cx+r,cy),anchors=[(cx,cy)])
        s.center((cx,cy-r),(cx,cy+r),anchors=[(cx,cy)])
    for cx in (84,212):s.center((cx,22),(cx,119))
    s.center((494,40),(494,119));s.center((464,163),(464,260))
    for xx in (36,260):
        s.line((xx-2.5,288),(xx+2.5,288),.8);s.line((xx,278),(xx,288),.22);s.arrow(xx,288,0,1 if mutation!='reverse_cut' else -1);s.text(xx,273,'А',7)
        s.line((xx-2.5,224),(xx+2.5,224),.8);s.line((xx,234),(xx,224),.22);s.arrow(xx,224,0,-1);s.text(xx,242,'Б',7)
    for i,(v,a0,b0,c0,n) in enumerate(POS):
        if mutation=='wrong_position' and i==1:n=3
        if mutation=='wrong_position_anchor' and i==1:a0=POS[3][1]
        pos(s,a0,b0,c0,n)
    for i,t in enumerate(NOTES):
        if mutation=='wrong_note' and i==3:t=t.replace('18; 27','18; 28')
        s.text(350,263+6.5*i,t,3.5,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['drawing_designation'],name=ROOTNAME,material='',scale='2:1',page_format='А2',revision='01',mass_display='')
    s.finish()
COLS=(20,26,32,40,110,173,183,205)
def specification(path,mutation=None):
    s=S(path);s.w,s.h=210,297;s.c.setPageSize((210*U,297*U));s.c.setTitle(R['designation']+' - Спецификация');s.rect(20,5,205,292,.5)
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
        nm=R['parts'][2]['name'] if mutation=='wrong_name' and i==1 else row['name'];s.text(36,y,str(row['position']),3.4);s.text(42,y,row['designation'],3.3,False);s.text(112,y,nm,3.3,False);s.text(178,y,'2' if mutation=='wrong_quantity' and i==4 else str(row['quantity']),3.4);s.text(184,y,'Не выпущ.' if mutation!='false_detail_release' or i!=1 else 'Выпущен',2.4,False)
        if mutation=='wrong_format' and i==1:s.text(23,y,'А4',2.7)
    form2(s,R['designation'],ROOTNAME,mutation);s.finish()
def spec_csv(path):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'));w.writerows([p['position'],p['section'],p['designation'],p['name'],p['quantity']] for p in R['parts'])
if __name__=='__main__':
    render(ROOT/'SPURV-0167.step',ROOT/'SPURV-0167.pdf');specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv')
