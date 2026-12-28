"""Explicit numeric educational contract; no implied fit, GD&T, surface method or loads."""
import math,re
from fractions import Fraction as F
from eccentric_bush_live_contract import deviation,parse_number,one_line
NAME='Пластина присоединительная'
SCOPE='educational_numeric_only_grouped_surface_ra_no_fits_gdt_treatment'
ORIENT='top_plus_Z_X_right_from_midplane_Y_up_from_midplane_K1K3_same_negative_Y_K2_positive_Y'
SIZE=('length','width','thickness','corner_cut','corner_angle_deg')
SEAT=('x','y','step_d','step_depth','sphere_r','sphere_depth')
PORTS=('x','y','bore','sink','angle_deg')
RA=('sphere','step_floor','general')
REQ={'step_sha256','designation','revision','source','title','material','functional_scope','orientation','nominals','size_deviations','seat_deviations','port_deviations','roughness'}
def nominals(g):return {'size':g['size_mm'],'seat':g['seat'],'ports':{p['id']:{k:p[k] for k in PORTS} for p in g['ports']}}
def valid_numbers(v):
    if isinstance(v,dict):return all(valid_numbers(t) for t in v.values())
    return type(v) in (int,float) and math.isfinite(v)
def validate(g,r):
    if set(r)!=REQ or r['step_sha256']!=g['step_sha256']:raise ValueError('SPHERICAL_REQ: неизвестные/неполные поля или другая ревизия.')
    if r['title']!=NAME or r['functional_scope']!=SCOPE or r['orientation']!=ORIENT:raise ValueError('Подтвердите узкий профиль и ориентацию; иные требования ручные.')
    if not all(one_line(r[k]) for k in ('designation','revision','source','title','material')) or not re.fullmatch('[A-Za-zА-Яа-яЁё0-9]{1,3}',r['revision']):raise ValueError('Неполные реквизиты.')
    n=nominals(g)
    if not valid_numbers(r['nominals']) or r['nominals']!=n:raise ValueError('SPHERICAL_REQ: номинальные адреса не совпали с STEP.')
    if not isinstance(r['roughness'],dict) or set(r['roughness'])!=set(RA):raise ValueError('Нужны все адресные группы Ra: сфера, плоскость ступени и остальные поверхности.')
    for x in r['roughness'].values():parse_number(x,25)
    def interval(vals,dev,fields):
        if not isinstance(dev,dict) or set(dev)!=set(fields):raise ValueError('Не совпал набор размерных адресов.')
        ds={k:deviation(v) for k,v in dev.items()}
        if any(ds[k][0]!=-ds[k][1] for k in fields):raise ValueError('В данном профиле подтверждаются только симметричные отклонения; иные варианты ручные.')
        return {k:float(F(str(vals[k]))+ds[k][0]) for k in fields},{k:float(F(str(vals[k]))+ds[k][1]) for k in fields},{k:float(ds[k][1]) for k in fields}
    sl,sh,sd=interval(n['size'],r['size_deviations'],SIZE)
    a,b,d=interval(n['seat'],r['seat_deviations'],SEAT)
    if set(r['port_deviations'])!=set(n['ports']):raise ValueError('Не совпали адреса отверстий.')
    p={k:interval(v,r['port_deviations'][k],PORTS) for k,v in n['ports'].items()}
    # Fail closed before any trigonometry, even if a serialized geometry receipt is forged.
    if any(not (0<sl[k]<=sh[k]) for k in ('length','width','thickness','corner_cut')):raise ValueError('SPHERICAL_LIMIT: неположительный габарит/скос.')
    if sl['corner_cut']>=min(sl['length'],sl['width']):raise ValueError('SPHERICAL_LIMIT: скос выходит за габарит.')
    if any(not (0<a[k]<=b[k]) for k in ('step_d','step_depth','sphere_r','sphere_depth')):raise ValueError('SPHERICAL_LIMIT: неположительный сферический/ступенчатый размер.')
    for lo,hi,dd in p.values():
        if not (0<lo['angle_deg']<=hi['angle_deg']<180):raise ValueError('SPHERICAL_LIMIT: угол зенковки вне (0,180) до тангенса.')
        if any(not (0<lo[k]<=hi[k]) for k in ('bore','sink')):raise ValueError('SPHERICAL_LIMIT: неположительный диаметр.')
    if not(40<sl['corner_angle_deg']<=sh['corner_angle_deg']<50):raise ValueError('Угол угла вне класса.')
    if not(0<a['sphere_depth']<=b['sphere_depth']<a['sphere_r']):raise ValueError('Глубина сферы вне класса.')
    mouth=math.sqrt(2*b['sphere_r']*b['sphere_depth']-b['sphere_depth']**2)
    gap=[a['step_d']/2-mouth,sl['thickness']-b['step_depth']-b['sphere_depth'],a['step_depth'],a['sphere_depth']]
    def rectangle(xlo,xhi,ylo,yhi,rr):
        # Conservative chamfer envelope: both legs covered by square bound.
        corner=max(sh['corner_cut'],sh['corner_cut']/math.tan(math.radians(sl['corner_angle_deg'])),sh['corner_cut']*math.tan(math.radians(sh['corner_angle_deg'])))
        return [sl['length']/2-max(abs(xlo),abs(xhi))-rr,sl['width']/2-max(abs(ylo),abs(yhi))-rr,
                sl['length']/2+sl['width']/2-corner-xhi-yhi-math.sqrt(2)*rr]
    gap+=rectangle(a['x'],b['x'],a['y'],b['y'],b['step_d']/2)
    for k,(lo,hi,dd) in p.items():
        hmax=(hi['sink']-lo['bore'])/2/math.tan(math.radians(lo['angle_deg']/2))
        gap += [lo['bore'],lo['sink']-hi['bore'],sl['thickness']-hmax]
        gap += rectangle(lo['x'],hi['x'],lo['y'],hi['y'],hi['sink']/2)
        q=n['ports'][k];s=n['seat'];gap.append(math.dist((q['x'],q['y']),(s['x'],s['y']))-math.hypot(dd['x'],dd['y'])-math.hypot(d['x'],d['y'])-hi['sink']/2-b['step_d']/2)
    for i,k in enumerate(p):
        for j,l in enumerate(p):
            if j<=i:continue
            u,v=n['ports'][k],n['ports'][l];a0,b0,d0=p[k];a1,b1,d1=p[l]
            gap.append(math.dist((u['x'],u['y']),(v['x'],v['y']))-math.hypot(d0['x'],d0['y'])-math.hypot(d1['x'],d1['y'])-b0['sink']/2-b1['sink']/2)
    # Layout expects B-B cuts both negative-Y holes and no seat; C-C cuts positive-Y hole and ring only.
    gap += [a['y']-p['K1'][1]['y']-b['step_d']/2,p['K2'][0]['y']-b['y']-mouth,a['step_d']/2-(p['K2'][1]['y']-a['y'])]
    if min(gap)<=0:raise ValueError('SPHERICAL_LIMIT: потеря перемычки/глубины/положения разреза; ручная ветка.')
    return {'min_conservative_gap_mm':min(gap),'linear_and_angular_independent_limits_only':True,'scope':'no functional position, fits, GDT, treatment or manufacturing'}
