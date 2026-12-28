"""One A2, actual two-direction sections and top/bottom HLR."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
def F(p):return(160+2*p[0],105-2*p[1])
def A(p):return(160+2*p[0],263-2*p[1])
def B(p):return(448+2*p[0],140-2*p[1])
def T(p):return(448+2*p[0],266-2*p[1])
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
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0144','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume(1e-10):.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def ax(s,x,y,t,direction):
    s.line((x-2.5,y),(x+2.5,y),.65);s.line((x,y-direction*9),(x,y),.22);s.arrow(x,y,0,direction);s.text(x-4,y-direction*11,t,7)
def hax(s,x,y,t,direction):
    s.line((x,y-2.5),(x,y+2.5),.65);s.line((x-direction*9,y),(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*14,y-2,t,7)
def render(step,pdf,mutation=None):
    solid=cq.importers.importStep(str(step)).val();f,a,b,t=views(solid);s=S(pdf);s.c.setTitle('СПУРВ.0144 - Переходник кожуха')
    w=lambda key,default,alt:alt if key==mutation else default
    s.rect(20,5,589,415,.6)
    outline(s,f,F);outline(s,a['full'],A);cut(s,a,A,mutation=='hatch_A');outline(s,b['full'],B);cut(s,b,B,mutation=='hatch_B');outline(s,t,T)
    # top view: flange and both rounded profiles at upper end
    s.hd(92,228,23,53,53,w('flange_width','68±0,1','69±0,1'))
    s.vd(55,53,157,92,92,w('flange_length','52±0,1','53±0,1'))
    s.leader(F((-29-5/math.sqrt(2),21+5/math.sqrt(2))),(65,42),(39,42),w('flange_r','4×R5','4×R6'))
    s.hd(116,204,36,69,69,w('outer_w','44±0,1','45±0,1'))
    s.hd(128,192,50,81,81,w('inner_w','32±0,1','33±0,1'))
    s.leader(F((12+10/math.sqrt(2),8+10/math.sqrt(2))),(240,58),(265,58),w('outer_r','4×R10','4×R11'))
    s.leader(F((-12-4/math.sqrt(2),-8-4/math.sqrt(2))),(104,145),(129,145),w('inner_r','4×R4','4×R5'))
    for x in (86,234):ax(s,x,105,'А',-1 if mutation!='cut_direction' else 1)
    for y in (15,163):hax(s,160,y,'Б',-1)
    s.center((160,64),(160,145),anchors=[(160,105)])
    s.center((112,105),(208,105),anchors=[(160,105)])
    # axial cut A-A, true lower circular and upper rectangular widths
    s.text(160,184,'А-А',4 if mutation=='small_label' else 7)
    s.vd(67,195,263,116,92,w('height','34±0,1','35±0,1'))
    s.vd(81,207,263,116,92,w('upper_station','28±0,1','29±0,1'))
    s.vd(246,243,263,196,228,w('lower_station','10±0,1','11±0,1'))
    s.vd(260,251,263,228,228,w('flange_h','6±0,1','7±0,1'))
    s.hd(136,184,279,263,263,w('inner_d','⌀24±0,1','⌀25±0,1'))
    s.hd(124,196,291,243,243,w('outer_d','⌀36±0,1','⌀37±0,1'))
    s.center((160,190),(160,268),anchors=[(160,243)])
    # bottom surface roughness with explicit lead line
    s.line((106,263),(96,276),.22);s.rough(96,276,'3,2')
    s.line((92,281),(92,267),.22);s.arrow(92,267,0,-1);s.text(83,280,'В',7)
    s.text(448,30,'Б-Б',7)
    s.hd(412,484,46,72,72,w('outer_h','36±0,1','37±0,1'))
    s.hd(424,472,58,72,72,w('inner_h','24±0,1','25±0,1'))
    s.center((448,66),(448,145),anchors=[(448,120)])
    # B-B independently displays conversion on narrow dimension; width on top view.
    s.text(448,198,'В',7)
    # bottom view: flange holes and slot. Top profiles not projected as fictitious lines.
    s.center((420,266),(476,266),anchors=[(448,266)]);s.center((448,238),(448,294),anchors=[(448,266)])
    for x,y in [(394,238),(394,294),(502,266)]:
        s.center((x-9,y),(x+9,y),anchors=[(x,y)]);s.center((x,y-9),(x,y+9),anchors=[(x,y)])
    s.hd(380,394,193,214,238,w('left_x','7±0,05','8±0,05'))
    s.vd(365,214,238,380,394,w('left_y','12±0,05','13±0,05'))
    s.vd(352,238,294,394,394,w('left_pitch','28±0,05','29±0,05'))
    s.leader(T((-27+2.5/math.sqrt(2),-14-2.5/math.sqrt(2))),(407,308),(443,308),'')
    s.dtext(425,306.4,w('left_d','2 отв. ⌀5','2 отв. ⌀6'),dev=('+0,1',''))
    s.hd(502,516,328,266,318,w('right_x','7±0,05','8±0,05'))
    s.vd(532,266,318,502,516,w('right_y','26±0,05','27±0,05'))
    s.leader(T((27+3.5/math.sqrt(2),-3.5/math.sqrt(2))),(533,245),(563,245),w('right_d','⌀7±0,05','⌀8±0,05'))
    # slot centre at x23, y-18; underside coordinates reverse y.
    s.center((479,230),(509,230),anchors=[(494,230)]);s.center((494,222),(494,238),anchors=[(494,230)])
    s.hd(494,516,187,230,214,w('slot_x','11±0,05','12±0,05'))
    s.vd(546,214,230,516,494,w('slot_y','8±0,05','9±0,05'))
    s.hd(484,504,209,230,230,w('slot_l','10±0,05','11±0,05'))
    s.vd(526,225,235,504,504,w('slot_w','5±0,05','6±0,05'))
    s.leader(T((23-2.5-2.5/math.sqrt(2),18-2.5/math.sqrt(2))),(463,235),(438,235),w('slot_r','2×R2,5*','2×R3*'))
    s.rough(541,20,'6,3');s.text(567,16,'(',4);s.text(586,16,')',4);s.line((572,13),(575,18),.22);s.line((575,18),(581,7),.22)
    for y,tt in [(333,'* Размер для справок.'),
                 (339,'1. Центры профилей и фланца совпадают.'),
                 (345,'2. Переход по линейчатым поверхностям модели STEP.'),
                 (351,'3. Кромки притупить до 0,2 мм. Учебное задание.'),
                 (357,'    Не для производства. Герметичность не задана.')]:
        s.text(404,y,tt,3.0,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Переходник кожуха',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0144.step',ROOT/'SPURV-0144.pdf')
