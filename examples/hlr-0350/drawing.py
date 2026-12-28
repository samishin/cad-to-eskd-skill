"""One-sheet A1: two views, rear orientation view, true notch section and full through-window cut."""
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
F=lambda p:(90+4*p[0],160-4*p[1])
T=lambda p:(90+4*p[0],415-4*p[1])
E=lambda p:(740+2*p[0],155-2*p[1])
A=lambda p:(520+4*p[0],155-4*p[1])
B=lambda p:(520+4*p[0],405-4*p[1])
def heading(s,x,y,t,suff=None):
    if suff is None:s.text(x,y,t,7);return
    from reportlab.pdfbase import pdfmetrics
    a=pdfmetrics.stringWidth(t,'Drawing',7*U/CAP)/U;b=pdfmetrics.stringWidth(suff,'Drawing',3.5*U/CAP)/U;l=x-(a+b+2)/2;s.text(l,y,t,7,False);s.text(l+a+2,y,suff,3.5,False)
def mark(s,t,d,lab,txt):
    n=(-d[1],d[0]);s.line(add(t,n,-4),add(t,n,4),.8);s.line(add(t,d,-13),t,.3);b=add(t,d,-5.5);s.poly([t,add(b,n,.85),add(b,n,-.85)],fill=1);s.text(*txt,lab,7)
def viewmark(s,t,d,lab,txt):
    n=(-d[1],d[0]);b=add(t,d,-7);s.line(add(t,d,-15),t,.3);s.poly([t,add(b,n,1.05),add(b,n,-1.05)],fill=1);s.text(*txt,lab,5)
def render(step,pdf,m=None):
    s=S(pdf);s.c.setTitle(R['designation']+' '+R['name']);s.rect(20,5,836,589,.60)
    if m=='thin_old':s.thin=.22
    shape=cq.importers.importStep(str(step)).val();f,t,e,a,b=views(shape);outline(s,f,F);outline(s,t,T);outline(s,e,(lambda p:(740+2.5*p[0],155-2.5*p[1])) if m=='wrong_rear_geometry_scale' else E)
    section(s,b if m=='swap_sections' else a,A,False,m!='missing_hatch');section(s,a if m=='swap_sections' else b,B,m!='removed_B',m!='missing_hatch')
    for cy,box in ((160,(272.396,158.34,278.201,161.661)),(415,(141.396,412.698,147.201,417.305))):draw_center(s,(82,cy),(354,cy),anchors=[],width=.3,break_boxes=[] if m=='old_axis_overlap' else [box])
    for cx,cy,r in ((740,155,56),(520,155,112),(520,405,64)):
        draw_center(s,(cx-r-5,cy),(cx+r+5,cy),anchors=[(cx,cy)],width=.3);draw_center(s,(cx,cy-r-5),(cx,cy+r+5),anchors=[(cx,cy)],width=.3)
    heading(s,520,30,'А-А');heading(s,520,317,'Б-Б' if m!='wrong_caption' else 'Г-Г');heading(s,740,84,'В','(2:1)' if m!='wrong_view_scale' else '(4:1)')
    for y in (42,278):mark(s,(118,y),(1,0) if m=='reverse_A' else (-1,0),'А',(139,y+2.5))
    for y in (88,232):mark(s,(234,y),(-1,0) if m=='reverse_B' else (1,0),'Б',(213,y+2.5))
    viewmark(s,(82,160),(1,0),'В',(66,151))
    s.hd(90,346,25,60,160,'64' if m!='wrong_length' else '65');s.hd(90,154,37,60,48,'16' if m!='wrong_flange_length' else '17')
    s.vd(46,48,272,100,100,'⌀56' if m!='wrong_flange_d' else '⌀58');s.vd(365,96,224,250,250,'⌀32' if m!='wrong_stem_d' else '⌀34')
    s.hd(90,314,285,272,224,'56' if m!='wrong_sphere_station' else '55')
    # True spherical meridian radius, explicit sphere qualification because the same view contains a toroidal fillet.
    th=math.radians(35);tip=F((44+20*math.cos(th),20*math.sin(th)));el=add(tip,(-math.cos(th),math.sin(th)),35);end=(el[0]-34,el[1]);s.leader(tip,el,end,'Сфера R20' if m!='wrong_sphere_radius' else 'R20')
    # Actual concave circular meridian of toroidal shoulder, not the rotation major radius.
    tip=F((20-4/math.sqrt(2),20-4/math.sqrt(2)));el=add(tip,(math.sqrt(.5),-math.sqrt(.5)),28);end=(el[0]+23,el[1]);s.leader(tip,el,end,'R4' if m!='wrong_torus_radius' else 'R5')
    # Full open capsule on main view, true rounded axial ends and width.
    s.hd(206,262,245,160,160,'14' if m!='wrong_window_length' else '15');s.hd(90,206,270,272,160,'29' if m!='wrong_window_station' else '30')
    s.vd(278,144,176,246,246,'8' if m!='wrong_window_width' else '9')
    th=3*math.pi/4;tip=F((33+4*math.cos(th),4*math.sin(th)));el=add(tip,(-math.sqrt(.5),-math.sqrt(.5)),22);end=(el[0]-25,el[1]);s.leader(tip,el,end,'R4*' if m!='wrong_window_radius' else 'R5*')
    # Other pocket is a different actual orthogonal view and independently addressed floor on section A.
    s.hd(90,102,546,527,435,'3' if m!='wrong_notch_station' else '4');s.hd(102,134,546,435,435,'8' if m!='wrong_notch_length' else '9');s.vd(147,395,435,134,134,'10' if m!='wrong_notch_width' else '11')
    s.hd(520,596,284,267,175,'19' if m!='wrong_notch_floor' else '20')
    # Rear phase flat independently shown on actual view from -X and axial extent on main view.
    s.hd(740,790,230,211,155+2*math.sqrt(159),'25' if m!='wrong_phase_floor' else '24')
    # Short 2 mm axial length of the real phase flat (8 mm on sheet) with outward-positioned arrows.
    for xx,yy in ((90,60),(98,60)):s.line((xx,yy),(xx,82),.3)
    s.line((78,80),(110,80),.3);s.arrow(90,80,1,0);s.arrow(98,80,-1,0);s.text(106,78.4,'2' if m!='wrong_phase_length' else '3',3.5)
    notes=['1. Лыска у левого торца задаёт +Y.', '   Открытая выборка направлена к +Y.', '2. Сквозное окно ориентировано по Z;', '   два полукруглых окончания.', '3. * Радиус концов окна для справок.', '4. Материал, допуски, шероховатость,', '   способ обработки и рабочие свойства', '   не заданы.', '5. Учебная геометрия; не для производства.']
    if m=='wrong_axis_note':notes[2]='2. Сквозное окно ориентировано по Y;'
    for j,v in enumerate(notes):s.text(652,444+8*j,v,3.5,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,page_format='А1',designation=R['designation'],name=R['name'],scale='4:1',material='',revision='01',blank_organization=True,paper_mode=True,name_size=3.45)
    s.c.showPage();s.c.save()
if __name__=='__main__':render(ROOT/'SPURV-0350.step',ROOT/'SPURV-0350.pdf')
