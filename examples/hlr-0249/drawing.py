import math
from pathlib import Path
from functools import lru_cache
from geometry import ROOT,R,views,read,sha,closed_loops
from sheet_style import S,U
from form1_layout import form1
F=lambda q:(120+2*q[0],125-2*q[1])
E=lambda q:(540+2*q[0],125-2*q[1])
A=lambda q:(120+2*q[0],305-2*q[1])
T=lambda q:(120+2*q[0],475-2*q[1])
D=lambda q:(735+5*(q[0]-59),315-5*(q[1]-25))
@lru_cache(maxsize=3)
def actual(path,digest):return views(read(path))
def outline(s,g,fn):
    seen=set()
    for l in g['sharp']+g['silhouette']:
        for a,b in zip(l,l[1:]):
            if math.dist(a,b)<1e-8:continue
            p,q=fn(a),fn(b);k=tuple(sorted((tuple(round(v,5) for v in p),tuple(round(v,5) for v in q))))
            if k not in seen:s.line(p,q,.6);seen.add(k)
def direction_arrow(s,tip,d,length,head=5.2):
    x,y=tip;dx,dy=d;half=math.tan(math.radians(9))*head
    s.line((x-length*dx,y-length*dy),tip,.3)
    s.poly([tip,(x-head*dx-half*dy,y-head*dy+half*dx),(x-head*dx+half*dy,y-head*dy-half*dx)],fill=1)
def mark(s,tip,d,lab,pos,mut=None):
    x,y=tip;dx,dy=d
    # Outer end of each cut trace exactly 2.5mm from arrow tip, 8mm trace.
    if mut=='short_cut_trace':s.line((x,y-3),(x,y+3),.8)
    elif mut=='centered_cut_arrow':s.line((x,y-4),(x,y+4),.8)
    else:s.line((x,y-2.5 if y<125 else y-5.5),(x,y+5.5 if y<125 else y+2.5),.8)
    direction_arrow(s,tip,d,12);s.text(*pos,lab,7)
def axes(s,y,split=None):
    if split:
        s.center((113,y),(split[0],y));s.center((split[1],y),(447,y))
    else:s.center((113,y),(447,y))
def direct_dia(s,x,a,b,label,mut=None):
    s.line((x,a),(x,b),.3);s.arrow(x,a,0,-1);s.arrow(x,b,0,1);s.dtext(x-1.8,(a+b)/2,label,True)
def local_edges(g):
    # Source HLR segments intersect with [49,69]×[19,26], retaining genuine profile only.
    for l in g['sharp']+g['silhouette']:
        for a,b in zip(l,l[1:]):
            x,y=a;xx,yy=b
            lo,hi=0.,1.;dx=xx-x;dy=yy-y
            for v,d,mn,mx in ((x,dx,49,69),(y,dy,19,26)):
                if abs(d)<1e-9:
                    if not mn-1e-8<=v<=mx+1e-8:lo,hi=1,0
                else:
                    t,u=sorted([(mn-v)/d,(mx-v)/d]);lo=max(lo,t);hi=min(hi,u)
            if hi-lo>1e-8:yield (x+lo*dx,y+lo*dy),(x+hi*dx,y+hi*dy)
