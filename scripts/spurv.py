#!/usr/bin/env python3
"""Пользовательская точка входа СПУРВ. Только локальные файлы и черновые чертежи."""
from pathlib import Path
import argparse, hashlib, importlib.util, json, os, shutil, subprocess, sys, tempfile

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'scripts'
PROFILES = {
    'flange': ('Фланец с одной ступицей и одним круговым массивом', 'flange.md', 'examples/flange/flange.step', 'examples/flange/requirements.json'),
    'pocket': ('Прямоугольная плита с одним скруглённым глухим карманом', 'pocket.md', 'examples/pocket/pocket.step', 'examples/pocket/requirements.json'),
    'slotted_plate': ('Прямоугольная плита: 1–2 продольных паза на общей линии и сквозные отверстия; ограниченная компоновка А3', 'slots.md', 'examples/slots/guide/plate.step', 'examples/slots/guide/requirements.json'),
    'eccentric_bush': ('Эксцентриковая втулка: две параллельные оси Z, один нижний бурт и верхняя расточка; ограниченная компоновка А3', 'eccentric-bush.md', 'examples/eccentric-bush/bush.step', 'examples/eccentric-bush/requirements.json'),
    'opposed_inner_cone_spindle': ('Шпиндель с двумя противоположными внутренними конусами, тремя проточками и наружной лыской; ограниченная A1', 'opposed-inner-cone-spindle.md', 'examples/hlr-0235/SPURV-0235.step', 'examples/hlr-0235/live-demo-requirements.json'),
    'dual_cone_shaft': ('Вал с двумя противоположными конусами, проточкой и открытым полукруглым пазом; ограниченная A2', 'dual-cone-shaft.md', 'examples/hlr-0169/SPURV-0169.step', 'examples/hlr-0169/live-demo-requirements.json'),
    'spherical_plate': ('Пластина со скошенным углом, кольцевой ступенью, сферой и тремя действительными зенковками; ограниченная A2', 'spherical-plate.md', 'examples/hlr-0176/SPURV-0176.step', 'examples/hlr-0176/live-demo-requirements.json'),
    'arc_slot_plate': ('Круглая плита с лыской, двумя действительными дуговыми пазами, двумя сквозными ступенчатыми расточками и центральными фасками; ограниченная А2', 'arc-slot-plate.md', 'examples/hlr-0123/SPURV-0123.step', 'examples/hlr-0123/live-demo-requirements.json'),
    'bent_section': ('Диск: одно сквозное и одно глухое ступенчатое отверстие; действительный ломаный разрез А2, полярные адреса', 'bent-section.md', 'examples/bent-section/disk.step', 'examples/bent-section/live-demo-requirements.json'),
    'stepped_section': ('Плита: два смещённых осевых отверстия с верхними расточками и разными окончаниями; А2 ступенчатый разрез', 'stepped-section.md', 'examples/stepped-section/plate.step', 'examples/stepped-section/live-demo-requirements.json'),
    'dovetail_guide': ('Фрезерованная направляющая: симметричный ласточкин хвост, две верхние расточки и две нижние глухие; А2', 'dovetail-guide.md', 'examples/dovetail-guide/guide.step', 'examples/dovetail-guide/live-demo-requirements.json'),
    'bearing_cup': ('Ступенчатый стакан: осевой канал, внутренний паз и 4 сквозных отверстия; учебный числовой А2 без GD&T/термообработки', 'bearing-cup.md', 'examples/bearing-cup/cup.step', 'examples/bearing-cup/live-demo-requirements.json'),
    'polar_flange': ('Плоский фланец: два различных круговых массива и установочное отверстие; ограниченная компоновка А2', 'polar-pattern.md', 'examples/polar-flange/flange.step', 'examples/polar-flange/live-demo-requirements.json'),
    'conical_sleeve': ('Соосная втулка с наружным уменьшающимся конусом, буртом и расточкой; А2, подтверждённая контрольная плоскость', 'conical-sleeve.md', 'examples/conical-sleeve/sleeve.step', 'examples/conical-sleeve/requirements.json'),
    'shaft': ('Ступенчатый вал вдоль X, кольцевая канавка, торцевые фаски 45°', 'shaft.md', 'examples/demo-pair/shaft.step', 'examples/demo-pair/shaft.json'),
    'bushing': ('Простая соосная втулка вдоль X с одной расточкой', 'local-run.md', 'examples/bushing.step', 'examples/bushing-requirements.json'),
    'manifold': ('Экспериментальный: прямоугольный корпус с ортогональными цилиндрическими каналами', 'housing.md', 'examples/demo-pair/housing.step', 'examples/demo-pair/housing.json'),
}
COMMON = {'source': 'Документ-источник и ревизия', 'designation': 'Обозначение детали', 'material': 'Марка материала и стандарт'}
FLANGE = {'outer':'наружный диаметр','hub':'диаметр ступицы','bore':'диаметр центрального отверстия','holes':'диаметр крепёжных отверстий','pcd':'диаметр окружности центров','total':'общая толщина','plate':'толщина фланца'}
POCKET = {'length':'длина плиты','width':'ширина плиты','thickness':'толщина плиты','pocket_length':'длина кармана','pocket_width':'ширина кармана','offset_x':'координата X кармана','offset_y':'координата Y кармана','depth':'глубина кармана','plan_radius':'радиус в плане','floor_radius':'радиус перехода к дну'}
EXTRA = {'shaft': {'shaft_fits','shaft_general_tolerances'}, 'bushing': {'bore_fit','bore_ra_um','counterbore_rz_um'}, 'manifold': {'housing_roughness','housing_notes','housing_detail_section','housing_detail_requirements','housing_section_diameter_pm_mm'}}
REVIEW = [
 'Для каждого рабочего размера: индивидуальный допуск или утверждённые общие допуски; контроль размерных цепей.',
 'Функциональные базы и геометрические допуски, включая область действия; не назначать по осям STEP.',
 'Для каждой поверхности: шероховатость, исключения из общего указания и, если нужно, способ обработки.',
 'Резьбы, фаски, радиусы, проточки и прочие элементы: проверить полноту; резьбовые свойства не угадывать по цилиндру.',
 'При необходимости: термообработка, покрытия, твердость, маркировка и иные технические требования.',
 'Наименование, обозначение, материал, масса при подтверждённой плотности, ревизия, утверждённый штамп и применимая редакция ЕСКД.',
 'Функциональная ориентация, достаточность видов/разрезов, визуальная читаемость конечного PDF и независимый нормоконтроль.',
]

FORM1_AUX_PROFILES={'flange','pocket','slotted_plate','conical_sleeve','polar_flange','bearing_cup','dovetail_guide','stepped_section','bent_section','arc_slot_plate','spherical_plate','dual_cone_shaft','opposed_inner_cone_spindle'}

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def read_json(path):
    def pairs(xs):
        d = {}
        for k,v in xs:
            if k in d: raise ValueError(f'Повтор ключа JSON: {k}')
            d[k]=v
        return d
    d=json.loads(path.read_text(encoding='utf-8-sig'),object_pairs_hook=pairs,parse_constant=lambda v: (_ for _ in ()).throw(ValueError('Недопустимое число: '+v)))
    if not isinstance(d,dict): raise ValueError('Требования должны быть JSON-объектом.')
    return d

def write_json(path,d): path.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def emit(d): print(json.dumps(d,ensure_ascii=False,indent=2))
def valid_step(p):
    if p.suffix.lower() not in {'.step','.stp'} or not p.is_file(): raise ValueError('Нужен существующий STEP/STP.')
    return p.resolve()
def target(p):
    if p.exists() or p.is_symlink() or not p.parent.is_dir(): raise ValueError('Нужна новая папка результата в существующей папке.')
    return p.absolute()
def env(): return {**os.environ,'QT_QPA_PLATFORM':os.environ.get('QT_QPA_PLATFORM','offscreen'),'PYTHONDONTWRITEBYTECODE':'1'}
def run(cmd, timeout=180, overrides=None, cwd=None):
    p=subprocess.run([str(x) for x in cmd],capture_output=True,text=True,timeout=timeout,env={**env(),**(overrides or {})},cwd=cwd)
    if p.returncode: raise ValueError((p.stderr+'\n'+p.stdout).strip()[-3000:] or f'Код ошибки {p.returncode}')
    return p.stdout

def slot_questionnaire(step,req,a):
    import math
    from slot_geometry import required_tolerances,REQ_FIELDS
    before=sha(step)
    g=json.loads(run([a.cad_python,SCRIPTS/'slot_geometry.py','--freecad-lib',a.freecad_lib,'inspect',step,'--live'],90))
    if g.get('status')!='verified_geometry' or g.get('step_sha256')!=before or sha(step)!=before:
        raise ValueError('Не подтверждена текущая геометрия STEP.')
    slots=[r for r in g['features'] if r['kind']=='slot']
    fields=required_tolerances(g); ids={r['id'] for r in slots}
    allf=g['features']; labels={'length_x':'габарит X','length_y':'габарит Y','thickness_z':'толщина','length':'полная длина паза','width':'ширина паза','diameter':'диаметр отверстия','x':'координата X центра','y':'координата Y центра','depth':'глубина глухого паза от верха'}
    groups={}
    for k in sorted(fields):
        if k in ('length_x','length_y','thickness_z'):groups[k]=[{'id':'STOCK','nominal_mm':g['dimensions_mm'][k]}]
        else:
            rows=allf if k in ('x','y') else slots if k in ('length','width') else [r for r in allf if r['kind']=='round'] if k=='diameter' else [r for r in slots if not r['through_bottom']]
            groups[k]=[{'id':r['id'],'nominal_mm':r[k]} for r in rows]
    template={'step_sha256':before,**{k:None for k in ('source','designation','title','material')},'tolerances_mm':{k:None for k in sorted(fields)},'slot_roughness_ra_um':{k:None for k in sorted(ids)}}
    missing=[];bad=[]
    if req.get('step_sha256') is None:missing.append({'field':'step_sha256','question':'Подтвердите SHA-256 именно этой ревизии STEP.'})
    elif req['step_sha256']!=before:bad.append('SHA-256 требований не совпадает с текущим STEP. Не перепривязывать автоматически.')
    for k,label in {**COMMON,'title':'Наименование детали'}.items():
        v=req.get(k)
        if v is None or isinstance(v,str) and not v.strip():missing.append({'field':k,'question':label+'?'})
        elif not isinstance(v,str) or any(ord(c)<32 for c in v):bad.append(k+': ожидается однострочный текст.')
    if set(req)-REQ_FIELDS:bad.append('Неизвестные/неподдерживаемые требования: '+', '.join(sorted(set(req)-REQ_FIELDS))+'. Не удалять; ручная ветка.')
    for group,keys,limit in [('tolerances_mm',fields,1),('slot_roughness_ra_um',ids,25)]:
        vals=req.get(group,{})
        if not isinstance(vals,dict):bad.append(group+': ожидается объект.');continue
        if set(vals)-keys:bad.append(group+': неизвестные адреса '+', '.join(sorted(set(vals)-keys))+'.')
        for k in sorted(keys):
            v=vals.get(k)
            if group=='tolerances_mm':
                addr='; '.join(f"{r['id']}: {r['nominal_mm']:g} мм" for r in groups[k]);question=f"Каков общий симметричный допуск ±, мм, для группы {labels[k]} ({addr})? При разных допусках требуется ручная ветка."
            else:
                r=next(r for r in slots if r['id']==k);question=f"Ra, мкм, стенок паза {k} (X={r['x']:g}, Y={r['y']:g}; {r['length']:g}×{r['width']:g}; глубина {r['depth']:g} мм)?"
            if v is None:missing.append({'field':group+'.'+k,'question':question})
            elif type(v) not in (int,float) or not math.isfinite(v) or not 0<v<=limit or abs(v-round(v,3))>1e-10:bad.append(group+'.'+k+': значение вне поддерживаемого диапазона/точности.')
    if a.section_y is not None:bad.append('Плоскость разреза для slotted_plate извлекается из STEP; внешний --section-y не поддерживается.')
    return {'status':'needs_input' if missing or bad else 'ready_for_profile_check','profile':'slotted_plate','step_sha256':before,'geometry':g,'tolerance_address_groups':groups,'missing':missing,'blocked':bad,'requirements_template':template,'manual_review':REVIEW,'manufacturing_release_allowed':False}


