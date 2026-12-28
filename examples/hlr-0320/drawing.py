"""One-sheet A1 educational panel, real HLR and two actual full cuts."""
from geometry import *
from sheet_style import S,U,CAP
from paper_form1_layout import form1
from section_geometry import closed_loops
F=lambda q:(50+2*q[0],115-2*q[1])
P=lambda q:(50+2*q[0],340-2*q[1])
A=lambda q:(420+2*q[0],145-2*q[1])
B=lambda q:(420+2*q[0],310-2*q[1])
def lines(s,rr,fn):
    for row in rr:
        for a,b in zip(row,row[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.60)
def outline(s,g,fn):lines(s,g['sharp']+g['silhouette'],fn)
def section(s,g,fn,full=True,hatch=True):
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
def large_arrow(s,t,d):
    dx,dy=d;a=add(t,d,-5.5);n=(-dy,dx)
    s.poly([t,add(a,n,.85),add(a,n,-.85)],fill=1)
def secmark(s,t,d,lab,textpos):
    n=(-d[1],d[0]);s.line(add(t,n,-4),add(t,n,4),.8);s.line(add(t,d,-13),t,s.thin);large_arrow(s,t,d);s.text(*textpos,lab,7)
def title(s,x,y,t,suff=None):
    if suff is None:s.text(x,y,t,7);return
    from reportlab.pdfbase import pdfmetrics
    a=pdfmetrics.stringWidth(t,'Drawing',7*U/CAP)/U;b=pdfmetrics.stringWidth(suff,'Drawing',3.5*U/CAP)/U
    l=x-(a+b+2)/2;s.text(l,y,t,7,False);s.text(l+a+2,y,suff,3.5,False)
def fmt(x,n=2):return f'{x:.{n}f}'.rstrip('0').rstrip('.').replace('.',',')
def render(step,pdf,m=None):
    s=S(pdf);s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.60)
    if m=='thin_old':s.thin=.22
    solid=cq.importers.importStep(str(step)).val();f,p,a,b=views(solid)
    outline(s,f,F);outline(s,p,P)
    # Negative variants deliberately keep an invalid actual 3x projection.
    ap,bp=(lambda q:(420+3*q[0],145-3*q[1]),lambda q:(420+3*q[0],310-3*q[1])) if m in ('old_scale_3x','label_only_2x') else (A,B)
    section(s,a,ap,True,m!='missing_hatch');section(s,b,bp,m!='removed_B',m!='missing_hatch')
    # True plan positions. A cut across y40 from -Y; B across x64 from +X.
    d=(0,1) if m=='reverse_A' else (0,-1)
    secmark(s,(40,260),d,'А',(40,283));secmark(s,(320,260),d,'А',(320,283) if m=='old_mark_collision' else (328,271))
    secmark(s,(178,170),(-1,0),'Б',(203,173));secmark(s,(178,349),(-1,0),'Б',(203,352))
    suff='(3:1)' if m=='old_scale_3x' else '(2:1)' if m=='label_only_2x' else None
    title(s,550,70,'А-А',suff);title(s,500,242,'Б-Б' if m!='wrong_caption' else 'В-В',suff)
    # Overall and independently located apertures. No repeated extension strokes.
    s.hd(50,310,65,113,113,'130' if m!='wrong_length' else '131')
    s.vd(30,180,340,50,50,'80' if m!='wrong_width' else '81')
    for x,y in ((50,340),(102,300),(258,300)):s.line((x,y),(x,372),s.thin)
    for x0,x1,label in ((50,102,'26'),(102,258,'78' if m!='wrong_window_len' else '79')):
        s.line((x0,370),(x1,370),s.thin);s.arrow(x0,370,-1,0);s.arrow(x1,370,1,0);s.dtext((x0+x1)/2,368.4,label)
    # From the lower panel edge; two windows unequal, width 18 of integral bridge.
    for y,x in ((340,310),(300,258),(278,258),(242,258),(208,258)):s.line((x,y),(352,y),s.thin)
    for ya,yb,lab in ((300,340,'20'),(278,300,'11' if m!='wrong_window_a' else '17'),(242,278,'18' if m!='wrong_bridge_width' else '17'),(208,242,'17' if m!='wrong_window_b' else '11')):
        s.line((350,ya),(350,yb),s.thin);s.arrow(350,ya,0,-1);s.arrow(350,yb,0,1);s.dtext(348.2,(ya+yb)/2,lab,True)
    # Physical thickness on true horizontal tail, external arrows because available span is narrow.
    for y in (143,147):s.line((420,y),(393,y),s.thin)
    s.line((395,135),(395,157),s.thin);s.arrow(395,143,0,1);s.arrow(395,147,0,-1)
    s.dtext(392.8,154,'2' if m!='wrong_t' else '2,5',True)
    parts=nominal_parts();bend=[q for q in parts if q['kind']=='arc'][2]
    tip=A(offset_arc(bend,bend['sign'],.5));el=(tip[0]-12,176);end=(tip[0]-60,176)
    s.leader(tip if m!='wrong_radius_address' else A(offset_arc(bend,-bend['sign'],.5)),el,end,'R3 (4 места)' if m!='wrong_r' else 'R4 (4 места)')
    # Reference maximum rise from actual convex arc to upper planar base. The value is not independent.
    highest=(bend['center'][0],bend['center'][1]+5);rise=highest[1]-1
    s.vd(708,A(highest)[1],143,A(highest)[0],680,fmt(rise)+'*' if m!='wrong_rise_ref' else '99*')
    # Authorial midline coordinate construction; actual BRep has tangent circles, not sharp vertices.
    xx=[420,456,525,594];yt=365;row=10
    for x in xx:s.line((x,yt),(x,yt+5*row),s.thin)
    for j in range(6):s.line((xx[0],yt+j*row),(xx[-1],yt+j*row),s.thin)
    rows=[['№','X, мм','Z, мм'],['1','35','0'],['2','48','7'],['3','76','15'],['4','95','0']]
    if m=='wrong_table':rows[2][2]='15'
    for j,rowv in enumerate(rows):
        for i,v in enumerate(rowv):s.text((xx[i]+xx[i+1])/2,yt+j*row+6.6,v,3.5)
    s.text(420,354,'Пересечения прямых средней линии',3.5,False)
    s.text(420,425,'X от левого торца; Z от средней',3.5,False);s.text(420,433,'плоскости основания.',3.5,False)
    s.text(420,441,'Средний радиус построения 4 мм.',3.5,False)
    angle=math.degrees(math.atan2(8,28))
    s.text(420,449,f'Угол среднего участка {fmt(angle)}°*. ',3.5,False)
    notes=['1. Толщина по нормали на всех участках.',
           '2. Четыре касательных перехода R3',
           '   по внутренним поверхностям сгибов.',
           '3. * Размеры для справок.',
           '4. Материал, допуски и шероховатость',
           '   не заданы. Развёртка и технология',
           '   не определены.',
           '5. Учебная схема; для выпуска согласовать',
           '   размерную схему и требования.',
           '6. Не для производства.']
    if m=='wrong_tt':notes[0]='1. Толщина по вертикали.'
    for j,v in enumerate(notes):s.text(652,444+8*j,v,3.5,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True,name_size=3.6)
    s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0320.step',ROOT/'SPURV-0320.pdf')
