"""One A1 unsigned assembly sheet + separate A4 first-sheet specification."""
import math,csv
from geometry import ROOT,R,views,read_occurrences,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form2_layout import form2
from reportlab.pdfbase import pdfmetrics
def F(p):return (60+2*p[0],175-2*p[1])
def T(p):return (60+2*p[0],390-2*p[1])
def A(p):return (420+2*p[0],175-2*p[1])
def B(p):return (460+2*p[0],410-2*p[1])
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
        for k in range(0,1450,spacing):s.line((k,0),(k-594,594),.22)
    else:
        for k in range(-594,842,spacing):s.line((k,0),(k+594,594),.22)
    s.c.restoreState()
def draw_cut(s,cut,fn,mutation):
    g,sec=cut
    for n,z in sec.items():
        p=int(n[1])
        if p==6 and mutation!='hatched_pin':continue
        if p==1 and mutation=='base_unhatched':continue
        sg=1 if p in (1,3,4,6) else -1
        if mutation=='same_hatch' and p==2:sg=1
        hatching(s,z,fn,sg,4 if p!=4 else 6)
    if mutation=='section_only':
        for z in sec.values():
            for row in z['section']:
                for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
    else:outline(s,g,fn)
def mark(s,x,y,t,d):
    dx,dy=d;s.line((x-3*dy,y+3*dx),(x+3*dy,y-3*dx),.8)
    s.line((x-9*dx,y-9*dy),(x,y),.22);s.arrow(x,y,dx,dy)
    if dx:s.text(x-14*dx,y-3,t,7)
    else:s.text(x-4,y-15*dy,t,7)
def pos(s,anchor,elbow,end,n):
    s.line(anchor,elbow,.22);s.line(elbow,end,.22)
    s.c.circle(*s.p(*anchor),.60*U,stroke=0,fill=1)
    s.text((elbow[0]+end[0])/2,elbow[1]-1.5,str(n),5)
# Independent physical addresses for one representative each of six BOM positions.
LEADS=[('P1_BASE','A',(12,5),(400,192),(382,192),1),
       ('P2_PAD_L','A',(21,14),(399,145),(381,145),2),
       ('P3_POST_L','A',(24,30),(399,109),(381,109),3),
       ('P4_POST_R','A',(97,32),(681,109),(700,109),4),
       ('P5_BRIDGE','A',(38,56),(469,40),(449,40),5),
       ('P6_PIN_R2','B',(44.8,56),(627,267),(647,267),6)]
