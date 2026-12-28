"""One A2. Authentic HLR, transverse pin-hole cut, enlarged real groove, symbolic thread."""
from pathlib import Path
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
def F(p):return(50+4*p[1],130-4*p[0])
def T(p):return(487+4*p[0],130-4*p[1])
def A(p):return(475+2*p[0],277-2*p[1])
def D(p):return(175+10*(p[1]-33.5),276-10*(p[0]-10.25))
def ordinary_end(row):return len(row)>4 and all(abs(math.hypot(*p)-10.5)<1e-4 for p in row)
def outline(s,g,fn,suppress_end=False,mutation=None):
    for line in g['sharp']+g['silhouette']:
        if suppress_end and ordinary_end(line) and mutation!='show_end_chamfer':continue
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def outline_local(s,g,fn,center,radius):
    cx,cy=center
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):
            px,py=a[0]-cx,a[1]-cy;dx,dy=b[0]-a[0],b[1]-a[1];A=dx*dx+dy*dy
            if A<1e-20:continue
            B=2*(px*dx+py*dy);C=px*px+py*py-radius*radius;disc=B*B-4*A*C
            if disc<0:continue
            root=math.sqrt(max(0,disc));lo=max(0,(-B-root)/(2*A));hi=min(1,(-B+root)/(2*A))
            if hi-lo>1e-9:s.line(fn((a[0]+lo*dx,a[1]+lo*dy)),fn((a[0]+hi*dx,a[1]+hi*dy)),.6)
def cut(s,g,fn,wrong=False,removed=False):
    loops=closed_loops(g['section']);path=s.c.beginPath()
    for row in loops:
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    if wrong:
        row=[(-1.5,-5),(1.5,-5),(1.5,5),(-1.5,5),(-1.5,-5)]
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState()
    if removed:
        for row in loops:
            for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
    else:outline(s,g['full'],fn)
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0103','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume(1e-10):.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def cut_mark(s,x,y,t,direction):
    s.line((x,y-2.5),(x,y+2.5),.65);s.line((x-direction*9,y),(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*14,y-2,t,7)
def rough(s,x,y,text):
    s.line((x-2.5,y-4),(x,y),.22);s.line((x,y),(x+4.5,y-7.8),.22);s.line((x+4.5,y-7.8),(x+28,y-7.8),.22);s.text(x+16,y-3.1,'Ra '+text,3.5)
def frame(s,mutation=None):
    x,y=304,194;s.rect(x,y,x+29,y+7,.24);s.line((x+7,y),(x+7,y+7),.24);s.line((x+22,y),(x+22,y+7),.24)
    s.line((x+1.6,y+5.4),(x+5.5,y+1.6),.25);s.arrow(x+5.5,y+1.6,.707,-.707)
    s.text(x+14.5,y+5.4,'0,04',3.3);s.text(x+25.5,y+5.4,'В' if mutation!='wrong_datum' else 'Б',3.5)
    tip=F((-8,72));bend=(337,183);s.line((x+29,y+3.5),bend,.22);s.line(bend,tip,.22);v=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*v);s.arrow(*tip,v[0]/n,v[1]/n)
