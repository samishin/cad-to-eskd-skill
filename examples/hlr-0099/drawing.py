"""One A2, authentic HLR, five true removed sections + central axial full cut, slot detail."""
import math,hashlib
from functools import lru_cache
import cadquery as cq
from pathlib import Path
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
def F(p):return(150+2*p[0],95-2*p[1])
def T(p):return(150+2*p[0],215-2*p[1])
def A(p):return(430+2*p[0],90-2*p[1])
def ear_fn(i):
    c=[(365,157),(520,157),(365,202),(520,202)][i]
    return lambda p:(c[0]+p[0],c[1]-p[1])
def E(p):return(365+p[0],252-p[1])
def J(p):return(520+4*(p[0]-8),263-4*(p[1]-35.5))
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def outline_local(s,g,fn,center,radius):
    # Clip each actual sampled edge segment geometrically before PDF emission.
    # This avoids invisible full-view vectors outside the detail polygon and
    # their false intersections with the stamp when audited.
    cx,cy=center
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):
            px,py=a[0]-cx,a[1]-cy;dx,dy=b[0]-a[0],b[1]-a[1]
            A=dx*dx+dy*dy
            if A<1e-20:continue
            B=2*(px*dx+py*dy);C=px*px+py*py-radius*radius;disc=B*B-4*A*C
            if disc<0:continue
            root=math.sqrt(max(0,disc));lo=max(0,(-B-root)/(2*A));hi=min(1,(-B+root)/(2*A))
            if hi-lo>1e-9:s.line(fn((a[0]+lo*dx,a[1]+lo*dy)),fn((a[0]+hi*dx,a[1]+hi*dy)),.6)
def cut(s,g,fn,full=False,mutation=None):
    loops=closed_loops(g['section']);path=s.c.beginPath()
    for row in loops:
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    if mutation=='wrong_hatch':
        p=[fn(q) for q in [(-8,7),(8,7),(8,16),(-8,16)]]
        path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState()
    if full:outline(s,g['full'],fn)
    else:
        for row in loops:
            for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
def trace(s,x,y,t,direction=-1,dx=0,old_overlap=False):
    s.line((x-2.5,y),(x+2.5,y),.65);s.line((x,y-direction*9),(x,y),.22);s.arrow(x,y,0,direction);s.text(x+dx,y-direction*(13 if old_overlap else 19),t,5.85 if t=="Д" else 7)
def rough(s,x,y,text):
    # no mandatory material removal method inferred; standard general symbol
    s.line((x-2.5,y-4),(x,y),.22);s.line((x,y),(x+4.5,y-7.8),.22);s.line((x+4.5,y-7.8),(x+28,y-7.8),.22);s.text(x+16,y-3.1,'Ra '+text,3.5)
def rough_lead(s,tip,bend,ra):
    s.line(bend,tip,.22);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);rough(s,*bend,ra)
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0099','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7100 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def frame(s,mutation=None):
    x,y=490,28.5;s.rect(x,y,x+29,y+7,.24);s.line((x+7,y),(x+7,y+7),.24);s.line((x+22,y),(x+22,y+7),.24)
    s.line((x+1.5,y+5.4),(x+5.5,y+5.4),.25);s.line((x+3.5,y+1.6),(x+3.5,y+5.4),.25)
    s.text(x+14.5,y+5.4,'⌀0,03',3.2);s.text(x+25.5,y+5.4,'И' if mutation!='wrong_datum' else 'Ж',3.5);s.line((464,32),(490,32),.22)
@lru_cache(maxsize=2)
def _load_views(step,sha):
    solid=cq.importers.importStep(step).val()
    return solid,views(solid)
