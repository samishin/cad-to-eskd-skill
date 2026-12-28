"""Approved requirement authority only, no inference from CAD."""
from fractions import Fraction as F
import math
from eccentric_bush_live_contract import deviation,parse_number,one_line
NAME='Фланец индексируемый'
ORIENT='positive_Z_pin_plus_X_CCW'
REQ={'step_sha256','designation','revision','source','title','material','orientation','group_nominals','deviations','roughness'}
FIELDS=('outer','thickness','bore','pin_diameter','pin_radius','G1_diameter','G1_pcd','G1_phase','G2_diameter','G2_pcd','G2_phase')
RA=('bore','pin','G1','G2','general')
GROUP_FIELDS=('count','diameter_mm','pcd_mm','phase_deg')
def group_nominals(g):return {k:{f:q[f] for f in GROUP_FIELDS} for k,q in g['groups'].items()}
def nominals(g):
    a,b=g['groups']['G1'],g['groups']['G2']
    return dict(zip(FIELDS,(g['outer_diameter_mm'],g['thickness_mm'],g['bore_diameter_mm'],g['pin_diameter_mm'],g['pin_radius_mm'],a['diameter_mm'],a['pcd_mm'],a['phase_deg'],b['diameter_mm'],b['pcd_mm'],b['phase_deg'])))
def validate(g,r):
    if set(r)!=REQ or r['step_sha256']!=g['step_sha256']:raise ValueError('POLAR_REQ: неподдерживаемые поля или другая ревизия.')
    if r['title']!=NAME or r['orientation']!=ORIENT:raise ValueError('Подтвердите обозначенное направление и наименование.')
    if not all(one_line(r[k]) for k in ('designation','revision','source','title','material')) or len(r['revision'])!=2:raise ValueError('POLAR_REQ: однострочные поля/ревизия.')
    if not isinstance(r['group_nominals'],dict) or set(r['group_nominals'])!={'G1','G2'} or any(not isinstance(q,dict) or set(q)!=set(GROUP_FIELDS) or any(type(v) not in (int,float) or not math.isfinite(v) for v in q.values()) for q in r['group_nominals'].values()) or r['group_nominals']!=group_nominals(g):
        raise ValueError('POLAR_REQ: подтверждённые номинальные угловые адреса/PCD и количество не совпали с текущим STEP.')
    if set(r['deviations'])!=set(FIELDS) or set(r['roughness'])!=set(RA):raise ValueError('POLAR_REQ: все адресные требования обязательны.')
    d={k:deviation(v) for k,v in r['deviations'].items()}
    for k in ('G1_phase','G2_phase'):
        lo,hi=d[k]
        if lo!=-hi or not 0<hi<=F(1,2):raise ValueError('Поддерживается симметричный индивидуальный допуск каждого угла от номинала до ±0,5°.')
    for v in r['roughness'].values():parse_number(v,25)
    n=nominals(g);lo={k:float(F(str(n[k]))+d[k][0]) for k in FIELDS};hi={k:float(F(str(n[k]))+d[k][1]) for k in FIELDS}
    if min(lo[k] for k in FIELDS if not k.endswith('phase'))<=0:raise ValueError('Отрицательные размеры.')
    # Conservative interval lower limit: annular separation + any angle within each independently specified pattern.
    limit=[lo['outer']/2-hi['G1_pcd']/2-hi['G1_diameter']/2,
           lo['G1_pcd']/2-hi['G2_pcd']/2-(hi['G1_diameter']+hi['G2_diameter'])/2,
           lo['pin_radius']-hi['bore']/2-hi['pin_diameter']/2,
           lo['G2_pcd']/2-hi['pin_radius']-(hi['G2_diameter']+hi['pin_diameter'])/2]
    for k in ('G1','G2'):
        q=g['groups'][k];limit.append(lo[k+'_pcd']*math.sin(math.radians(q['step_deg']/2-max(abs(d[k+'_phase'][0]),abs(d[k+'_phase'][1]))))-hi[k+'_diameter'])
    if min(limit)<=0:raise ValueError('POLAR_LIMIT: допуски разрушают гарантированную перемычку; ручная ветка.')
    return {'min_conservative_gap_mm':min(limit),'scope':'ideal diameters, radial intervals and individual angular intervals; not strength/technology'}
