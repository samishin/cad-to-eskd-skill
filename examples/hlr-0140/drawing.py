from pathlib import Path
"""One A2, actual two-direction sections and top/bottom HLR."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
from roughness_symbol import general_finish
from form1_layout import form1
from form1_mass import check_mass
def F(p):return(160+2*p[0],110-2*p[1])
def A(p):return(160+2*p[0],265-2*p[1])
def B(p):return(448+2*p[0],147-2*p[1])
def T(p):return(448+2*p[0],265-2*p[1])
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
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0140','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume(1e-10):.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def ax(s,x,y,t,direction):
    s.line((x-2.5,y),(x+2.5,y),.65);s.line((x,y-direction*9),(x,y),.22);s.arrow(x,y,0,direction);s.text(x-4,y-direction*11,t,7)
def hax(s,x,y,t,direction):
    s.line((x,y-2.5),(x,y+2.5),.65);s.line((x-direction*9,y),(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*14,y-2,t,7)
def render(step,pdf,mutation=None):
    solid=cq.importers.importStep(str(step)).val();f,a,b,t=views(solid);s=S(pdf);s.c.setTitle('СПУРВ.0140 - Корпус направляющей')
    w=lambda key,default,alt:alt if key==mutation else default
    s.rect(20,5,589,415,.6)
    outline(s,f,F);outline(s,a['full'],A);cut(s,a,A,mutation=='hatch_A');outline(s,b['full'],B);cut(s,b,B,mutation=='hatch_B');outline(s,t,T)
    # top, left: outer dimensions, upper window, mounting recess and boss
    s.hd(80,240,23,50,50,w('body_width','80±0,1','81±0,1'))
    s.vd(53,50,170,80,80,w('body_length','60±0,1','61±0,1'))
    s.hd(160,208,74,92,92,w('upper_width','24±0,05','25±0,05'))
    s.vd(220,92,128,208,208,w('upper_height','18±0,05','19±0,05'))
    s.leader(F((12+8+4/math.sqrt(2),-5-4/math.sqrt(2))),(251,145),(278,145),w('upper_R','4×R4','4×R5'))
    s.hd(90,122,194,146,146,w('mount_width','16±0,05','17±0,05'))
    s.vd(66,74,146,90,90,w('mount_length','36±0,05','37±0,05'))
    s.hd(80,106,38,50,74,w('mount_pos','13±0,05','14±0,05'))
    s.leader(F((-27-6-2/math.sqrt(2),16+2/math.sqrt(2))),(49,59),(25,59),w('mount_R','4×R2','4×R3'))
    s.center((106,68),(106,152),anchors=[(106,90),(106,130)])
    s.center((94,90),(118,90),anchors=[(106,90)]);s.center((94,130),(118,130),anchors=[(106,130)])

    s.hd(220,240,40,58,50,w('boss_x','10±0,1','11±0,1'))
    s.vd(255,50,70,240,232,w('boss_y','10±0,1','11±0,1'))
    s.leader(F((30+6/math.sqrt(2),20-6/math.sqrt(2))),(258,86),(283,86),w('boss_d','⌀12±0,1','⌀13±0,1'))
    s.center((205,70),(235,70),anchors=[(220,70)]);s.center((220,55),(220,85),anchors=[(220,70)])
    # Real section A-A y=0, looking +Y; section B-B x=-27, looking -X
    for x in (74,246):ax(s,x,110,'А',-1 if mutation!='cut_direction' else 1)
    for y in (44,182):hax(s,106,y,'Б',-1)
    s.text(160,199,'А-А',4 if mutation=='small_label' else 7)
    s.text(448,61,'Б-Б',7)
    s.vd(57,205,265,80,80,w('body_thickness','30±0,1','31±0,1'))
    s.vd(253,225,265,208,240,w('transition','20±0,05','21±0,05'))
    # x=0 inlet centre and x=12 step centre; 12 is x-projected dimension, not angle.
    s.center((160,261),(160,278),anchors=[(160,265)])
    s.center((184,202),(184,225),anchors=[(184,205)])
    s.hd(160,184,282,265,225,w('shift','12±0,05','13±0,05'))
    s.hd(80,160,294,265,265,w('inlet_pos','40±0,05','41±0,05'))
    s.line((136,265),(126,278),.22);s.rough(126,278,'1,6')
    s.vd(270,195,205,220,220,w('boss_height','5±0,1','6±0,1'))
    # B-B dimensions actual two coaxial bores. Pocket floor 24 and CB floor 20.
    s.vd(373,87,99,388,408,w('mount_depth','6±0,05','7±0,05'))
    s.vd(516,99,107,498,497,w('cb_depth','4±0,05','5±0,05'))
    s.hd(388,412,71,87,87,w('pocket_pos','12±0,05','13±0,05'))
    s.hd(419,437,77,99,99,w('cb_d','2 отв. ⌀9±0,05','2 отв. ⌀10±0,05'))
    s.hd(423,433,158,147,147,w('hole_d','2 отв. ⌀5','2 отв. ⌀6'),dev=('+0,1',''))
    s.hd(428,468,170,147,147,w('pitch','20±0,05','21±0,05'))
    s.hd(388,428,182,147,147,w('hole_pos','20±0,05','21±0,05'))
    for x in (428,468):s.center((x,83),(x,151),anchors=[(x,99)])
    # Bottom view by reference arrow shown on section A looking upward.
    s.line((86,284),(86,270),.22);s.arrow(86,270,0,-1);s.text(94,280,'В',7)
    s.text(448,197,'В',7)
    s.hd(432,464,241,253,253,w('lower_width','16±0,05','17±0,05'))
    s.vd(480,253,277,464,464,w('lower_height','12±0,05','13±0,05'))
    s.leader(T((-8+3-3/math.sqrt(2),6-3+3/math.sqrt(2))),(418,237),(393,237),w('lower_r','4×R3','4×R4'))
    # Lower opening y=0 dimension to the bottom-view outer long edge.

    s.vd(543,265,325,448,528,w('lower_y','30±0,05','31±0,05'))
    s.center((424,265),(472,265),anchors=[(448,265)]);s.center((448,247),(448,283),anchors=[(448,265)])
    general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra 6,3',brackets=(565,586,17))
    for y,tt in [(333,'1. Нижний профиль канала смещается на 12 мм по X'),
                 (339,'    от входа до ступени, без поворота профиля.'),
                 (345,'2. Центры профилей на ступени совпадают; стенки верхнего'),
                 (351,'    перпендикулярны опорной плоскости.'),
                 (357,'3. Кромки притупить до 0,2 мм. Учебное. Не для производства.')]:
        s.text(404,y,tt,3.0,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Корпус направляющей',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0140.step',ROOT/'SPURV-0140.pdf')