def eccentric_questionnaire(step,req,a):
    from eccentric_bush_live_contract import REQUIRED,FIELDS,LABELS,deviation,parse_number,one_line
    from eccentric_bush_sheet import limit_data,NAME
    before=sha(step)
    g=json.loads(run([a.cad_python,SCRIPTS/'eccentric_bush_geometry.py',step,'--freecad-lib',a.freecad_lib,'--live'],90))
    if g.get('status')!='verified_geometry' or g.get('step_sha256')!=before or sha(step)!=before:
        raise ValueError('Не подтверждена текущая геометрия эксцентриковой втулки.')
    addresses=dict(zip(FIELDS,g['size']))
    template={'step_sha256':before,**{k:None for k in ('designation','revision','source','material','title')},'deviations':{k:None for k in FIELDS},'bore_ra':None,'general_ra':None}
    missing=[];bad=[]
    if req.get('step_sha256') is None:missing.append({'field':'step_sha256','question':'Подтвердите SHA-256 именно этой ревизии STEP.'})
    elif req['step_sha256']!=before:bad.append('SHA-256 требований не совпадает с текущим STEP. Не перепривязывать автоматически.')
    if set(req)-REQUIRED:bad.append('Неизвестные/неподдерживаемые требования: '+', '.join(sorted(set(req)-REQUIRED))+'. Не удалять; ручная ветка.')
    for k,label in {**COMMON,'revision':'Обозначение ревизии','title':f'Подтвердите наименование «{NAME}»'}.items():
        v=req.get(k)
        if v is None or isinstance(v,str) and not v.strip():missing.append({'field':k,'question':label+'?'})
        elif not one_line(v):bad.append(k+': нужен непустой однострочный текст.')
    if req.get('title') is not None and req.get('title')!=NAME:bad.append('Иное наименование требует ручной компоновки.')
    dev=req.get('deviations',{})
    if not isinstance(dev,dict):bad.append('deviations: нужен объект');dev={}
    if set(dev)-set(FIELDS):bad.append('Неизвестные адреса допусков: '+', '.join(sorted(set(dev)-set(FIELDS))))
    for k in FIELDS:
        v=dev.get(k)
        if v is None:missing.append({'field':'deviations.'+k,'question':f"Какое подтверждённое отклонение для {LABELS[k]}, номинал {addresses[k]:g} мм? Строка ±… либо +… при нулевом нижнем; другие виды ручные."})
        else:
            try:deviation(v)
            except ValueError as exc:bad.append('deviations.'+k+': '+str(exc))
    for k,label in [('bore_ra','Ra стенок сквозной ступени'),('general_ra','Общее Ra остальных поверхностей, включая расточку')]:
        v=req.get(k)
        if v is None:missing.append({'field':k,'question':label+', мкм?'})
        else:
            try:parse_number(v,25)
            except ValueError as exc:bad.append(k+': '+str(exc))
    if a.section_y is not None:bad.append('Плоскость разреза для eccentric_bush определяется двумя осями STEP; --section-y не поддерживается.')
    limits=None
    if not missing and not bad:
        try:
            n,m=limit_data(g,req,live=True);limits={'nominal_min_wall_mm':n,'limit_min_wall_mm':m,'scope':'идеальные параллельные цилиндры; не прочность/технология'}
        except (ValueError,TypeError,KeyError) as exc:bad.append(str(exc))
    return {'status':'needs_input' if missing or bad else 'ready_for_profile_check','profile':'eccentric_bush','step_sha256':before,'geometry':g,'nominal_addresses_mm':addresses,'ideal_limit_check':limits,'missing':missing,'blocked':bad,'requirements_template':template,'manual_review':REVIEW,'manufacturing_release_allowed':False}


def stepped_questionnaire(step,req,a):
    from stepped_section_live_contract import REQ,SIZE,RA,SCOPE,validate,addresses,fields,port_nominals
    before=sha(step);g=json.loads(run([a.cad_python,SCRIPTS/'stepped_section_live_geometry.py',step,'--freecad-lib',a.freecad_lib],90))
    if g.get('status')!='verified_geometry' or g.get('step_sha256')!=before or sha(step)!=before:raise ValueError('Геометрия STEP не подтверждена.')
    addr=addresses(g);template={'step_sha256':before,**{k:None for k in ('source','designation','revision','title','material','functional_scope')},'size_deviations':{k:None for k in SIZE},'port_nominals':{p['id']:None for p in g['ports']},'port_deviations':{p['id']:{k:None for k in fields(p)} for p in g['ports']},'roughness':{k:None for k in RA}}
    missing=[];bad=[]
    if req.get('step_sha256') is None:missing.append({'field':'step_sha256','question':'Подтвердите текущую ревизию STEP.'})
    elif req['step_sha256']!=before:bad.append('Другая ревизия STEP.')
    if set(req)-REQ:bad.append('Неизвестные/неподдерживаемые требования: '+', '.join(sorted(set(req)-REQ))+'. Ручная ветка.')
    for k in ('source','designation','revision','title','material','functional_scope'):
        if req.get(k) is None:missing.append({'field':k,'question':k+(': подтвердите ограниченный учебный черновик без посадок/GD&T/обработки: '+SCOPE if k=='functional_scope' else ': подтвердите из конструкторского задания')})
    for key,fields0 in (('size_deviations',SIZE),('roughness',RA)):
        d=req.get(key,{})
        if not isinstance(d,dict):bad.append(key+': ожидается объект.');d={}
        if set(d)-set(fields0):bad.append(key+': неизвестные адреса.')
        for k in fields0:
            if d.get(k) is None:missing.append({'field':key+'.'+k,'question':f'{k}: номинал {addr["size"][k]:g}, допуск ± мм?' if key=='size_deviations' else f'{k}: подтверждённое Ra, мкм?'})
    confirmed=req.get('port_nominals',{})
    if not isinstance(confirmed,dict):bad.append('port_nominals: нужен объект');confirmed={}
    if set(confirmed)-{'P1','P2'}:bad.append('Неизвестные номинальные адреса.')
    pd=req.get('port_deviations',{})
    if not isinstance(pd,dict):bad.append('port_deviations: нужен объект');pd={}
    if set(pd)-{'P1','P2'}:bad.append('Неизвестные отверстия.')
    for p in g['ports']:
        i=p['id']
        if confirmed.get(i) is None:missing.append({'field':'port_nominals.'+i,'question':f'Подтвердите положение, диаметры, глубины и окончание {i}; измерено {port_nominals(g)[i]}'})
        d=pd.get(i,{})
        if not isinstance(d,dict):bad.append(i+': нужен объект');d={}
        if set(d)-set(fields(p)):bad.append(i+': неизвестные адреса.')
        for k in fields(p):
            if d.get(k) is None:missing.append({'field':'port_deviations.'+i+'.'+k,'question':f'{i} ({p["termination"]}): {k}, номинал {p[k]:g}, подтверждённое отклонение мм?'})
    if a.section_y is not None:bad.append('Ступенчатый разрез определяется двумя измеренными осями и свободным участком; --section-y не поддерживается.')
    limits=None
    if not missing and not bad:
        try:limits=validate(g,req)
        except (ValueError,TypeError,KeyError) as exc:bad.append(str(exc))
    return {'status':'needs_input' if missing or bad else 'ready_for_profile_check','profile':'stepped_section','step_sha256':before,'geometry':g,'nominal_addresses':addr,'ideal_limit_check':limits,'missing':missing,'blocked':bad,'requirements_template':template,'manual_review':REVIEW,'manufacturing_release_allowed':False}

def dovetail_questionnaire(step,req,a):
    from dovetail_guide_live_contract import REQ,SIZE,RA,NAME,SCOPE,ANGLE_MODE,validate,values,hole_fields,hole_nominals
    before=sha(step);g=json.loads(run([a.cad_python,SCRIPTS/'dovetail_guide_live_geometry.py',step,'--freecad-lib',a.freecad_lib],90))
    if g.get('status')!='verified_geometry' or g.get('step_sha256')!=before or sha(step)!=before:raise ValueError('Геометрия STEP не подтверждена.')
    addr=values(g);template={'step_sha256':before,**{k:None for k in ('source','designation','revision','title','material','functional_scope','angle_mode','angle_limits_deg')},'size_deviations':{k:None for k in SIZE},'hole_nominals':{str(h['id']):None for h in g['holes']},'hole_deviations':{str(h['id']):{k:None for k in hole_fields(h)} for h in g['holes']},'roughness':{k:None for k in RA}}
    missing=[];bad=[]
    if req.get('step_sha256') is None:missing.append({'field':'step_sha256','question':'Подтвердите текущую ревизию STEP.'})
    elif req['step_sha256']!=before:bad.append('Другая ревизия STEP.')
    if set(req)-REQ:bad.append('Неизвестные/неподдерживаемые требования: '+', '.join(sorted(set(req)-REQ))+'. Ручная ветка.')
    questions={'functional_scope':'Подтвердите числовой учебный профиль без назначенных посадок, GD&T или отдельной обработки корней; при этих требованиях ручная ветка: '+SCOPE,
               'angle_mode':'Подтвердите размерную цепочку, задающую угол, а не независимый дополнительный номинал: '+ANGLE_MODE,
               'angle_limits_deg':f'Подтвердите два предела угла наклонной грани к основанию, градусы. Из STEP измерен номинал {g["flank_angle_to_base_deg"]:.6f}°, это НЕ функциональный допуск.'}
    for k in ('source','designation','revision','title','material','functional_scope','angle_mode','angle_limits_deg'):
        if req.get(k) is None:missing.append({'field':k,'question':questions.get(k,k+': подтвердите из конструкторского задания')})
    for key,fields in (('size_deviations',SIZE),('roughness',RA)):
        d=req.get(key,{})
        if not isinstance(d,dict):bad.append(key+': ожидается объект.');d={}
        if set(d)-set(fields):bad.append(key+': неизвестные адреса.')
        for k in fields:
            if d.get(k) is None:missing.append({'field':key+'.'+k,'question':f'{k}: номинал {addr["size"][k]:g}, допуск ± мм?' if key=='size_deviations' else f'{k}: подтверждённое Ra, мкм?'})
    confirmed=req.get('hole_nominals',{})
    if not isinstance(confirmed,dict):bad.append('hole_nominals: нужен объект');confirmed={}
    if set(confirmed)-{'1','2','3','4'}:bad.append('Неизвестные отверстия номиналов.')
    for h in g['holes']:
        i=str(h['id'])
        if confirmed.get(i) is None:missing.append({'field':'hole_nominals.'+i,'question':f'Подтвердите номинальное положение/роль отверстия {i} по заданию; измерено {hole_nominals(g)[i]}'})
    hd=req.get('hole_deviations',{})
    if not isinstance(hd,dict):bad.append('hole_deviations: нужен объект');hd={}
    if set(hd)-{'1','2','3','4'}:bad.append('Неизвестные отверстия.')
    for h in g['holes']:
        i=str(h['id']);d=hd.get(i,{})
        if not isinstance(d,dict):bad.append('Отверстие '+i+': нужен объект');d={}
        fields=hole_fields(h)
        if set(d)-set(fields):bad.append('Неизвестные адреса отверстия '+i)
        for k in fields:
            if d.get(k) is None:missing.append({'field':'hole_deviations.'+i+'.'+k,'question':f'Отверстие {i} ({h["kind"]}): {k}, номинал {h[k]:g}, подтверждённое отклонение мм?'})
    if a.section_y is not None:bad.append('Разрез определяется измеренными осями и свободным участком; --section-y не поддерживается.')
    limits=None
    if not missing and not bad:
        try:limits=validate(g,req)
        except (ValueError,TypeError,KeyError) as exc:bad.append(str(exc))
    return {'status':'needs_input' if missing or bad else 'ready_for_profile_check','profile':'dovetail_guide','step_sha256':before,'geometry':g,'nominal_addresses':addr,'ideal_limit_check':limits,'missing':missing,'blocked':bad,'requirements_template':template,'manual_review':REVIEW,'manufacturing_release_allowed':False}

