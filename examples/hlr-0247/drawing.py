"""One A1 paper-aware civil frame drawing with symbolic welds; separate A4 specification."""
import math,csv
from functools import lru_cache
from pathlib import Path
from geometry import ROOT,R,views,read_occurrences,closed_loops
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from form2_layout import form2
from reportlab.pdfbase import pdfmetrics
import hashlib
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def F(p):return (60+p[0],110-p[1])
def T(p):return (60+p[0],425-p[1])
def D(p):return (350+p[0],165-p[1])
def E(p):return (550+p[0],110-p[1])
def B(p):return (600+p[0],240-p[1])
@lru_cache(maxsize=3)
def actual(path,digest):return views(*read_occurrences(path))
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def hatching(s,g,fn,sg):
    path=s.c.beginPath()
    for row in closed_loops(g['section']):
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    if sg>0:
        for k in range(0,1450,4):s.line((k,0),(k-594,594),.3)
    else:
        for k in range(-594,842,4):s.line((k,0),(k+594,594),.3)
    s.c.restoreState()
def view_arrow(s,tip,d,t,lab):
    dx,dy=d;x,y=tip;stem=(x-17*dx,y-17*dy);s.line(stem,tip,.3)
    head=6;w=head*math.tan(math.radians(9));b=(x-head*dx,y-head*dy)
    s.poly([tip,(b[0]-w*dy,b[1]+w*dx),(b[0]+w*dy,b[1]-w*dx)],fill=1);s.text(*lab,t,7)
def mark(s,tip,d,t):
    x,y=tip;dx,dy=d;s.line((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8)
    s.line((x-9*dx,y-9*dy),(x,y),.3);s.arrow(x,y,dx,dy);s.text(x,y-17*dy,t,7)
def pos(s,anchor,elbow,end,n):
    s.line(anchor,elbow,.3);s.line(elbow,end,.3);s.c.circle(*s.p(*anchor),.60*U,stroke=0,fill=1);s.text((elbow[0]+end[0])/2,elbow[1]-1.5,str(n),5)
def cross(s,c,r):
    x,y=c;s.center((x-r-3,y),(x+r+3,y),anchors=[c],solid=True);s.center((x,y-r-3),(x,y+r+3),anchors=[c],solid=True)
def hidden(s,x,a,b,n=None):
    if n is None:n=round((b-a+1.5)/6)
    d=(b-a-1.5*(n-1))/n
    for i in range(n):
        lo=a+i*(d+1.5);s.line(D((x,-lo)),D((x,-(lo+d))),.3)
def half_arrow(s,tip,bend,double=False):
    dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);dx/=m;dy/=m
    base=(tip[0]-2.9*dx,tip[1]-2.9*dy)
    s.poly([tip,base,(base[0]-.85*dy,base[1]+.85*dx)],fill=1)
    if double:s.poly([tip,base,(base[0]+.85*dy,base[1]-.85*dx)],fill=1)
def weld(s,tip,bend,end,number,*,full=False,reverse=False,intermittent=False,num_pos=None,mut=None):
    s.line(tip,bend,.3);s.line(bend,end,.3);half_arrow(s,tip,bend,mut=='double_arrow')
    y=bend[1]+6.5 if reverse else bend[1]-1.5
    if not full:s.text((bend[0]+end[0])/2,y,'№'+str(number),3.5);return
    s.text(*num_pos,'№'+str(number),3.5)
    tag='ГОСТ 5264-80-Т1-' if mut!='wrong_type' else 'ГОСТ 5264-80-Т3-'
    x=bend[0]+2;s.text(x,y,tag,3.5,False);x+=pdfmetrics.stringWidth(tag,'Drawing',3.5*U/CAP)/U+1
    s.line((x,y),(x,y-3.5),.3);s.line((x,y-3.5),(x+3.5,y),.3);s.line((x+3.5,y),(x,y),.3)
    x+=4.5;size='6' if mut!='wrong_leg' else '5';s.text(x,y,size,3.5,False);x+=pdfmetrics.stringWidth(size,'Drawing',3.5*U/CAP)/U
    if intermittent:
        value='-30' if mut!='wrong_pitch_length' else '-50';s.text(x,y,value,3.5,False);x+=pdfmetrics.stringWidth(value,'Drawing',3.5*U/CAP)/U+1
        if mut=='wrong_chain_symbol':
            s.line((x,y-3.5),(x+3.5,y-3.5),.3);s.line((x+3.5,y-3.5),(x,y),.3);s.line((x,y),(x+3.5,y),.3);x+=4
        else:
            dx=3.5/math.sqrt(3);s.line((x,y),(x+dx,y-3.5),.3);x+=dx+1
        s.text(x,y,'50' if mut!='wrong_pitch' else '20',3.5,False)
