"""Assembly and separate specification: pulley on shaft."""
import math,csv
from geometry import ROOT,R,views,read_occurrences,closed_loops,NAMES
from sheet_style import S,U,CAP
from form2_layout import form2
from form1_layout import form1
ROOTNAME='Шкив с втулками'
def front(p):return (55+2*p[0],105-2*p[1])
def top(p):return (390+2*p[0],105-2*p[1])
def A(p):return (55+2*p[0],305-2*p[1])
def B(p):return (380+p[0],283-p[1])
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
    s=S(pdf);s.c.setTitle('СПУРВ.0112 СБ - Шкив с втулками')
    a,d=read_occurrences(step);f,t,ac,bc,sa,sb=views(a,d)
    s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top)
    for n,g in sa.items():
        if mutation!='missing_bush_hatch' or n!=NAMES[2]:hatching(s,g,-1 if n.startswith(('P3','P4','P6')) else 1,A)
    if mutation=='hatched_shaft':
        from geometry import cut_projection
        hatching(s,cut_projection(d[NAMES[0]].Solids()[0],1,0,-1,(1,0,0)),1,A)
    for n,g in sb.items():hatching(s,g,-1 if n.startswith('P4') else 1,B)
    outline(s,ac,A);outline(s,bc,B)
    s.text(165,220,'А-А',7);s.text(380,225,'Б-Б' if mutation!='wrong_section_ref' else 'А-А',7 if mutation!='wrong_section_size' else 3.5);s.text(380,233,'(1:1)',3.5)
    s.hd(55,275,211,125,125,'110*' if mutation!='wrong_length' else '109*')
    s.hd(105,225,202,185,185,'60±0,1')
    s.vd(290,25,185,225,225,'⌀80±0,1')
    s.hd(55,105,397,325,385,'25*')
    s.hd(225,275,397,385,325,'25*')
    s.vd(302,285,325,275,275,'⌀20*')
    for yy in (17,199):
        s.line((390,yy-2.5),(390,yy+2.5),.65);s.line((399,yy),(390,yy),.22);s.arrow(390,yy,-1 if mutation!='reverse_cut' else 1,0);s.text(403,yy-4 if yy==17 else yy+4,'А',7)
        yb=yy if yy==17 else 190
        s.line((201,yb-2.5),(201,yb+2.5),.65);s.line((192,yb),(201,yb),.22);s.arrow(201,yb,1,0);s.text(212,yb-4 if yy==17 else yb+5,'Б',7)
    s.center((49,105),(281,105));s.center((49,305),(281,305));
    s.center((304,105),(476,105),anchors=[(390,105)]);s.center((390,19),(390,191),anchors=[(390,105)])
    s.center((334,283),(426,283),anchors=[(380,283)]);s.center((380,237),(380,329),anchors=[(380,283)])
    # Position balloons are bound to physical instances, not abstract geometries.
    pos(s,(65,305),(47,326),(33,326),1)
    pos(s,(125,60),(120,16),(106,16),2)
    pos(s,(121,277),(97,252),(83,252),3)
    pos(s,(205,271),(237,252),(251,252),4)
    pos(s,(97,81),(94,60),(80,60),5)
    pos(s,(233,81),(240,54),(254,54),5)
    pos(s,(85,75),(70,42),(56,42),6)
    pos(s,(245,75),(270,67),(284,67),2 if mutation=='wrong_position' else 6)
    lines=['1. * Размеры для справок.', '2. Втулки различны; кольца двух типов.', '3. Вылет вала за крайними кольцами по 12 мм.', '4. Посадки, удержание и передача момента', '    не определены. Ремень не назначен.', '5. Материал, масса и нагрузки не определены.', '6. Деталировки не входят в комплект.', '7. Учебное задание. Не для производства.']
    if mutation=='wrong_note':lines[2]='3. Вылет вала за крайними кольцами по 13 мм.'
    for i,txt in enumerate(lines):s.text(435,263+7*i,txt,3.0,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['drawing_designation'],name=ROOTNAME,material='',scale='2:1',page_format='А2',revision='01',mass_display='')
    s.finish()

COLS=(20,26,32,40,110,173,183,205)
def specification(path,mutation=None):
    s=S(path);s.w,s.h=210,297;s.c.setPageSize((210*U,297*U))
    s.c.setTitle('СПУРВ.0112 - Спецификация');s.rect(20,5,205,292,.5)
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
    render(ROOT/'SPURV-0112.step',ROOT/'SPURV-0112.pdf')
    specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv')