def cup_questionnaire(step,req,a):
    from bearing_cup_live_contract import REQ,FIELDS,RA,NAME,ORIENT,SCOPE,validate,nominals
    before=sha(step);g=json.loads(run([a.cad_python,SCRIPTS/'bearing_cup_live_geometry.py',step,'--freecad-lib',a.freecad_lib],90))
    if g.get('status')!='verified_geometry' or g.get('step_sha256')!=before or sha(step)!=before:raise ValueError('Геометрия STEP не подтверждена.')
    addr=nominals(g);template={'step_sha256':before,**{k:None for k in ('source','designation','revision','title','material','orientation','functional_scope','seat_fit')},'deviations':{k:None for k in FIELDS},'roughness':{k:None for k in RA}}
    missing=[];bad=[]
    if req.get('step_sha256') is None:missing.append({'field':'step_sha256','question':'Подтвердите текущую ревизию STEP.'})
    elif req['step_sha256']!=before:bad.append('Другая ревизия STEP.')
    if set(req)-REQ:bad.append('Неизвестные/неподдерживаемые требования: '+', '.join(sorted(set(req)-REQ))+'. Ручная ветка.')
    questions={'orientation':'Подтвердите передний вид с +Z и отсутствие нормирования поворота всей группы отверстий: '+ORIENT,
               'functional_scope':'Подтвердите именно ограниченный учебный черновик, где функциональные базы, GD&T, специальные зоны, термообработка и покрытия не заданы. При наличии этих требований ручная ветка: '+SCOPE,
               'seat_fit':'Подтвердите одинаковое требование обоих поясков: H7 с числовыми отклонениями по ГОСТ 25347-2013 или numeric_only. Другие ручные.'}
    for k in ('source','designation','revision','title','material','orientation','functional_scope','seat_fit'):
        if req.get(k) is None:missing.append({'field':k,'question':questions.get(k,k+': подтвердите из конструкторского задания')})
    for key,fields in (('deviations',FIELDS),('roughness',RA)):
        d=req.get(key,{})
        if not isinstance(d,dict):bad.append(key+': ожидается объект.');d={}
        if set(d)-set(fields):bad.append(key+': неизвестные адреса.')
        for k in fields:
            if d.get(k) is None:
                question=(f'{k}: номинал {addr[k]:g}, подтверждённые lower/upper '+('градусы' if k=='hole_angle' else 'мм')+'?' if key=='deviations' else f'{k}: подтверждённое Ra, мкм?')
                missing.append({'field':key+'.'+k,'question':question})
    if a.section_y is not None:bad.append('Разрез определён через ось и два отверстия; --section-y не поддерживается.')
    limits=None
    if not missing and not bad:
        try:limits=validate(g,req)
        except (ValueError,TypeError,KeyError) as exc:bad.append(str(exc))
    return {'status':'needs_input' if missing or bad else 'ready_for_profile_check','profile':'bearing_cup','step_sha256':before,'geometry':g,'nominal_addresses':addr,'ideal_limit_check':limits,'missing':missing,'blocked':bad,'requirements_template':template,'manual_review':REVIEW,'manufacturing_release_allowed':False}

def polar_questionnaire(step,req,a):
    from polar_flange_live_contract import REQ,FIELDS,RA,NAME,ORIENT,validate,nominals,group_nominals
    before=sha(step);g=json.loads(run([a.cad_python,SCRIPTS/'polar_flange_live_geometry.py',step,'--freecad-lib',a.freecad_lib],90))
    if g.get('status')!='verified_geometry' or g.get('step_sha256')!=before or sha(step)!=before:raise ValueError('Геометрия STEP не подтверждена.')
    addr=nominals(g);template={'step_sha256':before,**{k:None for k in ('source','designation','revision','title','material','orientation')},'deviations':{k:None for k in FIELDS},'roughness':{k:None for k in RA},'group_nominals':{k:None for k in ('G1','G2')}}
    missing=[];bad=[]
    if req.get('step_sha256') is None:missing.append({'field':'step_sha256','question':'Подтвердите текущую ревизию STEP.'})
    elif req['step_sha256']!=before:bad.append('Другая ревизия STEP.')
    if set(req)-REQ:bad.append('Неизвестные требования: '+', '.join(sorted(set(req)-REQ))+'. Ручная ветка.')
    for k in ('source','designation','revision','title','material','orientation'):
        if req.get(k) is None:missing.append({'field':k,'question':k+(': подтвердите '+ORIENT if k=='orientation' else ': подтвердите из конструкторского задания')})
    for key,fields in (('deviations',FIELDS),('roughness',RA),('group_nominals',('G1','G2'))):
        d=req.get(key,{})
        if not isinstance(d,dict):bad.append(key+': ожидается объект.');d={}
        if set(d)-set(fields):bad.append(key+': неизвестные адреса.')
        for k in fields:
            if d.get(k) is None:
                question=(f'{k}: номинал {addr[k]:g}, подтверждённое отклонение '+('каждого центра от номинального угла, градусы' if k.endswith('phase') else 'мм')+'?' if key=='deviations' else f'{k}: подтверждённое Ra, мкм?' if key=='roughness' else f'{k}: подтвердите функциональную группу из задания, измеренная геометрия {group_nominals(g)[k]}')
                missing.append({'field':key+'.'+k,'question':question})
    if a.section_y is not None:bad.append('Разрез определён через ось и установочное отверстие; --section-y не поддерживается.')
    limits=None
    if not missing and not bad:
        try:limits=validate(g,req)
        except (ValueError,TypeError,KeyError) as exc:bad.append(str(exc))
    return {'status':'needs_input' if missing or bad else 'ready_for_profile_check','profile':'polar_flange','step_sha256':before,'geometry':g,'nominal_addresses':addr,'ideal_limit_check':limits,'missing':missing,'blocked':bad,'requirements_template':template,'manual_review':REVIEW,'manufacturing_release_allowed':False}

def bent_questionnaire(step,req,a):
    from bent_section_live_contract import REQ,SIZE,RA,SCOPE,ORIENT,validate,addresses,fields,port_nominals
    before=sha(step);g=json.loads(run([a.cad_python,SCRIPTS/'bent_section_live_geometry.py',step,'--freecad-lib',a.freecad_lib],90))
    if g.get('status')!='verified_geometry' or g.get('step_sha256')!=before or sha(step)!=before:raise ValueError('Геометрия STEP не подтверждена.')
    addr=addresses(g);template={'step_sha256':before,**{k:None for k in ('source','designation','revision','title','material','functional_scope','orientation')},'size_deviations':{k:None for k in SIZE},'port_nominals':{p['id']:None for p in g['port_addresses']},'port_deviations':{p['id']:{k:None for k in fields(p)} for p in g['port_addresses']},'roughness':{k:None for k in RA}}
    missing=[];bad=[]
    if req.get('step_sha256') is None:missing.append({'field':'step_sha256','question':'Подтвердите текущую ревизию STEP.'})
    elif req['step_sha256']!=before:bad.append('Другая ревизия STEP.')
    if set(req)-REQ:bad.append('Неизвестные/неподдерживаемые требования: '+', '.join(sorted(set(req)-REQ))+'. Ручная ветка.')
    for k in ('source','designation','revision','title','material','functional_scope','orientation'):
        if req.get(k) is None:missing.append({'field':k,'question':k+(': подтвердите ограниченный учебный черновик без посадок/GD&T/обработки: '+SCOPE if k=='functional_scope' else ': подтвердите направление и отсчёт угла: '+ORIENT if k=='orientation' else ': подтвердите из конструкторского задания')})
    for key,fields0 in (('size_deviations',SIZE),('roughness',RA)):
        d=req.get(key,{})
        if not isinstance(d,dict):bad.append(key+': ожидается объект.');d={}
        if set(d)-set(fields0):bad.append(key+': неизвестные адреса.')
        for k in fields0:
            if d.get(k) is None:missing.append({'field':key+'.'+k,'question':f'{k}: номинал {addr["size"][k]:g}, допуск ± мм?' if key=='size_deviations' else f'{k}: подтверждённое Ra, мкм?'})
    confirmed=req.get('port_nominals',{})
    if not isinstance(confirmed,dict):bad.append('port_nominals: нужен объект');confirmed={}
    if set(confirmed)-{'P1','P2'}:bad.append('Неизвестные номинальные адреса.')
    pd=req.get('port_deviations',{})
    if not isinstance(pd,dict):bad.append('port_deviations: нужен объект');pd={}
    if set(pd)-{'P1','P2'}:bad.append('Неизвестные отверстия.')
    for p in g['port_addresses']:
        i=p['id']
        if confirmed.get(i) is None:missing.append({'field':'port_nominals.'+i,'question':f'Подтвердите положение, диаметры, глубины и окончание {i}; измерено {port_nominals(g)[i]}'})
        d=pd.get(i,{})
        if not isinstance(d,dict):bad.append(i+': нужен объект');d={}
        if set(d)-set(fields(p)):bad.append(i+': неизвестные адреса.')
        for k in fields(p):
            if d.get(k) is None:missing.append({'field':'port_deviations.'+i+'.'+k,'question':f'{i} ({p["termination"]}): {k}, номинал {p[k]}, подтверждённое отклонение {("градусы" if k=="angle_deg" else "мм")}?'})
    if a.section_y is not None:bad.append('Ломаный разрез определяется двумя радиальными плоскостями; --section-y не поддерживается.')
    limits=None
    if not missing and not bad:
        try:
            limits=validate(g,req)
            from bent_section_live import layout
            layout(g)
        except (ValueError,TypeError,KeyError) as exc:bad.append(str(exc))
    return {'status':'needs_input' if missing or bad else 'ready_for_profile_check','profile':'bent_section','step_sha256':before,'geometry':g,'nominal_addresses':addr,'ideal_limit_check':limits,'missing':missing,'blocked':bad,'requirements_template':template,'manual_review':REVIEW,'manufacturing_release_allowed':False}


def arc_questionnaire(step,req,a):
    from arc_slot_live_contract import REQ,SIZE,SLOTS,PORTS,RA,SCOPE,ORIENT,validate,nominals
    before=sha(step);g=json.loads(run([a.cad_python,SCRIPTS/'arc_slot_live_geometry.py',step,'--freecad-lib',a.freecad_lib],120))
    if g.get('status')!='verified_geometry' or g.get('step_sha256')!=before or sha(step)!=before:raise ValueError('Геометрия STEP не подтверждена.')
    addr=nominals(g);template={'step_sha256':before,**{k:None for k in ('source','designation','revision','title','material','functional_scope','orientation')},'nominals':{'size':None,'slots':{k:None for k in ('S1','S2')},'ports':{k:None for k in ('P3','P4')}},'size_deviations':{k:None for k in SIZE},'slot_deviations':{k:{v:None for v in SLOTS} for k in ('S1','S2')},'port_deviations':{k:{v:None for v in PORTS} for k in ('P3','P4')},'roughness':{k:None for k in RA}}
    missing=[];bad=[]
    if req.get('step_sha256') is None:missing.append({'field':'step_sha256','question':'Подтвердите текущую ревизию STEP.'})
    elif req['step_sha256']!=before:bad.append('Другая ревизия STEP.')
    if set(req)-REQ:bad.append('Неизвестные/неподдерживаемые требования: '+', '.join(sorted(set(req)-REQ))+'. Ручная ветка.')
    for k in ('source','designation','revision','title','material','functional_scope','orientation'):
        if req.get(k) is None:missing.append({'field':k,'question':k+(': подтвердите ограниченный учебный черновик с группами Ra без посадок/GD&T/обработки: '+SCOPE if k=='functional_scope' else ': подтвердите ориентацию; α2 на чертеже от −X, в номиналах STEP абсолютный угол от +X: '+ORIENT if k=='orientation' else ': подтвердите из конструкторского задания')})
    n=req.get('nominals',{})
    if not isinstance(n,dict):bad.append('nominals: требуется объект');n={}
    if set(n)-{'size','slots','ports'}:bad.append('Неизвестные номинальные адреса.')
    if n.get('size') is None:missing.append({'field':'nominals.size','question':'Подтвердите геометрические номиналы '+str(addr['size'])})
    for key in ('slots','ports'):
        v=n.get(key,{})
        if not isinstance(v,dict):bad.append('nominals.'+key+': требуется объект');v={}
        if set(v)-set(addr[key]):bad.append('Неизвестный номинальный адрес в '+key)
        for k,q in addr[key].items():
            if v.get(k) is None:missing.append({'field':'nominals.'+key+'.'+k,'question':f'Подтвердите точный адрес {k}: {q}'})
    def ask(key,fields0,v,n):
        if not isinstance(v,dict):bad.append(key+': ожидается объект.');v={}
        if set(v)-set(fields0):bad.append(key+': неизвестные адреса.')
        for k in fields0:
            if v.get(k) is None:missing.append({'field':key+'.'+k,'question':f'{k}: подтвержденное Ra (мкм), группа поверхностей целиком?' if key=='roughness' else f'{k}: измерено {n[k]}, подтвердите отклонение ({("градусы" if k.endswith("_deg") else "мм")}).'})
    ask('size_deviations',SIZE,req.get('size_deviations',{}),addr['size']);ask('roughness',RA,req.get('roughness',{}),{})
    for k,fields0,kind in (('slot_deviations',SLOTS,'slots'),('port_deviations',PORTS,'ports')):
        v=req.get(k,{})
        if not isinstance(v,dict):bad.append(k+': нужен объект');v={}
        if set(v)-set(addr[kind]):bad.append(k+': неизвестный адрес.')
        for i,q in addr[kind].items():ask(k+'.'+i,fields0,v.get(i,{}),q)
    if a.section_y is not None:bad.append('Разрезы определены измеренными центрами расточек и радиальной плоскостью; --section-y не поддерживается.')
    limits=None
    if not missing and not bad:
        try:limits=validate(g,req)
        except (ValueError,TypeError,KeyError) as exc:bad.append(str(exc))
    return {'status':'needs_input' if missing or bad else 'ready_for_profile_check','profile':'arc_slot_plate','step_sha256':before,'geometry':g,'nominal_addresses':addr,'ideal_limit_check':limits,'missing':missing,'blocked':bad,'requirements_template':template,'manual_review':REVIEW,'manufacturing_release_allowed':False}


