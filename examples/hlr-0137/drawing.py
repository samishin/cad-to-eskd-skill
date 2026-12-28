"""One A2, native HLR views and two actual removed sections."""
import math,sys
import cadquery as cq
from geometry import ROOT,R,views,yz,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
def F(p):return (65+2*p[0],110-2*p[1])
def T(p):return (65+2*p[0],220-2*p[1])
def E(p):return (365+2*p[0],220-2*p[1])
def A(p):return (365+2*p[0],105-2*p[1])
def B(p):return (500+2*p[0],105-2*p[1])
def projection(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):
            if math.dist(a,b)>1e-8:s.line(fn(a),fn(b),.6)
def cut(s,g,fn,hatch=True):
    for loop in closed_loops(g['section']):
        p=[fn(q) for q in loop]
        if hatch:s.hatchpoly(p)
        else:s.poly(p,.6)
def mark(s,x,y,t):
    s.line((x,y-2.5),(x,y+2.5),.65)
    s.line((x+10,y),(x,y),.22);s.arrow(x,y,-1,0);s.text(x+15,y+1,t,7)
def axes(s,fn,e,p,r,missing=False,wrong=False):
    y,z=yz(e,p);cy,cz=fn((y,z));o=fn((0,0))
    # Cross of the actual journal and datum origin: independently identifiable.
    if not missing:
        s.center((cy-2*r-4,cz),(cy+2*r+4,cz),anchors=[(cy,cz)])
        s.center((cy,cz-2*r-4),(cy,cz+2*r+4),anchors=[(cy,cz)])
    s.line((o[0]-26,o[1]),(o[0]+37,o[1]),.22)
    s.line((o[0],o[1]+20),(o[0],o[1]-38),.22)
    s.arrow(o[0]+37,o[1],1,0);s.arrow(o[0],o[1]-38,0,-1)
    s.text(o[0]+41,o[1]+2,'Y',3.5);s.text(o[0]-2,o[1]-41,'Z',3.5)
    s.text(o[0]-3,o[1]+5,'O',3.5);s.line(o,(cy,cz),.22)
    # Diagram of eccentric vector; numerical definition in the coordinate table.
    q=yz(e,p+(4 if wrong else 0))
    s.arrow(*fn(q),q[0]/e,-q[1]/e)
def render(step,pdf,mutation=None):
    solid=cq.importers.importStep(str(step)).val();f,t,end,a,b=views(solid);s=S(pdf)
    s.c.setTitle('СПУРВ.0137 - Вал двухколенный')
    s.rect(20,5,589,415,.6)
    projection(s,f,F);projection(s,t,T)
    if mutation!='missing_end':projection(s,end,E)
    cut(s,a,A,hatch=mutation!='no_hatch')
    cut(s,a if mutation=='swapped_section' else b,B,hatch=True)
    s.text(365,34,'А-А',3.5 if mutation=='small_label' else 7);s.text(500,34,'А-А' if mutation=='wrong_label' else 'Б-Б',7)
    s.text(365,171,'В' if mutation!='wrong_end_label' else 'Г',7)
    s.line((307,110),(287,110),.22);s.arrow(287,110,-1,0);s.text(311,108,'В',7)
    # Full lines and journal center axes with physical y/z coordinates.
    for fn,coord in ((F,1),(T,0)):
        s.center(fn((-5,0)),fn((109,0)),anchors=[fn((0,0)),fn((104,0))])
        for i in (2,6):
            pos=yz(R['offsets_mm'][i],R['phase_deg'][i])[coord]
            a0,a1=R['axial_mm'][i:i+2]
            s.center(fn((a0-3,pos)),fn((a1+3,pos)),anchors=[fn((a0,pos)),fn((a1,pos))])
    s.center((325,220),(405,220),anchors=[(365,220)]);s.center((365,180),(365,260),anchors=[(365,220)])
    axes(s,A,12,35,7,missing=mutation=='missing_axis',wrong=mutation=='wrong_vector')
    axes(s,B,10,140,6)
    for x,label in ((29,'А'),(74,'Б')):
        if mutation=='bad_cut' and label=='Б':x+=1
        for y in (58,163):mark(s,F((x,0))[0],y,label)
    # Overall derived reference dimension; axial boundaries defined in table.
    s.hd(65,273,45,94,94,'103*' if mutation=='wrong_length' else '104*')
    # Identifiers via table X intervals; no redundant independent dimensions.
    s.text(169,279,'Координаты цилиндрических участков',4.2)
    cols=[32,58,96,134,176,220,265,305]
    y0=284
    for x in cols:s.line((x,y0),(x,y0+100),.55 if x in (cols[0],cols[-1]) else .24)
    for i in range(11):s.line((cols[0],y0+10*i),(cols[-1],y0+10*i),.55 if i in (0,10) else .24)
    row0=('Участок','X1, мм','X2, мм','⌀, мм','e, мм','φ, град','Назнач.')
    labels=['Опора','Щека','Шейка','Щека','Опора','Щека','Шейка','Щека','Опора']
    rows=[row0]
    for i in range(9):
        x1,x2=R['axial_mm'][i:i+2];dia=R['diameters_mm'][i];e=R['offsets_mm'][i];p=R['phase_deg'][i]
        if mutation=='wrong_table_phase' and i==6:p=35
        if mutation=='wrong_table_dia' and i==7:dia=35
        if mutation=='wrong_table_offset' and i==2:e=11
        if mutation=='wrong_table_x' and i==5:x2+=1
        rows.append((str(i+1),str(x1),str(x2),str(dia),str(e),str(p) if e else '—',labels[i]))
    if mutation=='swap_table':rows[3],rows[7]=rows[7],rows[3]
    for j,row in enumerate(rows):
        for i,txt in enumerate(row):s.text((cols[i]+cols[i+1])/2,y0+7+10*j,txt,3.3)
    s.text(32,394,'X — от левого торца; e — расстояние от оси опор.',3.5,False)
    s.text(32,403,'φ — от +Y к +Z в сечении со стороны правого торца.',3.5,False)
    notes=['1. * Размер для справок.',
           '2. Учебные отклонения координат и диаметров',
           '    ±0,1 мм, углов ±0,5°.',
           '3. Материал, радиусы переходов, шероховатость',
           '    и функциональные посадки не заданы.',
           '4. Учебная геометрия. Не для производства.']
    if mutation=='wrong_tt':notes[2]='    ±0,2 мм, углов ±0,5°.'
    for i,txt in enumerate(notes):s.text(405,304+8*i,txt,3.5,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name=R['name'],material='',scale='2:1',page_format='А2',revision='01',mass_display='')
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0137.step',ROOT/'SPURV-0137.pdf')
