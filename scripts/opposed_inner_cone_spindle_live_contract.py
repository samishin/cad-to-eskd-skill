"""Explicit educational authority, exact addresses, no inferred fits/Ra/material."""
import re,math
from fractions import Fraction
from opposed_inner_cone_spindle_live_geometry import FIELDS
PROFILE='opposed_inner_cone_spindle';NAME='Шпиндель конусный'
SCOPE='educational_numeric_only_no_fits_gdt_treatment'
ORIENT='axis_plus_X_left_face_X0_larger_left_cone_flat_positive_Z'
NO_MATERIAL='not_assigned';NO_RA='not_normalized'
RA=('left_cone','right_cone','remaining')
REQ={'step_sha256','designation','revision','source','title','material','functional_scope','orientation','nominals','deviations','roughness'}
DEC=re.compile(r'^(?:0|[1-9][0-9]*)(?:[,.][0-9]{1,3})?$')
def number(s,limit):
    if not isinstance(s,str) or not DEC.fullmatch(s):raise ValueError('Требуется десятичная строка 1–3 знака после запятой.')
    f=Fraction(s.replace(',','.'))
    if not 0<f<=limit:raise ValueError('Число вне поддерживаемого диапазона.')
    return float(f)
def one(s):return isinstance(s,str) and bool(s.strip()) and len(s)<=160 and not any(ord(c)<32 for c in s)
def material_display(r):return '' if r['material']==NO_MATERIAL else r['material']
def validate(g,r):
    if set(r)!=REQ or r['step_sha256']!=g['step_sha256']:raise ValueError('Не совпал набор требований или SHA-256 STEP.')
    if r['title']!=NAME or r['functional_scope']!=SCOPE or r['orientation']!=ORIENT:raise ValueError('Нужны узкий учебный профиль и явная ориентация.')
    if not all(one(r[k]) for k in ('designation','revision','source','title','material')) or not re.fullmatch('[A-Za-zА-Яа-яЁё0-9]{1,3}',r['revision']):raise ValueError('Не подтверждены реквизиты/материал.')
    p=g['nominals']
    if not isinstance(r['nominals'],dict) or set(r['nominals'])!=set(FIELDS) or any(type(v) not in (int,float) or not math.isfinite(v) for v in r['nominals'].values()) or r['nominals']!=p:raise ValueError('Номинальные адреса не совпали с актуальным STEP.')
    if not isinstance(r['deviations'],dict) or set(r['deviations'])!=set(FIELDS):raise ValueError('Нужны все 27 адресных отклонений.')
    if not isinstance(r['roughness'],dict) or set(r['roughness'])!=set(RA):raise ValueError('Нужно явно задать все три группы Ra.')
    for k,v in r['roughness'].items():
        if v!=NO_RA:number(v,25)
    if r['roughness']['remaining']!=NO_RA and any(r['roughness'][k]==NO_RA for k in RA[:2]):raise ValueError('При общем Ra обе локальные группы должны быть адресно назначены.')
    ds={}
    for k,v in r['deviations'].items():
        if not isinstance(v,str) or not v.startswith('±'):raise ValueError('Только подтвержденное симметричное отклонение; другие ручные.')
        ds[k]=number(v[1:],1)
    lo={k:p[k]-ds[k] for k in FIELDS};hi={k:p[k]+ds[k] for k in FIELDS}
    if min(lo.values())<=0:raise ValueError('Неположительная граница размера.')
    gaps=[lo['x1'],lo['x2']-hi['x1'],lo['x3']-hi['x2'],lo['x4']-hi['x3'],lo['length']-hi['x4'],
          lo['g1_x']-hi['x1'],lo['x2']-hi['g1_x']-hi['g1_w'],lo['g2_x']-hi['x3'],lo['x4']-hi['g2_x']-hi['g2_w'],
          lo['d1']-hi['d2'],lo['d2']-hi['g1_d'],lo['d5']-hi['d4'],lo['d4']-hi['g2_d'],
          lo['d3']-max(hi[k] for k in ('d1','d2','d4','d5')),lo['left_d']-hi['right_d'],lo['right_d']-hi['bore_d'],lo['right_l']-hi['left_l'],
          lo['g3_d']-hi['bore_d'],lo['g3_x']-hi['left_l'],lo['length']-hi['right_l']-hi['g3_x']-hi['g3_w'],
          lo['flat_x']-hi['x2'],lo['x3']-hi['flat_x']-hi['flat_l'],lo['g3_x']-hi['flat_x'],lo['flat_x']+lo['flat_l']-hi['g3_x']-hi['g3_w'],lo['d3']/2-hi['flat_z']]
    # Conservative combined interval wall proof for each actual external land.
    def innermax(a,b):
        rb=hi['bore_d']/2;rs=[rb]
        if a<hi['left_l']:rs.append(rb+(hi['left_d']/2-rb)*max(0.,1-max(0.,a)/hi['left_l']))
        if b>lo['length']-hi['right_l']:rs.append(rb+(hi['right_d']/2-rb)*min(1.,max(0.,(b-(lo['length']-hi['right_l']))/hi['right_l'])))
        if a<hi['g3_x']+hi['g3_w'] and b>lo['g3_x']:rs.append(hi['g3_d']/2)
        return max(rs)
    outer=[(0,hi['x1'],'d1'),(lo['x1'],hi['g1_x'],'d2'),(lo['g1_x'],hi['g1_x']+hi['g1_w'],'g1_d'),(lo['g1_x']+lo['g1_w'],hi['x2'],'d2'),
           (lo['x2'],hi['x3'],'d3'),(lo['x3'],hi['g2_x'],'d4'),(lo['g2_x'],hi['g2_x']+hi['g2_w'],'g2_d'),(lo['g2_x']+lo['g2_w'],hi['x4'],'d4'),(lo['x4'],hi['length'],'d5')]
    walls=[lo[d]/2-innermax(a,b) for a,b,d in outer]+[lo['flat_z']-innermax(lo['flat_x'],hi['flat_x']+hi['flat_l'])]
    if min(gaps)<=0 or min(walls)<=0:raise ValueError('Предельные сочетания разрушают адресные ступени, стенку или область канавки. Ручная ветка.')
    return {'min_conservative_address_gap_mm':round(min(gaps),8),'min_conservative_wall_mm':round(min(walls),8),'roughness_assignments':{k:v!=NO_RA for k,v in r['roughness'].items()},'material_assigned':r['material']!=NO_MATERIAL,'scope':'nominal geometric constraints only; not functional fit or release'}