def table(s,cols,y,rows,title,sz=3.5):
    s.text((cols[0]+cols[-1])/2,y-5,title,4.2)
    for x in cols:s.line((x,y),(x,y+9*len(rows)),.3)
    for i in range(len(rows)+1):s.line((cols[0],y+9*i),(cols[-1],y+9*i),.3)
    for i,row in enumerate(rows):
        for j,t in enumerate(row):s.text((cols[j]+cols[j+1])/2,y+6.5+9*i,t,sz)
def render(step,pdf,mut=None):
    s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['drawing_designation']+' - '+R['name'])
    f,t,d,e,cut=actual(str(Path(step).resolve()),sha(step));s.rect(20,5,836,589,.6)
    for v,fn in ((f,F),(t,T),(d,D),(e,E)):outline(s,v,fn)
    g,sec=cut
    for n,z in sec.items():
        if mut=='missing_hatch' and n=='P1_RAIL_NEAR':continue
        hatching(s,z,B,1 if n.startswith('P1') else -1)
    outline(s,g,B)
    s.text(690,182,'Б–Б',7);s.text(440,151,'А',7);s.text(680,56,'Г',7)
    view_arrow(s,(220,116),(0,-1),'А',(207,133));view_arrow(s,(246,90),(-1,0),'Г',(268,82))
    for tip in ((47,400),(253,400)):mark(s,tip,(0,-1),'Б')
    # Reference gabarits and assigned assembly/mounting dimensions.
    s.hd(60,240,145,110,110,'180*' if mut!='wrong_gabarit' else '181*');s.vd(45,70,110,102,60,'40*')
    s.vd(35,165,425,60,60,'260*')
    s.hd(60,102,53,104,70,'42±0,1');s.hd(60,192,37,104,70,'132±0,1')
    s.vd(261,265,325,240,240,'60±0,1')
    # All small paper circles <12 mm: solid center crosses.
    for x in (15,165):
        for y in (50,210):cross(s,T((x,y)),4);cross(s,D((x,-y)),4)
    for y in (50,210):cross(s,E((y,25)),5)
    # Position identifiers are separate from weld-group numbers.
    pos(s,(83,107),(44,122),(25,122),1)
    pos(s,(105,86),(127,65),(155,65),2 if mut!='wrong_position' else 1)
    s.leader((225+4/math.sqrt(2),375+4/math.sqrt(2)),(250,432),(321,432),'4 отв. ⌀8±0,1')
    s.leader((760+5/math.sqrt(2),85-5/math.sqrt(2)),(779,63),(826,63),'4 отв. ⌀10±0,1')
    # Conditional seam paths: visible W1 coincide with actual contact edges; W2
    # gaps are proved by hidden lower-face projection. These are not solid beads.
    for x,a,b0 in ((42,0,100),(42,160,260)):
        hidden(s,x,a,b0)
    for a,b0 in ((10,40),(60,90),(170,200),(220,250)):
        if mut=='missing_segment' and a==220:continue
        if mut=='continuous_hidden' and a in (10,170):hidden(s,138,a,b0+50,15)
        elif mut=='continuous_hidden':continue
        else:hidden(s,138,a,b0,6)
    if mut=='ghost_segment':hidden(s,138,40,60,4)
    # Full face-side symbols, then repeated face and reverse identifiers.
    weld(s,(102 if mut!='wrong_weld_address' else 108,375),(116,307),(190,307),1,full=True,intermittent=mut=='swap_weld_texts',num_pos=(120,332),mut=mut)
    weld(s,(102,215),(124,283),(157,283),1 if mut!='merge_group' else 2,reverse=mut=='wrong_face_side')
    weld(s,(198,400),(255,383),(335,383),2 if mut!='merge_group' else 1,full=True,intermittent=mut!='swap_weld_texts',num_pos=(226,389),mut=mut)
    weld(s,(488,350),(534,365),(555,365),2 if mut!='merge_group' else 1,reverse=mut!='wrong_reverse_side')
    table(s,(45,90,160,230,310),458,[('Группа','Отверстие','X, мм','Y, мм'),('Поз. 1','Ø8','15±0,1','50±0,1'),('Поз. 1','Ø8','165±0,1','50±0,1'),('Поз. 1','Ø8','15±0,1','210±0,1'),('Поз. 1','Ø8','165±0,1','210±0,1')],'Установочные отверстия')
    table(s,(565,610,670,730,830),287,[('Поз.','⌀, мм','Y, мм','Z, мм'),('2','10','50±0,1','25±0,1'),('2','10','210±0,1','25±0,1')],'Присоединительные отверстия каждой поперечины')
    table(s,(565,593,653,730,830),361,[('№','X, мм','Y, мм','Провариваемые участки, Y'),('1','42','0–100','0–100'),('1','42','160–260','160–260'),('2','138','0–100','10–40; 60–90'),('2','138','160–260','170–200; 220–250')],'Адреса условных швов')
    notes=['1. * Размеры для справок.',
           '2. №1 — два непрерывных шва, сторона -X.',
           '3. №2 — два прерывистых шва, сторона +X.',
           '    По 2 участка длиной 30, шаг 50 в каждом.',
           '4. Все швы на верхней стороне планок, Z=6.',
           '    Остальные кромки по заданию не сваривают.',
           '5. Швы в STEP условно не смоделированы.',
           '    Материал, режимы, контроль не утверждены.',
           '6. Деталировочные чертежи не входят в комплект.',
           '7. Учебная сборка. Не для производства.',
           '8. X/Y от левого нижнего угла плана; Z от низа.']
    if mut=='wrong_origin':notes[10]='8. X/Y от правого верхнего угла плана; Z от низа.'
    if mut=='wrong_tt_group':notes[3]='    По 2 участка длиной 30, шаг 20 в каждом.'
    if mut=='wrong_face_authority':notes[2]='3. №2 — два прерывистых шва, сторона -X.'
    for i,q in enumerate(notes):s.text(652,447+8*i,q,3.5,False)
    form1(s,designation=R['drawing_designation'],name=R['name'],material='',scale='1:1',page_format='А1',revision='01',mass_display='',paper_mode=True)
    s.finish()
