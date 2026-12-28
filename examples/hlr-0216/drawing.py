"""One A2 sheet, half-view/actual half-section and genuine limited bottom view."""
import math
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U
from form1_layout import form1
from roughness_symbol import draw_symbol,general_finish
def F(p):return (160+2*p[0],168-2*p[1])
def T(p):return (160+2*p[0],310-2*p[1])
def D(p):return (360+2*p[0],156-2*p[1])
def segments(g,minx=-1e9,maxx=1e9):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):
            low,high=0.,1.;dx=b[0]-a[0];dy=b[1]-a[1]
            if abs(dx)<1e-10:
                if not minx-1e-6<=a[0]<=maxx+1e-6:continue
            else:
                q,r=sorted(((minx-a[0])/dx,(maxx-a[0])/dx));low=max(low,q);high=min(high,r)
            if high-low<=1e-8:continue
            yield ((a[0]+low*dx,a[1]+low*dy),(a[0]+high*dx,a[1]+high*dy))
def outline(s,g,fn,minx=-1e9,maxx=1e9,omit=None):
    for a,b in segments(g,minx,maxx):
        if omit and omit(a,b):continue
        s.line(fn(a),fn(b),.6)
def hatching(s,g,*,wrong=False,omit_text_gap=False):
    path=s.c.beginPath()
    for row in closed_loops(g['section']):
        p=[F(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    # Restrict to actual right material half only; left exterior must not be hatched.
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    if not wrong:s.c.clipPath(s.path([(160,60),(260,60),(260,174),(160,174)]),stroke=0,fill=0)
    if not omit_text_gap:
        mask=s.c.beginPath();mask.rect(*s.p(0,420),594*U,420*U);mask.rect(*s.p(197.4,168.5),6.5*U,13.3*U);s.c.clipPath(mask,stroke=0,fill=0,fillMode=0)
    for k in range(0,720,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState()
def half_dia(s,x,y,t,mut=None):
    # ГОСТ 2.307-2011: dimension line is broken beyond the axis.
    s.line((153,y),(x,y),.22);s.arrow(x,y,1,0);s.dtext((160+x)/2,y-1.6,t)
def shortvd(s,x,a,b,xa,xb,t):
    for y,q in ((a,xa),(b,xb)):s.line((q,y),(x+(-2 if x<q else 2),y),.22)
    s.line((x,a-5),(x,b+5),.22);s.arrow(x,a,0,1);s.arrow(x,b,0,-1);s.dtext(x-1.8,(a+b)/2,t,True)
def rough(s,tip,bend,value):
    s.line(bend,tip,.22);d=(tip[0]-bend[0],tip[1]-bend[1]);n=math.hypot(*d);s.arrow(*tip,d[0]/n,d[1]/n);draw_symbol(s,bend,value='Ra '+value)
def wave(s,x,y0,y1):
    # Continuous thin line, coincides with clipping plane only at its endpoints
    # and near the two real arc intersections, so no contour gap is created.
    pts=[]
    for i in range(81):
        y=y0+(y1-y0)*i/80
        t=max(0,min(1,(min(y-y0,y1-y)-4)/5))
        pts.append((x+.85*t*math.sin(2*math.pi*(y-y0)/9),y))
    for a,b in zip(pts,pts[1:]):s.line(a,b,.22)
def render(step,pdf,mutation=None):
    s=S(pdf);s.w,s.h=594,420;s.c.setTitle(R['designation']+' - '+R['name']);s.rect(20,5,589,415,.6)
    body=cq.importers.importStep(str(step)).val();f,g,t,b=views(body)
    outline(s,f,F,maxx=0)
    if mutation!='no_hatch':hatching(s,g,wrong=mutation=='wrong_left_hatch',omit_text_gap=mutation=='hatch_over_depth_text')
    outline(s,g['full'] if mutation!='wrong_right_view' else f,F,minx=0)
    if mutation=='solid_divider':s.line((160,60),(160,174),.6)
    elif mutation=='wave_divider':wave(s,160,60,174)
    else:s.center((160,60),(160,176),anchors=[(160,168),(160,68)])
    outline(s,t,T)
    s.center((64,310),(256,310),anchors=[(160,310)]);s.center((160,214),(160,406),anchors=[(160,310)])
    # Main overall and flank diameters, with selected offsets outside outlines.
    s.hd(112,208,37,72,72,'⌀48±0,2')
    s.vd(43,68,168,116,72,'50±0,2' if mutation!='wrong_height' else '51±0,2')
    s.vd(58,144,168,72,72,'12±0,2')
    s.hd(70,250,205,166,166,'⌀90±0,2')
    s.center((228,154),(228,194),anchors=[(228,168)])
    s.hd(160,228,188,176,168,'34±0,1' if mutation!='wrong_pocket_center' else '35±0,1')
    # Right-hand dimensions refer to actual visible inner wall addresses.
    half_dia(s,188,85,'⌀28±0,1' if mutation!='wrong_upper_d' else '⌀29±0,1')
    half_dia(s,180,123,'⌀20±0,05' if mutation!='wrong_bore' else '⌀21±0,05')
    half_dia(s,192,164,'⌀32±0,1' if mutation!='wrong_lower_d' else '⌀33±0,1')
    s.vd(233,68,88,204,188,'10±0,1' if mutation!='wrong_upper_depth' else '11±0,1')
    shortvd(s,204,156,168,192,192,'6±0,1' if mutation!='wrong_lower_depth' else '7±0,1')
    shortvd(s,273,158,168,242,242,'5±0,1' if mutation!='wrong_pocket_depth' else '6±0,1')
    # ГОСТ 2.307-2011 5.44 Fig.56: short horizontal linear dimensions
    # (true shown radial legs), external arrows, numerals displaced to free space.
    def chamfer(a,b,ya,yb,yy,start,end,tx,label,shared=False):
        if not shared:s.line((a,ya),(a,yy-2),.22)
        s.line((b,yb),(b,yy-2),.22);s.line((start,yy),(end,yy),.22)
        s.arrow(a,yy,1,0);s.arrow(b,yy,-1,0);s.dtext(tx,yy-1.6,label)
    if mutation=='legacy_chamfer_leader':s.leader((114,70),(89,55),(55,55),'2×45°')
    else:chamfer(112,116,72,68,49,85,121,96,'2×45°' if mutation!='wrong_chamfer' else '3×45°',True)
    chamfer(188,190,70,68,53,162,195,174,'1×45°')
    chamfer(248,250,144,146,126,243,309,280,'2 фаски 1×45°')
    # Ra addresses: cylindrical surfaces and actual pocket floor; general for all others.
    rough(s,(188,80),(257,47),'3,2')
    rough(s,(180,112),(247,99),'1,6' if mutation!='wrong_bore_ra' else '3,2')
    rough(s,(232,158),(292,143),'3,2')
    # Bottom local view of the right pocket. Full CAD HLR projected from below;
    # left square boundary is a thin break, not a fictional physical contour.
    s.line((244,194),(244,175),.6);s.arrow(244,175,0,-1 if mutation!='reverse_local_arrow' else 1);s.text(255,195,'А' if mutation!='wrong_local_letter' else 'Б',7)
    s.text(428,54,'А',7)
    if mutation!='missing_local':outline(s,b,D,minx=22)
    if mutation!='missing_break':wave(s,404,156-2*math.sqrt(45**2-22**2),156+2*math.sqrt(45**2-22**2))
    s.center((406,156),(458,156),anchors=[(428,156)])
    s.center((428,126),(428,141));s.center((428,152),(428,190),anchors=[(428,156)])
    s.line((414,150),(442,150),.22);s.arrow(414,150,-1,0);s.arrow(442,150,1,0);s.dtext(428,148.4,'14±0,1' if mutation!='wrong_pocket_length' else '15±0,1')
    s.vd(476,138,174,436,436,'18±0,1')
    tip=D((38+3/math.sqrt(2),6+3/math.sqrt(2)))
    s.leader(tip,(457,106),(495,106),'4 R3±0,1' if mutation!='wrong_radius' else '4 R4±0,1')
    # Local view identifies shape and count; shared depth and floor Ra in main.
    s.text(428,239,'2 одинаковых кармана',3.5)
    # Technical requirements in column over title block, no fabricated signatures.
    notes=['1. Карманы расположены симметрично','    относительно оси, 2 шт.',
           '    Глубина от нижнего торца.',
           '2. Отклонения фасок: ±0,1 мм; ±1°.',
           '3. Ra 3,2 — цилиндрическая стенка','    нижней расточки.' if mutation!='wrong_lower_ra' else '    верхней расточки.',
           '4. Остальные поверхности — по общему Ra.',
           '5. Учебный лист. Не для производства.']
    for i,line in enumerate(notes):s.text(405 if mutation!='wrong_tt' else 295,290+i*8,line,3.5,False)
    if mutation!='missing_general':general_finish(s,tip=(513,30),bracket_tip=(570,26),value='Ra 6,3',brackets=(553,583,27))
    form1(s,designation=R['designation'],name=R['name'],material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display='')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0216.step',ROOT/'SPURV-0216.pdf')
