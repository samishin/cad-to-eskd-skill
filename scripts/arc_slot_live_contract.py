"""Address-level requirements for two actual swept slots; no functional fit inference."""
import math,re
from fractions import Fraction as F
from eccentric_bush_live_contract import deviation,parse_number,one_line
NAME='Плита поворотная'
SCOPE='educational_numeric_only_grouped_surface_ra_no_fits_gdt_treatment'
ORIENT='top_from_plus_Z_flat_plus_X_S1_from_plus_X_S2_from_minus_X_counterbores_plus_Z'
SIZE=('outer_dia','thickness','flat_x','center_dia','chamfer','chamfer_angle_deg')
SLOTS=('radius','width','start_deg','span_deg')
PORTS=('x','y','bore','counter','depth')
RA=('center_bore','S1_wall','S2_wall','P3_all_hole_surfaces','P4_all_hole_surfaces','general')
REQ={'step_sha256','designation','revision','source','title','material','functional_scope','orientation','nominals','size_deviations','slot_deviations','port_deviations','roughness'}
def nominals(g):return {'size':{**g['size_mm'],'chamfer_angle_deg':45.},'slots':{p['id']:{k:p[k] for k in SLOTS} for p in g['slots']},'ports':{p['id']:{k:p[k] for k in PORTS} for p in g['ports']}}
def valid_numbers(v):
    if isinstance(v,dict):return all(valid_numbers(t) for t in v.values())
    return type(v) in (int,float) and math.isfinite(v)
def dist_arc(x,y,r,start,span):
    a=math.degrees(math.atan2(y,x))%360;rho=math.hypot(x,y)
    if start<=a<=start+span:return abs(rho-r)
    return min(math.hypot(x-r*math.cos(math.radians(t)),y-r*math.sin(math.radians(t))) for t in (start,start+span))
def validate(g,r):
    if set(r)!=REQ or r['step_sha256']!=g['step_sha256']:raise ValueError('ARC_REQ: неизвестные/неполные поля или другая ревизия.')
    if r['title']!=NAME or r['functional_scope']!=SCOPE or r['orientation']!=ORIENT:raise ValueError('Подтвердите узкий профиль и ориентацию; иные требования ручные.')
    if not all(one_line(r[k]) for k in ('designation','revision','source','title','material')) or not re.fullmatch('[A-Za-zА-Яа-я0-9]{1,3}',r['revision']):raise ValueError('Неполные реквизиты.')
    n=nominals(g)
    if not valid_numbers(r['nominals']) or r['nominals']!=n:raise ValueError('ARC_REQ: номинальные адреса не совпали с STEP.')
    if not isinstance(r['roughness'],dict) or set(r['roughness'])!=set(RA):raise ValueError('Нужны все адресные группы Ra.')
    for x in r['roughness'].values():parse_number(x,25)
    def interval(vals,dev,fields,symmetric):
        if not isinstance(dev,dict) or set(dev)!=set(fields):raise ValueError('Не совпал набор размерных адресов.')
        ds={k:deviation(v) for k,v in dev.items()}
        if any(ds[k][0]!=-ds[k][1] for k in symmetric):raise ValueError('Координаты/углы/габариты только симметричные.')
        lo={k:float(F(str(vals[k]))+ds[k][0]) for k in fields};hi={k:float(F(str(vals[k]))+ds[k][1]) for k in fields};dd={k:float(max(abs(ds[k][0]),abs(ds[k][1]))) for k in fields}
        return lo,hi,dd
    sl,sh,sd=interval(n['size'],r['size_deviations'],SIZE,('outer_dia','thickness','flat_x','chamfer','chamfer_angle_deg'))
    if not isinstance(r['slot_deviations'],dict) or set(r['slot_deviations'])!={'S1','S2'} or not isinstance(r['port_deviations'],dict) or set(r['port_deviations'])!={'P3','P4'}:raise ValueError('Не совпали адреса пазов/расточек.')
    slots={k:interval(v,r['slot_deviations'][k],SLOTS,('radius','start_deg','span_deg')) for k,v in n['slots'].items()}
    ports={k:interval(v,r['port_deviations'][k],PORTS,('x','y','depth')) for k,v in n['ports'].items()}
    gaps=[sl['outer_dia']/2-sh['flat_x'],sl['flat_x'],sl['center_dia'],sl['chamfer'],sl['thickness']-2*sh['chamfer']]
    if sl['chamfer_angle_deg']<=40 or sh['chamfer_angle_deg']>=50:raise ValueError('Угол фаски вне узкого интервала.')
    # Chamfer angle changes radial width; use maximum radial reach at min angle.
    coremax=sh['center_dia']/2+sh['chamfer']/math.tan(math.radians(sl['chamfer_angle_deg']))
    for k,(lo,hi,dd) in slots.items():
        gaps += [lo['width'],lo['radius']-hi['width']/2-coremax,sl['outer_dia']/2-hi['radius']-hi['width']/2,sl['flat_x']-hi['radius']-hi['width']/2 ]
        if lo['span_deg']<=0 or not 0<lo['start_deg']<hi['start_deg']+hi['span_deg']<360:raise ValueError('Угол дуги вне схемы.')
    a,b=slots.values();gaps.append(b[0]['radius']-b[1]['width']/2-a[1]['radius']-a[1]['width']/2)
    for k,(lo,hi,dd) in ports.items():
        p=n['ports'][k];rho=math.hypot(p['x'],p['y']);shift=math.hypot(dd['x'],dd['y']);rmax=hi['counter']/2
        gaps += [rho-shift-rmax-coremax,sl['outer_dia']/2-rho-shift-rmax,sl['flat_x']-hi['x']-rmax,lo['bore'],lo['counter']-hi['bore'],lo['depth'],sl['thickness']-hi['depth']]
        for kk,(l,h,d) in slots.items():
            s=n['slots'][kk];arcshift=d['radius']+h['radius']*math.radians(d['start_deg']+d['span_deg'])
            gaps.append(dist_arc(p['x'],p['y'],s['radius'],s['start_deg'],s['span_deg'])-rmax-h['width']/2-shift-arcshift)
    p,q=n['ports'].values();a,b=ports.values()
    gaps.append(math.dist((p['x'],p['y']),(q['x'],q['y']))-math.hypot(a[2]['x'],a[2]['y'])-math.hypot(b[2]['x'],b[2]['y'])-a[1]['counter']/2-b[1]['counter']/2)
    if min(gaps)<=0:raise ValueError('ARC_LIMIT: потеря перемычки/длины/глубины; ручная ветка.')
    return {'min_conservative_gap_mm':min(gaps),'linear_and_angular_independent_limits_only':True,'scope':'no functional position, fits, GDT, treatment or manufacturing'}
