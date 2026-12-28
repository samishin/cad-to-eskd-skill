"""One A2, normative conventional gear representation and actual local flank detail."""
import math,hashlib
import cadquery as cq
from geometry import ROOT,R,params,views,closed_loops,pt,half_angle
from section_geometry import sample
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
mn,mt,Z,alpha,beta,rp,rb,ra,rf,st,twist=params(R['gear'])
period=2*math.pi/Z;ph=math.radians(twist)-period # tooth center adjacent to +u in end view
def E(p):return(130+2*p[0],110-2*p[1])
def A(p):return(282+2*p[0],110-2*p[1])
def rotor(p):
    # end HLR xdir=-X, ydir=-Y; local selected tooth centre angle ph in that frame
    return(p[0]*math.cos(ph)+p[1]*math.sin(ph),-p[0]*math.sin(ph)+p[1]*math.cos(ph))
def D(p):
    x,y=rotor(p);return(150+10*y,330-10*(x-rf))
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
def segments(s,polys,fn,w=.6):
    for line in polys:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),w)
def mass_contract(s,volume=None):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0133','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{(s.Volume() if volume is None else volume):.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
_CACHE={}
def data(step):
    h=hashlib.sha256(step.read_bytes()).hexdigest()
    if h not in _CACHE:
        s=cq.importers.importStep(str(step)).val();f,a=views(s)
        face=next(fa for fa in s.Faces() if fa.geomType()=='PLANE' and abs(fa.BoundingBox().zmin-8)<1e-6 and abs(fa.BoundingBox().zmax-8)<1e-6)
        top=[[( -p.x,-p.y) for p in sample(e)] for e in face.outerWire().Edges()]
        _CACHE[h]=(s,f,a,top,mass_contract(s))
    return _CACHE[h]
def hatching(s,poly,mutation=None):
    path=s.c.beginPath();p=[A(q) for q in poly];path.moveTo(*s.p(*p[0]))
    for q in p[1:]:path.lineTo(*s.p(*q))
    path.close();s.c.saveState();s.c.clipPath(path,stroke=0,fill=0)
    if mutation!='hatched_tooth':
        cp=s.c.beginPath();cp.rect(*s.p(281,110+2*rf),18*U,4*rf*U);s.c.clipPath(cp,stroke=0,fill=0)
    for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
    s.c.restoreState()
def render(step,pdf,mutation=None):
    solid,f,a,top,mass=data(step);s=S(pdf);s.c.setTitle('СПУРВ.0133 - Колесо косозубое')
    wrong=lambda key,default,alt:alt if key==mutation else default
    s.rect(20,5,589,415,.6)
    # GOST 2.402: tooth tip circle thick, pitch dash-dot, root circle thin.
    s.circle(130,110,2*ra,.6);s.circle(130,110,2*rp,.22,dash=None if mutation=='pitch_continuous' else [7,1.3,1,1.3]);s.circle(130,110,2*rf,.22)
    segments(s,[l for l in f['sharp']+f['silhouette'] if max(math.hypot(*p) for p in l)<15],E)
    s.center((51,110),(89,110));s.center((99,110),(209,110),anchors=[(130,110)]);s.center((130,31),(130,145),anchors=[(130,110)]);s.center((130,157),(130,189))
    s.vd(95,105,115,109.4,109.4,wrong('key_width','5±0,05','6±0,05'))
    s.hd(109.4,146,153,110,110,wrong('key_floor','18,3±0,05','19,3±0,05'))
    # Axial section plane X=0, observer +X; top end xdir -X so view direction on end is right.
    for y in (28,192):
        s.line((130,y-2.5),(130,y+2.5),.65);s.line((121,y),(130,y),.22);s.arrow(130,y,1 if mutation!='wrong_trace' else -1,0);s.text(116,y+(-2 if y<100 else 10),'А',7)
    s.text(290,20,'А-А',4 if mutation=='small_label' else 7)
    # True CAD section hatching only within root; conventional uncut teeth aligned
    # with section as required by GOST 2.402. No fake individual tooth profile.
    for loop in closed_loops(a['section']):hatching(s,loop,mutation)
    for sign in (-1,1):
        for r,w in ((ra,.6),(rf,.6)):
            y=110-2*sign*r;s.line((282,y),(298,y),w)
        y=110-2*sign*rp;s.center((282,y),(298,y))
        # Actual bore straight boundaries, not the flipped keyway.
        s.line(A((0,sign*8)),A((8,sign*8)),.6)
        for x in (282,298):s.line((x,110-2*sign*8),(x,110-2*sign*ra),.6)
    s.center((273,110),(307,110))
    s.vd(260,110-2*ra,110+2*ra,282,282,'⌀73,282*')
    s.hd(282,298,31,110-2*ra,110-2*ra,wrong('width','8±0,05','9±0,05'),short=True)
    s.vd(320,94,126,298,298,'⌀16H7',dev=('+0,018' if mutation!='fit' else '+0,021',''))
    s.rough(284,126,'1,6')
    # Local true end-face tooth profile from STEP (not the conventional circles).
    q=E((rp*math.cos(ph),rp*math.sin(ph)));s.circle(*q,10,.22)
    s.line((q[0]+7,q[1]-math.sqrt(51)),(220,92),.22);s.line((220,92),(238,92),.22);s.text(229,90,'Б',7)
    s.text(150,274,'Б (10:1)',7)
    for row in top:
        for v,w in zip(row,row[1:]):
            cr=clipseg(rotor(v),rotor(w),(rf-.6,-4.8,ra+.5,4.8))
            if cr:
                fn=lambda q:(150+10*q[1],330-10*(q[0]-rf))
                s.line(fn(cr[0]),fn(cr[1]),.6)
    # Local actual flank Ra, address from actual profile at pitch circle.
    theta=ph+math.pi/(2*Z);tip=D((rp*math.cos(theta),rp*math.sin(theta)))
    s.line(tip,(210,289),.22);s.line((210,289),(241,289),.22);dx,dy=tip[0]-210,tip[1]-289;d=math.hypot(dx,dy);s.arrow(*tip,dx/d,dy/d);s.rough(210,289,'3,2')
    s.text(150,347,'Фактический торцевой профиль STEP',3.3)
    # Strict three-part table geometry per GOST 2.403-75 figs. 3-4.
    rows=[
      ('Модуль нормальный','m','2'),
      ('Число зубьев','z',wrong('teeth','30','31')),
      ('Угол наклона','β',wrong('beta','30°','31°')),
      ('Направление линии зуба','',wrong('hand','Правое','Левое')),
      ('Нормальный исходный контур','','Не определён'),
      ('Угол профиля нормальный','α','20°'),
      ('Коэф. высоты головки','h*a','1'),
      ('Коэф. граничной высоты','h*l','-'),
      ('Коэф. радиуса переходной','ρ*f','-'),
      ('Коэф. радиального зазора','c*','0,25*'),
      ('Коэффициент смещения','x','0*'),
      ('Степень точности, сопряжение','','Не назначены'),
      ('Контроль толщины зубьев','','Не назначен'),
      ('Контроль по нормам точности','','Не назначен'),
      ('Делительный диаметр','d','69,282*'),
      ('Основной диаметр','db','63,870*'),
      ('Диаметр впадин','df','64,282*'),
      ('Осевой шаг','px','12,566*'),
      ('Ход зуба','pz','376,991*'),
      ('Поворот торцевого профиля','','7,6394°*')]
    x0,x1,x2,x3=455,520,530,565;y0=28;rh=10;y1=y0+rh*len(rows)
    for x in (x0,x1,x2,x3):s.line((x,y0),(x,y1),.6 if x in (x0,x3) else .22)
    for i in range(len(rows)+1):
        w=.6 if i in (0,12,14,len(rows)) else .22
        if mutation=='wrong_table_divider' and i==12:w=.22
        s.line((x0,y0+i*rh),(x3,y0+i*rh),w)
    for i,(label,symbol,val) in enumerate(rows):
        y=y0+i*rh+6.6;s.text(x0+2,y,label,3.0,False);s.text((x1+x2)/2,y,symbol,3.0);s.text((x2+x3)/2,y,val,3.0)
    s.rough(540,20,'6,3');s.text(567,16,'(',4);s.text(586,16,')',4);s.line((572,13),(575,18),.22);s.line((575,18),(581,7),.22)
    notes=[(311,'* Размеры для справок.'),
           (318,'1. Венец изображён условно по ГОСТ 2.402-68.'),
           (325,'2. Эвольвентно-винтовые боковые поверхности модели;'),
           (332,'    впадины круговые, переходная кривая не воспроизведена.'),
           (339,'3. Фаски зубьев, исходный контур и нормы точности'),
           (346,'    не назначены. Сопряжение не проверено.'),
           (353,'4. Учебная геометрия. Не для производства.')]
    for y,text in notes:s.text(404,y,text,3.0,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Колесо косозубое',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass,designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0133.step',ROOT/'SPURV-0133.pdf')
