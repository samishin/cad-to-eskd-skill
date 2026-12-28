"""One-sheet A1: two views, two true removed transverse sections, actual enlarged detail."""
from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
from centerlines import draw_center
def lines(s,rr,fn):
    for row in rr:
        for a,b in zip(row,row[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
def outline(s,g,fn):lines(s,g['sharp']+g['silhouette'],fn)
def section(s,g,fn,full=False,hatch=True):
    if hatch:
        path=s.c.beginPath()
        for row in closed_loops(g['section']):
            pp=[fn(p) for p in row];path.moveTo(*s.p(*pp[0]))
            for q in pp[1:]:path.lineTo(*s.p(*q))
            path.close()
        s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
        for k in range(0,1450,4):s.line((k,0),(k-594,594),s.thin)
        s.c.restoreState()
    if full:outline(s,g['full'],fn)
    else:lines(s,g['section'],fn)
def secmark(s,t,d,lab,txt):
    n=(-d[1],d[0]);s.line(add(t,n,-4),add(t,n,4),.8);s.line(add(t,d,-13),t,s.thin)
    b=add(t,d,-5.5);s.poly([t,add(b,n,.85),add(b,n,-.85)],fill=1);s.text(*txt,lab,7)
def title(s,x,y,t):
    from reportlab.pdfbase import pdfmetrics
    suff='(2:1)';a=pdfmetrics.stringWidth(t,'Drawing',7*U/CAP)/U;b=pdfmetrics.stringWidth(suff,'Drawing',3.5*U/CAP)/U;l=x-(a+b+2)/2
    s.text(l,y,t,7,False);s.text(l+a+2,y,suff,3.5,False)
F=lambda q:(150+2*q[0],218-2*q[1])
T=lambda q:(150+2*q[0],326-2*q[1])
A=lambda q:(380+4*q[0],320-4*q[1])
B=lambda q:(650+4*q[0],320-4*q[1])
DETAIL=lambda q:(435+5*(q[0]-21),145-5*(q[1]-27))
def clipline(a,b,box=(15,23,27,31)):
    # Exact Liang-Barsky clipping of projected CAD segments to local detail window.
    x0,y0,x1,y1=box;dx,dy=sub(b,a);lo,hi=0.,1.
    for p,q in ((-dx,a[0]-x0),(dx,x1-a[0]),(-dy,a[1]-y0),(dy,y1-a[1])):
        if abs(p)<1e-14:
            if q<0:return None
        else:
            t=q/p
            if p<0:lo=max(lo,t)
            else:hi=min(hi,t)
            if lo>hi:return None
    if hi-lo<1e-10:return None
    return add(a,(dx,dy),lo),add(a,(dx,dy),hi)
def odim(s,a,b,e1,e2,label):
    # Explicit oriented linear size between actual projected extension points.
    d=sub(b,a);m=math.hypot(*d);u=(d[0]/m,d[1]/m);s.line(a,b,s.thin);s.arrow(*a,-u[0],-u[1]);s.arrow(*b,*u);s.line(e1,a,s.thin);s.line(e2,b,s.thin)
    t=math.atan2(u[1],u[0]);
    if t>math.pi/2:t-=math.pi
    if t<-math.pi/2:t+=math.pi
    n=(-math.sin(t),math.cos(t));p=add(((a[0]+b[0])/2,(a[1]+b[1])/2),n,-1.6)
    s.c.saveState();s.c.translate(*s.p(*p));s.c.rotate(-math.degrees(t));s.c.setFont('Drawing',3.5*U/CAP);s.c.drawCentredString(0,0,label);s.c.restoreState()
def actual_detail(s,g,fn):
    for row in g['sharp']+g['silhouette']:
        for a,b in zip(row,row[1:]):
            c=clipline(a,b)
            if c:s.line(fn(c[0]),fn(c[1]),.6)
def render(step,pdf,m=None):
    s=S(pdf);s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.60)
    if m=='thin_old':s.thin=.22
    shape=cq.importers.importStep(str(step)).val();f,t,sections=views(shape);outline(s,f,F);outline(s,t,T)
    for i,cut in enumerate(sections):
        fn=(lambda q:(380+3*q[0],320-3*q[1])) if m=='wrong_section_scale_geometry' and i==0 else (A,B)[i]
        section(s,sections[1-i] if m=='swap_sections' else cut,fn,False,m!='missing_hatch')
    draw_center(s,(150,61),(150,223),anchors=[],width=.3,break_boxes=() if m=='old_waist_axis' else [(145.7,134.5,154.3,140.5)])
    for cx,cy,r in ((150,326,48),(380,320,96),(650,320,96)):
        draw_center(s,(cx-r-5,cy),(cx+r+5,cy),anchors=[(cx,cy)],width=.3);draw_center(s,(cx,cy-r-5),(cx,cy+r+5),anchors=[(cx,cy)],width=.3)
    for z,lab in ((15,'А'),(52,'Б')):
        y=218-2*z
        for x in (88,212):
            dy=24 if z==52 and x==212 and m!='old_B_label' else 16
            secmark(s,(x,y),(0,-1) if m=='reverse_section' and z==52 else (0,1),lab,(x,y-dy))
    s.text(380,208,'А-А (4:1)',7);s.text(650,208,'Б-Б (4:1)' if m!='wrong_caption' else 'В-В (4:1)',7)
    s.vd(45,66,218,102,102,'76' if m!='wrong_length' else '77')
    s.hd(102,198,236,218,218,'⌀48' if m!='wrong_outer' else '⌀49')
    s.hd(104,196,140,140,140,'⌀46' if m!='wrong_waist' else '⌀45')
    for a,b,val in ((202,218,'8'),(164,202,'19'),(132,164,'16'),(96,132,'18')):
        if m=='swap_band_labels' and val in ('19','18'):val='18' if val=='19' else '19'
        s.vd(238,a,b,198,198,'20' if m=='wrong_band_boundary' and val=='19' else val)
    s.hd(144,156,50,66,66,'6' if m!='wrong_slot_width' else '7');s.vd(263,66,78,198,150,'6' if m!='wrong_slot_depth' else '7')
    # True lower round groove, radius arrow directed along a radius off the main axes.
    tip=(B if m=='round_radius_wrong_address' else A)((math.sqrt(2),-24+math.sqrt(2)));el=add(tip,(-math.sqrt(.5),math.sqrt(.5)),24);end=(el[0]-40,el[1]);s.leader(tip,el,end,'R2 (12 мест)' if m!='wrong_round_radius' else 'R3 (12 мест)')
    # True width and floor location of one addressable upper rectangular groove, oriented by phase 15°.
    phi=math.radians(15);r=(math.sin(phi),-math.cos(phi));q=(math.cos(phi),math.sin(phi));a=add((0,0),r,21.5);l=add(a,q,-1.5);h=add(a,q,1.5)
    L=add(l,r,6);H=add(h,r,6);odim(s,B(L),B(H),B(l),B(h),'3' if m!='wrong_flat_width' else '4')
    a0=add((0,0),q,27);a1=add(a,q,27);fn=A if m=='upper_floor_wrong_address' else B;odim(s,fn(a0),fn(a1),fn((0,0)),fn(a),'21,5' if m!='wrong_floor' else '22')
    # Source identification at real lower band boundary and enlargement from the same HLR data.
    s.c.setLineWidth(.3*U);s.c.circle(*s.p(192,164),15*U,stroke=1,fill=0)
    s.line((202.6066,153.3934),(215,143),.3);s.line((215,143),(230,143),.3);s.text(222.5,141.5,'В',5)
    if m!='missing_detail':
        fn=(lambda q:(435+4*(q[0]-21),145-4*(q[1]-27))) if m=='wrong_detail_scale_geometry' else DETAIL
        actual_detail(s,t if m=='wrong_detail' else f,fn)
    s.text(435,112,'В (4:1)' if m=='wrong_detail_scale_label' else 'Г (5:1)' if m=='wrong_detail_label' else 'В (5:1)',7)
    # Explicit address by named band and phase; no claim of normative knurling or machining process.
    notes=['1. Нижний пояс: 12 круглых углублений;', '   центры на радиусе 24, шаг 30°, фаза 0°.', '2. Верхний пояс: 8 углублений с плоским', '   дном, шаг 45°, фаза 15° от оси X.', '   Гладкий пояс ⌀46 без рельефа.', '3. Фазы на виде сверху, от направления X;', '   ось X вдоль торцевого паза.', '4. Материал, допуски, шероховатость,', '   способ обработки и рабочие свойства', '   не заданы. Накатка не назначена.', '5. Учебная геометрия; не для производства.']
    if m=='wrong_band_role':notes[0]='1. Верхний пояс: 12 круглых углублений;'
    for j,v in enumerate(notes):s.text(652,444+8*j,v,3.5,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True,name_size=3.6)
    s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0337.step',ROOT/'SPURV-0337.pdf')