def spherical_questionnaire(step,req,a):
    from spherical_plate_live_contract import REQ,SIZE,SEAT,PORTS,RA,SCOPE,ORIENT,validate,nominals
    before=sha(step);g=json.loads(run([a.cad_python,SCRIPTS/'spherical_plate_live_geometry.py',step,'--freecad-lib',a.freecad_lib],120))
    if g.get('status')!='verified_geometry' or g.get('step_sha256')!=before or sha(step)!=before:raise ValueError('Геометрия STEP не подтверждена.')
    addr=nominals(g);template={'step_sha256':before,**{k:None for k in ('source','designation','revision','title','material','functional_scope','orientation')},'nominals':{'size':None,'seat':None,'ports':{k:None for k in ('K1','K2','K3')}},'size_deviations':{k:None for k in SIZE},'seat_deviations':{k:None for k in SEAT},'port_deviations':{k:{v:None for v in PORTS} for k in ('K1','K2','K3')},'roughness':{k:None for k in RA}}
    missing=[];bad=[]
    if req.get('step_sha256') is None:missing.append({'field':'step_sha256','question':'Подтвердите текущую ревизию STEP.'})
    elif req['step_sha256']!=before:bad.append('Другая ревизия STEP.')
    if set(req)-REQ:bad.append('Неизвестные/неподдерживаемые требования: '+', '.join(sorted(set(req)-REQ))+'. Ручная ветка.')
    for k in ('source','designation','revision','title','material','functional_scope','orientation'):
        if req.get(k) is None:missing.append({'field':k,'question':k+(': подтвердите узкое учебное задание '+SCOPE if k=='functional_scope' else ': подтвердите ориентацию '+ORIENT if k=='orientation' else ': подтвердите из конструкторского задания')})
    n=req.get('nominals',{})
    if not isinstance(n,dict):bad.append('nominals: требуется объект');n={}
    if set(n)-{'size','seat','ports'}:bad.append('Неизвестные номинальные адреса.')
    for key in ('size','seat'):
        if n.get(key) is None:missing.append({'field':'nominals.'+key,'question':'Подтвердите геометрические номиналы '+str(addr[key])})
    v=n.get('ports',{})
    if not isinstance(v,dict):bad.append('nominals.ports: требуется объект');v={}
    if set(v)-set(addr['ports']):bad.append('Неизвестный номинальный адрес отверстия.')
    for k,qq in addr['ports'].items():
        if v.get(k) is None:missing.append({'field':'nominals.ports.'+k,'question':f'Подтвердите точный адрес {k}: {qq}'})
    def ask(key,fields0,v,n):
        if not isinstance(v,dict):bad.append(key+': ожидается объект.');v={}
        if set(v)-set(fields0):bad.append(key+': неизвестные адреса.')
        for k in fields0:
            if v.get(k) is None:missing.append({'field':key+'.'+k,'question':f'{k}: подтвержденное Ra (мкм)?' if key=='roughness' else f'{k}: измерено {n[k]}, подтвердите симметричное отклонение ({("градусы" if k.endswith("_deg") else "мм")}).'})
    for k,fields0,kind in [('size_deviations',SIZE,'size'),('seat_deviations',SEAT,'seat')]:ask(k,fields0,req.get(k,{}),addr[kind])
    ask('roughness',RA,req.get('roughness',{}),{})
    v=req.get('port_deviations',{})
    if not isinstance(v,dict):bad.append('port_deviations: нужен объект');v={}
    if set(v)-set(addr['ports']):bad.append('port_deviations: неизвестный адрес.')
    for i,qq in addr['ports'].items():ask('port_deviations.'+i,PORTS,v.get(i,{}),qq)
    if a.section_y is not None:bad.append('Разрезы определены измеренными центрами и A2; --section-y не поддерживается.')
    limits=None
    if not missing and not bad:
        try:limits=validate(g,req)
        except (ValueError,TypeError,KeyError) as exc:bad.append(str(exc))
    return {'status':'needs_input' if missing or bad else 'ready_for_profile_check','profile':'spherical_plate','step_sha256':before,'geometry':g,'nominal_addresses':addr,'ideal_limit_check':limits,'missing':missing,'blocked':bad,'requirements_template':template,'manual_review':REVIEW,'manufacturing_release_allowed':False}


def opposed_inner_questionnaire(step,req,a):
    from opposed_inner_cone_spindle_live_geometry import read
    from opposed_inner_cone_spindle_live_contract import questionnaire as q
    before=sha(step)
    try:g=read(step)
    except (ValueError,RuntimeError,AssertionError,TypeError,OSError) as exc:
        return {'status':'manual_review','profile':'opposed_inner_cone_spindle','step_sha256':before,'blocked':[str(exc)],'missing':[],'manufacturing_release_allowed':False,'manual_review':REVIEW}
    if g['step_sha256']!=before or sha(step)!=before:raise ValueError('Геометрия STEP не подтверждена.')
    return {**q(g,req,a.section_y),'manual_review':REVIEW}


def dual_cone_questionnaire(step,req,a):
    from dual_cone_shaft_live_contract import REQ,STATIONS,DIAMETERS,SLOT,RA,SCOPE,ORIENT,NO_MATERIAL,NO_GENERAL,validate,nominals
    from dual_cone_shaft_live_exact import verify_exact
    before=sha(step);g=json.loads(run([a.cad_python,SCRIPTS/'dual_cone_shaft_live_geometry.py',step,'--freecad-lib',a.freecad_lib],120))
    if g.get('status')!='verified_geometry' or g.get('step_sha256')!=before or sha(step)!=before:raise ValueError('Геометрия STEP не подтверждена.')
    # Mandatory adaptive independent gate even for prepare, not only drawing.
    g['high_precision']=verify_exact(step,g)
    addr=nominals(g);template={'step_sha256':before,**{k:None for k in ('source','designation','revision','title','material','functional_scope','orientation')},'nominals':{'stations':None,'diameters':None,'slot':None},'station_deviations':{k:None for k in STATIONS},'diameter_deviations':{k:None for k in DIAMETERS},'slot_deviations':{k:None for k in SLOT},'roughness':{k:None for k in RA}}
    missing=[];bad=[]
    if req.get('step_sha256') is None:missing.append({'field':'step_sha256','question':'Подтвердите текущую ревизию STEP.'})
    elif req['step_sha256']!=before:bad.append('Другая ревизия STEP.')
    if set(req)-REQ:bad.append('Неизвестные/неподдерживаемые требования: '+', '.join(sorted(set(req)-REQ))+'. Ручная ветка.')
    for k in ('source','designation','revision','title','material','functional_scope','orientation'):
        if req.get(k) is None:missing.append({'field':k,'question':k+(': подтвердите узкое учебное задание '+SCOPE if k=='functional_scope' else ': подтвердите ориентацию '+ORIENT if k=='orientation' else ': подтверждённый материал или явное '+NO_MATERIAL if k=='material' else ': подтвердите из конструкторского задания')})
    n=req.get('nominals',{})
    if not isinstance(n,dict):bad.append('nominals: требуется объект');n={}
    if set(n)-{'stations','diameters','slot'}:bad.append('Неизвестные номинальные адреса.')
    for key in ('stations','diameters','slot'):
        if n.get(key) is None:missing.append({'field':'nominals.'+key,'question':'Подтвердите геометрические номиналы '+str(addr[key])})
    def ask(key,fields0,v,n):
        if not isinstance(v,dict):bad.append(key+': ожидается объект.');v={}
        if set(v)-set(fields0):bad.append(key+': неизвестные адреса.')
        for k in fields0:
            if v.get(k) is None:missing.append({'field':key+'.'+k,'question':(f'{k}: подтвержденное Ra (мкм)?'+(' или явное '+NO_GENERAL if k=='remaining' else '')) if key=='roughness' else f'{k}: измерено {n[k]}, подтвердите симметричное отклонение (мм).'})
    for k,fields0,kind in [('station_deviations',STATIONS,'stations'),('diameter_deviations',DIAMETERS,'diameters'),('slot_deviations',SLOT,'slot')]:ask(k,fields0,req.get(k,{}),addr[kind])
    ask('roughness',RA,req.get('roughness',{}),{})
    if a.section_y is not None:bad.append('Два действительных осевых разреза; --section-y не поддерживается.')
    limits=None
    if not missing and not bad:
        try:limits=validate(g,req)
        except (ValueError,TypeError,KeyError) as exc:bad.append(str(exc))
    return {'status':'needs_input' if missing or bad else 'ready_for_profile_check','profile':'dual_cone_shaft','step_sha256':before,'geometry':g,'nominal_addresses':addr,'ideal_limit_check':limits,'missing':missing,'blocked':bad,'requirements_template':template,'manual_review':REVIEW,'manufacturing_release_allowed':False}


