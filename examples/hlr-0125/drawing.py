"""Assembly and separate specification: pulley on shaft."""
import math,csv
from geometry import ROOT,R,views,read_occurrences,closed_loops,NAMES
from sheet_style import S,U,CAP
from form2_layout import form2
from form1_layout import form1
ROOTNAME='Кронштейн сварной'
def front(p):return (65+2*p[0],150-2*p[1])
def top(p):return (65+2*p[0],315-2*p[1])
def A(p):return (370+2*p[0],150-2*p[1])
def B(p):return (370+2*p[0],270-2*p[1])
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
def weld(s,mutation=None):
    # The sole designated, author-selected training seam, on visible front contact.
    tip=(155,138) if mutation!='weld_wrong_address' else (155,122);bend=(270,160);end=(353,160)
    s.line(tip,bend,.22);s.line(bend,end,.22)
    dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);dx/=m;dy/=m
    base=(tip[0]-2.9*dx,tip[1]-2.9*dy)
    # Single-sided arrowhead, not a bilateral dimension arrow.
    s.poly([tip,base,(base[0]-.85*dy,base[1]+.85*dx)],fill=1)
    if mutation=='weld_double_arrow':s.poly([tip,base,(base[0]+.85*dy,base[1]-.85*dx)],fill=1)
    y=158.5 if mutation!='weld_wrong_side' else 167
    tag='ГОСТ 5264-80-Т1-' if mutation!='weld_wrong_type' else 'ГОСТ 5264-80-Т3-'
    s.text(273,y,tag,3.5,False)
    x=273+s.c.stringWidth(tag,'Drawing',3.5*U/CAP)/U+1
    # Figure 5 GOST 2.312-72: right-angle triangle, left leg vertical.
    s.line((x,y),(x,y-3.5),.22);s.line((x,y-3.5),(x+3.5,y),.22)
    if mutation!='weld_bad_symbol':s.line((x+3.5,y),(x,y),.22)
    s.text(x+4.5,y,'4' if mutation!='weld_wrong_leg' else '5',3.5,False)

def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0125 СБ - Кронштейн сварной')
    a,d=read_occurrences(step);f,t,ac,bc,sa,sb=views(a,d)
    s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top)
    for n,g in sa.items():
        if n!=NAMES[2] or mutation=='wrong_longitudinal_rib_hatch':
            hatching(s,g,-1 if n==NAMES[1] else 1,A,4)
    for n,g in sb.items():
        if mutation!='missing_rib_hatch' or n!=NAMES[2]:hatching(s,g,-1 if n==NAMES[2] else 1,B,4)
    outline(s,ac,A);outline(s,bc,B)
    s.text(460,220,'Б-Б',7)
    s.text(434,36,'А-А',4 if mutation=='small_label' else 7)
    s.hd(65,245,170,150,150,'90*' if mutation!='wrong_length' else '91*')
    s.vd(50,50,150,95,65,'50*')
    s.vd(48,187,315,65,65,'64*')
    # Installation hole pattern: author training dimensions are grouped on actual views.
    s.hd(85,225,330,295,295,'70±0,1')
    s.hd(65,85,341,315,295,'10±0,1')
    s.vd(260,207,295,225,225,'44±0,1')
    s.vd(275,295,315,225,245,'10±0,1')
    s.leader((85+8/math.sqrt(2),207-8/math.sqrt(2)),(105,181),(144,181),'4 отв. ⌀8±0,1')
    s.hd(119,191,40,86,86,'36±0,1')
    s.hd(65,119,30,138,86,'27±0,1')
    s.vd(260,86,150,191,245,'32±0,1')
    s.leader((191+10/math.sqrt(2),86-10/math.sqrt(2)),(211,64),(249,64),'2 отв. ⌀10±0,1')
    for x in (119,191):
        s.center((x-14,86),(x+14,86),anchors=[(x,86)]);s.center((x,72),(x,100),anchors=[(x,86)])
    for x in (85,225):
        for y in (207,295):
            s.center((x-11,y),(x+11,y),anchors=[(x,y)]);s.center((x,y-11),(x,y+11),anchors=[(x,y)])
    # Real section across three plates at X=47, observer +X.
    for y in (183,350):mark(s,159,y,'А',-1 if mutation!='bad_section_direction' else 1)
    for x in (57,267):
        s.line((x-2.5,237),(x+2.5,237),.65);s.line((x,246),(x,237),.22);s.arrow(x,237,0,-1);s.text(x+(-4 if x==57 else 8),251,'Б',7)
    # Positions on actual occurrences, all dots and shelves checked.
    pos(s,(77,144),(50,164),(32,164),1)
    pos(s,(207,104),(240,72),(258,72),2 if mutation!='wrong_position' else 3)
    pos(s,(438,117),(512,101),(536,101),3)
    if mutation!='missing_weld':weld(s,mutation)
    # Selected seam is only the front line, rib joins remain unapproved.
    lines=['* Размеры для справок.','1. Условный шов между поз. 1 и 2 только с передней стороны.',
           '    Шов на всей прямой линии контакта. Катет - учебное назначение.',
           '2. Соединения ребра с основанием и стойкой не определены.',
           '3. Материал, технология сварки, контроль и нагрузки не утверждены.',
           '4. Валик шва в STEP не моделируется. Деталировки не выпущены.',
           '5. Учебное задание. Не для производства.']
    if mutation=='wrong_note':lines[2]='    Шов с двух сторон стойки.'
    for i,txt in enumerate(lines):s.text(404,311+7*i,txt,3.0,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['drawing_designation'],name=ROOTNAME,material='',scale='2:1',page_format='А2',revision='01',mass_display='')
    s.finish()

COLS=(20,26,32,40,110,173,183,205)
def specification(path,mutation=None):
    s=S(path);s.w,s.h=210,297;s.c.setPageSize((210*U,297*U))
    s.c.setTitle('СПУРВ.0125 - Спецификация');s.rect(20,5,205,292,.5)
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
        s.text(36,y,str(row['position']),3.4);s.text(42,y,row['designation'],3.3,False);s.text(112,y,'Втулка' if mutation=='wrong_name' and i==1 else row['name'],3.3,False);s.text(178,y,'2' if mutation=='wrong_quantity' and i==1 else str(row['quantity']),3.4)
        s.text(184,y,'Не выпущ.',2.4,False)
    form2(s,R['designation'],ROOTNAME,mutation)
    s.finish()
def spec_csv(path):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'))
        w.writerows([p['position'],p['section'],p['designation'],p['name']+(' '+p['standard'] if 'standard'in p else ''),p['quantity']] for p in R['parts'])
if __name__=='__main__':
    render(ROOT/'SPURV-0125.step',ROOT/'SPURV-0125.pdf')
    specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv')
