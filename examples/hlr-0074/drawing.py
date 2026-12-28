"""One A2 assembly sheet and separate first-sheet A4 specification."""
import math,csv
from geometry import ROOT,R,views,read_occurrences,closed_loops,NAMES
from sheet_style import S,U,CAP
from form2_layout import form2
from form1_layout import form1
from form1_mass import check_mass
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen import canvas
from pathlib import Path
from drawing_numbers import deviation_display
ROOTNAME='Опора измерительной рамы'
def front(p):return (50+2*p[0],144-2*p[1])
def top(p):return (50+2*p[0],333-2*p[1])
def A(p):return (331+2*p[0],144-2*p[1])
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def hatching(s,g,direction):
    loops=closed_loops(g['section']);path=s.c.beginPath()
    for row in loops:
        p=[A(q) for q in row]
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
    s.line((x-2.5,y),(x+2.5,y),.65);q=(x,y-direction*9);s.line(q,(x,y),.22);s.arrow(x,y,0,direction);s.text(x-4,y-direction*11,t,7) if x<100 else s.text(x,y-3,t,7)
def pos(s,anchor,elbow,end,n):
    s.line(anchor,elbow,.22);s.line(elbow,end,.22)
    s.c.circle(*s.p(*anchor),.60*U,stroke=0,fill=1)
    s.text((elbow[0]+end[0])/2,elbow[1]-1.5,str(n),5)