def render(step,pdf,mutation=None):
    s=S(pdf);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['drawing_designation']+' - '+R['name'])
    a,d=read_occurrences(step);f,t,ac,bc=views(a,d)
    s.rect(20,5,836,589,.6);outline(s,f,F);outline(s,t,T)
    draw_cut(s,ac,A,mutation);draw_cut(s,bc,B,mutation)
    s.text(540,33,'А-А',7);s.text(532,258,'Б-Б',7)
    # Reference gabarits and real mounting interface from physical axes.
    s.hd(60,300,192,175,175,'120*' if mutation!='wrong_gabarit' else '121*')
    s.vd(40,55,175,96,60,'60*')
    s.vd(40,246,390,60,60,'72*')
    s.hd(80,280,409,370,370,'100*')
    s.hd(60,80,423,390,370,'10*')
    s.vd(321,266,370,280,280,'52*')
    s.vd(321,370,390,280,300,'10*')
    for x,y in R['base']['mount_centres']:
        xx,yy=T((x,y));s.center((xx-17,yy),(xx+17,yy),anchors=[(xx,yy)]);s.center((xx,yy-17),(xx,yy+17),anchors=[(xx,yy)])
    tip=T((110+(7 if mutation=='wrong_mount_tip' else 4)/math.sqrt(2),62+(7 if mutation=='wrong_mount_tip' else 4)/math.sqrt(2)));s.leader(tip,(314,243),(350,243),'4 отв. ⌀8*' if mutation!='wrong_mount_dia' else '4 отв. ⌀9*',3.5)
    tip=T((10+7/math.sqrt(2),10-7/math.sqrt(2)));s.leader(tip,(94,434),(125,434),'4 цек. ⌀14*',3.5)
    # Full depth information is an explicit authorial reference, not tolerance.
    for x,y in R['pin_centres']:
        xx,yy=T((x,y));s.center((xx-9,yy),(xx+9,yy),anchors=[(xx,yy)],solid=mutation!='old_small_cross_dash');s.center((xx,yy-9),(xx,yy+9),anchors=[(xx,yy)],solid=mutation!='old_small_cross_dash')
    for xx in (50,310):mark(s,xx,334,'А',(0,1) if mutation=='reverse_cut' else (0,-1))
    for yy in (237,399):mark(s,246,yy,'Б',(-1,0))
    for n,view,xy,el,end,k in LEADS:
        if mutation=='missing_position' and k==6:continue
        pt=(A if view=='A' else B)(xy)
        pos(s,pt,el,end,3 if mutation=='wrong_position' and k==4 else k)
    # Part locating axes: two pins in each section, avoid text fields.
    for x in (28,93):s.center((A((x,60))[0],A((x,60))[1]-4),(A((x,44))[0],A((x,44))[1]+4))
    for y in (28,44):s.center((B((y,60))[0],B((y,60))[1]-4),(B((y,44))[0],B((y,44))[1]+4))
    # Reference component addresses shown on assembly sheet. Individual part
    # drawings, material/fit/torque and fastening method not present.
    notes=['1. * Размеры для справок.',
           '2. Цековки монтажных отверстий: глубина 4*.',
           '3. Поз. 2 — две проставки, поз. 6 — четыре штифта.',
           '4. Штифты условные, без назначения посадки.',
           '5. Материал, масса и способ закрепления не утверждены.',
           '6. Деталировочные чертежи не входят в комплект.',
           '7. Учебная сборка. Не для производства.']
    if mutation=='wrong_note':notes[2]='3. Поз. 2 — две проставки, поз. 6 — три штифта.'
    # Text within 185-mm stamp width, right aligned region.
    for i,txt in enumerate(notes):s.text(652,474+8*i,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['drawing_designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='01',mass_display='')
    s.finish()
COLS=(20,26,32,40,110,173,183,205)
def specification(path,mutation=None):
    s=S(path);s.w,s.h=210,297;s.c.setPageSize((210*U,297*U));s.c.setTitle(R['designation']+' - Спецификация')
    s.rect(20,5,205,292,.5)
    for x in COLS[1:-1]:s.line((x,5),(x,252),.24)
    for y in [20]+list(range(28,253,8)):s.line((20,y),(205,y),.24 if y>20 else .5)
    for x,t,k in ((23,'Ф-т',2.2),(29,'Зона',2.1),(36,'Поз.',2.4),(75,'Обозначение',3.2),(141.5,'Наименование',3.2),(178,'Кол.',2.5),(194,'Примечание',2.5)):s.text(x,14,t,k)
    def heading(y,t):
        s.text(112,y,t,3.5,False);w=pdfmetrics.stringWidth(t,'Drawing',3.5*U/CAP)/U;s.line((112,y+.6),(112+w,y+.6),.22)
    heading(33.6,'Документация')
    s.text(23,41.6,'А1',2.7);s.text(42,41.6,R['drawing_designation'],3.3,False);s.text(112,41.6,'Сборочный чертёж',3.3,False)
    heading(57.6,'Детали')
    for i,row in enumerate(R['parts']):
        y=65.6+8*i
        s.text(36,y,str(row['position']),3.4);s.text(42,y,row['designation'],3.3,False);s.text(112,y,row['name'],3.3,False)
        s.text(178,y,str(3 if mutation=='wrong_quantity' and row['position']==6 else row['quantity']),3.4)
        s.text(184,y,'Не выпущ.',2.4,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form2(s,R['designation'],R['name'],mutation);s.finish()
def spec_csv(path):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'))
        w.writerows([p['position'],'Детали',p['designation'],p['name'],p['quantity']] for p in R['parts'])
def occurrences_csv(path):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Вхождение XCAF','Обозначение'))
        w.writerows([p['position'],n,p['designation']] for p in R['parts'] for n in p['occurrences'])
if __name__=='__main__':
    render(ROOT/'SPURV-0227.step',ROOT/'SPURV-0227.pdf')
    specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv');occurrences_csv(ROOT/'occurrences.csv')
