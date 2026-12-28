"""One A2, actual two-direction sections and top/bottom HLR."""
import math,hashlib
from pathlib import Path
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from section_geometry import sample
from sheet_style import S,U,CAP
from form1_layout import form1
from roughness_symbol import general_finish
from form1_mass import check_mass
def F(p):return(145+2*p[0],115-2*p[1])
def A(p):return(145+2*p[0],257-2*p[1])
def B(p):return(310+2*p[0],257-2*p[1])
def D(p):return(304+10*p[1],347-10*(p[0]-41.5))
def outline(s,g,fn):
    for line in g['sharp']+g['silhouette']:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),.6)
def cut(s,g,fn,wrong=False):
    loops=closed_loops(g['section']);path=s.c.beginPath()
    for i,row in enumerate(loops):
        if wrong and i==1:continue
        p=[fn(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState()
    for row in loops:
        for a,b in zip(row,row[1:]):s.line(fn(a),fn(b),.6)
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0152','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume(1e-10):.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
def ax(s,x,y,t,direction):
    s.line((x-2.5,y),(x+2.5,y),.65);s.line((x,y-direction*9),(x,y),.22);s.arrow(x,y,0,direction);s.text(x-4,y-direction*11,t,7)
def hax(s,x,y,t,direction):
    s.line((x,y-2.5),(x,y+2.5),.65);s.line((x-direction*9,y),(x,y),.22);s.arrow(x,y,direction,0);s.text(x-direction*14,y-2,t,7)
def clipseg(a,b,box):
    lo,hi=0.,1.;dx=b[0]-a[0];dy=b[1]-a[1]
    for p,q in [(-dx,a[0]-box[0]),(dx,box[2]-a[0]),(-dy,a[1]-box[1]),(dy,box[3]-a[1])]:
        if abs(p)<1e-12:
            if q<0:return None
        else:
            t=q/p
            if p<0:lo=max(lo,t)
            else:hi=min(hi,t)
        if lo>hi:return None
    if hi-lo<1e-7:return None
    return (a[0]+lo*dx,a[1]+lo*dy),(a[0]+hi*dx,a[1]+hi*dy)
_SOURCE={}
def data(step):
    key=hashlib.sha256(Path(step).read_bytes()).hexdigest()
    if key not in _SOURCE:
        solid=cq.importers.importStep(str(step)).val();_SOURCE[key]=(solid,*views(solid),mass_contract(solid))
    return _SOURCE[key]
def render(step,pdf,mutation=None):
    solid,f,a,b,mass=data(step);s=S(pdf);s.c.setTitle('СПУРВ.0152 - Сектор зубчатый')
    w=lambda key,default,alt:alt if key==mutation else default
    s.rect(20,5,589,415,.6)
    # ГОСТ 2.402: tooth tips solid, pitch dash-dot, root thin; actual tail and holes.
    for row in f['sharp']+f['silhouette']:
        if min(math.hypot(*p) for p in row)>=41.5-1e-5:continue
        for p,q in zip(row,row[1:]):s.line(F(p),F(q),.6)
    for rr,width,dash in [(46,.6,None),(44,.22,None if mutation=='pitch_continuous' else [7,1.3,1,1.3]),(41.5,.22,None)]:
        if dash:s.c.setDash([k*U for k in dash])
        s.arc(145,115,2*rr,-45,90,width);s.c.setDash()
    for sign in (-1,1):
        s.line(F((41.5/math.sqrt(2),sign*41.5/math.sqrt(2))),F((46/math.sqrt(2),sign*46/math.sqrt(2))),.6)
    # Origin and coordinate axes, phase at sector bisector.
    s.center((116,115),(242,115),anchors=[(145,115)])
    s.center((145,72),(145,157),anchors=[(145,115)])
    s.line((145,72),(145,66),.22);s.arrow(145,66,0,-1);s.text(139,67,'Y',3.5)
    s.line((242,115),(249,115),.22);s.arrow(249,115,1,0);s.text(252,113,'X',3.5)
    # Angle of sector per GOST2.403 §3: radial limits on tip circumference.
    c=(145,115);r=112;ang=math.pi/4
    for sign in (-1,1):s.line(F((46/math.sqrt(2),sign*46/math.sqrt(2))),(145+(r+3)/math.sqrt(2),115-sign*(r+3)/math.sqrt(2)),.22)
    s.arc(*c,r,-45,90,.22)
    for sign in (-1,1):
        q=(145+r/math.sqrt(2),115-sign*r/math.sqrt(2))
        # start at -45° points towards increasing sheet y; end +45° points up-left
        s.arrow(*q,-math.sqrt(.5),-sign*math.sqrt(.5))
    s.dtext(261,115,w('sector_angle','90°*','91°*'),True)
    # tip diameter and references
    s.leader(F((46*math.cos(math.radians(25)),46*math.sin(math.radians(25)))),(246,46),(277,46),w('tip_d','⌀92*','⌀93*'))
    # Coordinate table: numbered actual tail polygon vertices, one datum origin.
    positions=[(188,70),(159,70),(119,74),(119,132),(130,150),(153,150),(176,165)]
    for j,(xy,q) in enumerate(zip(R['tail']['vertices'],positions),1):
        t=F(xy);s.line(t,q,.22);s.text(q[0],q[1]-1,str(j),3.5)
    x0,x1,x2,x3=285,302,330,358;y0=60;rh=8
    for x in (x0,x1,x2,x3):s.line((x,y0),(x,y0+8*rh),.4 if x in (x0,x3) else .22)
    for i in range(9):s.line((x0,y0+i*rh),(x3,y0+i*rh),.4 if i in (0,1,8) else .22)
    for j,val in enumerate(('Точка','X','Y')):s.text(((x0+x1)/2,(x1+x2)/2,(x2+x3)/2)[j],y0+5.5,val,3.3)
    for i,(x,y) in enumerate(R['tail']['vertices'],1):
        s.text((x0+x1)/2,y0+i*rh+5.5,str(i),3.3)
        s.text((x1+x2)/2,y0+i*rh+5.5,str(x+1) if mutation=='tail_table' and i==3 else str(x),3.3)
        s.text((x2+x3)/2,y0+i*rh+5.5,str(y),3.3)
    s.text(321.5,55,'Координаты контура ±0,1',3.3)
    # offset secondary bore coordinates directly on main view.
    s.hd(145,187,190,115,139,w('secondary_x','21±0,05','22±0,05'))
    s.vd(98,115,139,145,187,w('secondary_y','12±0,05','13±0,05'))
    s.center((180,139),(194,139),anchors=[(187,139)]);s.center((187,132),(187,146),anchors=[(187,139)])
    # Two cutting traces, same direction.
    for x in (116,270):ax(s,x,115,'А',-1 if mutation!='cut_direction' else 1)
    for x in (112,265):ax(s,x,139,'Б',-1)
    s.text(165,216,'А-А',4 if mutation=='small_label' else 7)
    s.text(328,216,'Б-Б',7)
    # axial cut, actual section loops with tooth unhatched beyond reference root
    loops=closed_loops(a['section']);path=s.c.beginPath()
    for row in loops:
        p=[A(q) for q in row];path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close()
    s.c.saveState();s.c.clipPath(path,stroke=0,fill=0,fillMode=0)
    if mutation!='hatched_tooth':
        cp=s.c.beginPath();cp.rect(*s.p(100,270),128*U,60*U);s.c.clipPath(cp,stroke=0,fill=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState()
    for row in a['section']:
        for p,q in zip(row,row[1:]):s.line(A(p),A(q),.6)
    for row in a['full']['sharp']+a['full']['silhouette']:
        for p,q in zip(row,row[1:]):
            cr=clipseg(p,q,(-12,-1,41.5,13))
            if cr:s.line(A(cr[0]),A(cr[1]),.6)
    s.line((228,233),(228,257),.6)
    s.center((233,230),(233,260))
    s.center((145,228),(145,262),anchors=[(145,245)])
    s.vd(110,233,257,125,125,w('width','12±0,1','13±0,1'))
    s.hd(129,161,226,233,233,w('counterbore_d','⌀16±0,05','⌀17±0,05'))
    s.vd(119,233,241,129,129,w('counterbore_depth','4±0,05','5±0,05'))
    s.hd(135,155,270,257,257,'⌀10',dev=('+0,05' if mutation!='fit' else '+0,06',''))
    # Off-axis removed section B-B, actual material and secondary hole.
    cut(s,b,B,mutation=='hatch_B')
    s.hd(346,358,270,257,257,w('secondary_d','⌀6±0,05','⌀7±0,05'))
    s.center((352,229),(352,262),anchors=[(352,245)])
    # True enlarged end tooth of sector, not conventional gear circles.
    q=F((44,0));s.circle(*q,8,.22)
    s.line((q[0]-5,q[1]-math.sqrt(39)),(211,34),.22);s.line((211,34),(193,34),.22);s.text(202,32,'В',7)
    s.text(304,287,'В (10:1)',7)
    face=next(fa for fa in solid.Faces() if fa.geomType()=='PLANE' and abs(fa.BoundingBox().zmin-12)<1e-6 and abs(fa.BoundingBox().zmax-12)<1e-6)
    for edge in face.outerWire().Edges():
        row=[(p.x,p.y) for p in sample(edge)]
        for p,q in zip(row,row[1:]):
            cr=clipseg(p,q,(41,-4.8,46.5,4.8))
            if cr:s.line(D(cr[0]),D(cr[1]),.6)
    theta=math.pi/88;tip=D((44*math.cos(theta),44*math.sin(theta)))
    bend=(365,311);s.line(tip,bend,.22);dx,dy=tip[0]-bend[0],tip[1]-bend[1];m=math.hypot(dx,dy);s.arrow(*tip,dx/m,dy/m);s.rough(*bend,'1,6')
    # Table GOST 2.403-75 §§6,8: reference full-sector wheel z vs sector tooth count.
    rows=[('Модуль','m','2'),('Число зубьев колеса','z',w('reference_z','44','45')),
          ('Нормальный исходный контур','','Не определён'),('Угол профиля','α','20°'),('Коэф. высоты головки','h*a','1'),('Коэф. граничной высоты','h*l','-'),('Коэф. радиуса переходной','ρ*f','-'),('Коэф. радиального зазора','c*','0,25*'),('Коэффициент смещения','x','0*'),('Степень точности, сопряжение','','Не назначены'),
          ('Общая нормаль, номинал','W5',w('span','27,802*','27,9*')),('Допуск общей нормали','','Не назначен'),('Контроль по нормам точности','','Не назначен'),
          ('Делительный диаметр','d','88*'),('Число зубьев сектора','',w('sector_z','11','12')),('Основной диаметр','db','82,693*'),('Диаметр впадин','df','83*')]
    x0,x1,x2,x3=455,520,530,565;y0=42;rh=10;y1=y0+rh*len(rows)
    for x in (x0,x1,x2,x3):s.line((x,y0),(x,y1),.6 if x in (x0,x3) else .22)
    for i in range(len(rows)+1):
        width=.6 if i in (0,10,13,len(rows)) else .22
        if mutation=='wrong_table_divider' and i==10:width=.22
        s.line((x0,y0+i*rh),(x3,y0+i*rh),width)
    for i,(label,symbol,val) in enumerate(rows):
        y=y0+i*rh+6.6;s.text(x0+2,y,label,3.0,False);s.text((x1+x2)/2,y,symbol,3.0);s.text((x2+x3)/2,y,val,3.0)
    general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra 6,3',brackets=(565,586,17),main_scale=1.0 if mutation=='rough_main_1x' else 1.5,bracket_scale=1.5 if mutation=='rough_bracket_1_5x' else 1.)
    for y,tt in [(315,'* Размеры для справок.'),(322,'1. Профиль модельный эвольвентный; впадины круговые.'),
                 (329,'    Переходная кривая и исходный контур не определены.'),
                 (336,'2. Кромки корпуса притупить до 0,2 мм; фаски зубьев'),
                 (343,'    и допуски точности не назначены. Сопряжение не проверено.'),
                 (350,'3. Учебная геометрия. Не для производства.')]:
        s.text(404,y,tt,3.0,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Сектор зубчатый',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass,designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0152.step',ROOT/'SPURV-0152.pdf')
