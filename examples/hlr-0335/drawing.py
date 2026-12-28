"""One-sheet A1: three addressed side views, end view and three true transverse cuts."""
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
CENTERS=[130,365,605];BASE=175;TOP=47;SEC=[130,330,530,730];SY=330
def side_map(i):return lambda q:(CENTERS[i]+2*q[0],BASE-2*q[1])
def cut_map(i):return lambda q:(SEC[i]+2*q[0],SY-2*q[1])
def viewmark(s,t,d,lab,txt):
    n=(-d[1],d[0]);b=add(t,d,-7);s.line(add(t,d,-15),t,.3);s.poly([t,add(b,n,1.05),add(b,n,-1.05)],fill=1);s.text(*txt,lab,5)
def render(step,pdf,m=None):
    s=S(pdf);s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.60)
    if m=='thin_old':s.thin=.22
    shape=cq.importers.importStep(str(step)).val();views_side,top,cuts=views(shape)
    for i,view in enumerate(views_side):
        fn=side_map(i);slot=R['slots'][i];cx=CENTERS[i];outline(s,view,fn);draw_center(s,(cx,TOP-5),(cx,BASE+5),anchors=[],width=.3)
        z=slot['cap_center_z_mm'];w=slot['width_mm'];r=slot['cap_radius_mm'];up=slot['open_end']=='upper';cy=BASE-2*z;edge=TOP if up else BASE
        # Open end and extremum in the actual direct radial projection, not a hidden center address.
        cap=cy+2*r if up else cy-2*r
        if m=='swap_size_ends' and i==1:edge=TOP
        s.hd(cx-w,cx+w,31 if up else 206,edge,edge,str(int(w)) if m!='wrong_width' or i!=2 else '5')
        val=int((64-z+r) if up else (z+r));a,b=sorted((edge,cap));s.vd(cx+(90 if i or m=='old_layout' else 108),a,b,cx if a==cap else cx+72,cx if b==cap else cx+72,str(val) if m!='wrong_length' or i!=0 else str(val+1))
        sign=1 if up else -1;tip=(cx+2*r*math.cos(math.pi/4),cy+sign*2*r*math.sin(math.pi/4));el=(cx+18,cy+sign*18);end=(cx+50,el[1]);s.leader(tip,el,end,('R'+str(int(r))+'*') if m!='wrong_radius' or i!=1 else 'R4*')
        s.text(cx,18 if i else 220,('Г' if i==1 else 'Д' if i==2 else 'Паз 1'),5)
    s.vd(30,TOP,BASE,58,58,'64' if m!='wrong_body' else '65')
    for j,(z,lab) in enumerate(zip(R['stations_mm'],('А','Б','В'))):
        y=BASE-2*z
        for x in (47,213):
            dy=16 if m=='old_layout' else 24 if j==2 or (j==0 and x==213) else 16
            secmark(s,(x,y),(0,-1) if m=='reverse_section' and j==1 else (0,1),lab,(x,y-dy))
    # Top directly below main, two actual additional radial views marked by arrows.
    fn=cut_map(0);outline(s,top,fn)
    for i,a in enumerate(R['slots'][1:],1):
        phi=math.radians(a['azimuth_deg']);rad=(math.cos(phi),-math.sin(phi));tip=add((SEC[0],SY),rad,81);d=(-rad[0],-rad[1]);txt=add(tip,rad,21);viewmark(s,tip,d,'Г' if i==1 else 'Д',txt)
    s.vd(33,SY-72,SY+72,130,130,'⌀72' if m!='wrong_outer' else '⌀74')
    s.vd(224,SY-40,SY+40,130,130,'⌀40' if m!='wrong_bore' else '⌀42')
    for i,cut in enumerate(cuts):
        q=cuts[(i+1)%3] if m=='swap_sections' else cut
        section(s,q,cut_map(i+1),full=i>0 and not (m=='removed_disjoint' and i==1),hatch=m!='missing_hatch')
        s.text(SEC[i+1],237,('А-А','Б-Б','В-В')[i] if m!='wrong_caption' or i!=1 else 'Д-Д',7)
        for endpoint in (((SEC[i+1]-77,SY),(SEC[i+1]+77,SY)),((SEC[i+1],SY-77),(SEC[i+1],SY+77))):draw_center(s,*endpoint,anchors=[(SEC[i+1],SY)],width=.3)
    draw_center(s,(53,SY),(207,SY),anchors=[(130,SY)],width=.3);draw_center(s,(130,SY-77),(130,SY+77),anchors=[(130,SY)],width=.3)
    notes=['1. Три паза по радиальным плоскостям.', '   От оси паза 1: 0°, 120°, 240°', '   против часовой стрелки на виде сверху.', '2. Паз 1 и паз 3 открыты к верхнему торцу;', '   паз 2 — к нижнему торцу.', '   Паз 2 — вид Г, паз 3 — вид Д.', '3. * Радиусы концов пазов для справок.', '4. Материал, допуски и шероховатость', '   не заданы. Рабочие свойства не заданы.', '5. Учебная геометрия; не для производства.']
    if m=='wrong_authority':notes[3]='2. Все пазы открыты к верхнему торцу.'
    for j,v in enumerate(notes):s.text(652,444+8*j,v,3.5,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,page_format='А1',designation=R['designation'],name=R['name'],scale='2:1',material='',revision='01',blank_organization=True,paper_mode=True,name_size=3.5)
    s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0335.step',ROOT/'SPURV-0335.pdf')
