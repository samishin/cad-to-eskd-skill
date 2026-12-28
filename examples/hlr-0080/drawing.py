"""One A2 assembly sheet and separate A4 specification for a cantilevered roller."""
import math,csv
from geometry import ROOT,R,views,read_occurrences,closed_loops,NAMES
from sheet_style import S,U,CAP
from form2_layout import form2
from form1_layout import form1
from decimal import Decimal,ROUND_HALF_UP
ROOTNAME='Каретка роликовая'
def front(p):return (267+2*p[0],174-2*p[1])
def end(p):return (50+2*p[0],174-2*p[1])
def A(p):return (360+2*p[0],342-2*p[1])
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
    s.line((x,y-2.5),(x,y+2.5),.65);q=(x-direction*9,y);s.line(q,(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*12,y-4,t,7)
def pos(s,anchor,elbow,end,n):
    s.line(anchor,elbow,.22);s.line(elbow,end,.22)
    s.c.circle(*s.p(*anchor),.60*U,stroke=0,fill=1)
    s.text((elbow[0]+end[0])/2,elbow[1]-1.5,str(n),5)
def mass_estimate(a):
    vol=sum(ch.toCompound().Volume() for ch in a.children if not ch.name.startswith('P5_'))
    n=sum(ch.name.startswith('P5_') for ch in a.children)
    m=Decimal(str(vol))*Decimal('0.00000785')+Decimal('0.037')*n
    return str(m.quantize(Decimal('.001'),rounding=ROUND_HALF_UP)).replace('.',',')
def bearing_symbols(s,mutation=None):
    # ГОСТ 2.420-69 §2 рис.1: centered plus in each half-section.
    for x in (21,39):
        for z in (41,19):
            if mutation=='missing_cross' and (x,z)==(39,19):continue
            u,v=A((x,z));h=2.5
            if mutation=='wrong_cross' and (x,z)==(21,41):
                s.line((u-h,v-h),(u+h,v+h),.35);s.line((u-h,v+h),(u+h,v-h),.35)
            else:
                s.line((u-h,v),(u+h,v),.35);s.line((u,v-h),(u,v+h),.35)
def render(step,pdf,mutation=None):
    s=S(pdf);s.c.setTitle('СПУРВ.0080 СБ - Каретка роликовая')
    a,d=read_occurrences(step);f,t,c,sec=views(a,d)
    s.rect(20,5,589,415,.6)
    outline(s,f,front);outline(s,t,end)
    hatching(s,sec[NAMES['base']],1)
    hatching(s,sec[NAMES['roller']],-1)
    hatching(s,sec[NAMES['spacer']],1)
    if mutation=='hatched_bearing':hatching(s,sec[NAMES['bearing_left']],1)
    if mutation=='hatched_axle':hatching(s,sec[NAMES['axle']],1)
    outline(s,c,A);bearing_symbols(s,mutation)
    s.text(411,198,'А-А',7)
    X=lambda x:267+2*x;Z=lambda z:174-2*z;Y=lambda y:50+2*y
    s.hd(X(0),X(51),187,Z(0),Z(20.185),'51*')
    s.vd(249,Z(60),Z(0),X(0),X(0),'60*')
    s.hd(X(16),X(44),31,Z(53),Z(53),'28±0,1')
    s.vd(382,Z(53),Z(7),X(44),X(44),'⌀46±0,1')
    s.center((X(2)-7,Z(30)),(X(51)+7,Z(30)))
    # End view in direct first-angle relation: looking along -X.
    s.hd(Y(0),Y(72),201,Z(0),Z(0),'72*')
    s.hd(Y(10),Y(62),212,Z(10),Z(10),'52±0,2')
    s.hd(Y(0),Y(10),224,Z(0),Z(10),'10±0,1')
    s.vd(212,Z(50),Z(10),Y(62),Y(62),'40±0,2')
    s.vd(212,Z(10),Z(0),Y(62),Y(72),'10±0,1')
    for y,z in R['base']['mount_yz']:
        xx,yy=end((y,z));ext=11
        s.center((xx-ext,yy),(xx+ext,yy),anchors=[(xx,yy)])
        s.center((xx,yy-ext),(xx,yy+ext),anchors=[(xx,yy)])
    xx,yy=end((36,30));ext=50
    s.center((xx-ext,yy),(xx+ext,yy),anchors=[(xx,yy)])
    s.center((xx,yy-ext),(xx,yy+ext),anchors=[(xx,yy)])
    s.leader((Y(62)+7/math.sqrt(2),Z(50)-7/math.sqrt(2)),(200,45),(237,45),'4 отв. ⌀7±0,1',3.3)
    # Plane y=36 trace on end view; arrows towards +Y.
    for yy in (48,189):mark(s,Y(36),yy,'А',-1 if mutation=='reverse_cut' else 1)
    s.center((A((0,30))[0]-6,A((0,30))[1]),(A((51,30))[0]+6,A((51,30))[1]))
    # Six occurrences, explicitly addressed diagnostic position leaders.
    pos(s,(368,292),(334,327),(320,327),1)
    pos(s,(400,242),(410,215),(423,215),2)
    pos(s,(456,280),(490,259),(503,259),3)
    pos(s,(420,296),(440,350),(453,350),4)
    pos(s,(400,254),(380,207),(367,207),5)
    pos(s,(440,254),(477,210),(491,210),4 if mutation=='wrong_position' else 5)
    # Technical requirements specific to assembly interfaces, not part drawings.
    lines=[
      '1. * Размеры для справок.',
      '2. Ось ролика: 36±0,1 мм от левой и',
      '    30±0,1 мм от нижней грани плиты.',
      '3. Средняя плоскость ролика на расстоянии',
      '    30±0,1 мм от установочной плоскости плиты.',
      '4. Ролик должен вращаться свободно.',
      '5. Подшипники изображены упрощённо.',
      '6. Резьба оси и плиты в STEP условная.',
      '7. Масса расчётная: подшипники по 0,037 кг',
      '    справочно, остальные детали по STEP.',
      '8. Деталировки не входят в комплект.',
      '9. Учебное задание. Не для производства.'
    ]
    if mutation=='wrong_axis_x':lines[4]='    31±0,1 мм от установочной плоскости плиты.'
    for i,txt in enumerate(lines):s.text(405,32+9*i,txt,3.3,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['drawing_designation'],name=ROOTNAME,material='',scale='2:1',page_format='А2',revision='01',mass_display=mass_estimate(a))
    s.finish()

COLS=(20,26,32,40,110,173,183,205)
def specification(path,mutation=None):
    s=S(path);s.w,s.h=210,297;s.c.setPageSize((210*U,297*U))
    s.c.setTitle('СПУРВ.0080 - Спецификация');s.rect(20,5,205,292,.5)
    for x in COLS[1:-1]:s.line((x,5),(x,252),.24)
    levels=[20]+list(range(28,253,8))
    for y in levels:s.line((20,y),(205,y),.24 if y>20 else .5)
    for x,t,k in ((23,'Ф-т',2.2),(29,'Зона',2.1),(36,'Поз.',2.4),(75,'Обозначение',3.2),(141.5,'Наименование',3.2),(178,'Кол.',2.5),(194,'Примечание',2.5)):s.text(x,14,t,k)
    def heading(y,t):
        s.text(112,y,t,3.5,False);fs=3.5*U/CAP;w=s.c.stringWidth(t,'Drawing',fs)/U;s.line((112,y+.6),(112+w,y+.6),.22)
    heading(33.6,'Документация')
    s.text(23,41.6,'А2',2.7);s.text(42,41.6,R['drawing_designation'],3.3,False);s.text(112,41.6,'Сборочный чертёж',3.3,False)
    heading(57.6,'Детали')
    for i,row in enumerate(R['parts'][:4]):
        y=65.6+8*i
        s.text(36,y,str(row['position']),3.4);s.text(42,y,row['designation'],3.3,False);s.text(112,y,row['name'],3.3,False);s.text(178,y,'1',3.4)
        s.text(184,y,'Не выпущ.',2.4,False)
    heading(105.6,'Стандартные изделия')
    row=R['parts'][4];y=113.6
    s.text(36,y,str(row['position']),3.4);s.text(112,y,row['name'] if mutation!='wrong_bearing' else 'Подшипник 202',3.25,False);s.text(178,y,'1' if mutation=='wrong_quantity' else '2',3.4)
    s.text(112,y+8,row['standard'],3.25,False)
    form2(s,R['designation'],ROOTNAME,mutation)
    s.finish()
def spec_csv(path):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'))
        w.writerows([p['position'],p['section'],p['designation'],p['name']+(' '+p['standard'] if 'standard'in p else ''),p['quantity']] for p in R['parts'])
if __name__=='__main__':
    render(ROOT/'SPURV-0080.step',ROOT/'SPURV-0080.pdf')
    specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv')