def render(step,pdf,mutation=None):
    step=Path(step).resolve()
    solid,records=_load_views(str(step),hashlib.sha256(step.read_bytes()).hexdigest());f,t,a,ears,k=records;s=S(pdf);s.c.setTitle('СПУРВ.0099 - Крышка подшипниковая')
    s.rect(20,5,589,415,.6)
    outline(s,f,F);outline(s,t,T);cut(s,a,A,True,mutation)
    # Main elevation and plan. Outer register height and flange datum plane.
    s.hd(90,210,38,51,51,'⌀60±0,1')
    s.vd(33,51,95,90,48,'22±0,1')
    s.vd(269,71,95,232,252,'12±0,1')
    s.center((150,45),(150,102),anchors=[(150,75)])
    rough_lead(s,F((-40,0)),(82,106),'1,6')
    # Main axial full cut shows the real underside recess, bore and fillet.
    s.text(430,18,'А-А',4 if mutation=='small_label' else 7)
    s.hd(396,464,32,48,48,'⌀34',dev=('+0,05','') if mutation!='wrong_bore_tol' else ('+0,1',''))
    s.hd(382,478,104,90,90,'⌀48',dev=('+0,08',''))
    s.hd(348,512,117,90,90,'⌀82±0,2')
    s.vd(558,80,90,478,512,'5±0,1' if mutation!='wrong_recess_depth' else '6±0,1')
    s.center((430,41),(430,94),anchors=[(430,72)])
    q=A((32-math.sqrt(2),14-math.sqrt(2)))
    s.leader(q,(521,58),(557,58),'R2±0,1' if mutation!='wrong_fillet_dim' else 'R3±0,1')
    s.leader(A((17.5,21.5)),(492,43),(537,43),'1±0,1×45°')
    rough_lead(s,A((-17,14)),(337,57),'1,6')
    # Actual lower receiving plane datum I (Russian И), not unknown developer.
    dx,dy=365,90;s.poly([(dx,dy+3),(dx-1.6,dy),(dx+1.6,dy)] if mutation!='old_datum_tip' else [(dx,dy),(dx-1.6,dy+3),(dx+1.6,dy+3)],fill=1);s.line((dx,dy+3),(dx,dy+9),.22);s.rect(dx-4,dy+9,dx+4,dy+16,.24);s.text(dx,dy+14.5,'И',3.5);frame(s,mutation)
    rough(s,548,17,'6,3');s.text(577.5,13,'(',4);s.text(587,13,')',4);s.line((579.5,10),(582,14),.22);s.line((582,14),(586,7),.22)
    # Coordinate plan (X,Y,O) with each cut marked and addressed ears.
    s.center((38,215),(263,215),anchors=[(150,215)]);s.center((150,108),(150,321),anchors=[(150,215)])
    s.text(259,208,'X',4);s.text(157,111,'Y',4);s.text(157,221,'O',3.5)
    for x in (34,266):trace(s,x,215,'А',old_overlap=mutation=='old_cut_label_overlap')
    for i,e in enumerate(R['ears']):
        x,y=e['center'];px,py=T((x,y));ty=py
        for xx in (34,266):trace(s,xx,ty,e['section'],1 if mutation=='wrong_section_direction' and i==1 else -1,old_overlap=mutation=='old_cut_label_overlap')
        s.center((px-11,py),(px+11,py),anchors=[(px,py)]);s.center((px,py-11),(px,py+11),anchors=[(px,py)])
        L=math.hypot(x,y);r=e['diameter']/2;tip=T((x+r*x/L,y+r*y/L))
        if mutation=='wrong_ear_leader' and i==2:tip=T((42+9,15))
        bend,end=[((275,163),(289,163)),((69,107),(53,107)),((31,278),(47,278)),((219,322),(239,322))][i]
        s.leader(tip,bend,end,e['id'],4.2)
    # Symmetric slot is locally oriented along X but eccentrically located;
    # all coordinates originate from the centre of central bore.
    for xx in (45,255):trace(s,xx,144,'Е',old_overlap=mutation=='old_cut_label_overlap')
    px,py=T((8,35.5));s.center((px-18,py),(px+18,py),anchors=[(px,py)]);s.center((px,py-9),(px,py+9),anchors=[(px,py)])
    s.circle(px,py,19,.22);s.line((178,144-math.sqrt(19**2-12**2)),(200,113),.22);s.line((200,113),(226,113),.22);s.text(213,111,'Ж',7)
    # Б-Б is a true full cut (§7.10); remaining three are removed sections, each passes through respective
    # blind bore centre. Table below records individual heights and depths.
    for i,(g,e) in enumerate(zip(ears,R['ears'])):
        fn=ear_fn(i);cx,cy=[(365,157),(520,157),(365,202),(520,202)][i]
        cut(s,g,fn,full=((i==0 and mutation!='b_section_only') or (mutation=='wrong_removed_section' and i==2)))
        s.text(cx-7,cy-28,e['section']+'-'+e['section'],5.85 if e['section']=='Д' else 7);s.text(cx+24,cy-28,'(1:1)',3.5)
        s.text(cx,cy+6,'Прилив '+e['id'],3.2)
        q=fn((e['center'][0],0));s.center((q[0],cy-e['height']-3),(q[0],cy+3),anchors=[(q[0],cy-e['height']+e['hole_depth']/2)])
    # Actual removed section through the slot axis, independent of ear 2 section.
    cut(s,k,E);s.text(354,224,'Е-Е',7);s.text(384,224,'(1:1)',3.5)
    # Four mm actual depth at 1:1: use external arrows and a shelf, not
    # overlapping arrows within a narrow interval.
    x=398;y0,y1=240,244
    s.line((380,y0),(x+2,y0),.22);s.line((380,y1),(x+2,y1),.22)
    s.line((x,y0-7),(x,y1+7),.22);s.arrow(x,y0,0,1);s.arrow(x,y1,0,-1)
    s.line((x,y0-7),(418,y0-7),.22);s.text(408,y0-8.6,'4±0,1' if mutation!='wrong_slot_depth' else '5±0,1',3.5)
    # Slot detail generated by clipping authentic HLR in native plan.
    s.text(520,222,'Ж (4:1)',7)
    outline_local(s,t,J,(8,35.5),9.5)
    s.hd(492,548,233,263,263,'14±0,1')
    s.vd(564,253,273,538,538,'5±0,1' if mutation!='wrong_slot_width' else '6±0,1')
    s.center((485,263),(555,263),anchors=[(520,263)])
    s.text(520,304,'Концы паза полукруглые',3.5)
    # Table of actual unequal ears with individual position, outer diameter,
    # height, blind bore diameter and depth. All heights from bottom datum.
    cols=[25,44,82,120,162,200,244,291];ys=[339,350,361,372,383,394]
    s.text(158,334,'Размеры приливов и глухих отверстий, мм',4.2)
    for x0 in cols:s.line((x0,ys[0]),(x0,ys[-1]),.5 if x0 in (cols[0],cols[-1]) else .22)
    for y0 in ys:s.line((cols[0],y0),(cols[-1],y0),.5 if y0 in (ys[0],ys[-1]) else .22)
    rows=[('Поз.','X','Y','⌀ прилива','H','⌀ отв.','t')]
    for e in R['ears']:
        x,y=e['center'];depth=str(e['hole_depth']).replace('.',',')
        if mutation=='wrong_ear_depth_table' and e['id']=='2':depth='8'
        rows.append((e['id'],f'{x:+d}±0,1',f'{y:+d}±0,1',f"{e['diameter']}±0,2",f"{e['height']}±0,1",f"{e['hole_diameter']}+0,1",depth+'±0,1'))
    for i,row in enumerate(rows):
        for j,v in enumerate(row):
            x=(cols[j]+cols[j+1])/2;y=ys[i]+8
            if i>0 and j==5:s.dtext(x,y,v.split('+')[0],dev=('+0,2' if mutation=='wrong_hole_upper' and i==4 else '+0,1',''))
            else:s.text(x,y,v,3.25)
    s.text(25,401,'H - высота от плоскости И; t - глубина от торца прилива.',3.1,False)
    s.text(25,408,'X, Y - координаты центра прилива и соосного отверстия от O.',3.1,False)
    # explicit coordinate address and finish. No casting/manufacturing decision.
    for y,tt in [(312,'Паз: X = +8±0,1 мм; Y = +35,5±0,1 мм; ось вдоль X.' if mutation!='wrong_slot_position' else 'Паз: X = +9±0,1 мм; Y = +35,5±0,1 мм; ось вдоль X.'),
                 (319,'1. Ra 1,6 - нижняя опорная плоскость и сквозное отверстие.'),
                 (326,'2. Ra 3,2 - расточка, глухие отверстия и поверхности паза.'),
                 (333,'3. Глухие отверстия с плоскими днищами; кромки притупить до 0,2 мм.'),
                 (340,'4. Материал авторский. Способ получения, припуски, уклоны,'),
                 (347,'    прочность и сопряжения не подтверждены.'),
                 (354,'5. Учебное задание. Не для производства.')]:
        s.text(405,y,tt,3.05,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Крышка подшипниковая',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0099.step',ROOT/'SPURV-0099.pdf')
