"""Exact user authority: dynamic control plane, nominal diameter and taper limits."""
import math,re
from fractions import Fraction as F
from eccentric_bush_live_contract import deviation,parse_number,one_line
from conical_sleeve_live_geometry import exact_taper,layout
NAME='Втулка коническая';MODE='diameter_at_fixed_plane'
FIELDS=('depth','flange_length','length','flange','bore','counter','control_diameter')
LABELS={'depth':'глубина нижней расточки','flange_length':'осевая длина бурта','length':'общая длина','flange':'наружный диаметр бурта','bore':'диаметр сквозного отверстия','counter':'диаметр нижней расточки','control_diameter':'диаметр в подтверждённом контрольном сечении'}
REQ={'step_sha256','designation','revision','source','material','title','mode','plane_from_flange_mm','diameter_at_plane_mm','taper_limits','deviations','cone_ra','general_ra'}
def number(v,decimals):
    if type(v) not in (int,float) or not math.isfinite(v) or v<=0:raise ValueError('Нужно положительное конечное число.')
    f=F(str(v))
    if (f*10**decimals).denominator!=1:raise ValueError('Недопустимая точность номинала.')
    return f
def taper_limit(v):
    if not isinstance(v,str) or not re.fullmatch(r'0[,.][0-9]{1,5}',v):raise ValueError('Предельное C — десятичная строка 0,… до 5 знаков.')
    a=F(v.replace(',','.'))
    if not 0<a<1:raise ValueError('Предельное C должно быть положительным и меньше 1.')
    return a
def control_nominal(g,p):
    z,h,H,R,b,c,r0,r1=map(lambda x:F(str(x)),g['size']);p=number(p,2)
    if not max(F(15),h+5)<=p<=min(F(30),H-5):raise ValueError('Контрольное сечение вне допустимой компоновки.')
    d=r0-(p-h)*exact_taper(g)
    if (d*1000).denominator!=1:raise ValueError('В контрольной плоскости номинал не представляется точно с 3 знаками.')
    return d
def validate(g,r):
    if set(r)!=REQ:raise ValueError('CONE_LIVE_REQ: отсутствующие или лишние требования; ручная ветка.')
    if r['step_sha256']!=g['step_sha256']:raise ValueError('CONE_PAIR: SHA-256 не совпадает с текущей моделью.')
    if not all(one_line(r[k]) for k in ('designation','revision','source','material','title')):raise ValueError('CONE_LIVE_REQ: нужны непустые однострочные реквизиты.')
    if r['title']!=NAME or r['mode']!=MODE:raise ValueError('CONE_LIVE_REQ: иное наименование/другая схема конусности требует ручной ветки.')
    if not re.fullmatch(r'[A-Za-zА-Яа-яЁё0-9]{1,3}',r['revision']):raise ValueError('CONE_LIVE_REQ: ревизия 1–3 буквы/цифры.')
    actual=control_nominal(g,r['plane_from_flange_mm'])
    if number(r['diameter_at_plane_mm'],3)!=actual:raise ValueError('CONE_CONTROL: заданный диаметр не совпадает с STEP.')
    if g.get('control',{}).get('plane_from_flange_mm')!=r['plane_from_flange_mm'] or abs(g['control']['diameter_at_plane_mm']-float(actual))>1e-6:raise ValueError('CONE_CONTROL: нет измерения в указанной плоскости.')
    if not isinstance(r['taper_limits'],list) or len(r['taper_limits'])!=2:raise ValueError('CONE_LIMIT: два предельных значения конусности.')
    c0,c1=map(taper_limit,r['taper_limits']);nom_taper=exact_taper(g)
    if not c0<nom_taper<c1:raise ValueError('CONE_LIMIT: фактическая номинальная конусность не входит в подтверждённый интервал.')
    if not isinstance(r['deviations'],dict) or set(r['deviations'])!=set(FIELDS):raise ValueError('CONE_LIVE_TOL: нужны все семь адресов, без лишних.')
    z,h,H,R,b,c,r0,r1=map(lambda x:F(str(x)),g['size'])
    dims=dict(zip(FIELDS,(z,h,H,R,b,c,actual)));lim={}
    for k,v in dims.items():
        lo,hi=deviation(r['deviations'][k]);lim[k]=(v+lo,v+hi)
    for k in ('cone_ra','general_ra'):parse_number(r[k],25)
    p=number(r['plane_from_flange_mm'],2)
    if not (0<lim['depth'][0]<=lim['depth'][1]<lim['flange_length'][0] and lim['flange_length'][1]<p<lim['length'][0] and 0<lim['bore'][0]<=lim['bore'][1]<lim['counter'][0]):
        raise ValueError('CONE_LIMIT: в предельном состоянии исчезают уступ или контрольное сечение.')
    little=lim['control_diameter'][0]-c1*(lim['length'][1]-p)
    big=lim['control_diameter'][1]+c1*(p-lim['flange_length'][0])
    walls=[(little-lim['bore'][1])/2,(lim['flange'][0]-big)/2,(lim['flange'][0]-lim['counter'][1])/2]
    if min(walls)<=0:raise ValueError('CONE_LIMIT: предельное состояние даёт прорыв стенки/исчезновение уступа.')
    layout(g)
    return {'minimum_ideal_cone_wall_limit_mm':float(walls[0]),'minimum_ideal_flange_shoulder_mm':float(walls[1]),'minimum_ideal_counterbore_wall_mm':float(walls[2]),'nominal_taper_ratio':str(nom_taper),'scope':'ideal geometry only, not loads or manufacturing'}
