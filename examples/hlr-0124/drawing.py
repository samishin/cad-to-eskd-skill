"""Assembly and separate specification: keyed sleeve coupling."""
import math,csv
from geometry import ROOT,R,views,read_occurrences,closed_loops,NAMES
from sheet_style import S,U,CAP
from form2_layout import form2
from form1_layout import form1
ROOTNAME='Муфта шпоночная'
def front(p):return (55+2*p[0],100-2*p[1])
def top(p):return (390+2*p[0],100-2*p[1])
def A(p):return (55+2*p[0],290-2*p[1])
def B(p):return (380+2*p[0],285-2*p[1])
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
    s=S(pdf);s.c.setTitle('СПУРВ.0124 СБ - Муфта шпоночная')
    a,d=read_occurrences(step);f,t,ac,bc,sa,sb=views(a,d)
    s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top)
    for n,g in sa.items():
        if mutation!='missing_bush_hatch' or n!=NAMES[3]:hatching(s,g,-1 if n.startswith(('P4','P5')) else 1,A)
    if mutation=='hatched_shaft':
        from geometry import cut_projection
        hatching(s,cut_projection(d[NAMES[0]].Solids()[0],1,0,-1,(1,0,0)),1,A)
    for n,g in sb.items():hatching(s,g,-1 if n.startswith(('P4','P5','P6')) else 1,B,3 if n.startswith('P6') else 4)
    outline(s,ac,A);outline(s,bc,B)
    s.text(155,205,'А-А',7);s.text(380,217,'Б-Б' if mutation!='wrong_section_ref' else 'А-А',7 if mutation!='wrong_section_size' else 3.5)
    s.hd(55,255,28,80,80,'100*' if mutation!='wrong_length' else '99*')
    s.hd(85,225,182,148,148,'70±0,1')
    s.vd(290,52,148,225,225,'⌀48±0,1')
    s.vd(305,270,310,255,255,'⌀20*')
    s.hd(145,165,301,310,310,'10*')
    for yy in (43,160):
        s.line((390,yy-2.5),(390,yy+2.5),.65);s.line((399,yy),(390,yy),.22);s.arrow(390,yy,-1 if mutation!='reverse_cut' else 1,0);s.text(403,yy-4 if yy==43 else yy+4,'А',7)
        yb=yy if yy==43 else 163
        s.line((115,yb-2.5),(115,yb+2.5),.65);s.line((106,yb),(115,yb),.22);s.arrow(115,yb,1,0);s.text(126,yb-4 if yy==43 else yb+5,'Б',7)
    s.center((49,100),(261,100));s.center((49,290),(261,290));
    s.center((336,100),(444,100),anchors=[(390,100)]);s.center((390,46),(390,160),anchors=[(390,100)])
    s.center((326,285),(434,285),anchors=[(380,285)]);s.center((380,231),(380,345),anchors=[(380,285)])
    pos(s,(65,100),(48,84),(34,84),1)
    pos(s,(235,290),(267,280),(281,280),2)
    pos(s,(125,62),(106,46),(92,46),3)
    pos(s,(93,264),(70,237),(56,237),4)
    pos(s,(205,260),(230,237),(244,237),5)
    pos(s,(105,268),(110,223),(124,223),6)
    pos(s,(185,268),(185,223),(171,223),6)
    pos(s,(115,344),(105,369),(91,369),7)
    pos(s,(195,344),(205,369),(219,369),2 if mutation=='wrong_position' else 7)
    lines=['1. * Размеры для справок.', '2. Вылет валиков по 15 мм.', '3. Втулки различны; шпонки и штифты', '    по два одинаковых экземпляра.', '4. Посадки, удержание и передача момента', '    не определены.', '5. Материал, масса и нагрузки не заданы.', '6. Деталировки не выпущены.', '7. Учебное задание. Не для производства.']
    if mutation=='wrong_note':lines[1]='2. Вылет валиков по 16 мм.'
    for i,txt in enumerate(lines):s.text(445,270+7*i,txt,3.0,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['drawing_designation'],name=ROOTNAME,material='',scale='2:1',page_format='А2',revision='01',mass_display='')
    s.finish()

COLS=(20,26,32,40,110,173,183,205)
def specification(path,mutation=None):
    s=S(path);s.w,s.h=210,297;s.c.setPageSize((210*U,297*U))
    s.c.setTitle('СПУРВ.0124 - Спецификация');s.rect(20,5,205,292,.5)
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
        s.text(36,y,str(row['position']),3.4);s.text(42,y,row['designation'],3.3,False);s.text(112,y,'Вал' if mutation=='wrong_name' and i==1 else row['name'],3.3,False);s.text(178,y,'1' if mutation=='wrong_quantity' and i==5 else str(row['quantity']),3.4)
        s.text(184,y,'Не выпущ.',2.4,False)
    form2(s,R['designation'],ROOTNAME,mutation)
    s.finish()
def spec_csv(path):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'))
        w.writerows([p['position'],p['section'],p['designation'],p['name']+(' '+p['standard'] if 'standard'in p else ''),p['quantity']] for p in R['parts'])
if __name__=='__main__':
    render(ROOT/'SPURV-0124.step',ROOT/'SPURV-0124.pdf')
    specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv')
