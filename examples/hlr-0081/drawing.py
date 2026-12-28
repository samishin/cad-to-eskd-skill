"""A2 gear drawing: normative conventional ring plus real STEP tooth enlargement."""
import math,hashlib,functools
import cadquery as cq
from geometry import ROOT,R,views,closed_loops
from sheet_style import S,U,CAP
from form1_layout import form1
from form1_mass import check_mass
from roughness_symbol import general_finish
def E(p):return (145+2*p[0],140-2*p[1])
def A(p):return (278+2*p[0],140-2*p[1])
def D(p):return (145+10*p[1],335-10*(p[0]-41.5))
def mass_contract(s):
    return {'designation':R['designation'],'revision':R['revision'],'stage':'prototype','drawing_kind':'part','source':'calculated','context_ref':'Авторское учебное задание СПУРВ.0081','volume_ref':'STEP, мм³','density_ref':'Учебное значение 7850 кг/м³','volume_mm3':f'{s.Volume():.6f}','density_kg_m3':str(R['density_kg_m3']),'display_unit':'кг','decimal_places':3}
@functools.lru_cache(maxsize=2)
def source_snapshot(path,sha):
    # The cache is revision keyed, never reused for a different input.
    assert hashlib.sha256(path.read_bytes()).hexdigest()==sha
    solid=cq.importers.importStep(str(path)).val();f,a=views(solid)
    assert hashlib.sha256(path.read_bytes()).hexdigest()==sha
    return solid,f,a
def data(step):
    return source_snapshot(step,hashlib.sha256(step.read_bytes()).hexdigest())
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
def lines(s,polys,fn,w=.6):
    for line in polys:
        for a,b in zip(line,line[1:]):s.line(fn(a),fn(b),w)