def conical_questionnaire(step,req,a):
    from conical_sleeve_live_contract import REQ,FIELDS,LABELS,NAME,MODE,one_line,deviation,parse_number,number,taper_limit,control_nominal,validate
    from conical_sleeve_live_geometry import exact_taper
    before=sha(step)
    cmd=[a.cad_python,SCRIPTS/'conical_sleeve_live_geometry.py',step,'--freecad-lib',a.freecad_lib]
    g=json.loads(run(cmd,90))
    if g.get('status')!='verified_geometry' or g.get('step_sha256')!=before or sha(step)!=before:
        raise ValueError('Не подтверждена текущая геометрия конической втулки.')
    template={'step_sha256':before,**{k:None for k in ('designation','revision','source','material','title','mode','plane_from_flange_mm','diameter_at_plane_mm','taper_limits')},'deviations':{k:None for k in FIELDS},'cone_ra':None,'general_ra':None}
    missing=[];bad=[]
    if req.get('step_sha256') is None:missing.append({'field':'step_sha256','question':'Подтвердите SHA-256 именно этой ревизии STEP.'})
    elif req['step_sha256']!=before:bad.append('SHA-256 требований не совпадает. Не перепривязывать автоматически.')
    if set(req)-REQ:bad.append('Неизвестные/неподдерживаемые требования: '+', '.join(sorted(set(req)-REQ))+'. Не удалять; ручная ветка.')
    for k,label in {**COMMON,'revision':'Обозначение ревизии','title':f'Подтвердите наименование «{NAME}»'}.items():
        v=req.get(k)
        if v is None or isinstance(v,str) and not v.strip():missing.append({'field':k,'question':label+'?'})
        elif not one_line(v):bad.append(k+': нужен непустой однострочный текст.')
    if req.get('title') is not None and req.get('title')!=NAME:bad.append('Иное наименование требует ручной компоновки.')
    if req.get('mode') is None:missing.append({'field':'mode','question':'Подтвердите схему назначения требований: диаметр в заданном контрольном сечении и интервалы конусности (diameter_at_fixed_plane)?'})
    elif req['mode']!=MODE:bad.append('Иная схема задания конуса поддерживается только вручную.')
    pp=req.get('plane_from_flange_mm');actual=None
    if pp is None:missing.append({'field':'plane_from_flange_mm','question':f'Где контрольное сечение от нижнего торца z=0? Измеренный наружный конус расположен на z={g["size"][1]:g}…{g["size"][2]:g} мм; ограниченная компоновка допускает 15–30 мм и отступ не менее 5 мм от концов конуса.'})
    else:
        try:actual=control_nominal(g,pp)
        except (ValueError,TypeError) as exc:bad.append('plane_from_flange_mm: '+str(exc))
        if actual is not None:
            current=json.loads(run([*cmd,'--control-plane',str(pp)],90))
            if current.get('step_sha256')!=before or current.get('size')!=g.get('size') or current.get('section')!=g.get('section') or sha(step)!=before or abs(current.get('control',{}).get('diameter_at_plane_mm',-1)-float(actual))>1e-6:
                raise ValueError('Не совпала фактическая геометрия в подтверждаемой плоскости.')
            g=current
    dd=req.get('diameter_at_plane_mm')
    if dd is None:missing.append({'field':'diameter_at_plane_mm','question':('Какой утверждён номинальный диаметр в контрольной плоскости? '+(f'Измерено Ø{float(actual):g} мм; подтвердите или уточните.' if actual is not None else 'Сначала нужна плоскость контроля.'))})
    else:
        try:
            v=number(dd,3)
            if actual is not None and v!=actual:bad.append('diameter_at_plane_mm: не совпал с фактическим диаметром STEP.')
        except ValueError as exc:bad.append('diameter_at_plane_mm: '+str(exc))
    tl=req.get('taper_limits');nom=exact_taper(g)
    if tl is None:missing.append({'field':'taper_limits','question':f'Укажите два утверждённых предельных значения конусности C, десятичными строками. Из STEP номинальное C={float(nom):g} (диаметр/осевая длина), но пределы не измеряются из модели.'})
    else:
        try:
            if not isinstance(tl,list) or len(tl)!=2:raise ValueError('Нужны два значения.')
            lo,hi=map(taper_limit,tl)
            if not lo<nom<hi:raise ValueError('Номинальное C из STEP не входит в интервал.')
        except ValueError as exc:bad.append('taper_limits: '+str(exc))
    addr=dict(zip(FIELDS,(*g['size'][:6],float(actual) if actual is not None else None)))
    dev=req.get('deviations',{})
    if not isinstance(dev,dict):bad.append('deviations: нужен объект');dev={}
    if set(dev)-set(FIELDS):bad.append('Лишние адреса отклонений: '+', '.join(sorted(set(dev)-set(FIELDS))))
    for k in FIELDS:
        v=dev.get(k);n=addr[k]
        if v is None:missing.append({'field':'deviations.'+k,'question':f'Подтвердите индивидуальное отклонение для {LABELS[k]}, '+(f'номинал {n:g} мм.' if n is not None else 'номинал после выбора контрольной плоскости.')+' Строка ±… либо +… при нулевом нижнем; иные случаи ручные.'})
        else:
            try:deviation(v)
            except ValueError as exc:bad.append('deviations.'+k+': '+str(exc))
    for k,label in [('cone_ra','Ra наружной конической поверхности'),('general_ra','Общее Ra остальных поверхностей, включая цилиндры')]:
        v=req.get(k)
        if v is None:missing.append({'field':k,'question':label+', мкм?'})
        else:
            try:parse_number(v,25)
            except ValueError as exc:bad.append(k+': '+str(exc))
    if a.section_y is not None:bad.append('Плоскость осевого разреза определяется осью STEP; --section-y не поддерживается.')
    limits=None
    if not missing and not bad:
        try:limits=validate(g,req)
        except (ValueError,TypeError,KeyError) as exc:bad.append(str(exc))
    return {'status':'needs_input' if missing or bad else 'ready_for_profile_check','profile':'conical_sleeve','step_sha256':before,'geometry':g,'nominal_addresses_mm':addr,'ideal_limit_check':limits,'missing':missing,'blocked':bad,'requirements_template':template,'manual_review':REVIEW,'manufacturing_release_allowed':False}


def questionnaire(step,profile,req,section_y):
    import math
    req=req or {}; h=sha(step); missing=[]; bad=[]; template={'step_sha256':h}
    common={**COMMON,**({'title':'Наименование детали'} if profile in EXTRA else {})}
    for k,label in common.items():
        template[k]=None
        if not isinstance(req.get(k),str) or not req[k].strip(): missing.append({'field':k,'question':label+'?'})
    if req.get('step_sha256') is None: missing.append({'field':'step_sha256','question':'Подтвердите, что требования относятся к этой версии STEP (SHA-256 указан выше).'})
    elif req['step_sha256']!=h: bad.append('SHA-256 требований не совпадает с текущим STEP. Не перепривязывать автоматически.')
    allowed=set(template)
    if profile in ('flange','pocket'):
        dims=FLANGE if profile=='flange' else POCKET
        rough={'bore_ra':'стенка центрального отверстия','back_ra':'задний торец'} if profile=='flange' else {'floor_ra':'дно кармана','wall_ra':'стенки кармана'}
        for group,keys,limit in [('tolerances_mm',dims,1),('roughness_um',rough,25)]:
            allowed.add(group); template[group]={k:None for k in keys}; vals=req.get(group,{})
            if not isinstance(vals,dict): bad.append(group+': ожидается объект'); continue
            if set(vals)-set(keys):bad.append(group+': неизвестные адреса '+', '.join(sorted(set(vals)-set(keys))))
            for k,label in keys.items():
                v=vals.get(k)
                if v is None: missing.append({'field':group+'.'+k,'question':('Каково симметричное отклонение ± в мм: ' if group=='tolerances_mm' else 'Какое Ra, мкм: ')+label+'?'})
                elif type(v) not in (int,float) or not math.isfinite(v) or not 0<v<=limit: bad.append(group+'.'+k+': значение вне проверенного диапазона профиля; нужна ручная ветка.')
    else:
        allowed|=EXTRA[profile]
        if profile=='bushing':
            for k,label in [('bore_fit','Поле допуска сквозного отверстия'),('bore_ra_um','Ra сквозного отверстия, мкм'),('counterbore_rz_um','Rz цилиндра расточки, мкм')]:
                template[k]=None
                if req.get(k) is None: missing.append({'field':k,'question':label+'? Если требование иное или не применимо, нужна отдельная проверка.'})
            if section_y is None: missing.append({'field':'section_y','question':'Подтвердите координату плоскости Y (мм), проходящей через ось втулки.'})
        elif profile=='shaft':
            # Допуски могут задаваться индивидуально и/или общим указанием. D1…D8 требует адресной сверки по модели.
            if not req.get('shaft_fits') and not req.get('shaft_general_tolerances'):
                missing.append({'field':'shaft_fits / shaft_general_tolerances','question':'Какие шейки имеют поля допусков (D1…D8 после сверки геометрии) и какие подтверждённые общие допуски действуют?'})
        elif profile=='manifold':
            if not req.get('housing_roughness'): missing.append({'field':'housing_roughness','question':'Какие каналы имеют Ra/Rz, укажите отдельно для каждого в соответствии с их адресами?'})
            if not req.get('housing_section_diameter_pm_mm') and not req.get('housing_detail_requirements'): missing.append({'field':'housing_section_diameter_pm_mm / housing_detail_requirements','question':'Какие отклонения относятся к диаметрам и глубинам каналов? Укажите адреса после сверки.'})
    if set(req)-allowed: bad.append('Профиль не обрабатывает: '+', '.join(sorted(set(req)-allowed))+'. Не удалять требования: нужна ручная ветка.')
    return {'status':'needs_input' if missing or bad else 'ready_for_profile_check','profile':profile,'step_sha256':h,'missing':missing,'blocked':bad,'requirements_template':template,'manual_review':REVIEW,'manufacturing_release_allowed':False}

def doctor(a):
    checks={k:bool(shutil.which(k)) for k in ['pdftotext','pdftoppm','pdftocairo','pdfinfo','pdfimages']}
    for k in ['reportlab','fitz','cadquery','ezdxf']: checks[k]=importlib.util.find_spec(k) is not None
    try: checks['freecad']=run([a.cad_python,'-c','import sys;sys.path.insert(0,sys.argv[1]);import FreeCAD,Part,FreeCADGui;print(".".join(FreeCAD.Version()[:3]))',a.freecad_lib],30).strip().splitlines()[-1]
    except (ValueError,OSError,subprocess.TimeoutExpired):checks['freecad']=False
    core=['pdftotext','pdftoppm','pdftocairo','pdfinfo','pdfimages','reportlab','fitz','freecad']
    ok=all(checks[x] for x in core)
    return {'status':'ready' if ok else 'missing_dependencies','checks':checks,'optional_full_corpus':['cadquery','ezdxf'],'profile_extra_dependencies':{'conical_sleeve':{'cadquery':checks['cadquery']},'opposed_inner_cone_spindle':{'cadquery':checks['cadquery']}},'cad_python':a.cad_python,'freecad_lib':str(a.freecad_lib),'manufacturing_release_allowed':False}

