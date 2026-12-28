"""Constrained numerical requirements for educational draft, no implied production authority."""
from decimal import Decimal
import re,math
from eccentric_bush_live_contract import one_line,parse_number
from fit_band_values import limits
NAME='Стакан подшипника'
SCOPE='educational_numeric_only_no_gdt_or_treatment'
ORIENT='front_view_positive_Z_rear_origin_equal_holes_unclocked'
FIELDS=('rear','front','small','seat','groove','length','flange_thickness','shoulder','groove_width','groove_from_front','hole','pcd','hole_angle')
RA=('rear_outer','small','seat','groove','holes','general')
REQ={'step_sha256','designation','revision','source','title','material','orientation','functional_scope','seat_fit','deviations','roughness'}
def nominals(g):
    return dict(zip(FIELDS,(2*g['rear'],2*g['front'],2*g['small'],2*g['seat'],2*g['groove'],g['end'],g['end']-g['fl'],g['st'],g['g1']-g['g0'],g['end']-g['g1'],2*g['h'],2*g['p'],90)))
def signed(v):
    if not isinstance(v,str) or not re.fullmatch(r'[+-]?(?:0|[1-9][0-9]*)(?:[,.][0-9]{1,3})?',v):raise ValueError('Отклонения: десятичные строки, до 3 знаков.')
    n=Decimal(v.replace(',','.'))
    if abs(n)>1:raise ValueError('Отклонения не более 1 мм.')
    return n
def pair(x):
    if not isinstance(x,dict) or set(x)!={'lower','upper'}:raise ValueError('Каждый адрес: lower/upper.')
    lo,hi=signed(x['lower']),signed(x['upper'])
    if lo>=hi:raise ValueError('Верхнее больше нижнего.')
    return lo,hi
def validate(g,r):
    if set(r)!=REQ or r['step_sha256']!=g['step_sha256']:raise ValueError('CUP_REQ: неизвестное/неполное требование либо другая ревизия.')
    if r['title']!=NAME or r['orientation']!=ORIENT or r['functional_scope']!=SCOPE:raise ValueError('CUP_REQ: подтвердите ориентацию и ограниченный учебный профиль без GD&T/термообработки.')
    if not all(one_line(r[k]) for k in ('designation','revision','source','title','material')) or not re.fullmatch('[A-Za-zА-Яа-я0-9]{1,3}',r['revision']):raise ValueError('Неполные реквизиты.')
    if not isinstance(r['deviations'],dict) or set(r['deviations'])!=set(FIELDS) or not isinstance(r['roughness'],dict) or set(r['roughness'])!=set(RA):raise ValueError('Все адреса размеров/шероховатости обязательны.')
    d={k:pair(v) for k,v in r['deviations'].items()};n=nominals(g)
    low,high=d['hole_angle'];
    if low!=-high or not 0<high<=Decimal('0.5'):raise ValueError('Угловой допуск каждого номинального положения от первого отверстия: симметричный до ±0,5°.')
    if r['seat_fit']=='H7':
        expected=tuple(Decimal(v)/1000 for v in limits(n['seat'],'H7','g6')['hole_um'])
        if d['seat']!=expected:raise ValueError('H7: подтверждённые числовые отклонения не соответствуют проверенной строке ГОСТ 25347-2013.')
    elif r['seat_fit']!='numeric_only':raise ValueError('Другие посадки ручные, автоматически не назначаются.')
    for v in r['roughness'].values():parse_number(v,25)
    lo={k:float(Decimal(str(n[k]))+v[0]) for k,v in d.items()};hi={k:float(Decimal(str(n[k]))+v[1]) for k,v in d.items()}
    # A dimensional chain for axial segments from rear/forward surfaces, and independent radial wall bounds.
    candidates=[lo['seat']/2-hi['small']/2,lo['groove']/2-hi['seat']/2,lo['rear']/2-hi['groove']/2,
                lo['pcd']/2-hi['hole']/2-hi['rear']/2,lo['front']/2-hi['pcd']/2-hi['hole']/2,
                lo['length']-hi['flange_thickness']-hi['shoulder'],
                lo['flange_thickness']-hi['groove_from_front']-hi['groove_width'],
                lo['groove_from_front'],lo['groove_width'],lo['pcd']*math.sin(math.radians(45-float(high)))-hi['hole']]
    if min(candidates)<=0:raise ValueError('CUP_LIMIT: допуски разрушают ступень/поясок/перемычку.')
    return {'min_conservative_gap_mm':min(candidates),'scope':'ideal diameters and independent axial size intervals, no load or assembly approval'}
