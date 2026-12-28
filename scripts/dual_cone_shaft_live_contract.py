"""Explicit educational numeric contract for two opposed cones and one open slot."""
import math,re
from fractions import Fraction as F
from eccentric_bush_live_contract import deviation,parse_number,one_line
NAME='Вал конический'
SCOPE='educational_numeric_only_no_fits_gdt_treatment'
ORIENT='axis_plus_X_left_face_X0_key_open_left_round_end_at_positive_X_floor_positive_Z_Y_center_zero'
STATIONS=('x1','x2','x3','x4','x5','x6')
DIAMETERS=('d1','d2','d3','d4')
SLOT=('width','end_center_x','floor_z')
RA=('cone1','cone2','remaining')
REQ={'step_sha256','designation','revision','source','title','material','functional_scope','orientation','nominals','station_deviations','diameter_deviations','slot_deviations','roughness'}
NO_MATERIAL='not_assigned'
NO_GENERAL='not_normalized'
def material_display(r):return '' if r['material']==NO_MATERIAL else r['material']
def nominals(g):return {'stations':g['stations_mm'],'diameters':g['diameters_mm'],'slot':g['slot']}
def valid_numbers(v):
    if isinstance(v,dict):return all(valid_numbers(t) for t in v.values())
    return type(v) in (int,float) and math.isfinite(v)
def validate(g,r):
    if set(r)!=REQ or r['step_sha256']!=g['step_sha256']:raise ValueError('DUAL_CONE_REQ: неизвестные/неполные поля или другая ревизия.')
    if r['title']!=NAME or r['functional_scope']!=SCOPE or r['orientation']!=ORIENT:raise ValueError('Подтвердите узкий профиль и ориентацию; иные требования ручные.')
    if not all(one_line(r[k]) for k in ('designation','revision','source','title','material')) or not re.fullmatch('[A-Za-zА-Яа-яЁё0-9]{1,3}',r['revision']):raise ValueError('Неполные реквизиты. Материал без подтверждения только явным not_assigned.')
    n=nominals(g)
    if not valid_numbers(r['nominals']) or r['nominals']!=n:raise ValueError('DUAL_CONE_REQ: номинальные адреса не совпали с STEP.')
    if not isinstance(r['roughness'],dict) or set(r['roughness'])!=set(RA):raise ValueError('Нужно явно задать Ra двух конусов и остальных поверхностей (число либо not_normalized).')
    for k in ('cone1','cone2'):parse_number(r['roughness'][k],25)
    if r['roughness']['remaining']!=NO_GENERAL:parse_number(r['roughness']['remaining'],25)
    def interval(vals,dev,fields):
        if not isinstance(dev,dict) or set(dev)!=set(fields):raise ValueError('Не совпал набор размерных адресов.')
        ds={k:deviation(v) for k,v in dev.items()}
        if any(ds[k][0]!=-ds[k][1] for k in fields):raise ValueError('Только симметричные подтвержденные отклонения; другие ручные.')
        return {k:float(F(str(vals[k]))+ds[k][0]) for k in fields},{k:float(F(str(vals[k]))+ds[k][1]) for k in fields}
    xl,xh=interval(n['stations'],r['station_deviations'],STATIONS)
    dl,dh=interval(n['diameters'],r['diameter_deviations'],DIAMETERS)
    sl,sh=interval(n['slot'],r['slot_deviations'],SLOT)
    for lo,hi in ((xl,xh),(dl,dh),(sl,sh)):
        if any(not (0<lo[k]<=hi[k]) for k in lo):raise ValueError('DUAL_CONE_LIMIT: неположительная координата/размер или границы.')
    gap=[xl['x1']]
    for i in range(1,6):gap.append(xl[f'x{i+1}']-xh[f'x{i}'])
    gap += [(dl['d1']-dh['d3'])/2,(dl['d3']-dh['d4'])/2,(dl['d4']-dh['d2'])/2,
            xl['x1']-sh['end_center_x']-sh['width']/2]
    rad=dl['d1']/2;k=sh['width']/2
    if not 0<k<rad:raise ValueError('DUAL_CONE_LIMIT: ширина паза вне круга до sqrt.')
    gap += [math.sqrt(rad*rad-k*k)-sh['floor_z'],sl['floor_z']]
    if min(gap)<=0:raise ValueError('DUAL_CONE_LIMIT: потеря перемычки/длины/направления конусов; ручная ветка.')
    # Cone angles remain derived references, not extra independent tolerances.
    return {'min_conservative_gap_mm':min(gap),'linear_and_angular_independent_limits_only':True,'remaining_ra_assigned':r['roughness']['remaining']!=NO_GENERAL,'material_assigned':r['material']!=NO_MATERIAL,'scope':'no functional position, fits, GDT, treatment or manufacturing'}
