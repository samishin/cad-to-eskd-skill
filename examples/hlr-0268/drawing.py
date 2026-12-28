from terminal_tick import draw_tick
import math,csv
from geometry import ROOT,R,views,read_occurrences,closed_loops
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from form2_layout import form2
from reportlab.pdfbase import pdfmetrics
F=lambda q:(50+2*q[0],150-2*q[1])
T=lambda q:(50+2*q[0],395-2*q[1])
A=lambda q:(430+2*q[0],150-2*q[1])
B=lambda q:(430+2*q[0],310-2*q[1])
C=lambda q:(605+2*q[0],420-2*q[1])
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def hatching(s,g,fn,direction,spacing=4):
    path=s.c.beginPath()
    for row in closed_loops(g['section']):
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    if direction>0:
        for k in range(0,1450,spacing):s.line((k,0),(k-594,594),s.thin)
    else:
        for k in range(-594,842,spacing):s.line((k,0),(k+594,594),s.thin)
    s.c.restoreState()
def draw_cut(s,cut,fn,m,tag):
    g,sec=cut
    for n,z in sec.items():
        p=int(n[1])
        if p in (6,7) and m!='hatched_pin':continue
        if p==1 and m=='base_unhatched_'+tag:continue
        sg=1 if p==1 else -1
        if m=='same_hatch' and p==2:sg=1
        hatching(s,z,fn,sg,4 if p in (1,2,6,7) else 6)
    if m=='section_only_'+tag:
        for z in sec.values():
            for row in z['section']:
                for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
    else:outline(s,g,fn)
def mark(s,x,y,t,d,m,tag):
    if m=='missing_'+tag:return
    dx,dy=d
    if m=='reverse_'+tag:dx,dy=-dx,-dy
    draw_tick(s,(x,y),((-1 if x<200 else 1,0) if tag=='A' else (0,-1 if y<295 else 1)),4,m,first=(x,y)==(38,341),width=.8,first_vector=(-dy,dx));s.line((x-12*dx,y-12*dy),(x,y),s.thin);s.arrow(x,y,dx,dy)
    if dx:s.text(x-20*dx-(9 if y>395 else 0),y+(13 if y>395 else -3),t,7)
    else:s.text(x,y-19*dy,t,7)
def pos(s,anchor,elbow,end,n):
    s.line(anchor,elbow,s.thin);s.line(elbow,end,s.thin)
    s.c.circle(*s.p(*anchor),.60*U,stroke=0,fill=1)
    s.text((elbow[0]+end[0])/2,elbow[1]-1.5,str(n),5)