COLS=(20,26,32,40,110,173,183,205)
def specification(path,mut=None):
    s=S(path);s.w,s.h=210,297;s.c.setPageSize((210*U,297*U));s.c.setTitle(R['designation']+' - Спецификация')
    s.rect(20,5,205,292,.5)
    for x in COLS[1:-1]:s.line((x,5),(x,252),.24)
    for y in [20]+list(range(28,253,8)):s.line((20,y),(205,y),.24 if y>20 else .5)
    for x,t,k in ((23,'Ф-т',2.2),(29,'Зона',2.1),(36,'Поз.',2.4),(75,'Обозначение',3.2),(141.5,'Наименование',3.2),(178,'Кол.',2.5),(194,'Примечание',2.5)):s.text(x,14,t,k)
    def heading(y,t):
        s.text(112,y,t,3.5,False);w=pdfmetrics.stringWidth(t,'Drawing',3.5*U/CAP)/U;s.line((112,y+1.25),(112+w,y+1.25),.24)
    heading(33.6,'Документация')
    s.text(23,41.6,'А1',2.7);s.text(42,41.6,R['drawing_designation'],3.3,False);s.text(112,41.6,'Сборочный чертёж',3.3,False)
    heading(57.6,'Детали')
    for i,row in enumerate(R['parts']):
        y=65.6+8*i
        s.text(36,y,str(row['position']),3.4);s.text(42,y,row['designation'],3.3,False);s.text(112,y,row['name'],3.3,False)
        s.text(178,y,str(4 if mut=='wrong_quantity' and row['position']==2 else row['quantity']),3.4)
        s.text(184,y,'Не выпущ.',2.4,False)
    if mut=='fake_weld_part':s.text(36,81.6,'3',3.4);s.text(112,81.6,'Сварной шов',3.3,False);s.text(178,81.6,'2',3.4)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form2(s,R['designation'],R['name'],mut);s.finish()
def spec_csv(path):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'));w.writerows([p['position'],'Детали',p['designation'],p['name'],p['quantity']] for p in R['parts'])
def occurrences_csv(path):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Вхождение XCAF','Обозначение'));w.writerows([p['position'],n,p['designation']] for p in R['parts'] for n in p['occurrences'])
if __name__=='__main__':
    render(ROOT/'SPURV-0247.step',ROOT/'SPURV-0247.pdf');specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv');occurrences_csv(ROOT/'occurrences.csv')
