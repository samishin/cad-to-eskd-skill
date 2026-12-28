"""One A2. Authentic front HLR and two actual cuts."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
def F(p):return(48+4*p[1],110-4*p[0])
def A(p):return(48+4*p[1],264-4*p[0])
def B(p):return(495+5*p[0],110-5*p[1])
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def cut(s,g,fn,wrong=False):
    loops=closed_loops(g['section']);path=s.c.beginPath()
    for i,row in enumerate(loops):
        if wrong and i==1:continue
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState()
    for row in loops:
        for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0118','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume(1e-10):.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def cut_mark(s,x,y,t,direction):
    s.line((x,y-2.5),(x,y+2.5),.65);s.line((x-direction*9,y),(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*14,y-2,t,7)
def ax_mark(s,x,y,t,direction):
    s.line((x-2.5,y),(x+2.5,y),.65);s.line((x,y-direction*9),(x,y),.22);s.arrow(x,y,0,direction);s.text(x-4,y-direction*11,t,7)
def render(step,pdf,mutation=None):
    solid=cq.importers.importStep(str(step)).val();f,a,b=views(solid);s=S(pdf);s.c.setTitle('СПУРВ.0118 - Палец с полусферической головкой')
    wrong=lambda key,default,alt:alt if key==mutation else default
    s.rect(20,5,589,415,.6)
    outline(s,f,F);outline(s,a['full'],A);cut(s,a,A);cut(s,b,B,mutation=='hatch_bore')
    # Main, overall derived from three independent dimensions, hence reference.
    s.hd(48,376,24,82,110,wrong('overall','82*','83*'))
    s.hd(48,304,39,82,54,wrong('shaft_length','64±0,1','65±0,1'))
    s.hd(304,320,39,54,54,wrong('collar','4±0,05','5±0,05'),short=True)
    s.vd(33,78,142,54,54,'⌀16h6',dev=('','(-0,011)' if mutation!='fit' else '(-0,013)'))
    s.hd(48,88,162,138,142,wrong('groove_position','10±0,05','11±0,05'))
    s.hd(88,104,175,142,142,wrong('groove_width','4±0,05','5±0,05'),short=True)
    s.vd(96,86,134,96,96,wrong('groove_diameter','⌀12±0,05','⌀13±0,05'))
    s.leader(F((7.5,.5)),(72,66),(106,66),'1±0,1×45°')
    s.leader(F((6.5-.5/math.sqrt(2),10.5-.5/math.sqrt(2))),(125,63),(166,63),wrong('groove_radius','2 скр. R0,5±0,05','2 скр. R0,8±0,05'))
    s.leader(F((-14/math.sqrt(2),68+14/math.sqrt(2))),(386,176),(435,176),wrong('sphere_radius','Сфера R14±0,05','R15±0,05'))
    s.center((42,110),(92,110));s.center((100,110),(386,110),anchors=[(232,110),(320,110)])
    s.rough(172,78,'1,6')
    # Window position and length on the visible contour; width on actual B-B.
    s.hd(48,208,204,142,118,wrong('window_position','40±0,1','41±0,1'))
    s.hd(208,256,187,118,118,wrong('window_length','12±0,05','13±0,05'))
    s.leader(A((-2-1/math.sqrt(2),51+1/math.sqrt(2))),(270,317),(299,317),wrong('window_radius','4 скр. R1±0,05','4 скр. R2±0,05'))
    s.text(495,47,'Б-Б (5:1)',7)
    for y in (70,158):cut_mark(s,232,y,'Б',1 if mutation=='bad_cut_direction' else -1)
    ax_mark(s,445,110,'А',-1);ax_mark(s,545,110,'А',-1)
    s.text(68,230,'А-А',4 if mutation=='small_label' else 7)
    s.center((42,264),(386,264),anchors=[(232,264),(320,264)])
    s.center((449,110),(541,110),anchors=[(495,110)]);s.center((495,64),(495,156),anchors=[(495,110)])
    s.hd(480,510,165,147.081,147.081,wrong('window_width','6±0,05','7±0,05'))
    s.rough(217,276,'3,2')
    s.rough(540,20,'6,3');s.text(567,16,'(',4);s.text(586,16,')',4);s.line((572,13),(575,18),.22);s.line((575,18),(581,7),.22)
    for y,tt in [(318,'* Размер для справок.'),
                 (325,'1. Головка полусферическая, диаметр прилегающего'),
                 (332,'    цилиндра равен диаметру сферы.'),
                 (339,'2. Ra 3,2 - стенки сквозного окна; кромки притупить'),
                 (346,'    до 0,2 мм. Канавка нестандартная.'),
                 (353,'3. Учебное задание. Не для производства.')]:
        s.text(404,y,tt,3.1,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Палец с полусферической головкой',material=R['material'],scale='4:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0118.step',ROOT/'SPURV-0118.pdf')
