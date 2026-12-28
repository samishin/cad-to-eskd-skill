"""Assembly and separate specification: stepped sliding carriage."""
import math,csv
from geometry import ROOT,R,views,read_occurrences,closed_loops,NAMES
from sheet_style import S,U,CAP
from form2_layout import form2
from form1_layout import form1
ROOTNAME='Направляющая с кареткой'
def front(p):return (55+2*p[0],130-2*p[1])
def top(p):return (55+2*p[0],315-2*p[1])
def A(p):return (320+2*p[0],135-2*p[1])
def B(p):return (540+2*p[0],282-2*p[1])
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
    s=S(pdf);s.c.setTitle('СПУРВ.0117 СБ - Направляющая с кареткой')
    a,d=read_occurrences(step);f,t,ac,bc,sa,sb=views(a,d)
    s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top)
    for n,g in sa.items():
        if mutation!='missing_insert_hatch' or n!='P1_UNIT/INSERT_L':hatching(s,g,-1 if 'INSERT' in n or 'STOP' in n else 1,A)
    if mutation=='hatched_pin':
        from geometry import cut_projection
        hatching(s,cut_projection(d['P1_UNIT/PIN_L'].Solids()[0],1,24,-1,(1,0,0)),1,A)
    for n,g in sb.items():hatching(s,g,-1 if 'INSERT' in n or 'STOP' in n else 1,B)
    outline(s,ac,A);outline(s,bc,B)
    s.text(440,51,'А-А',7);s.text(470,204,'Б-Б' if mutation!='wrong_section_ref' else 'А-А',7 if mutation!='wrong_section_size' else 3.5)
    s.hd(55,295,41,82,82,'120*' if mutation!='wrong_length' else '119*')
    s.vd(30,66,130,155,55,'32*')
    s.vd(27,187,315,55,55,'64*')
    s.hd(55,115,346,315,291,'30±0,1')
    s.hd(115,235,358,291,291,'60*')
    s.hd(81,115,335,251,291,'17*')
    s.hd(235,269,335,291,251,'17*')
    s.leader((275+6/math.sqrt(2),283+6/math.sqrt(2)),(304,289),(343,289),'4 отв. ⌀6±0,1',3.5)
    for x,y in R['guide']['mount_xy']:
        xx,yy=top((x,y));s.center((xx-9,yy),(xx+9,yy),anchors=[(xx,yy)]);s.center((xx,yy-9),(xx,yy+9),anchors=[(xx,yy)])
    for x,y in R['carriage']['pin_xy']:
        xx,yy=top((x,y));s.center((xx-11,yy),(xx+11,yy),anchors=[(xx,yy)]);s.center((xx,yy-11),(xx,yy+11),anchors=[(xx,yy)])
    s.center((420,65),(420,137));s.center((460,211),(460,285))
    for xx in (43,303):mark_h(s,xx,267,'А',-1 if mutation!='reverse_cut' else 1)
    for yy in (174,320):
        s.line((195,yy-2.5),(195,yy+2.5),.65);s.line((186,yy),(195,yy),.22);s.arrow(195,yy,1,0);s.text(206,yy-4 if yy==174 else yy+4,'Б',7)
    pos(s,(440,91),(462,66),(476,66),1)
    pos(s,(330,127),(310,149),(296,149),2)
    pos(s,(73,251),(47,234),(33,234),3)
    pos(s,(277,251),(305,234),(319,234),2 if mutation=='wrong_position' else 3)
    lines=['1. * Размеры для справок.', '2. Зазоры до упоров по 17 мм; боковые', '    зазоры верхней ступени по 2 мм.', '3. Установочные оси: 10 и 110 мм от левой', '    грани; 16 и 48 мм от передней грани.', '4. Состав поз. 1 в отдельной спецификации.', '5. Материал, посадки и нагрузки не заданы.', '6. Деталировки и СБ узла не выпущены.', '7. Учебное задание. Не для производства.']
    if mutation=='wrong_note':lines[1]='2. Зазоры до упоров по 18 мм; боковые'
    for i,txt in enumerate(lines):s.text(405,294+5.9*i,txt,3.0,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['drawing_designation'],name=ROOTNAME,material='',scale='2:1',page_format='А2',revision='01',mass_display='')
    s.finish()

COLS=(20,26,32,40,110,173,183,205)
SUBNAME='Каретка в сборе'
def specification(path,mutation=None,child=False):
    s=S(path);s.w,s.h=210,297;s.c.setPageSize((210*U,297*U))
    s.c.setTitle('СПУРВ.0117 - Спецификация');s.rect(20,5,205,292,.5)
    for x in COLS[1:-1]:s.line((x,5),(x,252),.24)
    for y in [20]+list(range(28,253,8)):s.line((20,y),(205,y),.24 if y>20 else .5)
    for x,t,k in ((23,'Ф-т',2.2),(29,'Зона',2.1),(36,'Поз.',2.4),(75,'Обозначение',3.2),(141.5,'Наименование',3.2),(178,'Кол.',2.5),(194,'Примечание',2.5)):s.text(x,14,t,k)
    def heading(y,t):
        s.text(112,y,t,3.5,False);fs=3.5*U/CAP;w=s.c.stringWidth(t,'Drawing',fs)/U;s.line((112,y+.6),(112+w,y+.6),.22)
    def row(y,r):
        s.text(36,y,str(r['position']),3.4);s.text(42,y,r['designation'],3.3,False);s.text(112,y,'Вал' if mutation=='wrong_name' and r['position']==2 else r['name'],3.3,False);s.text(178,y,'1' if (mutation=='wrong_quantity' and r['position']==3) or (mutation=='sub_wrong_quantity' and child and r['position']==4) else str(r['quantity']),3.4);s.text(184,y,'СБ не вып.' if (not child and r['position']==1) else 'Не выпущ.',2.4,False)
    if child:
        heading(33.6,'Детали')
        for i,r in enumerate(R['subassembly_parts']):row(41.6+8*i,r)
        form2(s,'СПУРВ.0117.100',SUBNAME,mutation)
    else:
        heading(33.6,'Документация');s.text(23,41.6,'А2',2.7);s.text(42,41.6,R['drawing_designation'],3.3,False);s.text(112,41.6,'Сборочный чертёж',3.3,False)
        heading(57.6,'Сборочные единицы');row(65.6,R['parts'][0]);heading(81.6,'Детали');row(89.6,R['parts'][1]);row(97.6,R['parts'][2]);form2(s,R['designation'],ROOTNAME,mutation)
    s.finish()
def spec_csv(path,child=False):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'));w.writerows([p['position'],p['section'],p['designation'],p['name'],p['quantity']] for p in (R['subassembly_parts'] if child else R['parts']))
if __name__=='__main__':
    render(ROOT/'SPURV-0117.step',ROOT/'SPURV-0117.pdf');specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv');specification(ROOT/'subassembly-specification.pdf',child=True);spec_csv(ROOT/'subassembly-specification.csv',child=True)
