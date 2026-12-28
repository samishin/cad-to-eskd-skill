"""A2, actual HLR and two longitudinal cuts; square hole and open slot."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops,hlr
from sheet_style import S,U,CAP
from form1_layout import form1
from roughness_symbol import draw_parameter_symbol
def F(p):return (220+2*p[0],95-2*p[1])
def E(p):return (115+2*p[0],95-2*p[1])
def L(p):return (470+2*p[0],95-2*p[1])
def A(p):return (306+2*p[0],225-2*p[1])
def projection(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def cut(s,g,fn,hatch=True):
    path=s.c.beginPath()
    for loop in closed_loops(g['section']):
        p=[fn(q) for q in loop];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    if hatch:
        s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
        for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
        s.c.restoreState()
    projection(s,g['full'],fn)
def mark(s,q,u,n,t):
    s.line((q[0]-2.5*u[0],q[1]-2.5*u[1]),(q[0]+2.5*u[0],q[1]+2.5*u[1]),.65)
    s.line((q[0]-9*n[0],q[1]-9*n[1]),q,.22);s.arrow(*q,*n)
    s.text(q[0]-14*n[0],q[1]-14*n[1]-1+(5 if n[1]<0 else 0),t,7)
def rough(s,tip,el,v,mutation=None):
    s.line(tip,el,.22);dx,dy=tip[0]-el[0],tip[1]-el[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m)
    if mutation in ('bad_local_scale','bad_local_stroke'):draw_parameter_symbol(s,el,value='Ra '+v,scale=1.5 if mutation=='bad_local_scale' else 1.,stroke_override=.33 if mutation=='bad_local_stroke' else None)
    else:s.rough(*el,v)
def removed(s,g,fn,hatch=True):
    path=s.c.beginPath()
    for loop in closed_loops(g['section']):
        p=[fn(q) for q in loop];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    if hatch:
        s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
        for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
        s.c.restoreState()
    for line in g['section']:
        for a,b in zip(line,line[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def symbol_threads(s,mutation=None):
    # External threads: paper gaps 1/1.2 mm, true nominal-cylinder boundaries,
    # intersections with actual conical chamfers at x=.5 /69.6.
    for sign in (-1,1):
        for rr,x0,x1,bound,major,side in ((7.5,.5,18,18,8,'left'),(11.4,46,69.6,46,12,'right')):
            if mutation=='wrong_gap' and side=='left':rr=7.8
            if mutation=='wrong_extent' and side=='right':x1=68.5
            if mutation!='missing_thread_line' or side!='right' or sign!=1:s.line(F((x0,sign*rr)),F((x1,sign*rr)),.22)
            if mutation!='missing_boundary' or side!='left':s.line(F((bound,sign*rr)),F((bound,sign*major)),.6)
    for fn,r,side in ((E,11.4,'right'),(L,7.5,'left')):
        if mutation=='missing_arc' and side=='left':continue
        if mutation=='wrong_arc_gap' and side=='right':r=11.8
        s.arc(*fn((0,0)),2*r,30,360 if mutation=='wrong_arc_extent' and side=='left' else 270,.22)
def chamfer_dimension(s,side,mutation=None):
    # ГОСТ 2.307-2011, п.5.44, рис.56: each depicted 1 mm leg
    # spans 2 mm on A2 at 2:1, so a short linear dimension with two
    # outward-positioned arrowheads, not a chamfer-face leader.
    a,b,ya,yb,x0,x1,tx = (
        (220,222,109,111,200,227,208) if side=='left'
        else (358,360,119,117,353,380,372))
    y=131
    err=mutation if mutation and mutation.startswith(side+'_chamfer_') else ''
    if err.endswith('_legacy'):
        if side=='left':s.leader(F((.5,7.5)),(190,48),(155,48),'1×45°',3.5)
        else:s.leader(F((69.5,11.5)),(385,48),(420,48),'1×45°',3.5)
        return
    if err.endswith('_wrong_witness'):ya+=2
    if err.endswith('_wrong_span'):b+=1
    s.line((a,ya),(a,y+2),.22)
    if not err.endswith('_missing_witness'):s.line((b,yb),(b,y+2),.22)
    s.line((x0,y),(x1,y),.6 if err.endswith('_wrong_stroke') else .22)
    s.arrow(a,y,-1 if err.endswith('_wrong_arrow') else 1,0)
    if not err.endswith('_missing_arrow'):s.arrow(b,y,-1,0)
    label='2×45°' if mutation=='wrong_'+side+'_chamfer' else '1×45°'
    if not err.endswith('_missing_label'):
        s.text(a+1 if err.endswith('_wrong_text_position') else tx,y-1.6,label,2.5 if err.endswith('_wrong_font') else 3.5)
def render(step,pdf,mutation=None):
    solid=cq.importers.importStep(str(step)).val();f,e,l,a=views(solid);s=S(pdf)
    if mutation=='raw_end_chamfer':l=hlr(solid,(-1,0,0),(0,-1,0))
    s.c.setTitle('СПУРВ.0189 - Шпилька переходная')
    s.rect(20,5,589,415,.6);projection(s,f,F);projection(s,e,E);projection(s,l,L)
    removed(s,a,A,hatch=mutation!='no_hatch')
    symbol_threads(s,mutation)
    s.text(306,180,'А-А',3.5 if mutation=='small_label' else 7)
    s.hd(220,360,16,79,71,'70*' if mutation!='wrong_overall' else '71*')
    s.hd(220,256,40,81,79,'18' if mutation!='wrong_left_length' else '17')
    s.hd(312,360,40,71,73,'24' if mutation!='wrong_right_length' else '23')
    # Thread pitch/hand/class are separately authored, never inferred from solid.
    for x,top,bot,txt in ((236,79,111,'M16×1,5-6g-LH'),(340,71,119,'M24×2-6g')):
        if mutation=='wrong_hand' and x==236:txt='M16×1,5-6g'
        if mutation=='wrong_left_pitch' and x==236:txt='M16×2-6g-LH'
        if mutation=='wrong_right_pitch' and x==340:txt='M24×3-6g'
        if mutation=='wrong_left_field' and x==236:txt='M16×1,5-5g-LH'
        if mutation=='wrong_right_field' and x==340:txt='M24×2-6h'
        if mutation=='swap_designations':txt='M24×2-6g' if x==236 else 'M16×1,5-6g-LH'
        s.line((x,top),(x,bot),.22);s.arrow(x,top,0,-1);s.arrow(x,bot,0,1);s.dtext(x-2,95,txt,True)
    # Centre line interrupted only at the two diameter labels.
    for x0,x1 in ((210,228),(240,332),(344,370)):s.center((x0,95),(x1,95))
    for fn in (E,L,A):
        x,y=fn((0,0));s.center((x-37,y),(x+37,y),anchors=[(x,y)])
        if mutation!='missing_end_axis' or fn!=L:s.center((x,y-34),(x,y+34),anchors=[(x,y)])
    # True removed section at X=32; view from +X toward -X.
    if mutation!='missing_cut':
        for y in (58,132):mark(s,(284,y),(0,1),(1,0) if mutation=='wrong_cut_direction' else (-1,0),'А')
    s.vd(348,198,252,322,322,'27±0,1' if mutation!='wrong_hex' else '28±0,1')
    chamfer_dimension(s,'left',mutation);chamfer_dimension(s,'right',mutation)
    rough(s,F((20,-6.5)),(249,152),'3,2' if mutation!='wrong_ra' else '1,6',mutation)
    rough(s,F((44,-10)),(310,152),'3,2')
    # Shaft dimensions are author geometry, not derived thread tolerance limits.
    cols=[32,96,142,188,234,290];yy=300
    rows=[('Участок','X1, мм','X2, мм','⌀, мм','Примеч.'),('Т1','0','18','16','Условно'),('Проточка1','18','22','13','—'),('Шестигр.','22','42','—','S=27'),('Проточка2','42','46','20','—'),('Т2','46','70','24','Условно')]
    if mutation=='wrong_groove1':rows[2]=('Проточка1','18','22','14','—')
    if mutation=='wrong_groove2':rows[4]=('Проточка2','42','46','21','—')
    if mutation=='wrong_hex_length':rows[3]=('Шестигр.','22','43','—','S=27')
    if mutation=='wrong_left_station':rows[1]=('Т1','0','17','16','Условно')
    if mutation=='wrong_right_station':rows[5]=('Т2','47','70','24','Условно')
    def table(cols,y,rows):
        for x in cols:s.line((x,y),(x,y+10*len(rows)),.55 if x in (cols[0],cols[-1]) else .24)
        for j in range(len(rows)+1):s.line((cols[0],y+10*j),(cols[-1],y+10*j),.55 if j in (0,len(rows)) else .24)
        for j,row in enumerate(rows):
            for i,w in enumerate(row):s.text((cols[i]+cols[i+1])/2,y+7+10*j,w,3.3)
    s.text(161,294,'Координаты участков, номинально',4.2);table(cols,yy,rows)
    s.text(32,372,'Т1: цилиндр X=1...18 мм.',3.5,False)
    s.text(32,382,'Т2: цилиндр X=46...69 мм.',3.5,False)
    s.text(32,392,'Длины резьбы 18 и 24 мм с фасками.',3.5,False)
    s.text(32,402,'X от левого торца.',3.5,False)
    notes=['1. * Размер для справок.',
           '2. Т1 левая, Т2 правая; 6g авторски.',
           '   STEP: винтовых поверхностей нет.',
           '   Фактическая резьба не проверена.',
           '3. Ra 3,2 на дне обеих проточек;',
           '   остальные поверхности не нормированы.',
           '4. Учебные отклонения ±0,1 мм, ±0,5°',
           '   для остальных размеров.',
           '5. Учебная геометрия. Не для производства.']
    if mutation=='wrong_tt':notes[6]='4. Учебные отклонения ±0,2 мм, ±0,5°'
    for i,txt in enumerate(notes):s.text(405,290+8*i,txt,3.3,False)
    if mutation=='unapproved_general_ra':s.rough(530,23,'6,3')
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А2',revision='01',mass_display='')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0189.step',ROOT/'SPURV-0189.pdf')