def render(step,pdf,mut=None):
    s=S(pdf,paper_mode=True);s.w,s.h=841,594;s.c.setPageSize((841*U,594*U));s.c.setTitle(R['designation']+' - '+R['name']+' - 02')
    s.rect(20,5,836,589,.6)
    f,e,a=actual(str(Path(step).resolve()),sha(step))
    outline(s,f,F);outline(s,e,E);outline(s,a['full'],A)
    loops=closed_loops(a['section'])
    if mut!='no_hatch':
        p=s.c.beginPath()
        for l in loops:
            pp=[A(q) for q in l];p.moveTo(*s.p(*pp[0]))
            for q in pp[1:]:p.lineTo(*s.p(*q))
            p.close()
        s.c.saveState();s.c.clipPath(p,stroke=0,fill=0,fillMode=0)
        for k in range(0,1440,4):s.line((k,0),(k-594,594),.3)
        s.c.restoreState()
    if mut=='void_hatch':
        s.c.saveState();p=s.c.beginPath();p.rect(*s.p(382,315),56*U,20*U);s.c.clipPath(p,stroke=0,fill=0)
        for k in range(0,1440,4):s.line((k,0),(k-594,594),.3)
        s.c.restoreState()
    axes(s,125,(226,243));axes(s,305)
    s.center((483,125),(597,125),anchors=((540,125),));s.center((540,68),(540,182),anchors=((540,125),))
    s.text(280,235,'А–А' if mut!='bad_cut_label' else 'Б–Б',7)
    s.text(540,45,'Б' if mut!='bad_end_label' else 'В',7)
    mark(s,(540,62),(1,0) if mut!='reverse_cut' else (-1,0),'А',(525,57),mut)
    mark(s,(540,188),(1,0) if mut!='reverse_cut' else (-1,0),'А',(525,200),mut)
    # View direction Б, standalone right-side view.
    direction_arrow(s,(462,125),(-1,0),18,2.7 if mut=='short_view_head' else 5.2);s.text(473,119,'Б',7)
    s.hd(120,440,35,101,95,'160' if mut!='bad_length' else '161')
    for aa,bb,y0,y1,lab in [(120,156,101,75,'18'),(156,232,75,75,'38'),(232,244,75,75,'6'),(244,404,75,75,'80')]:
        # Groove x=56..62 => paper x232..244.
        s.hd(aa,bb,56,y0,y1,'7' if mut=='bad_relief_width' and lab=='6' else lab)
    # Right-neck length derived; diameters from projected surfaces.
    s.vd(95,101,149,120,120,'Ø24' if mut!='bad_left_dia' else 'Ø25')
    s.vd(455,95,155,440,440,'Ø30' if mut!='bad_right_dia' else 'Ø31')
    direct_dia(s,238,81,169,'Ø44' if mut!='bad_relief_dia' else 'Ø45')
    s.vd(611,75,175,540,540,'Ø50' if mut!='bad_roll_dia' else 'Ø51')
    # Actual cut bore at x130..160. Place diameter outside cut, bore depth below.
    s.vd(458,293,317,440,440,'Ø12' if mut!='bad_bore_dia' else 'Ø13')
    s.hd(380,440,370,317,317,'30' if mut!='bad_depth' else '29')
    # Detail I: actual HLR local relief enlarged; no duplicate model dimensions.
    s.circle(238,76,15,.3);s.line((238+15*2/math.sqrt(5),76+15/math.sqrt(5)),(270,96),.3);s.line((270,96),(281,96),.3);s.text(275,94,'В',5)
    s.text(735,278,'В (5:1)',7)
    if mut!='no_detail':
        for x,y in local_edges(f):s.line(D(x),D(y),.6)
        for x in (685,785):
            s.line((x,315),(x-2,324),.3);s.line((x-2,324),(x+2,333),.3);s.line((x+2,333),(x,345),.3)
        p=[(685,345),(702,341),(719,345),(735,341),(752,345),(769,341),(785,345)]
        for x,y in zip(p,p[1:]):s.line(x,y,.3)
    # Independent simplified geometry at same scale, no implied metallurgy.
    s.text(280,385,'Схема местной обработки',7)
    outline(s,f,T);axes(s,475)
    # Thick dash-dot, explicit paper offset 0.9 per table 3 row 4, both generators.
    rows=[(176,232,'З1'),(244,300,'З1'),(332,384,'З2')]
    if mut=='bridged_relief':rows=[(176,300,'З1'),(332,384,'З2')]
    if mut=='swapped_extent':rows=[(178,232,'З1'),(244,300,'З1'),(332,382,'З2')]
    if mut=='missing_zone':rows=rows[:2]
    off={'bad_offset':1.4,'zero_offset':0}.get(mut,.9)
    for x0,x1,lab in rows:
        for y in [425-off,525+off] if mut!='upper_only' else [425-off]:
            if mut!='solid_treatment':
                long=(x1-x0-5*3.5)/6
                if mut=='wrong_dash':long=12
                s.c.setDash([long*U,1.4*U,.7*U,1.4*U])
            s.line((x0,y),(x1,y),.55 if mut=='too_thick_treatment' else .2 if mut=='thin_treatment' else .38);s.c.setDash()
    # Independent start/end coordinates, offsets from left end; all treatment dimensions on simplified view.
    for x1,x2,lab,yy in [(120,176,'28',540),(176,300,'62',540),(120,332,'106',558),(332,384,'26',558)]:
        s.hd(x1,x2,yy,499 if x1==120 else 525,525,'27' if mut=='bad_zone_start' and lab=='28' else lab)
    # exact leader contact on each of three upper marked intervals. Repeat identical З1 value to avoid ambiguous shared arrow.
    for i,(tip,bend,end) in enumerate([((195,424.1),(170,399),(236,399)),((270,424.1),(250,399),(316,399)),((360,424.1),(335,399),(401,399))]):
        label=('З1: h 0,7...0,9; 48...52 HRC' if i<2 else 'З2: h 1,1...1,3; 54...58 HRC')
        if mut=='swap_HRC':label=('З1: h 1,1...1,3; 54...58 HRC' if i<2 else 'З2: h 0,7...0,9; 48...52 HRC')
        if mut=='wrong_h' and i==1:label='З1: h 0,6...0,8; 48...52 HRC'
        if mut=='wrong_leader' and i==1:tip=(238,424.1)
        if mut=='missing_leader' and i==2:continue
        s.leader(tip,bend,end,label)
    notes=['1. З1 — участки 28...56 и 62...90 мм.','2. З2 — участок 106...132 мм.','    Отсчет от левого торца.','3. З1 и З2 — по всей окружности Ø50.','    Канавка и торцы исключены.','4. h и HRC — учебные требования.','    Методы контроля не заданы.','5. Материал, технология не заданы.','    Допуски размеров и Ra не заданы.','6. Учебная геометрия.','    Не для производства.']
    if mut=='bad_TT':notes[4]='    Канавка включена в З1.'
    for i,t in enumerate(notes):s.text(470 if mut=='old_TT_position' else 718,458+i*6.5,t,3.5,False)
    if mut=='mask_treatment':
        s.c.saveState();s.c.setFillColorRGB(1,1,1);s.c.rect(*s.p(194,424.45),12*U,.7*U,stroke=0,fill=1);s.c.restoreState()
    form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А1',revision='02',mass_display='',audit_mutation=mut);s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0249.step',ROOT/'SPURV-0249.pdf')