def questionnaire(g,r,section_y=None):
    before=g['step_sha256'];p=g['nominals'];template={'step_sha256':before,**{k:None for k in ('designation','revision','source','title','material','functional_scope','orientation')},'nominals':{k:None for k in FIELDS},'deviations':{k:None for k in FIELDS},'roughness':{k:None for k in RA}}
    missing=[];bad=[]
    if not isinstance(r,dict):bad.append('Требования должны быть объектом.');r={}
    if set(r)-REQ:bad.append('Неизвестные/неподдерживаемые требования: '+', '.join(sorted(set(r)-REQ))+'. Ручная ветка.')
    for k in ('step_sha256','designation','revision','source','title','material','functional_scope','orientation'):
        if r.get(k) is None:
            hint={'step_sha256':'Подтвердите текущую ревизию STEP.','title':NAME,'material':'Подтверждённый материал или '+NO_MATERIAL,'functional_scope':SCOPE,'orientation':ORIENT}.get(k,'Подтвердите из задания.')
            missing.append({'field':k,'question':hint})
    for key,fields in (('nominals',FIELDS),('deviations',FIELDS),('roughness',RA)):
        d=r.get(key,{})
        if not isinstance(d,dict):bad.append(key+': ожидается объект.');d={}
        if set(d)-set(fields):bad.append(key+': неизвестные адреса.')
        for k in fields:
            if d.get(k) is None:missing.append({'field':key+'.'+k,'question':('Подтвердите измеренный номинал '+str(p[k])) if key=='nominals' else ('Подтвердите отклонение ± в мм для '+k) if key=='deviations' else ('Подтвердите Ra (мкм) или '+NO_RA+' для '+k)})
    if section_y is not None:bad.append('Два фиксированных фактических разреза; section_y не поддерживается.')
    limits=None
    if not missing and not bad:
        try:limits=validate(g,r)
        except (ValueError,TypeError,KeyError) as exc:bad.append(str(exc))
    return {'status':'needs_input' if missing or bad else 'ready_for_profile_check','profile':PROFILE,'step_sha256':before,'geometry':g,'nominal_addresses':p,'ideal_limit_check':limits,'missing':missing,'blocked':bad,'requirements_template':template,'manufacturing_release_allowed':False}