LEADS=[('P1_BASE','A',(5,6),(405,166),(385,166),1),('P2_RAIL_NEAR','A',(20,18),(402,95),(380,95),2),('P3_SADDLE','A',(44,34),(500,32),(476,32),3),('P4_SADDLE','B',(73,35),(602,197),(630,197),4),('P5_STOP','C',(10,30),(590,334),(566,334),5),('P6_PIN_LONG','C',(14,35),(628,320),(646,320),6),('P7_PIN_SHORT','C',(40,29),(729,305),(749,305),7)]
def render(step,pdf,m=None):
    s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['drawing_designation']+' - '+R['name'])
    a,d=read_occurrences(step);f,t,ac,bc,cc=views(a,d)
    s.rect(20,5,836,589,.6)
    if m=='old_width':s.thin=.22
    outline(s,f,F);outline(s,t,T);draw_cut(s,ac,A,m,'A');draw_cut(s,bc,B,m,'B');draw_cut(s,cc,C,m,'C')
    s.text(580,25,'А-А',7);s.text(530,198,'Б-Б',7);s.text(705,325,'В-В',7)
    s.vd(32,54,150,214,50,'48*' if m!='wrong_height' else '49*')
    s.hd(50,350,460,395,395,'150*' if m!='wrong_length' else '151*')
    s.vd(390,195,395,350,350,'100*' if m!='wrong_width' else '101*')
    s.hd(66,334,432,379,379,'134*' if m!='wrong_mount_x' else '135*')
    s.hd(50,66,446,395,379,'8*')
    s.vd(368,211,379,334,334,'84*' if m!='wrong_mount_y' else '85*')
    s.vd(368,379,395,334,350,'8*')
    for x,y in R['base']['mount_centres']:
        xx,yy=T((x,y));s.center((xx-12,yy),(xx+12,yy),anchors=[(xx,yy)]);s.center((xx,yy-12),(xx,yy+12),anchors=[(xx,yy)])
    tip=T((142+4/math.sqrt(2),92+4/math.sqrt(2)));s.leader(tip,(362,180),(420,180),'4 отв. ⌀8*' if m!='wrong_mount_dia' else '4 отв. ⌀9*')
    for x,y in ((131,14),(131,40)):
        xx,yy=T((x,y));s.center((xx-8,yy),(xx+8,yy),anchors=[(xx,yy)],solid=True);s.center((xx,yy-8),(xx,yy+8),anchors=[(xx,yy)],solid=True)
    for x in (38,362):mark(s,x,341,'А',(0,-1),m,'A')
    for y in (184,406):mark(s,250,y,'Б',(-1,0),m,'B')
    for y in (184,406):mark(s,312,y,'В',(-1,0),m,'C')
    for n,view,xy,el,end,k in LEADS:
        if m=='missing_position' and k==7:continue
        pt={'A':A,'B':B,'C':C}[view](xy)
        if m=='wrong_pos_address' and k==4:pt=B((72,43))
        pos(s,pt,el,end,3 if m=='wrong_position' and k==4 else k)
    for y in (27,73):
        x,y0=B((y,18));s.center((x,y0-16),(x,y0+16),anchors=[(x,y0)])
    for y in (14,40):
        x,y0=C((y,17));s.center((x,C((y,38 if y==14 else 32))[1]-4),(x,C((y,0))[1]+4),anchors=[(x,y0)])
    notes=['1. * Размеры для справок. Положение номинальное.','2. Оси поз. 2: Y=27 и 73 мм* от нижней кромки','    плиты на виде сверху; направление X вдоль длины.','3. Поз. 2 — две отдельные направляющие.','4. Поз. 6, 7 — условные гладкие пальцы, без посадок.','5. Точность, нагрузка, движение и крепление не заданы.','6. Материал, масса и деталировка не утверждены.','7. Учебная сборка. Не для производства.']
    if m=='wrong_note':notes[3]='3. Поз. 2 — одна общая направляющая.'
    if m=='wrong_axis_note':notes[1]='2. Оси поз. 2: Y=27 и 72 мм* от нижней кромки'
    for i,txt in enumerate(notes):s.text(652,473+8*i,txt,3.5,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    if m in ('field26_wrong_angle','field26_wrong_text','field26_missing'):
        oldrot=s.c.rotate;olddraw=s.c.drawCentredString;pending=[False]
        def rot(deg):
            if deg==180:pending[0]=True;deg=0 if m=='field26_wrong_angle' else deg
            return oldrot(deg)
        def draw(x,y,tx,*a,**kw):
            if pending[0]:
                pending[0]=False
                if m=='field26_missing':return
                if m=='field26_wrong_text':tx=R['designation']
            return olddraw(x,y,tx,*a,**kw)
        s.c.rotate=rot;s.c.drawCentredString=draw
    form1(s,designation=R['drawing_designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='',blank_organization=True,paper_mode=True)
    s.c.showPage();s.c.save()
COLS=(20,26,32,40,110,173,183,205)
def specification(path,m=None):
    s=S(path);s.w,s.h=210,297;s.c.setPageSize((210*U,297*U));s.c.setTitle(R['designation']+' - Спецификация')
    s.rect(20,5,205,292,.5)
    for x in COLS[1:-1]:s.line((x,5),(x,252),.24)
    for y in [20]+list(range(28,253,8)):s.line((20,y),(205,y),.24 if y>20 else .5)
    for x,t,k in ((23,'Ф-т',2.2),(29,'Зона',2.1),(36,'Поз.',2.4),(75,'Обозначение',3.2),(141.5,'Наименование',3.2),(178,'Кол.',2.5),(194,'Примечание',2.5)):s.text(x,14,t,k)
    def heading(y,t):
        s.text(112,y,t,3.5,False);w=pdfmetrics.stringWidth(t,'Drawing',3.5*U/CAP)/U;s.line((112,y+1.5),(112+w,y+1.5),.22)
    heading(33.6,'Документация')
    s.text(23,41.6,'А1',2.7);s.text(42,41.6,R['drawing_designation'] if m!='wrong_doc' else R['designation'],3.3,False);s.text(112,41.6,'Сборочный чертёж',3.3,False)
    heading(57.6,'Детали')
    for i,row in enumerate(R['parts']):
        y=65.6+8*i
        if m=='missing_row' and i==5:continue
        s.text(36,y,str(row['position']),3.4);s.text(42,y,row['designation'],3.3,False);s.text(112,y,row['name'],3.3,False)
        s.text(178,y,str(1 if m=='wrong_quantity' and row['position']==2 else row['quantity']),3.4)
        s.text(184,y,'Не выпущ.',2.4,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form2(s,R['designation'],R['name'],m)
    if m=='spec_field26':
        s.rect(20,5,90,19,.48);s.c.saveState();s.c.translate(*s.p(55,10));s.c.rotate(180);s.c.setFont('Drawing',5.2*U);s.c.drawCentredString(0,0,R['designation']);s.c.restoreState()
    s.c.showPage();s.c.save()
def spec_csv(path):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'))
        w.writerows([p['position'],'Детали',p['designation'],p['name'],p['quantity']] for p in R['parts'])
def occurrences_csv(path):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Вхождение XCAF','Обозначение'))
        w.writerows([p['position'],n,p['designation']] for p in R['parts'] for n in p['occurrences'])
if __name__=='__main__':
    render(ROOT/'SPURV-0268.step',ROOT/'SPURV-0268.pdf')
    specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv');occurrences_csv(ROOT/'occurrences.csv')
