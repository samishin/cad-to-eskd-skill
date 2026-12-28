from geometry import *
from sheet_style import S,U,CAP
from form1_layout import form1
from centerlines import draw_center
from roughness_symbol import draw_parameter_symbol,SymbolStyle
END_C=[(103,85),(500,85)]
CUT_C=[(100,217),(280,217),(465,217),(100,291),(280,291)]
def end_xy(side,x,y):return (END_C[side][0]+(y if side==0 else -y),85+x)
def end_proj(side,p):return (END_C[side][0]+p[0],85-p[1])
def side_proj(p):return (270+p[0],85-p[1])
def cut_proj(index,p):return (CUT_C[index][0]+p[0],CUT_C[index][1]-p[1])
def projection(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def cut(s,g,fn,hatch=True):
    path=s.c.beginPath()
    for loop in closed_loops(g['section']):
        p=[fn(q) for q in loop];path.moveTo(*s.p(*p[0]))
        for z in p[1:]:path.lineTo(*s.p(*z))
        path.close()
    if hatch:
        s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
        for k in range(-400,1100,4):s.line((k,0),(k-420,420),.22)
        s.c.restoreState()
    projection(s,g['full'],fn)
def mark(s,row,mut):
    side=0 if row['side']=='z36' else 1;theta=math.radians(row['angle_deg'])
    x,y=math.cos(theta),math.sin(theta);nx,ny=math.sin(theta),-math.cos(theta)
    # Arrow points from observer toward removed half to cutting plane.
    arrow=(-ny,-nx) if side==0 else (ny,-nx)
    if mut=='wrong_cut_direction' and row['id']=='Q2':arrow=tuple(-v for v in arrow)
    for sign in (-1,1):
        a=end_xy(side,sign*x*59,sign*y*59);b=end_xy(side,sign*x*64,sign*y*64)
        s.line(a,b,.6)
        tip=end_xy(side,sign*x*61.5,sign*y*61.5)
        tail=(tip[0]-arrow[0]*6,tip[1]-arrow[1]*6)
        s.line(tail,tip,.22);s.arrow(*tip,*arrow)
        tx,ty=end_xy(side,sign*x*69,sign*y*69);s.text(tx,ty+2,row['section'],7)
def rough(s,tip,val,el):
    s.line(tip,el,.22);dx,dy=tip[0]-el[0],tip[1]-el[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m)
    draw_parameter_symbol(s,el,value=val,style=SymbolStyle(width=.3))
def render(step,pdf,mut=None):
    solid=cq.importers.importStep(str(step)).val();ends,side,cuts=views(solid);s=S(pdf)
    s.c.setTitle('СПУРВ.0232 Переходник измерительной оснастки')
    s.rect(20,5,589,415,.6)
    for j,g in enumerate(ends):
        projection(s,g,lambda p,j=j:end_proj(j,p))
        # Diameter crosses on both visible bore circles and center axes; open trace marks external.
        for k,row in enumerate(R['holes'],1):
            if (row['side']=='z36')!=(j==0):continue
            t=math.radians(row['angle_deg']);p=end_xy(j,row['r']*math.cos(t),row['r']*math.sin(t));rr=row['diameter']/2+2
            draw_center(s,(p[0]-rr,p[1]),(p[0]+rr,p[1]),anchors=[p])
            draw_center(s,(p[0],p[1]-rr),(p[0],p[1]+rr),anchors=[p])
            s.text(p[0]+10,p[1]+3,str(3 if k==1 and mut=='wrong_number' else k),3.5)
        c=END_C[j]
        draw_center(s,(c[0]-57,c[1]),(c[0]+57,c[1]),anchors=[c])
        draw_center(s,(c[0],c[1]-57),(c[0],c[1]+57),anchors=[c])
        # Coordinate direction indicated locally inside each view.
        s.text(c[0]+(32 if j==0 else -32),c[1]-2,'+Y',3.5)
        s.text(c[0]+4,c[1]+34,'+X',3.5)
    projection(s,side,side_proj)
    draw_center(s,(264,85),(312,85),anchors=[(288,85)])
    s.hd(270,306,20,30,30,'36')
    s.vd(247,29,141,271,271,'⌀112')
    # Explicit chamfers, two circular outer edges at end faces.
    s.leader((305.5,29.5),(323,24),(359,24),'2 фаски 1×45°')
    s.text(68,156,'Торец 1',3.5);s.text(527,156,'Торец 2',3.5)
    # Passage width in Y and X directions, address on left end. Extensions do not cross hole.
    s.hd(90,108,68,79,79,'19' if mut=='wrong_pass_width' else '18')
    s.vd(128,79,107,108,108,'28')
    # 4 equal planar corner chamfers (section at end): leader to positive-X/positive-Y corner.
    s.leader((107,81) if mut=='wrong_chamfer_leader' else (107,80),(180,28),(220,28),'4 фаски 2×45°')
    for row in R['holes']:
        if not (mut=='missing_cut_mark' and row['id']=='P3'):mark(s,row,mut)
    # 5 actual full cuts; hatch the true intersection only. All target holes are at positive local x.
    for i,(row,g) in enumerate(zip(R['holes'],cuts)):
        fn=lambda p,i=i:cut_proj(i,p)
        cut(s,g,fn,not(mut=='missing_hatch' and i==3))
        x,y=CUT_C[i];name=row['section'];s.text(x,y-48,('Г-Г' if i==4 and mut=='wrong_section_label' else name+'-'+name),7)
        # actual blind floor and aperture axial dimension h, explicit per-row depth in coordinate table.
        rr=row['r'];dep=row['depth'];side=row['side']
        z0,z1=(36-dep,36) if side=='z36' else (0,dep)
        xpos=x+63;xa=x+rr+row['diameter']/2
        # The table is authoritative for depth. Indicate the exact h dimension on section; reference symbol h instead of duplication of numeric data.
        p0,p1=y-z1,y-z0
        s.vd(xpos,p0,p1+(1 if mut=='wrong_depth_address' and i==2 else 0),xa,xa,'h')
        xc=x+rr
        draw_center(s,(xc,p0-3),(xc,p1+3))
        val=row['Ra']
        if mut=='swap_table_ra' and row['id'] in ('P2','Q2'):val='3,2' if row['id']=='P2' else '0,8'
        if not(mut=='missing_ra' and i==4):rough(s,(xc-row['diameter']/2,(p0+p1)/2),'Ra '+val,(xc+1,p0-5 if side=='z36' else p1+12))
    # Ra of noncircular through passage on its wall in section А, which crosses it along global X.
    rough(s,cut_proj(0,(-6,18)),'Ra 3,2' if mut!='wrong_pass_ra' else 'Ra 1,6',(101,230))
    # Table of independent hole addresses (no hidden depth assumption from geometry).
    x0=405; xs=[405,423,447,473,496,518,551,586]
    ys=[245,254,263,272,281,290,299]
    s.rect(xs[0],ys[0],xs[-1],ys[-1],.6)
    for x in xs[1:-1]:s.line((x,ys[0]),(x,ys[-1]),.22)
    for y in ys[1:-1]:s.line((xs[0],y),(xs[-1],y),.22)
    s.text(497,239,'Глухие отверстия',5)
    headers=['Отв.','Торец','R','α','⌀','h±0,2' if mut=='wrong_tolerance' else 'h±0,1','Разрез']
    for i,t in enumerate(headers):s.text((xs[i]+xs[i+1])/2,251.5,t,3.5)
    for j,row in enumerate(R['holes']):
        vals=[str(j+1),'1' if row['side']=='z36' else '2',str(row['r']),str(row['angle_deg'])+'°',str(row['diameter']),str(row['depth']),row['section']+'-'+row['section']]
        if mut=='swap_table_depth' and row['id'] in ('P1','P3'):vals[5]='14' if row['id']=='P1' else '10'
        if mut=='wrong_angle' and row['id']=='Q1':vals[3]='46°'
        if mut=='wrong_side_table' and row['id']=='Q1':vals[1]='1'
        if mut=='wrong_section_ref' and row['id']=='P1':vals[6]='В-В'
        for i,t in enumerate(vals):s.text((xs[i]+xs[i+1])/2,260.5+9*j,t,3.5)
    notes=['1. R и α — полярные координаты центров;', '    α от +X к +Y в общей системе обоих торцов.', '2. Центр прохода: X = +8 мм, Y = -4 мм.','3. h — от торца до плоского дна.', '    Ra 3,2 — дно отверстий и все стенки прохода.','4. Неуказанные предельные отклонения','    линейных размеров ±0,2 мм, углов ±1°.','5. Материал и технология не заданы. Не для производства.']
    if mut=='wrong_coordinate_note':notes[2]='2. Центр прохода: X = +4 мм, Y = -8 мм.'
    for j,t in enumerate(notes):s.text(407,306+7*j,t,3.5,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,page_format='А2',designation=R['designation'],name=R['name'],scale='1:1',material='',revision='01')
    s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0232.step',ROOT/'SPURV-0232.pdf')
