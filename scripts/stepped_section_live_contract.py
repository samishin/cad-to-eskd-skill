"""Address-level authority for two-step holes; no inferred fits or GDT."""
import math,re
from fractions import Fraction as F
from eccentric_bush_live_contract import deviation,parse_number,one_line
NAME='Плита переходная'
SCOPE='educational_numeric_only_no_fit_gdt_or_treatment'
SIZE=('length','width','thickness')
RA=('P1_bore','P1_counter','P1_shoulder','P2_bore','P2_counter','P2_shoulder','P2_floor','general')
REQ={'step_sha256','designation','revision','source','title','material','functional_scope','size_deviations','port_nominals','port_deviations','roughness'}
def fields(p):return ('x','y','bore','counter','counter_depth')+(() if p['termination']=='through' else ('depth',))
def port_nominals(g):return {p['id']:{'termination':p['termination'],'depth':p['depth'],**{k:p[k] for k in fields(p)}} for p in g['ports']}
def addresses(g):return {'size':dict(zip(SIZE,g['size_mm'])),'ports':port_nominals(g)}
def validate(g,r):
    if set(r)!=REQ or r['step_sha256']!=g['step_sha256']:raise ValueError('STEPSEC_REQ: неизвестные/неполные поля или другая ревизия.')
    if r['title']!=NAME or r['functional_scope']!=SCOPE:raise ValueError('Подтвердите только числовой учебный профиль без посадок/GD&T/обработки.')
    if not all(one_line(r[k]) for k in ('designation','revision','source','title','material')) or not re.fullmatch('[A-Za-zА-Яа-я0-9]{1,3}',r['revision']):raise ValueError('Неполные реквизиты.')
    if not isinstance(r['port_nominals'],dict) or any(not isinstance(q,dict) or any(k!='termination' and (type(v) not in (int,float) or not math.isfinite(v)) for k,v in q.items()) for q in r['port_nominals'].values()) or r['port_nominals']!=port_nominals(g):raise ValueError('STEPSEC_REQ: номинальные адреса/окончания не совпали с STEP.')
    if not isinstance(r['size_deviations'],dict) or set(r['size_deviations'])!=set(SIZE) or not isinstance(r['port_deviations'],dict) or set(r['port_deviations'])!={'P1','P2'} or not isinstance(r['roughness'],dict) or set(r['roughness'])!=set(RA):raise ValueError('Все адресные размерные требования и Ra обязательны.')
    for x in r['roughness'].values():parse_number(x,25)
    sd={k:deviation(v) for k,v in r['size_deviations'].items()}
    if any(a!=-b for a,b in sd.values()):raise ValueError('Габаритные допуски только симметричные.')
    n=dict(zip(SIZE,g['size_mm']));lo={k:float(F(str(n[k]))+sd[k][0]) for k in SIZE};hi={k:float(F(str(n[k]))+sd[k][1]) for k in SIZE}
    rows=[];gaps=[]
    for p in g['ports']:
        d=r['port_deviations'][p['id']]
        if not isinstance(d,dict) or set(d)!=set(fields(p)):raise ValueError('Не совпал набор адресов '+p['id'])
        ds={k:deviation(v) for k,v in d.items()}
        for k in ('x','y'):
            if ds[k][0]!=-ds[k][1]:raise ValueError('Координаты только симметричные.')
        p_lo={k:float(F(str(p[k]))+ds[k][0]) for k in d};p_hi={k:float(F(str(p[k]))+ds[k][1]) for k in d}
        R=p_hi['counter']/2
        gaps += [p_lo['x']-R,p_lo['y']-R,lo['length']-p_hi['x']-R,lo['width']-p_hi['y']-R,p_lo['counter']-p_hi['bore'],p_lo['bore']]
        if p['termination']=='blind':
            gaps += [lo['thickness']-p_hi['depth'],p_lo['depth']-p_hi['counter_depth']]
        else:gaps.append(lo['thickness']-p_hi['counter_depth'])
        rows.append((p_lo,p_hi,R))
    a,b=rows
    gaps += [b[0]['x']-a[1]['x']-a[2]-b[2],b[0]['y']-a[1]['y']]
    if min(gaps)<=0:raise ValueError('STEPSEC_LIMIT: потеря дна, ступени или свободной полосы, пересечение.')
    return {'min_conservative_gap_mm':min(gaps),'scope':'ideal independent intervals, not functional position/GDT or manufacturing'}
