"""Assembly and separate specification: double-supported roller."""
import math,csv
from geometry import ROOT,R,views,read_occurrences,closed_loops,NAMES
from sheet_style import S,U,CAP
from form2_layout import form2
from form1_layout import form1
ROOTNAME='Опора роликовая вилочная'
def front(p):return (55+2*p[0],165-2*p[1])
def top(p):return (55+2*p[0],310-2*p[1])
def A(p):return (320+2*p[0],165-2*p[1])
def B(p):return (470+2*p[0],300-2*p[1])
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def hatching(s,g,direction,fn):
    loops=closed_loops(g['section']);path=s.c.beginPath()
    for row in loops:
        p=[fn(q) for q in row]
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
def mark_h(s,x,y,t,direction):
    s.line((x-2.5,y),(x+2.5,y),.65);q=(x,y-direction*9);s.line(q,(x,y),.22);s.arrow(x,y,0,direction);s.text(x-8 if x<45 else x+8,y-direction*7,t,7)
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0097 СБ - Опора роликовая вилочная')
    a,d=read_occurrences(step);f,t,ac,bc,sa,sb=views(a,d)
    s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top)
    for n,g in sa.items():hatching(s,g,-1 if n.startswith('P4_') else 1,A)
    if mutation=='hatched_axle':
        from geometry import cut_projection
        hatching(s,cut_projection(d[NAMES[2]].Solids()[0],1,30,-1,(1,0,0)),1,A)
    for n,g in sb.items():
        if mutation!='missing_bush_hatch' or n!=NAMES[3]:
            hatching(s,g,-1 if n.startswith('P4_') else 1,B)
    outline(s,ac,A);outline(s,bc,B)
    s.text(420,25,'А-А',7);s.text(410,182,'Б-Б' if mutation!='wrong_section_ref' else 'А-А',7 if mutation!='wrong_section_size' else 3.5)
    s.hd(45,265,27,165-2*(36+19/math.sqrt(3)),165-2*(36+19/math.sqrt(3)),'110*' if mutation!='wrong_length' else '109*')
    s.hd(85,225,38,53,53,'70±0,1')
    s.vd(280,53,165,225,255,'56*')
    s.hd(95,215,340,300,300,'60±0,2')
    s.hd(55,95,352,310,300,'20±0,1')
    s.vd(26,190,310,55,55,'60*')
    s.vd(490,188,268,410,410,'⌀40±0,1')
    s.leader((215+7/math.sqrt(2),200-7/math.sqrt(2)),(270,197),(316,197),'4 отв. ⌀7±0,1',3.5)
    for x,y in R['fork']['mount_xy']:
        xx,yy=top((x,y))
        s.center((xx-10,yy),(xx+10,yy),anchors=[(xx,yy)])
        s.center((xx,yy-10),(xx,yy+10),anchors=[(xx,yy)])
    s.center((39,93),(271,93))
    s.center((304,93),(536,93))
    s.center((362,228),(458,228),anchors=[(410,228)])
    s.center((410,184),(410,276),anchors=[(410,228)])
    for xx in (38,272):mark_h(s,xx,250,'А',-1 if mutation!='reverse_cut' else 1)
    for yy in (181,325):
        s.line((105,yy-2.5),(105,yy+2.5),.65);s.line((96,yy),(105,yy),.22);s.arrow(105,yy,1,0);s.text(116,yy-4,'Б',7)
    # Five positions and six occurrences, two equal bushes with distinct addresses.
    pos(s,(340,155),(299,166),(285,166),1)
    pos(s,(420,75),(430,42),(444,42),2)
    pos(s,(315,96),(295,57),(309,57),3)
    pos(s,(362,79),(350,39),(336,39),4)
    pos(s,(478,79),(490,39),(504,39),2 if mutation=='wrong_position' else 4)
    pos(s,(524,77),(551,65),(565,65),5)
    lines=['1. * Размеры для справок.',
      '2. Оси установочных отверстий: 5±0,1 мм',
      '    от продольной грани, шаг 50±0,2 мм.',
      '3. Осевой зазор по 3 мм; до основания 6 мм.',
      '4. Резьбы, посадки и материал не назначены.',
      '5. Масса и рабочие нагрузки не определены.',
      '6. Деталировки не входят в комплект.',
      '7. Учебное задание. Не для производства.']
    if mutation=='wrong_note':lines[3]='3. Осевой зазор по 4 мм; до основания 6 мм.'
    for i,txt in enumerate(lines):s.text(405,307+6*i,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['drawing_designation'],name=ROOTNAME,material='',scale='2:1',page_format='А2',revision='01',mass_display='')
    s.finish()

COLS=(20,26,32,40,110,173,183,205)
def specification(path,mutation=None):
    s=S(path);s.w,s.h=210,297;s.c.setPageSize((210*U,297*U))
    s.c.setTitle('СПУРВ.0097 - Спецификация');s.rect(20,5,205,292,.5)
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
        s.text(36,y,str(row['position']),3.4);s.text(42,y,row['designation'],3.3,False);s.text(112,y,'Вал' if mutation=='wrong_name' and i==1 else row['name'],3.3,False);s.text(178,y,'1' if mutation=='wrong_quantity' and i==3 else str(row['quantity']),3.4)
        s.text(184,y,'Не выпущ.',2.4,False)
    form2(s,R['designation'],ROOTNAME,mutation)
    s.finish()
def spec_csv(path):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'))
        w.writerows([p['position'],p['section'],p['designation'],p['name']+(' '+p['standard'] if 'standard'in p else ''),p['quantity']] for p in R['parts'])
if __name__=='__main__':
    render(ROOT/'SPURV-0097.step',ROOT/'SPURV-0097.pdf')
    specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv')