def draw(a, step, req, out, *, demo=False):
    if a.profile=='manifold' and not a.experimental_headless:
        emit({'status':'blocked','reason':'FreeCAD 1.0 TechDraw в этом профиле иногда зависает при headless-экспорте. Используйте архивный пример либо --experimental-headless для отдельного испытания.','manufacturing_release_allowed':False});return 2
    q=slot_questionnaire(step,req,a) if a.profile=='slotted_plate' else eccentric_questionnaire(step,req,a) if a.profile=='eccentric_bush' else conical_questionnaire(step,req,a) if a.profile=='conical_sleeve' else polar_questionnaire(step,req,a) if a.profile=='polar_flange' else cup_questionnaire(step,req,a) if a.profile=='bearing_cup' else dovetail_questionnaire(step,req,a) if a.profile=='dovetail_guide' else stepped_questionnaire(step,req,a) if a.profile=='stepped_section' else bent_questionnaire(step,req,a) if a.profile=='bent_section' else arc_questionnaire(step,req,a) if a.profile=='arc_slot_plate' else spherical_questionnaire(step,req,a) if a.profile=='spherical_plate' else dual_cone_questionnaire(step,req,a) if a.profile=='dual_cone_shaft' else opposed_inner_questionnaire(step,req,a) if a.profile=='opposed_inner_cone_spindle' else questionnaire(step,a.profile,req,a.section_y)
    if q['status']!='ready_for_profile_check':
        emit(q); return 3
    out=target(out); before=sha(step)
    with tempfile.TemporaryDirectory(prefix='spurv-entry-') as tmp:
        tmp=Path(tmp); stage=tmp/'result'; rpath=tmp/'requirements.json'; inner=dict(req)
        # FreeCAD 1.0 TechDraw may stall during PDF export on Unicode or long paths.
        # Give native CAD only short local staging paths; verify bytes before and after.
        model=tmp/'source.step';shutil.copyfile(step,model)
        if sha(model)!=before:raise ValueError('Копия STEP не совпадает с исходником.')
        if a.profile=='bushing': inner.pop('step_sha256') # legacy interface; outer revision verified before/after.
        write_json(rpath,inner)
        if a.profile in ['flange','pocket','slotted_plate','eccentric_bush','conical_sleeve','polar_flange','bearing_cup','dovetail_guide','stepped_section','bent_section','arc_slot_plate','spherical_plate','dual_cone_shaft','opposed_inner_cone_spindle']:
            script={'flange':'run_flange.py','pocket':'pocket_sheet.py','slotted_plate':'slot_sheet.py','eccentric_bush':'eccentric_bush_live.py','conical_sleeve':'conical_sleeve_live.py','polar_flange':'polar_flange_live.py','bearing_cup':'bearing_cup_live.py','dovetail_guide':'dovetail_guide_live.py','stepped_section':'stepped_section_live.py','bent_section':'bent_section_live.py','arc_slot_plate':'arc_slot_live.py','spherical_plate':'spherical_plate_live.py','dual_cone_shaft':'dual_cone_shaft_live.py','opposed_inner_cone_spindle':'opposed_inner_cone_spindle_live.py'}[a.profile]
            run([sys.executable,SCRIPTS/script,model,rpath,stage,'--freecad-lib',a.freecad_lib,'--cad-python',a.cad_python]+(['--live'] if a.profile=='slotted_plate' else ['--live-terminal'] if a.profile in ('flange','pocket') else []))
            report=read_json(stage/'acceptance.json')
            if report.get('release_allowed') is not False or report.get('pdf_sha256')!=sha(stage/'drawing.pdf'): raise ValueError('Не подтверждён PDF профиля.')
            if a.profile=='slotted_plate':
                geom=read_json(stage/'geometry.json')
                if report.get('live_layout_text_bounds_checked') is not True or geom.get('requirements')!=req or geom.get('features')!=q['geometry']['features'] or geom.get('dimensions_mm')!=q['geometry']['dimensions_mm']:
                    raise ValueError('Геометрия/требования slotted_plate не совпали с предварительной проверкой.')
            if a.profile=='eccentric_bush':
                geom=read_json(stage/'geometry.json')
                if geom.get('requirements')!=req or geom.get('step_sha256')!=before or geom.get('size')!=q['geometry']['size'] or geom.get('section')!=q['geometry']['section'] or report.get('live_layout_scope')!=geom.get('live_layout'):
                    raise ValueError('Геометрия/требования eccentric_bush не совпали с предварительной проверкой.')
            if a.profile=='stepped_section':
                geom=read_json(stage/'geometry.json')
                if geom!=q['geometry'] or report.get('ideal_limit_check')!=q.get('ideal_limit_check') or report.get('step_sha256')!=before or report.get('requirements_sha256')!=sha(rpath):
                    raise ValueError('Геометрия/требования stepped_section не совпали с предварительной проверкой.')
            if a.profile=='dovetail_guide':
                geom=read_json(stage/'geometry.json')
                if geom!=q['geometry'] or report.get('ideal_limit_check')!=q.get('ideal_limit_check') or report.get('step_sha256')!=before or report.get('requirements_sha256')!=sha(rpath):
                    raise ValueError('Геометрия/требования dovetail_guide не совпали с предварительной проверкой.')
            if a.profile=='bearing_cup':
                geom=read_json(stage/'geometry.json')
                if geom!=q['geometry'] or report.get('ideal_limit_check')!=q.get('ideal_limit_check') or report.get('step_sha256')!=before or report.get('requirements_sha256')!=sha(rpath):
                    raise ValueError('Геометрия/требования bearing_cup не совпали с предварительной проверкой.')
            if a.profile=='bent_section':
                geom=read_json(stage/'geometry.json')
                if geom!=q['geometry'] or report.get('ideal_limit_check')!=q.get('ideal_limit_check') or report.get('step_sha256')!=before or report.get('requirements_sha256')!=sha(rpath):
                    raise ValueError('Геометрия/требования bent_section не совпали с предварительной проверкой.')
            if a.profile=='arc_slot_plate':
                geom=read_json(stage/'geometry.json')
                if geom!=q['geometry'] or report.get('ideal_limit_check')!=q.get('ideal_limit_check') or report.get('step_sha256')!=before or report.get('requirements_sha256')!=sha(rpath):
                    raise ValueError('Геометрия/требования arc_slot_plate не совпали с предварительной проверкой.')
            if a.profile=='spherical_plate':
                geom=read_json(stage/'geometry.json')
                if geom!=q['geometry'] or report.get('ideal_limit_check')!=q.get('ideal_limit_check') or report.get('step_sha256')!=before or report.get('requirements_sha256')!=sha(rpath):
                    raise ValueError('Геометрия/требования spherical_plate не совпали с предварительной проверкой.')
            if a.profile=='dual_cone_shaft':
                geom=read_json(stage/'geometry.json')
                if geom!=q['geometry'] or report.get('ideal_limit_check')!=q.get('ideal_limit_check') or report.get('step_sha256')!=before or report.get('requirements_sha256')!=sha(rpath):
                    raise ValueError('Геометрия/требования dual_cone_shaft не совпали с предварительной проверкой.')
            if a.profile=='opposed_inner_cone_spindle':
                geom=read_json(stage/'geometry.json')
                if geom!=q['geometry'] or report.get('ideal_limit_check')!=q.get('ideal_limit_check') or report.get('step_sha256')!=before or report.get('requirements_sha256')!=sha(rpath):
                    raise ValueError('Геометрия/требования opposed_inner_cone_spindle не совпали с предварительной проверкой.')
            if a.profile=='polar_flange':
                geom=read_json(stage/'geometry.json');measured=dict(geom);confirmed=measured.pop('requirements',None)
                if confirmed!=req or measured!=q['geometry'] or report.get('ideal_limit_check')!=q.get('ideal_limit_check') or report.get('step_sha256')!=before or report.get('requirements_sha256')!=sha(rpath):
                    raise ValueError('Геометрия/требования polar_flange не совпали с предварительной проверкой.')
            if a.profile=='conical_sleeve':
                geom=read_json(stage/'geometry.json')
                measured=dict(geom);confirmed=measured.pop('requirements',None)
                if confirmed!=req or measured!=q['geometry'] or report.get('live_layout_scope')!=geom.get('live_layout') or report.get('ideal_limit_check')!=q.get('ideal_limit_check'):
                    raise ValueError('Геометрия/контрольное сечение/требования conical_sleeve не совпали с предварительной проверкой.')
        else:
            flag={'shaft':'--shaft','bushing':'--bushing','manifold':'--housing'}[a.profile]
            # Keep even macro/template paths and working directory ASCII for older Qt/FreeCAD.
            shutil.copytree(SCRIPTS,tmp/'scripts',ignore=shutil.ignore_patterns('__pycache__'))
            shutil.copytree(ROOT/'assets',tmp/'assets')
            cmd=[a.cad_python,tmp/'scripts/run_freecad.py',model,stage,'--freecad-lib',a.freecad_lib.resolve(),flag,'--requirements',rpath]
            if a.profile=='bushing':cmd+=['--section-y',a.section_y]
            # Fresh CAD profile avoids writing to user settings and conflicts between simultaneous jobs.
            private={}
            for k in ("HOME","XDG_CONFIG_HOME","XDG_DATA_HOME","XDG_CACHE_HOME","XDG_RUNTIME_DIR"):
                d=tmp/k;d.mkdir(mode=0o700);private[k]=str(d)
            run(cmd,timeout=45 if a.profile=='manifold' else 120,overrides=private,cwd=tmp)
            report=read_json(stage/'report.json')
            key={'shaft':'shaft','bushing':'bushing','manifold':'housing'}[a.profile]
            data=report.get(key)
            if (not isinstance(data,dict) or (key!='bushing' and data.get('status')!='verified_geometry') or report.get('status')!='draft_not_for_manufacturing' or report.get('source_sha256')!=before):raise ValueError('Выбранный профиль не подтвердил геометрию.')
            if report.get('eskd_review',{}).get('release_allowed') is not False:raise ValueError('Некорректный статус проверки.')
            for filename in ['drawing.pdf','drawing.FCStd']:
                if report.get('output_sha256',{}).get(filename)!=sha(stage/filename):raise ValueError('Хеш выхода не совпадает: '+filename)
            if a.profile=='manifold':
                if data.get('native_pdf_color_guard')!='selected_svg_rgb_styles_no_chromatic_color' or not data.get('native_print_role_properties'):
                    raise ValueError('Нативный цветовой контроль и свойства линий не подтверждены.')
                fixture=ROOT/'examples/demo-pair/housing.json'
                if fixture.is_file() and req==read_json(fixture):
                    from native_housing_pdf_style import audit as style_audit
                    style=style_audit(stage/'drawing.pdf')
                    if style['findings']:
                        raise ValueError('Нативный PDF 0011: '+json.dumps(style['findings'],ensure_ascii=False))
                    data['native_pdf_width_normative_status']='fixed_0011_witnesses_passed'
                    data['native_pdf_style']=style['roles']
                    write_json(stage/'report.json',report)
        info=run(['pdfinfo',stage/'drawing.pdf'],30)
        if not any(line.split()==['Pages:','1'] for line in info.splitlines()): raise ValueError('Требуется однолистовой PDF.')
        # Forward gate for actual generator routes selecting auxiliary Form1.
        # This is selected paper address/ink review, not applicability or release.

        if a.profile in FORM1_AUX_PROFILES or getattr(a,'require_form1_aux',False):
            from pdf_form1_aux_gate import review as verify_form1_aux
            aux=verify_form1_aux(stage/'drawing.pdf',req['designation'],required=True)
            write_json(stage/'form1-aux-review.json',aux)
        if sha(step)!=before or sha(model)!=before:raise ValueError('Исходный STEP изменился при выполнении.')
        shutil.copyfile(model,stage/'source.step');write_json(stage/'requirements.json',req)
        files={p.name:sha(p) for p in stage.iterdir() if p.is_file()}
        receipt={'status':'checked_draft_not_for_manufacturing','profile':a.profile,'demo':demo,'step_sha256':before,'files_sha256':files,'manual_review':REVIEW,'manufacturing_release_allowed':False}
        write_json(stage/'package.json',receipt)
        with tempfile.TemporaryDirectory(prefix='.spurv-publish-',dir=out.parent) as pub:
            finalstage=Path(pub)/'payload';shutil.copytree(stage,finalstage)
            if any(sha(finalstage/k)!=v for k,v in files.items()) or sha(finalstage/'package.json')!=sha(stage/'package.json'):raise ValueError('Копия результата не совпадает с проверенным комплектом.')
            from assembly_sheet import publish_directory
            publish_directory(finalstage,out)
    emit({'output':str(out),**receipt});return 0

