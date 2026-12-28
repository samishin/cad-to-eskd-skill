"""One A2. Authentic front HLR and two actual cuts."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
def F(p):return(48+4*p[1],128-4*p[0])
def A(p):return(48+4*p[1],294-4*p[0])
def B(p):return(495+4*p[0],110-4*p[1])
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
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0113','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume(1e-10):.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def cut_mark(s,x,y,t,direction):
    s.line((x,y-2.5),(x,y+2.5),.65);s.line((x-direction*9,y),(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*14,y-2,t,7)
def ax_mark(s,x,y,t,direction):
    s.line((x-2.5,y),(x+2.5,y),.65);s.line((x,y-direction*9),(x,y),.22);s.arrow(x,y,0,direction);s.text(x-4,y-direction*11,t,7)
def render(step,pdf,mutation=None):
    solid=cq.importers.importStep(str(step)).val();f,a,b=views(solid);s=S(pdf);s.c.setTitle('СПУРВ.0113 - Цапфа с квадратным концом')
    wrong=lambda key,default,alt:alt if key==mutation else default
    s.rect(20,5,589,415,.6)
    outline(s,f,F);outline(s,a['full'],A);cut(s,a,A);cut(s,b,B,mutation=='hatch_bore')
    # Front: overall, shoulder positions, relief and square.
    s.hd(48,408,24,76,92,wrong('overall','90±0,1','91±0,1'))
    s.hd(48,160,37,76,65,wrong('journal_length','28±0,1','29±0,1'))
    s.hd(160,220,37,48,48,wrong('collar_length','15±0,1','16±0,1'))
    s.hd(220,320,37,48,64,wrong('shank_length','25±0,1','26±0,1'))
    s.vd(33,72,184,54,54,'⌀28h6',dev=('','(-0,013)' if mutation!='fit' else '(-0,016)'))
    s.vd(190,48,208,160,160,wrong('collar','⌀40±0,1','⌀41±0,1'))
    s.vd(305,64,192,305,305,wrong('shank','⌀32±0,05','⌀33±0,05'))
    s.hd(220,256,216,192,190,wrong('groove_position','9±0,05','10±0,05'))
    s.hd(256,272,204,192,192,wrong('groove_width','4±0,05','5±0,05'),short=True)
    s.vd(264,72,184,264,264,wrong('groove_diameter','⌀28±0,05','⌀29±0,05'))
    s.leader(F((13.5,.5)),(72,62),(106,62),'1±0,1×45°')
    s.leader(F((15.5-1.5/math.sqrt(2),26.5+1.5/math.sqrt(2))),(125,85),(92,85),wrong('transition','R1,5±0,1','R2,5±0,1'))
    s.leader(F((14.5-.5/math.sqrt(2),52.5-.5/math.sqrt(2))),(278,56),(314,56),wrong('groove_radius','2 скр. R0,5±0,1','2 скр. R0,8±0,1'))
    for x0,x1 in [(42,182),(199,259),(269,301),(311,416)]:s.center((x0,128),(x1,128))
    s.rough(85,72,'0,8')
    # Axial cutting trace, displaced labels A-A and B-B are actual 7 mm.
    ax_mark(s,450,110,'А',-1)
    ax_mark(s,540,110,'А',-1)
    for y in (82,170):cut_mark(s,384,y,'Б',1 if mutation=='bad_cut_direction' else -1)
    s.text(62,220,'А-А',4 if mutation=='small_label' else 7)
    s.text(495,55,'Б-Б',7)
    s.center((42,294),(416,294));s.center((450,110),(540,110),anchors=[(495,110)]);s.center((495,65),(495,155),anchors=[(495,110)])
    s.hd(459,531,164,146,146,wrong('square','□18±0,05','□19±0,05'))
    # Blind hole's actual axial walls and conical bottom.
    s.hd(360,408,255,284,284,wrong('hole_depth','12±0,1','13±0,1'))
    s.hd(352,360,343,294,304,wrong('tip_depth','2±0,1','3±0,1'),short=True)
    s.vd(420,284,304,408,408,wrong('hole_diameter','⌀5±0,05','⌀6±0,05'))
    s.rough(376,304,'3,2')
    s.rough(540,20,'6,3');s.text(567,16,'(',4);s.text(586,16,')',4);s.line((572,13),(575,18),.22);s.line((575,18),(581,7),.22)
    # No standard center-hole designation (form and diameters independently given).
    for y,tt in [(318,'1. Центровое отверстие нестандартное; форму дна'),
                 (325,'    см. разрез А-А. Ra 3,2 - стенка отверстия.'),
                 (332,'2. Кромки квадратного конца притупить до 0,2 мм.'),
                 (339,'3. Состояние поставки, сопряжение и нагрузка'),
                 (346,'    не подтверждены. Учебное задание.'),
                 (353,'4. Не для производства.')]:
        s.text(430,y,tt,3.1,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Цапфа с квадратным концом',material=R['material'],scale='4:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0113.step',ROOT/'SPURV-0113.pdf')
