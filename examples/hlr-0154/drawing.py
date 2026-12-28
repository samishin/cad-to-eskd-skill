"""One A2 assembly sheet plus separate A4 form-2 specification."""
import math,csv
from geometry import ROOT,R,views,read_occurrences,closed_loops,NAMES
from sheet_style import S,U,CAP
from form2_layout import form2
from form1_layout import form1
ROOTNAME='Плита кондукторная'
def front(p):return (40+2*p[0],110-2*p[1])
def top(p):return (40+2*p[0],315-2*p[1])
def A(p):return (330+2*p[0],110-2*p[1])
def B(p):return (500+2*p[0],260-2*p[1])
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
POS=[((80,183),(57,153),(43,153),1),((119,251),(117,331),(103,331),2),((230,259),(240,331),(254,331),3),((275,241),(292,269),(304,269),4),((438,199),(451,183),(465,183),5),((414,199),(402,183),(388,183),5)]
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle(R['drawing_designation']+' - '+ROOTNAME)
    a,d=read_occurrences(step);f,t,ac,bc,sa,sb=views(a,d)
    s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top)
    for n,g in sa.items():
        if mutation!='missing_bush_hatch' or n!=NAMES[2]:hatching(s,g,1 if mutation=='same_hatch' and n==NAMES[2] else -1 if n.startswith(('P2','P3','P4')) else 1,A,3 if n.startswith('P3') else 4)
    for n,g in sb.items():hatching(s,g,-1 if n.startswith('P4') else 1,B,4)
    if mutation=='hatched_fastener':
        from geometry import cut_projection
        hatching(s,cut_projection(d[NAMES[4]].Solids()[0],0,112,-1,(0,-1,0)),1,B,3)
    outline(s,ac,A);outline(s,bc,B)
    s.text(454,34,'А–А',7);s.text(426,170,'Б–Б' if mutation!='wrong_section_ref' else 'А–А',7 if mutation!='wrong_section_size' else 3.5)
    s.hd(40,288,348,315,315,'124*' if mutation!='wrong_length' else '123*')
    s.vd(310,167,315,288,288,'74*')
    s.vd(302,46,110,274,288,'32*')
    s.hd(386,402,59,76,76,'⌀8*' if mutation!='wrong_bore' else '⌀12*',short=True)
    s.hd(490,514,59,74,74,'⌀12*' if mutation!='wrong_bore' else '⌀8*',short=True)
    s.vd(321,82,110,330,330,'14*')
    h=7/math.sqrt(2);s.leader((64-h,191+h),(48,212),(86,212),'4 отв. ⌀7*',3.5)
    for x,y in R['plate']['mount_centers']+R['plate']['seat_centers']+R['plate']['fastener_centers']:
        cx,cy=top((x,y));rad=32 if (x,y)==(86,37) else 26 if (x,y)==(32,37) else 10 if x==112 and y in (31,43) else 7
        s.center((cx-rad-4,cy),(cx+rad+4,cy),anchors=[(cx,cy)])
        # Fastener centers use one common continuous center segment to avoid double overprints.
        if x!=112 or y not in (31,43):s.center((cx,cy-rad-4),(cx,cy+rad+4),anchors=[(cx,cy)])
    s.center((264,215),(264,267),anchors=[(264,229),(264,253)])
    for cx in (394,502):s.center((cx,70),(cx,115))
    for cx in (414,438):s.center((cx,191),(cx,265))
    for xx in (29,299):
        s.line((xx-2.5,241),(xx+2.5,241),.8);s.line((xx,250),(xx,241),.22);s.arrow(xx,241,0,-1 if mutation!='reverse_cut' else 1);s.text(xx,258,'А',7)
    for yy in (157,325):
        s.line((264,yy-2.5),(264,yy+2.5),.8);s.line((255,yy),(264,yy),.22);s.arrow(264,yy,1,0);s.text(277,yy+3,'Б',7)
    for i,(a0,b0,c0,n) in enumerate(POS):
        if mutation=='wrong_position' and i==2:n=2
        if mutation=='wrong_position_anchor' and i==1:a0=(230,259)
        pos(s,a0,b0,c0,n)
    # Notes are nominal or explicitly unassigned; no invented working assembly fit.
    notes=['1. * Размеры для справок.', '2. Оси втулок: x = 32 и 86 мм, y = 37 мм.', '    Пары номиналов: ⌀18,2/18 и ⌀24,2/24.', '    Поля допусков и способ удержания не заданы.', '3. Оси отв. ⌀7: x = 12, 112 мм; y = 12, 62 мм.', '    Отсчёт x, y от левого и нижнего торцов вида.', '4. Упор: x = 104–120 мм; y = 27–47 мм.', '    Оси крепежа: x = 112 мм; y = 31, 43 мм.', '5. Элемент 5 — условный гладкий габарит.', '    Резьба, стандарт и способ крепления не заданы.', '6. Материал, масса, нагрузки, Ra не назначены.', '7. Деталировки не выпущены.', '8. Учебное задание. Не для производства.']
    if mutation=='wrong_note':notes[2]='    Пары номиналов: ⌀18,2/18 и ⌀24,1/24.'
    for i,t in enumerate(notes):s.text(405,284+5.4*i,t,3.5,False)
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
        nm=R['parts'][2]['name'] if mutation=='wrong_name' and i==1 else row['name'];s.text(36,y,str(row['position']),3.4);s.text(42,y,row['designation'],3.3,False);s.text(112,y,nm,3.3,False);s.text(178,y,'1' if mutation=='wrong_quantity' and i==4 else str(row['quantity']),3.4);s.text(184,y,'Не выпущ.' if mutation!='false_detail_release' or i!=1 else 'Выпущен',2.4,False)
        if mutation=='wrong_format' and i==1:s.text(23,y,'А4',2.7)
    form2(s,R['designation'],ROOTNAME,mutation);s.finish()
def spec_csv(path):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'));w.writerows([p['position'],p['section'],p['designation'],p['name'],p['quantity']] for p in R['parts'])
if __name__=='__main__':
    render(ROOT/'SPURV-0154.step',ROOT/'SPURV-0154.pdf');specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv')