def render(step,pdf,mutation=None):
    solid,f,a=data(step);s=S(pdf);s.c.setTitle('СПУРВ.0081 - Колесо зубчатое')
    s.rect(20,5,589,415,.6)
    # ГОСТ 2.402: conventional end view of external gear (not 44 drawn teeth).
    s.circle(145,140,92,.6)
    s.circle(145,140,88,.22,dash=None if mutation=='pitch_continuous' else [7,1.3,1,1.3])
    s.circle(145,140,83,.22)
    # Preserve the actual projected hub/through-bore/keyway edges, not a circle guessed from metadata.
    hlr=f['sharp']+f['silhouette']
    lines(s,[l for l in hlr if max(math.hypot(*p) for p in l)<30],E)
    s.center((45,140),(245,140),anchors=[(145,140)])
    s.center((145,40),(145,240),anchors=[(145,140)])
    # True keyway plus bore; width and diametral distance to floor from opposite nominal bore edge.
    s.vd(107,134,146,119.4,119.4,'6±0,05')
    s.hd(119.4,165,174,140,140,'22,8±0,05')
    # Section mark on end view: physical plane X=0; look toward negative X (screen +u).
    for y in (40,240):
        s.line((145,y-2.5),(145,y+2.5),.65)
        s.line((136,y),(145,y),.22);s.arrow(145,y,1 if mutation!='wrong_trace' else -1,0);s.text(132,y-4 if y<140 else y+11,'А',7)
    s.text(302,17,'А-А',7)
    # True longitudinal material intersection; standard requires teeth left unhatched.
    for loop in closed_loops(a['section']):
        p=[A(q) for q in loop];path=s.c.beginPath();path.moveTo(*s.p(*p[0]))
        for q in p[1:]:path.lineTo(*s.p(*q))
        path.close();s.c.saveState();s.c.clipPath(path,stroke=0,fill=0)
        if mutation!='hatched_tooth':
            cp=s.c.beginPath();cp.rect(*s.p(274,223),56*U,166*U);s.c.clipPath(cp,stroke=0,fill=0)
        for k in range(0,1015,4):s.line((k,0),(k-420,420),.22)
        s.c.restoreState()
        for x,y in zip(p,p[1:]):s.line(x,y,.6)
    # Actual cut passes through actual opposing teeth, profile convention aligns those teeth.
    # Root contours spanned full width in section; pitch lines thin dash-dot.
    for y in (57,223):s.line((278,y),(306,y),.6)
    for y in (52,228):s.center((278,y),(306,y))
    s.center((267,140),(337,140),anchors=[(302,140)])
    ax=lambda z:278+2*z;by=lambda r:140-2*r
    s.vd(262,by(46),by(-46),ax(0),ax(0),'⌀92±0,1')
    s.vd(346,by(25),by(-25),ax(24),ax(24),'⌀50±0,1')
    s.vd(363,by(10),by(-10),ax(23),ax(23),'⌀20H7',('(+0,021)' if mutation!='wrong_fit' else '(+0,033)',''))
    s.hd(ax(0),ax(14),32,by(46),by(46),'14±0,05')
    s.hd(ax(0),ax(24),253,by(-46),by(-25),'24±0,1')
    s.leader(A((23.5,10.5)),(342,101),(373,101),'1±0,1×45°±1°',3.3)
    s.text(361,107,'2 фаски',3.3)
    # Local bore roughness on actual cylindrical boundary.
    s.leader(A((10,-10)),(293,151),(320,151),'',arrow=True);s.rough(293,151,'1,6')
    # Enlarged actual tooth profile: designated local area on end view.
    s.c.setLineWidth(.22*U);s.c.roundRect(*s.p(223,152),19*U,24*U,3*U,stroke=1,fill=0)
    s.leader((242,128),(249,120),(256,120),'Б',7,False)
    s.text(134,275,'Б',7);s.text(153,275,'(10:1)',3.5)
    # Crop only the actual top end silhouette around one tooth; not an invented contour.
    df=D if mutation!='detail_wrong_scale' else lambda p:(145+8*p[1],335-8*(p[0]-41.5))
    for pol in hlr:
        for x,y in zip(pol,pol[1:]):
            cr=clipseg(x,y,(41,-4.5,47,4.5))
            if cr:s.line(df(cr[0]),df(cr[1]),.6)
    # The model flanks actually touch the pitch circle at ±pi/(2z). Local pitch arc thin.
    samples=[(44*math.cos(-.09+.18*j/40),44*math.sin(-.09+.18*j/40)) for j in range(41)]
    s.c.setDash([7*U,1.3*U,1*U,1.3*U]);s.c.setLineWidth(.22*U);pp=s.c.beginPath();pp.moveTo(*s.p(*D(samples[0])))
    for xy in samples[1:]:pp.lineTo(*s.p(*D(xy)))
    s.c.drawPath(pp);s.c.setDash()
    # Local Ra on the actual involute flank, computed at pitch circle by definition.
    ang=math.pi/(2*44);tip=D((44*math.cos(ang),44*math.sin(ang)))
    s.leader(tip,(205,294),(232,294),'',arrow=True)
    s.rough(205,294,'3,2' if mutation!='wrong_ra' else '6,3')
    s.text(148,353,'Эвольвентные участки модели',3.5)
    # 3-part gear parameter table; non-production omissions are explicit.
    s.text(487,39,'Параметры зубчатого венца',4.5)
    x0,x1,x2=385,498,580;rows=[
      ('Модуль m, мм','2'),
      ('Число зубьев z','44' if mutation!='wrong_teeth' else '45'),
      ('Угол профиля','20°' if mutation!='wrong_alpha' else '21°'),
      ('Угол наклона зуба','0°'),
      ('Коэффициент высоты головки','1'),
      ('Коэффициент радиального зазора','0,25'),
      ('Коэффициент смещения x','0'),
      ('Исходный контур','Учебный, см. ТТ'),
      ('Степень точности, сопряжение','Не назначены'),
      ('Учебный контроль W5, мм','27,75...27,85'),
      ('Число зубьев для W','5'),
      ('Делительный диаметр d, мм','88'),
      ('Основной диаметр db*, мм','82,693'),
      ('Диаметр впадин df*, мм','83')]
    y0=45;rowh=10.4;y1=y0+rowh*len(rows)
    for x in (x0,x1,x2):s.line((x,y0),(x,y1),.6 if x in (x0,x2) else .22)
    for j in range(len(rows)+1):
        y=y0+j*rowh;s.line((x0,y),(x2,y),.6 if j in (0,9,11,len(rows)) else .22)
    for j,(l,r) in enumerate(rows):
        yy=y0+j*rowh+7;s.text(x0+3,yy,l,3.3,False);s.text((x1+x2)/2,yy,r,3.3)
    s.text(386,y1+7,'* Справочные размеры модели.',3.1,False)
    general_finish(s,tip=(524,22),bracket_tip=(574,20),value='Ra 6,3' if mutation!='rough_wrong_value' else 'Ra 9,9',brackets=(565,586,17),main_scale=1. if mutation=='rough_general_unscaled' else 1.5,bracket_scale=1.5 if mutation=='rough_bracket_oversized' else 1.)
    # Technical requirements: explicitly incomplete gear control authority.
    for yy,txt in [(289,'1. Модель зуба эвольвентная, профиль представлен сплайном.'),
                   (297,'    Переходная кривая у впадины не назначена.'),
                   (305,'2. Ra 3,2 на всех боковых поверхностях зубьев.'),
                   (313,'3. Кромки зубьев притупить до 0,2 мм. Заусенцы удалить.'),
                   (321,'4. W5 — учебный интервал, не степень точности.'),
                   (329,'    Исходный контур и комплекс контроля не утверждены.'),
                   (337,'5. Не для производства. Учебное задание.')]:
        s.text(405,yy,txt,3.2,False)
    old=s.text;s.text=lambda x,y,w,k=3.45,center=True:old(x,y,w,k*CAP,center)
    form1(s,designation=R['designation'],name='Колесо зубчатое',material=R['material'],scale='2:1',page_format='А2',revision='01',mass_display=check_mass(mass_contract(solid),designation=R['designation'],revision=R['revision'])['display'])
    s.finish()
if __name__=='__main__':render(ROOT/'SPURV-0081.step',ROOT/'SPURV-0081.pdf')
