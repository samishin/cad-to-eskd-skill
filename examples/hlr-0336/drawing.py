"""One-sheet A1: actual main view, two ends, true collar cross-section and conditional thread symbols."""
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
F=lambda p:(230+4*p[0],180-4*p[1])
E=lambda p:(130+4*p[0],180-4*p[1])
L=lambda p:(700+4*p[0],180-4*p[1])
A=lambda p:(380+5*p[0],395-5*p[1])
def circular_arc(s,c,r,start,extent):
    s.c.setLineWidth(.3*U);x,y=s.p(*c);s.c.arc(x-r*U,y-r*U,x+r*U,y+r*U,startAng=start,extent=extent)
def thread_symbols(s,m=None):
    # Full-profile boundary is a complete thick transverse stroke on a smooth cylindrical envelope.
    # Sloped runout is a thin conventional line, no modeled helix or asserted root diameter.
    for id_,a,b,c,r,gap in [('tr',0,36,42,12,2.4),('metric',94,74,70,6,1.2)]:
        if m=='wrong_tr_gap' and id_=='tr':gap=.5
        if m=='wrong_metric_gap' and id_=='metric':gap=2.2
        if m=='wrong_tr_station' and id_=='tr':b=37
        if m=='wrong_metric_station' and id_=='metric':b=73
        if m=='swap_full_engagement' and id_=='tr':b=24
        rr=r-gap/4
        for sign in (-1,1):
            if not (m=='missing_thin_tr' and id_=='tr' and sign==1):s.line(F((a,sign*rr)),F((b,sign*rr)),.3)
            if not (m=='missing_runout' and id_=='tr'):s.line(F((b,sign*rr)),F((c,sign*r)),.3)
        if not (m=='missing_boundary' and id_=='tr'):
            if m=='short_boundary' and id_=='tr':
                for sign in (-1,1):s.line(F((b,sign*rr)),F((b,sign*r)),.6)
            else:s.line(F((b,-r)),F((b,r)),.3 if m=='thin_boundary' and id_=='tr' else .6)
        fn=L if id_=='tr' else E
        if not (m=='missing_arc' and id_=='metric'):circular_arc(s,fn((0,0)),4*rr,25,360 if m=='closed_arc' and id_=='tr' else 270)
def render(step,pdf,m=None):
    s=S(pdf);s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.6)
    if m=='thin_old':s.thin=.22
    shape=cq.importers.importStep(str(step)).val();f,e,l,a=views(shape);outline(s,f,F);outline(s,e,E);outline(s,l,L);fn=(lambda p:(380+4*p[0],395-4*p[1])) if m=='wrong_section_scale_geometry' else A;section(s,a,fn,False,m!='missing_hatch')
    thread_symbols(s,m)
    # Separate physical axial length of full profiles, runouts, neck and collar; total determines journal length.
    s.hd(230,606,72,132,156,'94' if m!='wrong_overall' else '95')
    for x1,x2,ya,yb,label,mut in [(0,36,132,132,'36','wrong_tr_full_length'),(36,42,132,132,'6','wrong_tr_runout'),(42,46,132,144,'4','wrong_neck_length'),(46,54,128,128,'8','wrong_collar_length'),(70,74,156,156,'4','wrong_metric_runout'),(74,94,156,156,'20','wrong_metric_full_length')]:
        val=str(int(label)+1) if m==mut else label
        if m=='swap_full_engagement' and x1==0:val='24'
        s.hd(F((x1,0))[0],F((x2,0))[0],100,ya,yb,val)
    # Actual diameter-address spans on each nominal major envelope (not an inferred thread root).
    tr=R['thread_tr']['label'];mt=R['thread_metric']['label']
    if m=='wrong_lead':tr='Tr24×6(P3) LH-8e-24'
    if m=='wrong_pitch':tr='Tr24×9(P2) LH-8e-24'
    if m=='wrong_hand':tr='Tr24×9(P3)-8e-24'
    if m=='wrong_field':tr='Tr24×9(P3) LH-8H-24'
    if m=='wrong_outer_field':tr='Tr24×9(P3) LH-8e 6h-24'
    if m=='missing_engagement_suffix':tr='Tr24×9(P3) LH-8e'
    if m=='engagement_suffix_full':tr='Tr24×9(P3) LH-8e-36'
    if m=='metric_pitch':mt='M12×1,25-6g'
    if m=='metric_field':mt='M12×1,5-6H'
    if m=='swap_labels':tr,mt=mt,tr
    for x,r,txt in ((300,12,tr),(560,6,mt),(406,9,'⌀18' if m!='wrong_neck_d' else '⌀19'),(478,8,'⌀16' if m!='wrong_journal_d' else '⌀17')):
        if m=='wrong_label_address' and x==300:x=478
        a0,b0=180-4*r,180+4*r;s.line((x,a0),(x,b0),.3);s.arrow(x,a0,0,-1);s.arrow(x,b0,0,1);s.dtext(x-1.8,180,txt,True)
    for x1,x2 in ((220,291),(309,397),(415,469),(487,551),(569,616)):draw_center(s,(x1,180),(x2,180),anchors=[],width=.3)
    for cx,cy,r in ((130,180,60),(700,180,60),(380,395,75)):
        draw_center(s,(cx-r-5,cy),(cx+r+5,cy),anchors=[(cx,cy)],width=.3);draw_center(s,(cx,cy-r-5),(cx,cy+r+5),anchors=[(cx,cy)],width=.3)
    for y in (119,241):
        x=430;t0=(x,y);d=(1,0) if m=='reverse_section' else (-1,0);n=(-d[1],d[0]);s.line(add(t0,n,-4),add(t0,n,4),.8);s.line(add(t0,d,-13),t0,.3);b0=add(t0,d,-5.5);s.poly([t0,add(b0,n,.85),add(b0,n,-.85)],fill=1);s.text(x+19,y+2.5,'А',7)
    s.text(380,305,'А-А (4:1)' if m=='wrong_section_scale_label' else 'Б-Б (5:1)' if m=='wrong_caption' else 'А-А (5:1)',7)
    s.hd(305,455,489,395,395,'⌀30' if m!='wrong_collar_d' else '⌀31');s.vd(475,330,460,380,380,'26' if m!='wrong_flat_size' else '27')
    notes=['1. Трапецеидальная резьба левая,', '   ход 9 мм, шаг 3 мм, три захода.', '   Длина полного профиля 36 мм;', '   сбег 6 мм; длина свинчивания 24 мм.', '2. Метрическая резьба правая,', '   один заход; полный профиль 20 мм;', '   сбег 4 мм.', '3. STEP: условные гладкие цилиндры.', '   Винтовые поверхности отсутствуют.', '4. Материал, Ra, прочие допуски,', '   технология и работа не подтверждены.', '5. Учебная геометрия; не для производства.']
    if m=='wrong_starts_note':notes[1]='   ход 9 мм, шаг 3 мм, два захода.'
    if m=='wrong_engagement_note':notes[3]='   сбег 6 мм; длина свинчивания 36 мм.'
    for j,v in enumerate(notes):s.text(652,433+8*j,v,3.5,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,page_format='А1',designation=R['designation'],name=R['name'],scale='4:1',material='',revision='01',blank_organization=True,paper_mode=m!='old_paper_mode',name_size=3.45)
    s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0336.step',ROOT/'SPURV-0336.pdf')
