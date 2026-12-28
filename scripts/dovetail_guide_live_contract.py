"""Explicit educational numerical authority; no fit or GD&T inference."""
from fractions import Fraction as F
import math,re
from eccentric_bush_live_contract import deviation,parse_number,one_line
NAME='Планка направляющая'
SCOPE='educational_numeric_only_no_fit_gdt_or_root_treatment'
ANGLE_MODE='dimension_chain_controls_angle_confirmed_limits'
REQ={'step_sha256','designation','revision','source','title','material','functional_scope','angle_mode','angle_limits_deg','size_deviations','hole_nominals','hole_deviations','roughness'}
SIZE=('length','base','crown','neck','height','shelf')
RA=('flank_left','flank_right','sole','H1','H2','H3','H4','general')
def hole_fields(h):return ('station','across','diameter','depth','step_diameter') if h['kind']=='top_step' else ('station','across','diameter','depth')
def values(g):
    return {'size':g['size'],'holes':{str(h['id']):{k:h[k] for k in hole_fields(h)} for h in g['holes']}}
def hole_nominals(g):return {str(h['id']):{'kind':h['kind'],**{k:h[k] for k in hole_fields(h)}} for h in g['holes']}
def validate(g,r):
    if set(r)!=REQ or r['step_sha256']!=g['step_sha256']:raise ValueError('DOVE_REQ: лишние/неполные поля или другая ревизия.')
    if r['title']!=NAME or r['functional_scope']!=SCOPE or r['angle_mode']!=ANGLE_MODE:raise ValueError('DOVE_REQ: подтвердите числовой учебный профиль без назначения посадки, GD&T или отдельной обработки корней.')
    if not all(one_line(r[k]) for k in ('designation','revision','source','title','material')) or not re.fullmatch('[A-Za-zА-Яа-я0-9]{1,3}',r['revision']):raise ValueError('Неполные реквизиты.')
    if not isinstance(r['size_deviations'],dict) or set(r['size_deviations'])!=set(SIZE) or not isinstance(r['hole_deviations'],dict) or set(r['hole_deviations'])!={'1','2','3','4'}:raise ValueError('Адресные размеры не полны.')
    if not isinstance(r['hole_nominals'],dict) or any(not isinstance(q,dict) or any(k!='kind' and (type(v) not in (int,float) or not math.isfinite(v)) for k,v in q.items()) for q in r['hole_nominals'].values()) or r['hole_nominals']!=hole_nominals(g):raise ValueError('DOVE_REQ: подтверждённые номинальные адреса отверстий не совпали с STEP.')
    if not isinstance(r['roughness'],dict) or set(r['roughness'])!=set(RA):raise ValueError('Все адресные Ra обязательны.')
    for x in r['roughness'].values():parse_number(x,25)
    dev={k:deviation(v) for k,v in r['size_deviations'].items()};n=g['size']
    if any(lo!=-hi for lo,hi in dev.values()):raise ValueError('Размеры профиля: только симметричные допуски; иные ручные.')
    lo={k:float(F(str(n[k]))+dev[k][0]) for k in SIZE};hi={k:float(F(str(n[k]))+dev[k][1]) for k in SIZE}
    gaps=[lo['shelf'],lo['height']-hi['shelf'],lo['neck'],lo['crown']-hi['neck'],lo['base']-hi['crown']]
    if min(gaps)<=0:raise ValueError('DOVE_LIMIT: уступ/наклон может исчезнуть.')
    amin=math.degrees(math.atan2(lo['height']-hi['shelf'],(hi['crown']-lo['neck'])/2))
    amax=math.degrees(math.atan2(hi['height']-lo['shelf'],(lo['crown']-hi['neck'])/2))
    band=r['angle_limits_deg']
    if not isinstance(band,list) or len(band)!=2:raise ValueError('Подтвердите два предела угла в градусах.')
    low,high=[float(parse_number(v,89)) for v in band]
    if not low<=amin<=amax<=high:raise ValueError('DOVE_ANGLE: цепь размеров не гарантирует указанный угол; ручная ветка.')
    limits=[]
    for h in g['holes']:
        hd=r['hole_deviations'][str(h['id'])]
        if not isinstance(hd,dict) or set(hd)!=set(hole_fields(h)):raise ValueError('Неверные адреса отверстия '+str(h['id']))
        ds={k:deviation(v) for k,v in hd.items()}
        for k in ('station','across'):
            if ds[k][0]!=-ds[k][1]:raise ValueError('Координаты только симметричные допуски.')
        step=h['kind']=='top_step';wide='step_diameter' if step else 'diameter'
        dimlo={k:float(F(str(h[k]))+ds[k][0]) for k in hd};dimhi={k:float(F(str(h[k]))+ds[k][1]) for k in hd}
        if dimlo['diameter']<=0:raise ValueError('Отверстие исчезает.')
        depth_limit=(lo['height']-hi['shelf']) if step else lo['shelf']
        gaps += [depth_limit-dimhi['depth'],lo['neck']/2-dimhi[wide]/2-max(abs(dimlo['across']),abs(dimhi['across'])),dimlo['station']-dimhi[wide]/2,lo['length']-dimhi['station']-dimhi[wide]/2]
        if step:gaps.append(dimlo['step_diameter']-dimhi['diameter'])
        limits.append((dimlo['station'],dimhi['station'],dimhi[wide]/2))
    for (a,b,ra),(c,d,rb) in zip(limits,limits[1:]):gaps.append(c-b-ra-rb)
    if min(gaps)<=0:raise ValueError('DOVE_LIMIT: интервалы отверстий/ступени пересекаются либо теряется стенка.')
    return {'min_conservative_gap_mm':min(gaps),'calculated_flank_angle_interval_deg':[amin,amax],'approved_angle_limits_deg':[low,high],'scope':'ideal symmetric profile and independent size intervals; not fit/strength'}
