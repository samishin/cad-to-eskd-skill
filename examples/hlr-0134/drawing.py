"""Assembly and separate specification: protective-cover hinge."""
import math,csv
from geometry import ROOT,R,views,read_occurrences,closed_loops,NAMES
from sheet_style import S,U,CAP
from form2_layout import form2
from form1_layout import form1
ROOTNAME='Петля шарнирная'
def front(p):return (55+2*p[0],100-2*p[1])
def top(p):return (55+2*p[0],280-2*p[1])
def A(p):return (320+2*p[0],110-2*p[1])
def B(p):return (440+4*p[0],250-4*p[1])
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
    s=S(pdf);s.c.setTitle('СПУРВ.0134 СБ - Петля шарнирная')
    a,d=read_occurrences(step);f,t,ac,bc,sa,sb=views(a,d)
    s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top)
    for n,g in sa.items():
        if mutation!='missing_leaf_hatch' or n!=NAMES[1]:hatching(s,g,-1 if n.startswith('P2') else 1,A,3 if n.startswith('P5') else 4)
    if mutation=='hatched_pin':
        from geometry import cut_projection
        hatching(s,cut_projection(d[NAMES[2]].Solids()[0],1,0,-1,(1,0,0)),1,A)
    if mutation=='hatched_washer':
        from geometry import cut_projection
        hatching(s,cut_projection(d[NAMES[3]].Solids()[0],1,0,-1,(1,0,0)),1,A,3)
    for n,g in sb.items():hatching(s,g,-1 if n.startswith(('P2','P3')) else 1,B,3)
    outline(s,ac,A);outline(s,bc,B)
    s.text(420,50,'А-А',7);s.text(440,196,'Б-Б' if mutation!='wrong_section_ref' else 'А-А',7 if mutation!='wrong_section_size' else 3.5);s.text(440,205,'(4:1)',3.5)
    s.hd(43,261,67,90,90,'109*' if mutation!='wrong_length' else '108*')
    s.vd(27,210,338,55,65,'64*')
    s.vd(575,226,274,440,556,'⌀12*')
    s.vd(289,264,274,300,300,'2,5*')
    s.leader((233+6/math.sqrt(2),236-6/math.sqrt(2)),(250,220),(284,220),'3 отв. ⌀6±0,1',3.3)
    s.leader((105-5.5/math.sqrt(2),320+5.5/math.sqrt(2)),(82,345),(48,345),'2 отв. ⌀5,5±0,1',3.3)
    s.leader((167,320),(171,347),(195,347),'Паз 12×5',3.3)
    for x,y in R['leaf_a']['mount_xy']+R['leaf_b']['mount_xy']:
        xx,yy=top((x,y));s.center((xx-10,yy),(xx+10,yy),anchors=[(xx,yy)]);s.center((xx,yy-10),(xx,yy+10),anchors=[(xx,yy)])
    for x in (46.5,53.5):
        xx,yy=top((x,-20));s.center((xx,yy-9),(xx,yy+9),anchors=[(xx,yy)])
    s.center((137,320),(173,320),anchors=[top((46.5,-20)),top((53.5,-20))])
    s.center((37,100),(267,100));s.center((37,280),(267,280));s.center((302,110),(532,110))
    s.center((411,250),(469,250),anchors=[(440,250)]);s.center((440,221),(440,279),anchors=[(440,250)])
    for xx in (38,269):mark_h(s,xx,280,'А',-1 if mutation!='reverse_cut' else 1)
    for yy in (198,356):
        s.line((155,yy-2.5),(155,yy+2.5),.65);s.line((146,yy),(155,yy),.22);s.arrow(155,yy,1,0);s.text(166,yy-4 if yy==198 else yy+4,'Б',7)
    pos(s,(115,230),(102,202),(88,202),1)
    pos(s,(185,310),(205,347),(219,347),2)
    pos(s,(360,110),(353,136),(339,136),3)
    pos(s,(318,102),(304,77),(290,77),4)
    pos(s,(520,102),(533,77),(547,77),4)
    pos(s,(524,102),(545,136),(559,136),2 if mutation=='wrong_position' else 5)
    lines=['1. * Размеры для справок.', '2. Положение карт на листе 180°;', '    осевой зазор между завитками 1 мм.', '3. Оси отв. карты 1: x = 10, 50, 89 мм,', '    y = 22 мм. Карта 2: x = 25, 75 мм,', '    y = -20 мм; центр паза x = 50 мм.', '    Отсчёт x от левого торца карты 1, y от оси.', '4. Крепление оси и кольца не назначено.', '5. Материал, масса и нагрузки не заданы.', '6. Деталировки не выпущены.', '7. Учебное задание. Не для производства.']
    if mutation=='wrong_note':lines[2]='    осевой зазор между завитками 2 мм.'
    for i,txt in enumerate(lines):s.text(405,292+5.6*i,txt,3.0,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['drawing_designation'],name=ROOTNAME,material='',scale='2:1',page_format='А2',revision='01',mass_display='')
    s.finish()

COLS=(20,26,32,40,110,173,183,205)
def specification(path,mutation=None):
    s=S(path);s.w,s.h=210,297;s.c.setPageSize((210*U,297*U))
    s.c.setTitle('СПУРВ.0134 - Спецификация');s.rect(20,5,205,292,.5)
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
    render(ROOT/'SPURV-0134.step',ROOT/'SPURV-0134.pdf')
    specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv')
