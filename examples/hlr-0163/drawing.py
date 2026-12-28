"""Educational A2 assembly and separate A4 form2 specification."""
import math,csv
from geometry import ROOT,R,views,read_occurrences,closed_loops,NAMES
from sheet_style import S,U,CAP
from form2_layout import form2
from form1_layout import form1
ROOTNAME='Рычаг шарнирный'
def front(p):return (48+2*p[0],112-2*p[1])
def top(p):return (48+2*p[0],342-2*p[1])
def A(p):return (345+2*p[0],112-2*p[1])
def B(p):return (560+2*p[0],253-2*p[1])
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

# Material coordinates are independently checked in check.py.
POS=[('A',(357,42),(340,17),(326,17),1),('A',(481,38),(495,17),(509,17),2),
 ('T',(110,195),(146,193),(160,193),3),('A',(415,75),(411,133),(425,133),4),
 ('A',(338,65),(310,88),(296,88),5),('A',(381,45),(382,17),(396,17),6),
 ('A',(449,43),(450,17),(464,17),7)]
# Anchor 4 lies below center on bush wall; 6,7 lie above center inside spacer annulus.
NOTES=['1. * Размеры для справок; все номиналы справочные.',
       '2. Ось пальца: y = 28 мм; z = 26 мм.',
       '    Ось отверстия рычага: x = 35 мм; y = 82 мм.',
       '3. 2 отв. ⌀6,5 сквозных в проушине 1; y = 6, 46 мм.',
       '    2 отв. ⌀8,5 сквозных в проушине 2; y = 7, 49 мм.',
       '    Оси: x = 6 и 68 мм соответственно.',
       '    Начало x, y: левый нижний угол проушины 1; z от опоры.',
       '4. Номиналы: палец ⌀12; отверстия проушин ⌀12,4;',
       '    втулка ⌀16 и ⌀12,2; отверстие рычага ⌀16,2.',
       '    Кольца ⌀20/⌀12,3 и ⌀22/⌀12,3; длины 13 и 15 мм.',
       '5. Посадки, удержание, материал, Ra, масса и',
       '    допустимые нагрузки не назначены.',
       '6. Деталировки не выпущены.',
       '7. Учебное задание. Не для производства.']
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle(R['drawing_designation']+' - '+ROOTNAME)
    a,d=read_occurrences(step);f,t,ac,bc,sa,sb=views(a,d)
    s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top)
    for n,g in sa.items():
        if mutation=='missing_bush_hatch' and n==NAMES[3]:continue
        dr=1 if n in (NAMES[0],NAMES[1],NAMES[2]) else -1
        if mutation=='same_hatch' and n==NAMES[5]:dr=1
        hatching(s,g,dr,A,3 if n==NAMES[3] else 4)
    for n,g in sb.items():
        hatching(s,g,1 if n in (NAMES[2],NAMES[4]) else -1,B,3 if n==NAMES[3] else 4)
    if mutation=='hatched_pin':
        from geometry import cut_projection
        hatching(s,cut_projection(d[NAMES[4]].Solids()[0],1,28,-1,(1,0,0)),1,A,3)
    outline(s,ac,A);outline(s,bc,B)
    s.text(420,22,'А–А' if mutation!='wrong_section_ref' else 'Б–Б',7 if mutation!='wrong_section_size' else 3.5)
    s.text(470,164,'Б–Б',7)
    s.hd(38,206,132,80,72,'84*' if mutation!='wrong_length' else '83*')
    s.vd(224,28,112,200,200,'42*')
    s.vd(231,158,342,132,200,'92*')
    s.hd(48,200,365,342,342,'76*')
    s.hd(369,395,149,80,80,'13*' if mutation!='wrong_spacer' else '15*')
    s.hd(435,465,149,82,82,'15*' if mutation!='wrong_spacer' else '13*')
    s.leader((118-7/math.sqrt(2),178-7/math.sqrt(2)),(153,168),(184,168),'⌀7*',3.5)
    s.center((30,286),(215,286),anchors=[(48,286),(118,286),(200,286)])
    s.center((118,156),(118,345),anchors=[(118,178),(118,286)])
    for x,y,d0 in ((6,6,6.5),(6,46,6.5),(68,7,8.5),(68,49,8.5)):
        cx,cy=top((x,y));r=d0+4
        s.center((cx-r,cy),(cx+r,cy),anchors=[(cx,cy)])
        s.center((cx,cy-r),(cx,cy+r),anchors=[(cx,cy)])
    s.center((106,178),(130,178),anchors=[(118,178)])
    s.center((30,60),(215,60));s.center((327,60),(512,60))
    s.center((492,201),(516,201),anchors=[(504,201)])
    s.center((504,187),(504,215),anchors=[(504,201)])
    for xx in (28,218):
        s.line((xx-2.5,286),(xx+2.5,286),.8);s.line((xx,296),(xx,286),.22);s.arrow(xx,286,0,-1 if mutation!='reverse_cut' else 1);s.text(xx,304,'А',7)
    for yy in (148,354):
        s.line((118,yy-2.5),(118,yy+2.5),.8);s.line((109,yy),(118,yy),.22);s.arrow(118,yy,1,0);s.text(130,yy+3,'Б',7)
    for i,(v,a0,b0,c0,n) in enumerate(POS):
        if mutation=='wrong_position' and i==5:n=7
        if mutation=='wrong_position_anchor' and i==5:a0=POS[6][1]
        pos(s,a0,b0,c0,n)
    for i,t in enumerate(NOTES):
        if mutation=='wrong_note' and i==7:t=t.replace('12,4','12,5')
        s.text(350,263+6.8*i,t,3.5,False)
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
    render(ROOT/'SPURV-0163.step',ROOT/'SPURV-0163.pdf');specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv')
