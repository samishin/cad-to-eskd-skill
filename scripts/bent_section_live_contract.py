"""Independent polar-address authority; no inferred material, fits, GDT or treatments."""
import math,re
from fractions import Fraction as F
from eccentric_bush_live_contract import deviation,parse_number,one_line
NAME='Диск переходный'
SCOPE='educational_numeric_only_no_fit_gdt_or_treatment'
ORIENT='top_from_plus_Z_P1_minus_X_P2_positive_Y_alpha_from_plus_X'
SIZE=('diameter','thickness')
RA=('P1_bore','P2_bore','P2_counter','P2_shoulder','P2_floor','general')
REQ={'step_sha256','designation','revision','source','title','material','functional_scope','orientation','size_deviations','port_nominals','port_deviations','roughness'}
def fields(p):return ('radius','bore') if p['id']=='P1' else ('radius','angle_deg','bore','depth','counter','counter_depth')
def port_nominals(g):return {p['id']:{k:v for k,v in p.items() if k!='id'} for p in g['port_addresses']}
def addresses(g):return {'size':dict(zip(SIZE,g['size_mm'])),'ports':port_nominals(g)}
def validate(g,r):
    if set(r)!=REQ or r['step_sha256']!=g['step_sha256']:raise ValueError('BENT_REQ: неизвестные/неполные поля или другая ревизия.')
    if r['title']!=NAME or r['functional_scope']!=SCOPE or r['orientation']!=ORIENT:raise ValueError('Подтвердите ограниченный учебный профиль и ориентацию.')
    if not all(one_line(r[k]) for k in ('designation','revision','source','title','material')) or not re.fullmatch('[A-Za-zА-Яа-я0-9]{1,3}',r['revision']):raise ValueError('Неполные реквизиты.')
    if not isinstance(r['port_nominals'],dict) or any(not isinstance(q,dict) or any(k!='termination' and (type(v) not in (int,float) or not math.isfinite(v)) for k,v in q.items()) for q in r['port_nominals'].values()) or r['port_nominals']!=port_nominals(g):raise ValueError('BENT_REQ: номинальные адреса, угол или окончания не совпали с STEP.')
    if not isinstance(r['size_deviations'],dict) or set(r['size_deviations'])!=set(SIZE) or not isinstance(r['port_deviations'],dict) or set(r['port_deviations'])!={'P1','P2'} or not isinstance(r['roughness'],dict) or set(r['roughness'])!=set(RA):raise ValueError('Все адресные размерные требования и Ra обязательны.')
    for x in r['roughness'].values():parse_number(x,25)
    sd={k:deviation(v) for k,v in r['size_deviations'].items()}
    if any(a!=-b for a,b in sd.values()):raise ValueError('Габаритные допуски только симметричные.')
    n=dict(zip(SIZE,g['size_mm']));lo={k:float(F(str(n[k]))+sd[k][0]) for k in SIZE};hi={k:float(F(str(n[k]))+sd[k][1]) for k in SIZE}
    gaps=[];bounds=[]
    for p in g['port_addresses']:
        d=r['port_deviations'][p['id']]
        if not isinstance(d,dict) or set(d)!=set(fields(p)):raise ValueError('Не совпал набор адресов '+p['id'])
        ds={k:deviation(v) for k,v in d.items()}
        for k in ('radius','angle_deg'):
            if k in ds and ds[k][0]!=-ds[k][1]:raise ValueError('Полярная координата только симметричная.')
        l={k:float(F(str(p[k]))+ds[k][0]) for k in d};h={k:float(F(str(p[k]))+ds[k][1]) for k in d}
        R=h.get('counter',h['bore'])/2;gaps += [lo['diameter']/2-h['radius']-R,l['radius']-R,l['bore']]
        if p['id']=='P2':
            gaps += [lo['thickness']-h['depth'],l['depth']-h['counter_depth'],l['counter']-h['bore'],l['counter_depth']]
            if not 0<l['angle_deg']<h['angle_deg']<90:raise ValueError('Угловой интервал выходит из проверенной четверти.')
        bounds.append((l,h,R))
    if min(gaps)<=0:raise ValueError('BENT_LIMIT: потеря стенки, дна, ступени или свободного центра.')
    return {'min_conservative_gap_mm':min(gaps),'P2_angle_interval_deg':[bounds[1][0]['angle_deg'],bounds[1][1]['angle_deg']],'scope':'ideal independent intervals, not functional GD&T or manufacturing'}