def verify(out):
    r=read_json(out/'package.json'); actual={p.name for p in out.iterdir() if p.is_file() and p.name!='package.json'}
    if r.get('manufacturing_release_allowed') is not False or r.get('status')!='checked_draft_not_for_manufacturing' or r.get('profile') not in PROFILES:raise ValueError('Некорректный статус протокола.')
    files=r['files_sha256']; required={'source.step','requirements.json','drawing.pdf'}
    required|={'acceptance.json','geometry.json'} if r['profile'] in ('flange','pocket','slotted_plate','eccentric_bush','conical_sleeve','polar_flange','bearing_cup','dovetail_guide','stepped_section','bent_section','arc_slot_plate','spherical_plate','dual_cone_shaft','opposed_inner_cone_spindle') else {'report.json','drawing.FCStd'}
    if r['profile'] in FORM1_AUX_PROFILES or 'form1-aux-review.json' in actual:required.add('form1-aux-review.json')
    if set(files)!=actual or not required<=actual or any(Path(n).name!=n or (out/n).is_symlink() or sha(out/n)!=v for n,v in files.items()):raise ValueError('Файл потерян, подменён или добавлен после приёмки.')
    if r['step_sha256']!=files['source.step'] or read_json(out/'requirements.json').get('step_sha256')!=files['source.step']:raise ValueError('Ревизия не совпадает.')
    if 'form1-aux-review.json' in required:
        from pdf_form1_aux_gate import review as verify_aux
        aux=verify_aux(out/'drawing.pdf',read_json(out/'requirements.json')['designation'],required=True)
        if read_json(out/'form1-aux-review.json')!=json.loads(json.dumps(aux,ensure_ascii=False)):raise ValueError('Повторная проверка граф 19–26 не совпала.')
    if r['profile'] in ('flange','pocket','slotted_plate'):
        from live_cut_terminal import verify_package
        verify_package(out,r['profile'],files)
    if r['profile'] in ('eccentric_bush','conical_sleeve','polar_flange'):
        from live_cut_second3 import verify_package
        verify_package(out,r['profile'],files)
    if r['profile'] in ('bearing_cup','dovetail_guide','arc_slot_plate'):
        from live_cut_third3 import verify_package
        verify_package(out,r['profile'],files)
    if r['profile'] in ('spherical_plate','dual_cone_shaft','opposed_inner_cone_spindle'):
        from live_cut_fourth3 import verify_package
        verify_package(out,r['profile'],files)
    if r['profile']=='bent_section':
        from live_cut_bent import verify_package
        verify_package(out,r['profile'],files)
    if r['profile']=='slotted_plate':
        if any(not p.is_file() or p.is_symlink() for p in out.iterdir()):raise ValueError('В комплект добавлен каталог или ссылка.')
        acc=read_json(out/'acceptance.json');geom=read_json(out/'geometry.json')
        if acc.get('release_allowed') is not False or acc.get('pdf_sha256')!=files['drawing.pdf'] or acc.get('live_layout_text_bounds_checked') is not True or geom.get('requirements')!=read_json(out/'requirements.json'):
            raise ValueError('Протокол slotted_plate не связан с PDF и требованиями.')
    if r['profile']=='eccentric_bush':
        if any(not p.is_file() or p.is_symlink() for p in out.iterdir()):raise ValueError('В комплект добавлен каталог или ссылка.')
        acc=read_json(out/'acceptance.json');geom=read_json(out/'geometry.json')
        if acc.get('release_allowed') is not False or acc.get('pdf_sha256')!=files['drawing.pdf'] or geom.get('step_sha256')!=files['source.step'] or acc.get('live_layout_scope')!=geom.get('live_layout') or geom.get('requirements')!=read_json(out/'requirements.json'):
            raise ValueError('Протокол eccentric_bush не связан с PDF, геометрией и требованиями.')
    if r['profile']=='stepped_section':
        if any(not p.is_file() or p.is_symlink() for p in out.iterdir()):raise ValueError('В комплект добавлен каталог или ссылка.')
        from stepped_section_live_contract import validate
        acc=read_json(out/'acceptance.json');geom=read_json(out/'geometry.json');req=read_json(out/'requirements.json')
        if acc.get('release_allowed') is not False or acc.get('pdf_sha256')!=files['drawing.pdf'] or geom.get('step_sha256')!=files['source.step'] or acc.get('step_sha256')!=files['source.step'] or acc.get('ideal_limit_check')!=validate(geom,req) or acc.get('requirements_sha256')!=files['requirements.json']:
            raise ValueError('Протокол stepped_section не связан с PDF, геометрией и требованиями.')
    if r['profile']=='dovetail_guide':
        if any(not p.is_file() or p.is_symlink() for p in out.iterdir()):raise ValueError('В комплект добавлен каталог или ссылка.')
        from dovetail_guide_live_contract import validate
        acc=read_json(out/'acceptance.json');geom=read_json(out/'geometry.json');req=read_json(out/'requirements.json')
        if acc.get('release_allowed') is not False or acc.get('pdf_sha256')!=files['drawing.pdf'] or geom.get('step_sha256')!=files['source.step'] or acc.get('step_sha256')!=files['source.step'] or acc.get('ideal_limit_check')!=validate(geom,req) or acc.get('requirements_sha256')!=files['requirements.json']:
            raise ValueError('Протокол dovetail_guide не связан с PDF, геометрией и требованиями.')
    if r['profile']=='bearing_cup':
        if any(not p.is_file() or p.is_symlink() for p in out.iterdir()):raise ValueError('В комплект добавлен каталог или ссылка.')
        from bearing_cup_live_contract import validate
        acc=read_json(out/'acceptance.json');geom=read_json(out/'geometry.json');req=read_json(out/'requirements.json')
        if acc.get('release_allowed') is not False or acc.get('pdf_sha256')!=files['drawing.pdf'] or geom.get('step_sha256')!=files['source.step'] or acc.get('step_sha256')!=files['source.step'] or acc.get('ideal_limit_check')!=validate(geom,req) or acc.get('requirements_sha256')!=files['requirements.json']:
            raise ValueError('Протокол bearing_cup не связан с PDF, геометрией и требованиями.')
    if r['profile']=='bent_section':
        if actual!=required:raise ValueError('Неподдерживаемые файлы в комплекте bent_section.')
        if any(not p.is_file() or p.is_symlink() for p in out.iterdir()):raise ValueError('В комплект добавлен каталог или ссылка.')
        from bent_section_live_contract import validate
        acc=read_json(out/'acceptance.json');geom=read_json(out/'geometry.json');req=read_json(out/'requirements.json')
        if acc.get('release_allowed') is not False or acc.get('pdf_sha256')!=files['drawing.pdf'] or geom.get('step_sha256')!=files['source.step'] or acc.get('step_sha256')!=files['source.step'] or acc.get('ideal_limit_check')!=validate(geom,req) or acc.get('requirements_sha256')!=files['requirements.json']:
            raise ValueError('Протокол bent_section не связан с PDF, геометрией и требованиями.')
        # Repeat independent vector/raster acceptance against the bound geometry;
        # verify remains local and does not recreate the CAD section from STEP.
        from bent_section_live import audit as pdf_audit
        try:again=pdf_audit(out/'drawing.pdf',geom,req)
        except (ValueError,AssertionError,TypeError,KeyError) as exc:raise ValueError('Повторная PDF-приёмка bent_section не прошла: '+str(exc)) from exc
        again['requirements_sha256']=files['requirements.json']
        if acc!=json.loads(json.dumps(again,ensure_ascii=False)):raise ValueError('Повторный протокол bent_section не совпал.')
    if r['profile']=='arc_slot_plate':
        if actual!=required:raise ValueError('Неподдерживаемые файлы в комплекте arc_slot_plate.')
        if any(not p.is_file() or p.is_symlink() for p in out.iterdir()):raise ValueError('В комплект добавлен каталог или ссылка.')
        from arc_slot_live_contract import validate
        acc=read_json(out/'acceptance.json');geom=read_json(out/'geometry.json');req=read_json(out/'requirements.json')
        if acc.get('release_allowed') is not False or acc.get('pdf_sha256')!=files['drawing.pdf'] or geom.get('step_sha256')!=files['source.step'] or acc.get('step_sha256')!=files['source.step'] or acc.get('ideal_limit_check')!=validate(geom,req) or acc.get('requirements_sha256')!=files['requirements.json']:
            raise ValueError('Протокол arc_slot_plate не связан с PDF, геометрией и требованиями.')
        # Repeat independent vector/raster acceptance against the bound geometry;
        # verify reopens the bound STEP in CadQuery; it does not rerun FreeCAD reconstruction.
        from arc_slot_live import audit as pdf_audit
        try:again=pdf_audit(out/'source.step',out/'drawing.pdf',geom,req)
        except (ValueError,AssertionError,TypeError,KeyError) as exc:raise ValueError('Повторная PDF-приёмка arc_slot_plate не прошла: '+str(exc)) from exc
        again['requirements_sha256']=files['requirements.json']
        if acc!=json.loads(json.dumps(again,ensure_ascii=False)):raise ValueError('Повторный протокол arc_slot_plate не совпал.')
    if r['profile']=='spherical_plate':
        if actual!=required:raise ValueError('Неподдерживаемые файлы в комплекте spherical_plate.')
        if any(not p.is_file() or p.is_symlink() for p in out.iterdir()):raise ValueError('В комплект добавлен каталог или ссылка.')
        from spherical_plate_live_contract import validate
        acc=read_json(out/'acceptance.json');geom=read_json(out/'geometry.json');req=read_json(out/'requirements.json')
        if acc.get('release_allowed') is not False or acc.get('pdf_sha256')!=files['drawing.pdf'] or geom.get('step_sha256')!=files['source.step'] or acc.get('step_sha256')!=files['source.step'] or acc.get('ideal_limit_check')!=validate(geom,req) or acc.get('requirements_sha256')!=files['requirements.json']:
            raise ValueError('Протокол spherical_plate не связан с PDF, геометрией и требованиями.')
        # Repeat independent vector/raster acceptance against the bound geometry;
        # verify reopens the bound STEP in CadQuery; it does not rerun FreeCAD reconstruction.
        from spherical_plate_live import audit as pdf_audit
        try:again=pdf_audit(out/'source.step',out/'drawing.pdf',geom,req)
        except (ValueError,AssertionError,TypeError,KeyError) as exc:raise ValueError('Повторная PDF-приёмка spherical_plate не прошла: '+str(exc)) from exc
        again['requirements_sha256']=files['requirements.json']
        if acc!=json.loads(json.dumps(again,ensure_ascii=False)):raise ValueError('Повторный протокол spherical_plate не совпал.')
    if r['profile']=='dual_cone_shaft':
        if actual!=required:raise ValueError('Неподдерживаемые файлы в комплекте dual_cone_shaft.')
        if any(not p.is_file() or p.is_symlink() for p in out.iterdir()):raise ValueError('В комплект добавлен каталог или ссылка.')
        from dual_cone_shaft_live_contract import validate
        acc=read_json(out/'acceptance.json');geom=read_json(out/'geometry.json');req=read_json(out/'requirements.json')
        if acc.get('release_allowed') is not False or acc.get('pdf_sha256')!=files['drawing.pdf'] or geom.get('step_sha256')!=files['source.step'] or acc.get('step_sha256')!=files['source.step'] or acc.get('ideal_limit_check')!=validate(geom,req) or acc.get('requirements_sha256')!=files['requirements.json']:
            raise ValueError('Протокол dual_cone_shaft не связан с PDF, геометрией и требованиями.')
        # Repeat independent vector/raster acceptance against the bound geometry;
        # verify reopens the bound STEP in CadQuery; it does not rerun FreeCAD reconstruction.
        from dual_cone_shaft_live import audit as pdf_audit
        try:again=pdf_audit(out/'source.step',out/'drawing.pdf',geom,req)
        except (ValueError,AssertionError,TypeError,KeyError) as exc:raise ValueError('Повторная PDF-приёмка dual_cone_shaft не прошла: '+str(exc)) from exc
        again['requirements_sha256']=files['requirements.json']
        if acc!=json.loads(json.dumps(again,ensure_ascii=False)):raise ValueError('Повторный протокол dual_cone_shaft не совпал.')
    if r['profile']=='opposed_inner_cone_spindle':
        if actual!=required or any(not p.is_file() or p.is_symlink() for p in out.iterdir()):raise ValueError('Лишние/недостающие файлы или ссылки в opposed_inner_cone_spindle.')
        from opposed_inner_cone_spindle_live_contract import validate
        from opposed_inner_cone_spindle_live import audit as pdf_audit
        acc=read_json(out/'acceptance.json');geom=read_json(out/'geometry.json');req=read_json(out/'requirements.json')
        if acc.get('release_allowed') is not False or acc.get('pdf_sha256')!=files['drawing.pdf'] or geom.get('step_sha256')!=files['source.step'] or acc.get('step_sha256')!=files['source.step'] or acc.get('ideal_limit_check')!=validate(geom,req) or acc.get('requirements_sha256')!=files['requirements.json']:
            raise ValueError('Протокол opposed_inner_cone_spindle не связан с STEP/PDF/требованиями.')
        again=pdf_audit(out/'source.step',out/'drawing.pdf',geom,req);again['requirements_sha256']=files['requirements.json']
        if acc!=json.loads(json.dumps(again,ensure_ascii=False)):raise ValueError('Повторная физическая приёмка opposed_inner_cone_spindle не совпала.')
    if r['profile']=='polar_flange':
        if any(not p.is_file() or p.is_symlink() for p in out.iterdir()):raise ValueError('В комплект добавлен каталог или ссылка.')
        from polar_flange_live_contract import validate
        acc=read_json(out/'acceptance.json');geom=read_json(out/'geometry.json');req=read_json(out/'requirements.json')
        if acc.get('release_allowed') is not False or acc.get('pdf_sha256')!=files['drawing.pdf'] or geom.get('step_sha256')!=files['source.step'] or acc.get('step_sha256')!=files['source.step'] or acc.get('ideal_limit_check')!=validate(geom,req) or acc.get('requirements_sha256')!=files['requirements.json']:
            raise ValueError('Протокол polar_flange не связан с PDF, геометрией и требованиями.')
    if r['profile']=='conical_sleeve':
        if any(not p.is_file() or p.is_symlink() for p in out.iterdir()):raise ValueError('В комплект добавлен каталог или ссылка.')
        acc=read_json(out/'acceptance.json');geom=read_json(out/'geometry.json');req=read_json(out/'requirements.json')
        if acc.get('release_allowed') is not False or acc.get('pdf_sha256')!=files['drawing.pdf'] or geom.get('step_sha256')!=files['source.step'] or acc.get('live_layout_scope')!=geom.get('live_layout') or geom.get('requirements')!=req or geom.get('control',{}).get('plane_from_flange_mm')!=req.get('plane_from_flange_mm') or acc.get('control_diameter_mm')!=req.get('diameter_at_plane_mm'):
            raise ValueError('Протокол conical_sleeve не связан с PDF, геометрией, контрольной плоскостью и требованиями.')
    emit({'status':'hashes_match','meaning':'Целостность и повторная адресная физическая проверка; не полный нормоконтроль.' if r['profile'] in ('opposed_inner_cone_spindle','flange','pocket','slotted_plate') else 'Целостность после генерации; не повторный нормоконтроль.','manufacturing_release_allowed':False});return 0

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    def deps(s):
        s.add_argument('--freecad-lib',type=Path,default=Path(os.environ.get('SPURV_FREECAD_LIB','/usr/lib/freecad/lib')))
        s.add_argument('--cad-python',default=os.environ.get('SPURV_CAD_PYTHON','/usr/bin/python3'))
    deps(sub.add_parser('doctor',help='Проверить установку'))
    sub.add_parser('profiles',help='Поддерживаемые генераторы и ограничения')
    sub.add_parser('examples',help='Все зарегистрированные учебные листы')
    s=sub.add_parser('review-example',help='Повторная проверка конкретной зарегистрированной учебной пары');s.add_argument('designation');deps(s)
    s=sub.add_parser('chamfer-review',help='Адресная модель/лист: фаска показанная или условно опущенная');s.add_argument('step',type=Path);s.add_argument('pdf',type=Path);s.add_argument('witnesses',type=Path)
    s=sub.add_parser('roughness-review',help='Адресная область Ra и фактические знаки по подтверждённым поверхностям');s.add_argument('pdf',type=Path);s.add_argument('witnesses',type=Path)
    s=sub.add_parser('section-topology-review',help='Выборочная топология секущей плоскости: число областей материала, не PDF');s.add_argument('step',type=Path);s.add_argument('witnesses',type=Path)
    s=sub.add_parser('tt-columns-review',help='Явные колонки технических требований и исходный список; выборочная проверка PDF');s.add_argument('pdf',type=Path);s.add_argument('witnesses',type=Path)
    s=sub.add_parser('spacing-review',help='Адресная проверка внешних размерных линий по бумажным мм');s.add_argument('pdf',type=Path);s.add_argument('witnesses',type=Path)
    s=sub.add_parser('normcheck',help='Предварительный текстовый нормоконтроль PDF');s.add_argument('pdf',type=Path)
    s=sub.add_parser('form1-aux-review',help='Физический адрес и видимые графы 19–26 формы 1; не полная проверка ЕСКД');s.add_argument('pdf',type=Path);s.add_argument('--designation',required=True,help='Полное подтверждённое обозначение документа включая СБ');s.add_argument('--diagnostic-only',action='store_true',help='При отсутствии вернуть NOT_OBSERVED, не допуск')
    s=sub.add_parser('plan',help='Минимум среди явно проверенных кандидатов изображений');s.add_argument('witnesses',type=Path)
    s=sub.add_parser('sketch-review',help='Ограниченный фото-эскиз: явные адресные наблюдения, не OCR');s.add_argument('image',type=Path);s.add_argument('observations',type=Path)
    s=sub.add_parser('sketch-step',help='Номинальная пластина из отдельно подтверждённого эскиза');s.add_argument('image',type=Path);s.add_argument('observations',type=Path);s.add_argument('--confirmation',type=Path,required=True);s.add_argument('--step',type=Path,required=True);s.add_argument('--synthetic-fixture',action='store_true',help='Только собственная демонстрационная фикстура')
    s=sub.add_parser('inspect',help='Независимая от профиля ведомость геометрии STEP');s.add_argument('step',type=Path);s.add_argument('--expect-sha256');s.add_argument('--candidates',action='store_true',help='Адресные цилиндрические кандидаты, без назначения требований')
    s=sub.add_parser('section',help='Геометрия сечения и разреза для заданной секущей плоскости');s.add_argument('step',type=Path);s.add_argument('--axis',choices=['X','Y','Z'],required=True);s.add_argument('--coord-mm',type=float,required=True);s.add_argument('--observer',type=int,choices=[-1,1],required=True);s.add_argument('--expect-sha256')
    for name in ['prepare','draw']:
        s=sub.add_parser(name,help='Вопросы по требованиям' if name=='prepare' else 'Построить и проверить черновик')
        s.add_argument('step',type=Path);s.add_argument('--profile',choices=PROFILES,required=True);s.add_argument('--requirements',type=Path);s.add_argument('--section-y',type=float)
        deps(s)
        if name=='draw':s.add_argument('--out',type=Path,required=True);s.add_argument('--experimental-headless',action='store_true');s.add_argument('--require-form1-aux',action='store_true',help='Блокировать черновик без подтверждённых граф 19–26')
    s=sub.add_parser('demo',help='Проверочный запуск встроенного образца');s.add_argument('--profile',choices=PROFILES,default='flange');s.add_argument('--out',type=Path,required=True);s.add_argument('--experimental-headless',action='store_true');s.add_argument('--require-form1-aux',action='store_true',help='Блокировать черновик без подтверждённых граф 19–26');deps(s)
    s=sub.add_parser('verify',help='Проверить, не изменились ли файлы результата');s.add_argument('out',type=Path)
    a=p.parse_args()
    try:
        if a.command=='doctor': q=doctor(a);emit(q);return 0 if q['status']=='ready' else 2
        if a.command=='profiles':emit({k:{'scope':v[0],'reference':v[1],'experimental': k=='manifold'} for k,v in PROFILES.items()});return 0
        if a.command=='examples':
            m=read_json(ROOT/'examples/corpus-v1.json');emit({'registered_examples':len(m['sheets']),'sheets':[{'id':r['id'],'profile':r['profile'],'pdf':r['pdf'],'step':r['step'],'requirements':r['requirements']} for r in m['sheets']],'manufacturing_release_allowed':False});return 0
        if a.command=='review-example':
            m=read_json(ROOT/'examples/corpus-v1.json');from verify_corpus import validate
            # Validate entire registry for duplicate identities and exact input paths,
            # then execute the same corpus acceptance route for this one row.
            validate(m,ROOT)
            key=a.designation
            if key.isascii() and key.isdigit():key='СПУРВ.'+key.zfill(4)
            rows=[r for r in m['sheets'] if r['id']==key]
            if len(rows)!=1:raise ValueError('Не найдено точное обозначение учебного листа.')
            with tempfile.TemporaryDirectory(prefix='spurv-review-example-') as td:
                path=Path(td)/'manifest.json';write_json(path,{**m,'sheets':rows})
                child=subprocess.run([sys.executable,str(SCRIPTS/'verify_corpus.py'),'--manifest',str(path),'--freecad-lib',str(a.freecad_lib),'--cad-python',a.cad_python],capture_output=True,text=True,timeout=240,env=env())
                if child.returncode not in (0,2):raise ValueError(child.stderr[-2000:] or 'Проверка не завершена')
                try:r=json.loads(child.stdout)
                except json.JSONDecodeError:raise ValueError(child.stderr[-2000:] or 'Нет протокола')
                emit(r);return 0 if r['verified_training_sheets']==1 and child.returncode==0 else 2
        if a.command=='chamfer-review':
            from chamfer_review import verify as verify_chamfer
            result=verify_chamfer(a.step,a.pdf,read_json(a.witnesses));emit(result)
            return 0
        if a.command=='roughness-review':
            from roughness_application import check_pdf as verify_ra_application
            result=verify_ra_application(a.pdf,read_json(a.witnesses));emit(result)
            return 3 if result['unknown_surfaces'] else 0
        if a.command=='section-topology-review':
            from section_topology_gate import topology
            result=topology(a.step,read_json(a.witnesses));emit(result);return 0 if result['status']=='selected_topology_compatible' else 3
        if a.command=='tt-columns-review':
            from tt_columns import verify as verify_tt
            result=verify_tt(a.pdf,read_json(a.witnesses));emit(result);return 0
        if a.command=='spacing-review':
            from pdf_dimension_spacing import verify as verify_spacing
            result=verify_spacing(a.pdf,read_json(a.witnesses));emit(result)
            return 0 if result['accepted'] else 2
        if a.command=='form1-aux-review':
            from pdf_form1_aux_gate import review
            result=review(a.pdf,a.designation,required=not a.diagnostic_only);emit(result)
            return 0 if result['status']=='CHECKED_SELECTED_GRAPH19_26' else 3
        if a.command=='normcheck':
            if not a.pdf.is_file() or a.pdf.suffix.lower()!='.pdf':raise ValueError('Нужен существующий PDF.')
            from pdf_text_normcheck import inspect
            import fitz
            with fitz.open(a.pdf) as document:
                if not any(page.get_text().strip() for page in document):raise ValueError('Скан или PDF без текстового слоя; нужна иная проверка.')
            try:
                from pdf_label_font_ratio import audit as physical_font_audit
                font_screen={'status':'selected_embedded_metrics_screen','labels':physical_font_audit(a.pdf)}
            except (ImportError,RuntimeError,ValueError,OSError) as exc:
                font_screen={'status':'unknown','reason':str(exc)}
            emit({'status':'screening_only_not_release','pdf_sha256':sha(a.pdf),'findings':inspect(a.pdf),'physical_font_screen':font_screen,'manufacturing_release_allowed':False,'scope':'selected text and embedded outline screening; no full ESKD conclusion or visibility guarantee'})
            return 0
        if a.command=='verify':return verify(a.out)
        if a.command in {'sketch-review','sketch-step'}:
            spec=importlib.util.spec_from_file_location('spurv_sketch_intake',ROOT/'examples'/'sketch-intake-S01'/'intake.py')
            module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
            d=read_json(a.observations)
            if a.command=='sketch-review':
                emit(module.review(a.image,d));return 3
            result=module.create_step(a.image,d,read_json(a.confirmation),a.step,allow_synthetic_fixture=a.synthetic_fixture)
            emit(result);return 0
        if a.command=='plan':
            from view_selection import solve
            record=read_json(a.witnesses)
            result=solve(record.get('input',record));emit(result)
            return 0 if result['status']=='selected_declared_minimum' else 3
        if a.command=='section':
            step=valid_step(a.step)
            with tempfile.TemporaryDirectory(prefix='spurv-section-cli-') as td:
                report=Path(td)/'report.json'
                run([sys.executable,SCRIPTS/'section_geometry.py',step,report,'XYZ'.index(a.axis),a.coord_mm,a.observer,a.expect_sha256 or ''],90)
                result=read_json(report)
                if result.get('status')=='blocked':raise ValueError(result.get('reason','Анализ не завершён.'))
                emit(result);return 0
        if a.command=='inspect':
            from step_intake import inspect_isolated
            emit(inspect_isolated(valid_step(a.step),a.expect_sha256,include_candidates=a.candidates));return 0
        if a.command=='demo':
            _,_,s,r=PROFILES[a.profile];step=valid_step(ROOT/s);req=read_json(ROOT/r);a.section_y=0 if a.profile=='bushing' else None
            if a.profile=='bushing':req['step_sha256']=sha(step) # dedicated original fixture whose revision is known here only.
            if a.profile=='eccentric_bush':req['title']='Втулка эксцентриковая' # confirmed name from original 0022 demo sheet only.
            if a.profile=='conical_sleeve':req['title']='Втулка коническая' # confirmed title from original 0023 demo only.
            return draw(a,step,req,a.out,demo=True)
        step=valid_step(a.step);req=read_json(a.requirements) if a.requirements else {}
        if a.command=='prepare':q=slot_questionnaire(step,req,a) if a.profile=='slotted_plate' else eccentric_questionnaire(step,req,a) if a.profile=='eccentric_bush' else conical_questionnaire(step,req,a) if a.profile=='conical_sleeve' else polar_questionnaire(step,req,a) if a.profile=='polar_flange' else cup_questionnaire(step,req,a) if a.profile=='bearing_cup' else dovetail_questionnaire(step,req,a) if a.profile=='dovetail_guide' else stepped_questionnaire(step,req,a) if a.profile=='stepped_section' else bent_questionnaire(step,req,a) if a.profile=='bent_section' else arc_questionnaire(step,req,a) if a.profile=='arc_slot_plate' else spherical_questionnaire(step,req,a) if a.profile=='spherical_plate' else dual_cone_questionnaire(step,req,a) if a.profile=='dual_cone_shaft' else opposed_inner_questionnaire(step,req,a) if a.profile=='opposed_inner_cone_spindle' else questionnaire(step,a.profile,req,a.section_y);emit(q);return 0 if q['status']=='ready_for_profile_check' else 3
        return draw(a,step,req,a.out)
    except (OSError,ValueError,TypeError,KeyError,RuntimeError,ImportError,subprocess.TimeoutExpired) as e:
        emit({'status':'blocked','reason':str(e),'manufacturing_release_allowed':False});return 2
if __name__=='__main__':raise SystemExit(main())
