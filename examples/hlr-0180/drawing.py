"""One A2 assembly and separate A4 Form2, nominal educational geometry."""
import math,csv
from geometry import ROOT,R,views,read_occurrences,closed_loops,NAMES
from sheet_style import S,U,CAP
from form2_layout import form2
from form1_layout import form1
ROOTNAME='Приспособление призматическое'
def front(p):return (40+2*p[0],126-2*p[1])
def top(p):return (40+2*p[0],320-2*p[1])
def A(p):return (365+2*p[0],125-2*p[1])
def B(p):return (515+2*p[0],263-2*p[1])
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



POS=[('T',(64,299),(75,339),(90,339),1),('A',(389,73),(342,75),(328,75),2),
 ('B',(493,203),(542,198),(556,198),3),('A',(400,41),(372,29),(358,29),4),
 ('B',(409,171),(382,162),(368,162),5)]
NOTES=['1. * Размеры для справок; все номиналы справочные.',
       '2. Направляющая: толщина 10 мм, выступ X6–122;',
       '    Y22–46; Z10–16. Начало X, Y от левого и',
       '    нижнего торцов плана, Z от опорной плоскости.',
       '3. Призмы: X14–48 и X78–114; Y8–60 мм.',
       '    Z10–40 и Z10–44; вершины выемок Y34,',
       '    Z28 и Z34 мм; угол 90° и 112,6° (справочно).',
       '    Пазы: Y21,8–46,2; верх Z16,3 мм.',
       '4. 4 сквозных отв. ⌀6,5: X6, 122; Y8, 60 мм.',
       '    Оси пальцев (X; Y): (31; 16), (96; 54,5) мм.',
       '    Отверстия в базе ⌀5,4 и ⌀7,4; в призмах',
       '    ⌀5,6 и ⌀7,6 мм; пальцы ⌀5 и ⌀7 мм.',
       '    Головки ⌀9×4 и ⌀10×4 мм.',
       '5. Посадки, перемещение, удержание, материал, Ra,',
       '    масса и допустимая нагрузка не назначены.',
       '6. Деталировки не выпущены. Учебный лист.',
       '    Не для производства.']
def render(step,pdf,mutation=None):
 s=S(pdf);s.c.setTitle(R['drawing_designation']+' - '+ROOTNAME)
 a,d=read_occurrences(step);f,t,ac,bc,sa,sb=views(a,d)
 s.rect(20,5,589,415,.6);outline(s,f,front);outline(s,t,top)
 for n,g in sa.items():
  if mutation=='missing_prism_hatch' and n==NAMES[1]:continue
  dr=-1 if n==NAMES[1] else 1
  if mutation=='same_hatch' and n==NAMES[1]:dr=1
  hatching(s,g,dr,A,4)
 for n,g in sb.items():hatching(s,g,-1 if n==NAMES[2] else 1,B,4)
 if mutation=='hatched_pin':
  from geometry import cut_projection
  hatching(s,cut_projection(d[NAMES[3]].Solids()[0],0,31,1,(0,1,0)),1,A,3)
 outline(s,ac,A);outline(s,bc,B)
 s.text(433,13,'А–А' if mutation!='wrong_section_ref' else 'Б–Б',7 if mutation!='wrong_section_size' else 3.5)
 s.text(447,141,'Б–Б',7)
 s.hd(40,296,145,126,126,'128*' if mutation!='wrong_length' else '127*')
 s.vd(309,30,126,242,296,'48*')
 s.vd(309,184,320,296,296,'68*')
 s.hd(409,457,29,45,45,'24*' if mutation!='wrong_v_width' else '30*')
 s.hd(417,477,152,175,175,'30*' if mutation!='wrong_v_width' else '24*')
 for x,y in R['base']['mount_centers']:
  cx,cy=top((x,y));r=10.5
  s.center((cx-r,cy),(cx+r,cy),anchors=[(cx,cy)])
  s.center((cx,cy-r),(cx,cy+r),anchors=[(cx,cy)])
 for x,y,d0 in ((31,16,9),(96,54.5,10)):
  cx,cy=top((x,y));r=d0+4
  s.center((cx-r,cy),(cx+r,cy),anchors=[(cx,cy)])
  s.center((cx,cy-r),(cx,cy+r),anchors=[(cx,cy)])
 s.center((32,252),(68,252));s.center((136,252),(196,252));s.center((268,252),(304,252))
 s.center((397,32),(397,132));s.center((406,162),(406,271))
 for yy in (176,328):
  s.line((102,yy-2.5),(102,yy+2.5),.8);s.line((111,yy),(102,yy),.22);s.arrow(102,yy,-1 if mutation!='reverse_cut' else 1,0);s.text(116,yy+3,'А',7)
  s.line((232,yy-2.5),(232,yy+2.5),.8);s.line((223,yy),(232,yy),.22);s.arrow(232,yy,1,0);s.text(246,yy+3,'Б',7)
 for i,(v,a0,b0,c0,n) in enumerate(POS):
  if mutation=='wrong_position' and i==1:n=3
  if mutation=='wrong_position_anchor' and i==1:a0=POS[3][1]
  pos(s,a0,b0,c0,n)
 for i,t in enumerate(NOTES):
  if mutation=='wrong_note' and i==7:t=t.replace('46,2','46,3')
  s.text(345,275+4.9*i,t,3.5,False)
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
        nm=R['parts'][2]['name'] if mutation=='wrong_name' and i==1 else row['name'];s.text(36,y,str(row['position']),3.4);s.text(42,y,row['designation'],3.3,False);s.text(112,y,nm,3.3,False);s.text(178,y,'2' if mutation=='wrong_quantity' and i==4 else str(row['quantity']),3.4);s.text(184,y,'Не выпущ.' if mutation!='false_detail_release' or i!=1 else 'Выпущен',2.4,False)
        if mutation=='wrong_format' and i==1:s.text(23,y,'А4',2.7)
    form2(s,R['designation'],ROOTNAME,mutation);s.finish()
def spec_csv(path):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(('Поз.','Раздел','Обозначение','Наименование','Кол.'));w.writerows([p['position'],p['section'],p['designation'],p['name'],p['quantity']] for p in R['parts'])
if __name__=='__main__':
    render(ROOT/'SPURV-0180.step',ROOT/'SPURV-0180.pdf');specification(ROOT/'specification.pdf');spec_csv(ROOT/'specification.csv')
