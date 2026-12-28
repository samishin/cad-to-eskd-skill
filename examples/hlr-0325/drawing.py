"""One-sheet A1: actual side/end views, full axial cut, two connected material sections."""
from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
from centerlines import draw_center
F=lambda q:(145+2*q[0],150-2*q[1])
T=lambda q:(665+2*q[0],100-2*q[1])
A=lambda q:(390+2*q[0],150-2*q[1])
B=lambda q:(200+2*q[0],320-2*q[1])
C=lambda q:(490+2*q[0],320-2*q[1])
def lines(s,rr,fn):
    for row in rr:
        for a,b in zip(row,row[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
def outline(s,g,fn):lines(s,g['sharp']+g['silhouette'],fn)
def section(s,g,fn,full=False,hatch=True):
    if hatch:
        path=s.c.beginPath()
        for row in closed_loops(g['section']):
            pp=[fn(p) for p in row];path.moveTo(*s.p(*pp[0]))
            for q in pp[1:]:path.lineTo(*s.p(*q))
            path.close()
        s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
        for k in range(0,1450,4):s.line((k,0),(k-594,594),s.thin)
        s.c.restoreState()
    if full:outline(s,g['full'],fn)
    else:lines(s,g['section'],fn)
def secmark(s,t,d,lab,txt):
    n=(-d[1],d[0]);s.line(add(t,n,-4),add(t,n,4),.8);s.line(add(t,d,-13),t,s.thin)
    b=add(t,d,-5.5);s.poly([t,add(b,n,.85),add(b,n,-.85)],fill=1);s.text(*txt,lab,7)
def title(s,x,y,t,suff='(2:1)'):
    from reportlab.pdfbase import pdfmetrics
    a=pdfmetrics.stringWidth(t,'Drawing',7*U/CAP)/U;b=pdfmetrics.stringWidth(suff,'Drawing',3.5*U/CAP)/U;l=x-(a+b+2)/2
    s.text(l,y,t,7,False);s.text(l+a+2,y,suff,3.5,False)
def fmt(x):return f'{x:.2f}'.rstrip('0').rstrip('.').replace('.',',')
def render(step,pdf,m=None):
    s=S(pdf);s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.60)
    if m=='thin_old':s.thin=.22
    shape=cq.importers.importStep(str(step)).val();f,t,a,b,c=views(shape)
    ss=3 if m in ('old_scale_3','label_only_2') else 2
    B=lambda q:(200+ss*q[0],320-ss*q[1]);C=lambda q:(490+ss*q[0],320-ss*q[1])
    outline(s,f,F);outline(s,t,T);section(s,a,A,m!='removed_A',m!='missing_hatch');section(s,b,B,False,m!='missing_hatch');section(s,b if m=='swap_sections' else c,C,False,m!='missing_hatch')
    for cx,cy,k in ((665,100,2),(200,320,3 if m=='old_axis_scale' else ss),(490,320,3 if m=='old_axis_scale' else ss)):
        draw_center(s,(cx-35*k-5,cy),(cx+32*k+5,cy),anchors=[(cx,cy)],width=.30)
        draw_center(s,(cx,cy-35*k-5),(cx,cy+35*k+5),anchors=[(cx,cy)],width=.30)
    for x in (145,390):draw_center(s,(x,43),(x,157),anchors=[],width=.30)
    for x,tx in ((585,(585,124)),(739,(739,124))):secmark(s,(x,100),(0,1) if m=='reverse_A' else (0,-1),'А',tx)
    for y,lab in ((128,'Б'),(78,'В')):
        for x,tx in ((65,(65,y-10 if m=='old_section_labels' else y-16)),(220,(220,y-10 if m=='old_section_labels' else y-16))):secmark(s,(x,y),(0,1),lab,tx)
    s.text(390,35,'А-А',7);ty=198 if ss==3 else 235;suff='(3:1)' if m=='old_scale_3' else '(2:1)';title(s,200,ty,'Б-Б',suff);title(s,490,ty,'В-В' if m!='wrong_caption' else 'Г-Г',suff)
    s.vd(45,50,150,75,75,'50' if m!='wrong_length' else '51')
    s.vd(477,106,150,436,454,'22' if m!='wrong_station' else '23')
    s.vd(555,30,170,665,665,'⌀70' if m!='wrong_outer' else '⌀72')
    s.hd(665,729,188,170,100+2*math.sqrt(35*35-32*32),'32' if m!='wrong_outer_flat' else '31')
    # True lower convex arc radius: slanted radial line (not the axis).
    tip=B(polar((15,0),8,math.radians(30)));el=add(tip,(-math.cos(math.pi/6),math.sin(math.pi/6)),45 if ss==3 else 30);end=(206 if ss==3 else 204,el[1])
    s.leader(tip,el,end,'R8' if m!='wrong_r8' else 'R9')
    # Genuine concave valley at 180 deg; approach from open passage along radius.
    k=R['void_profile'];r=k['convex_radius_mm'];v=k['concave_radius_mm'];q=k['convex_center_distance_mm'];cr=q/2+math.sqrt((r+v)**2-.75*q*q)
    tip2=B(polar((-cr,0),10,math.radians(30)));el2=add(tip2,(math.cos(math.pi/6),-math.sin(math.pi/6)),16 if ss==3 else 32/3);end2=(el2[0]+20 if ss==3 else 198.5,el2[1]);s.leader(tip2,el2,end2,'R10' if m!='wrong_r10' else 'R11')
    # Defined convex-centre radius 15 from common axis; one physical mark at actual circle centre.
    xx=200+15*ss;dy=446 if ss==3 else 412;by=320+35*ss;s.line((xx,316),(xx,324),s.thin);s.hd(200,xx,dy,by,324,'15' if m!='wrong_center_distance' else '16')
    # Actual chord location, upper removed section: nominal x21 from common axis toward external flat.
    s.hd(490,490+21*ss,dy,by,320+ss*math.sqrt(28),'21' if m!='wrong_chord' else '22')
    # Descriptive arc group table, not replacement for assigned size geometry.
    xs=[620,682,731,780,833];y=252;rh=10
    for x in xs:s.line((x,y),(x,y+3*rh),s.thin)
    for j in range(4):s.line((xs[0],y+j*rh),(xs[-1],y+j*rh),s.thin)
    rows=[['Пояс','Дуги R8','Дуги R10','Лыска'],['Нижний','3','3','Нет'],['Верхний','4','3','1']]
    if m=='wrong_table':rows[2][1]='3'
    for j,row in enumerate(rows):
        for i,v in enumerate(row):s.text((xs[i]+xs[i+1])/2,y+j*rh+6.6,v,3.5)
    s.text(620,241,'Состав границы прохода (описание)',3.5,False)
    s.text(620,293,'Центры выпуклых дуг: 0°, 120°, 240°.',3.5,False)
    s.text(620,301,'Центры вогнутых дуг: 60°, 180°, 300°.',3.5,False)
    s.text(620,309,'Расстояние последних до оси '+fmt(cr)+'* мм.',3.5,False)
    notes=['1. Три повторения через 120°; фаза 0°',
           '   направлена к наружной лыске.',
           '2. R8 и R10 — касательные дуги прохода.',
           '   На верхнем поясе вершина одной дуги',
           '   заменена плоскостью X=21.',
           '3. * Размеры для справок.',
           '4. Материал, допуски, шероховатость',
           '   и эксплуатационные свойства не заданы.',
           '5. Учебная геометрия; не стандартное',
           '   зацепление. Не для производства.']
    if m=='wrong_tt':notes[0]='1. Профили зависят от произвольной фазы.'
    for j,v in enumerate(notes):s.text(652,444+8*j,v,3.5,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True,name_size=3.6)
    s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0325.step',ROOT/'SPURV-0325.pdf')