def render(step,pdf,mutation=None):
    solid=cq.importers.importStep(str(step)).val();f,t,a=views(solid);s=S(pdf);s.c.setTitle('СПУРВ.0103 - Винт регулировочный')
    s.rect(20,5,589,415,.6)
    outline(s,f,F);outline(s,t,T,suppress_end=True,mutation=mutation);cut(s,a,A,wrong=mutation=='wrong_hatch',removed=mutation=='removed_A')
    # Thread convention; graphic minor radius 46.4 mm on sheet, no inferred actual root.
    if mutation!='missing_thread':
        y0,y1=(83.6,176.4) if mutation!='wrong_thread_offset' else (85.6,174.4)
        for y in (y0,y1):s.line((54.4,y),(178,y),.22)
        s.arc(487,130,46.4,23,360 if mutation=='full_thread_arc' else 270,.22)
    # Main overall and open axial dimension chains.
    s.hd(50,386,23,88,102,'84±0,1')
    s.hd(50,178,38,88,82,'32±0,1')
    s.hd(190,246,53,70,70,'14±0,1')
    s.hd(246,314,53,70,90,'17±0,1' if mutation!='wrong_journal_length' else '18±0,1')
    s.vd(35,82,178,56,56,'M24×2-6g' if mutation!='wrong_thread' else 'M24×1,5-6g')
    # Two interior diameter lines anchored to actual cylindrical contours.
    s.vd(184,89,171,184,184,'⌀20,5±0,05' if mutation!='wrong_groove_dim' else '⌀21,5±0,05')
    s.vd(275,90,170,275,275,'⌀20h6',dev=('','(-0,013)' if mutation!='wrong_fit_limit' else '(-0,016)'))
    s.vd(405,98,162,382,382,'⌀16±0,05')
    s.center((44,130),(174,130));s.center((246,130),(265,130));s.center((282,130),(397,130),anchors=[(358,130)])
    # Both external end bevels, attached to real conical edges.
    s.leader(F((11.25,.75)),(65,65),(103,65),'1,5±0,1×45°')
    s.leader(F((7.5,83.5)),(391,77),(417,77),'1±0,1×45°')
    # Journal axis datum V (Russian В), dimension line continuation.
    s.line((275,90),(275,74),.22);x,y=275,77;s.poly([(x,y),(x+3,y-1.6),(x+3,y+1.6)],fill=1);s.line((x+3,y),(x+7,y),.22);s.rect(x+7,y-4,x+14,y+4,.24);s.text(x+10.5,y+1.8,'В',3.5)
    rough(s,287,90,'1,6');frame(s,mutation)
    # Through pin hole visible in front and cut by real transverse A-A.
    x,y=358,130;s.center((x,y-13),(x,y+13),anchors=[(x,y)])
    tip=(x-10/math.sqrt(2),y-10/math.sqrt(2));bend=(333,72);end=(311,72)
    s.line(tip,bend,.22);s.line(bend,end,.22);v=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*v);s.arrow(*tip,v[0]/n,v[1]/n)
    s.dtext(322,70.5,'⌀5',dev=('+0,1','') if mutation!='wrong_hole_tol' else ('+0,2',''))
    s.hd(358,386,215,140,158,'7±0,1' if mutation!='wrong_hole_offset' else '8±0,1')
    for yy in (88,174):cut_mark(s,358,yy,'А',1 if mutation=='wrong_cut_direction' else -1)
    s.text(467,237,'А-А',4 if mutation=='small_label' else 7);s.text(489,237,'(2:1)' if mutation!='wrong_cut_scale' else '(4:1)',3.5)
    s.center((439,277),(511,277),anchors=[(475,277)]);s.center((475,240),(475,314),anchors=[(475,277)])
    # Thread end view shows actual hex and conditional 3/4 minor arc.
    s.center((412,130),(562,130),anchors=[(487,130)]);s.center((487,56),(487,204),anchors=[(487,130)])
    s.hd(427,547,220,130+4*15/math.sqrt(3),130+4*15/math.sqrt(3),'S30±0,1')
    s.rough(540,20,'6,3');s.text(567,16,'(',4);s.text(586,16,')',4);s.line((572,13),(575,18),.22);s.line((575,18),(581,7),.22)
    # Detail from actual groove flank in front HLR; actual scale 10:1.
    s.circle(184,86,20,.22);s.line((197,86-math.sqrt(20**2-13**2)),(213,65),.22);s.line((213,65),(232,65),.22);s.text(223,63,'Б',7)
    s.text(175,220,'Б (10:1)',7);outline_local(s,f,D,(10.25,33.5),5)
    s.hd(160,190,233,269,269,'3±0,05' if mutation!='wrong_groove_width' else '4±0,05')
    # Root fillet actual mid-arc point: torus major 10.65, centre z32.4.
    q=D((10.65-.4/math.sqrt(2),32.4-.4/math.sqrt(2)))
    s.leader(q,(130,295),(95,295),'2 скр. R0,4±0,05' if mutation!='wrong_fillet_dim' else '2 скр. R0,6±0,05')
    # Nonstandard groove explicitly stated; h6 applies only to actual journal.
    for y,tt in [(318,'1. Резьба правая, однозаходная. Масса по условной модели без витков.'),
                 (325,'2. Проточка нестандартная; Ra 3,2 - проточка и отверстие.'),
                 (332,'3. Кромки отверстия притупить до 0,2 мм.'),
                 (339,'4. Сопряжение, состояние поставки, термообработка, класс'),
                 (346,'    прочности и рабочая нагрузка не подтверждены.'),
                 (353,'5. Учебное задание. Не для производства.')]:
        s.text(404,y,tt,3.1,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Винт регулировочный',material=R['material'],scale='4:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0103.step',ROOT/'SPURV-0103.pdf')
