"""One A2. Authentic front HLR and two actual cuts."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
def F(p):return(154+4*p[0],112-4*p[1])
def A(p):return(154+4*p[0],290-4*p[1])
def B(p):return(460+2.5*p[0],111-2.5*p[1])
def T(p):return(484+2.5*p[0],265-2.5*p[1])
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
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0120','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume(1e-10):.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def cut_mark(s,x,y,t,direction):
    s.line((x,y-2.5),(x,y+2.5),.65);s.line((x-direction*9,y),(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*14,y-2,t,7)
def ax_mark(s,x,y,t,direction):
    s.line((x-2.5,y),(x+2.5,y),.65);s.line((x,y-direction*9),(x,y),.22);s.arrow(x,y,0,direction);s.text(x-4,y-direction*11,t,7)
def render(step,pdf,mutation=None):
    solid=cq.importers.importStep(str(step)).val();f,a,b,t=views(solid);s=S(pdf);s.c.setTitle('СПУРВ.0120 - Кулачок эксцентричный')
    wrong=lambda key,default,alt:alt if key==mutation else default
    s.rect(20,5,589,415,.6)
    outline(s,f,F);outline(s,a['full'],A);cut(s,a,A);cut(s,b,B,mutation=='hatch_bore');outline(s,t,T)
    # True circle radii and centre distance; tangent angle is derived, not independent.
    s.leader(F((-20*math.sqrt(3)/2,-10)),(50,173),(23,173),wrong('radius0','R20±0,05','R21±0,05'))
    s.leader(F((26+14*math.sqrt(3)/2,7)),(344,63),(373,63),wrong('radius1','R14±0,05','R15±0,05'))
    s.hd(154,258,205,192,168,wrong('centre_distance','26±0,05','27±0,05'))
    s.center((66,112),(324,112),anchors=[(154,112),(258,112)])
    s.center((154,25),(154,197),anchors=[(154,112)])
    s.center((258,53),(258,171),anchors=[(258,112)])
    s.rough(154-40*math.sqrt(3),72,'3,2',rot=90)
    # A-A through the centre line; arrows face +Y, actual axial view normal -Y.
    ax_mark(s,62,112,'А',-1);ax_mark(s,330,112,'А',-1)
    s.text(62,225,'А-А',4 if mutation=='small_label' else 7)
    s.center((154,219),(154,298),anchors=[(154,226),(154,290)])
    s.center((258,219),(258,298),anchors=[(258,226),(258,290)])
    # Main central stepped bore; diameters from cut; explicit thickness and depth.
    s.hd(110,198,219,226,226,wrong('counterbore','⌀22±0,05','⌀23±0,05'))
    s.hd(126,182,304,290,290,'⌀14H7',dev=('+0,018' if mutation!='fit' else '+0,021',''))
    s.hd(242,274,304,290,290,wrong('secondary_dia','⌀8±0,05','⌀9±0,05'))
    s.vd(58,226,290,74,74,wrong('thickness','16±0,05','17±0,05'))
    s.vd(190,226,250,198,198,wrong('counterbore_depth','6±0,05','7±0,05'))
    # B-B horizontal through z8, axial side bore is connected to secondary hole.
    ax_mark(s,66,258,'Б',1 if mutation!='bad_cut_direction' else -1);ax_mark(s,322,258,'Б',1 if mutation!='bad_cut_direction' else -1)
    s.text(460,48,'Б-Б (2,5:1)',7)
    s.center((402,111),(565,111),anchors=[(460,111),(525,111)])
    s.center((460,57),(460,165),anchors=[(460,111)]);s.center((525,72),(525,150),anchors=[(525,111)])
    # Side bore diameter in axial cut, height from base face; arrow directed to true wall.
    s.vd(342,248,268,314,314,wrong('side_dia','⌀5±0,05','⌀6±0,05'))
    s.vd(358,258,290,314,314,wrong('side_height','8±0,05','9±0,05'))
    s.center((285,258),(365,258))
    s.rough(182,276,'1,6',rot=90)
    # End view labelled by arrow in projection and actual bore opening.
    s.line((339,103),(321,103),.22);s.arrow(321,103,-1,0);s.text(344,101,'В',7)
    s.text(484,213,'В (2,5:1)',7)
    s.center((430,245),(538,245),anchors=[(484,245)])
    s.center((484,219),(484,270),anchors=[(484,245)])
    s.rough(540,20,'6,3');s.text(567,16,'(',4);s.text(586,16,')',4);s.line((572,13),(575,18),.22);s.line((575,18),(581,7),.22)
    for y,tt in [(318,'* Размер для справок.'),
                 (325,'1. Профиль авторский: две дуги и две общие касательные.'),
                 (332,wrong('angle','    Угол касательной к линии центров 13,3424°*.','    Угол касательной к линии центров 14,3424°*.')),
                 (339,'2. Боковое отверстие открыто в отверстие диаметром 8 мм.'),
                 (346,'3. Кромки притупить до 0,2 мм. Закон движения и нагрузка'),
                 (353,'    не подтверждены. Учебное задание. Не для производства.')]:
        s.text(404,y,tt,3.1,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Кулачок эксцентричный',material=R['material'],scale='4:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0120.step',ROOT/'SPURV-0120.pdf')