def mass_contract(a):
    return {'designation':R['drawing_designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'assembly','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0074','volume_ref':'сумма STEP, мм³','density_ref':'Учебное значение 7850 кг/м³ для стальных условных тел','volume_mm3':f'{sum(x.Volume() for x in a.toCompound().Solids()):.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0074 СБ - Опора измерительной рамы')
    a,d=read_occurrences(step);f,t,c,sec=views(a,d)
    s.rect(20,5,589,415,.6)
    outline(s,f,front);outline(s,t,top)
    hatching(s,sec[NAMES['base']],1)
    hatching(s,sec[NAMES['slider']],1 if mutation=='same_hatch' else -1)
    if mutation=='hatched_bolt':hatching(s,sec[NAMES['bolt_left']],1)
    if mutation=='hatched_washer':hatching(s,sec[NAMES['washer_left']],1)
    outline(s,c,A)
    s.text(451,20,'А-А',7)
    X=lambda x:50+2*x;Z=lambda z:144-2*z;T=lambda y:333-2*y
    s.hd(X(0),X(120),157,Z(0),Z(0),'120*')
    s.vd(33,Z(52),Z(0),X(45),X(0),'52*')
    # mounting dimensions, from the base mounting-hole axes;
    # ext lines begin on outermost circle centres, not the rim.
    s.vd(33,T(72),T(0),X(0),X(0),'72*')
    s.hd(X(10),X(110),351,T(10),T(10),'100±0,2')
    s.hd(X(0),X(10),363,T(0),T(10),'10±0,1')
    s.vd(306,T(62),T(10),X(110),X(110),'52±0,2')
    s.vd(306,T(10),T(0),X(110),X(120),'10±0,1')
    for x,y in R['base']['mount_xy']:
        xx,yy=top((x,y));ext=13
        s.center((xx-ext,yy),(xx+ext,yy),anchors=[(xx,yy)])
        s.center((xx,yy-ext),(xx,yy+ext),anchors=[(xx,yy)])
    # Actual bolt and washer axes in top, solid thin where paper dia <12.
    for x in (30,90):
        xx,yy=top((x,36));ext=19
        s.center((xx-ext,yy),(xx+ext,yy),anchors=[(xx,yy)])
        s.center((xx,yy-ext),(xx,yy+ext),anchors=[(xx,yy)])
        xx,yy=A((x,0));s.center((xx,Z(34.9)-6),(xx,Z(6)+5))
    # Section trace at the actual midpoint y=36.
    for xx in (45,295):mark(s,xx,T(36),'А',1 if mutation=='reverse_cut' else -1)
    # Mounting hole repeated note and support-pad interface dimensions.
    s.leader((X(110)+9/math.sqrt(2),T(62)-9/math.sqrt(2)),(285,172),(312,172),'4 отв. ⌀9±0,1',3.3)
    s.hd(X(45),X(75),216,T(51),T(51),'30*')
    s.vd(192,T(51),T(21),X(75),X(75),'30*')
    # Six separate occurrence witnesses: repeated positions refer to same BOM item.
    pos(s,(351,128),(337,162),(325,162),1)
    pos(s,(451,64),(467,31),(480,31),2)
    pos(s,(387,80),(369,52),(352,52),3)
    pos(s,(515,80),(535,52),(552,52),4 if mutation=='swap_position' else 3)
    pos(s,(378,86.4),(356,73),(343,73),4)
    if mutation!='omit_washer_position':pos(s,(524,86.4),(546,73),(559,73),4)
    # User-requested travel is functional data from explicitly authored requirements.
    # No implied hard stop, fastening torque, load capacity, tolerance allocation.
    lines=[
      '1. * Размеры для справок.',
      '2. Ход ползуна ±8 от показанного среднего положения.',
      '3. При перестановке ослабить болты, после установки закрепить.',
      '4. Крепёж изображён упрощённо; резьба в STEP условная.',
      '5. Масса рассчитана по условной модели.',
      '6. Деталировочные чертежи не входят в комплект.',
      '7. Учебное задание. Не для производства.'
    ]
    if mutation=='wrong_travel':lines[1]='2. Ход ползуна ±9 от показанного среднего положения.'
    for i,txt in enumerate(lines):s.text(405,292+9*i,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['drawing_designation'],name=ROOTNAME,material='',scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(a),designation=R['drawing_designation'],revision=R['revision'])['display'])
    s.finish()

COLS=(20,26,32,40,110,173,183,205)
def specification(path,mutation=None):
    # A4 table, original first-sheet form 2 stamp (185×40), separately numbered.
    s=S(path);s.w,s.h=210,297;s.c.setPageSize((210*U,297*U))
    # Use physical text height for drawing rows, not mixed units.
    s.c.setTitle('СПУРВ.0074 - Спецификация')
    s.rect(20,5,205,292,.5)
    for x in COLS[1:-1]:s.line((x,5),(x,252),.24)
    levels=[20]+list(range(28,253,8))
    for y in levels:s.line((20,y),(205,y),.24 if y>20 else .5)
    for x,t,k in ((23,'Ф-т',2.2),(29,'Зона',2.1),(36,'Поз.',2.4),(75,'Обозначение',3.2),(141.5,'Наименование',3.2),(178,'Кол.',2.5),(194,'Примечание',2.5)):s.text(x,14,t,k)
    def heading(y,t):
        s.text(112,y,t,3.5,False)
        fs=3.5*U/CAP;w=s.c.stringWidth(t,'Drawing',fs)/U;s.line((112,y+.6),(112+w,y+.6),.22)
    heading(33.6,'Документация')
    s.text(23,41.6,'А2',2.7);s.text(42,41.6,R['drawing_designation'],3.3,False);s.text(112,41.6,'Сборочный чертёж',3.3,False)
    heading(57.6,'Детали')
    for i,row in enumerate(R['parts'][:2]):
        y=65.6+8*i
        s.text(36,y,str(row['position']),3.4);s.text(42,y,row['designation'],3.3,False);s.text(112,y,row['name'],3.3,False);s.text(178,y,'1',3.4)
        s.text(184,y,'Не выпущ.',2.4,False)
    heading(89.6,'Стандартные изделия')
    for i,row in enumerate(R['parts'][2:]):
        y=97.6+i*16
        s.text(36,y,str(row['position']),3.4);s.text(112,y,row['name'],3.25,False);s.text(178,y,'1' if mutation=='wrong_quantity' and i==1 else '2',3.4)
        s.text(112,y+8,'ГОСТ 7798-70' if mutation=='wrong_standard' and i else row['standard'],3.25,False)
    # Form 2 of the first text document sheet, blank service fields.
    form2(s,R['designation'],ROOTNAME,mutation)
    s.finish()
def spec_csv(path):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'))
        w.writerows([p['position'],p['section'],p['designation'],p['name']+(' '+p['standard'] if 'standard' in p else ''),p['quantity']] for p in R['parts'])
if __name__=='__main__':
    render(ROOT/'SPURV-0074.step',ROOT/'SPURV-0074.pdf')
    specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv')
