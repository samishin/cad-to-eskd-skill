"""Find the smallest sufficient set among explicitly evidenced candidate images.
No geometry inference or production release. Missing evidence is a blocker.
"""
from itertools import combinations
import re,math
KINDS={'view','cut','section','detail','local_view','combined_half_view_cut'}
def solve(record):
    h=record['step_sha256'];p=record['pdf_sha256']
    if not all(isinstance(v,str) and re.fullmatch('[a-f0-9]{64}',v) for v in (h,p)):raise ValueError('Нужны SHA STEP и PDF.')
    def items(rows):
        out={}
        for r in rows:
            k=r['id']
            if not isinstance(k,str) or not k or k in out:raise ValueError('Повтор/пустой адрес.')
            out[k]=r
        return out
    candidates=items(record['candidates']);targets=items(record['targets'])
    if not 1<=len(candidates)<=16 or not targets:raise ValueError('Размер задачи вне диагностического диапазона.')
    main=record['main']
    if main not in candidates or candidates[main]['kind'] not in {'view','combined_half_view_cut'}:raise ValueError('Нужен подтверждённый главный вид.')
    w,hp=record['sheet_mm']
    def bbox(b):return len(b)==4 and all(math.isfinite(x) for x in b) and 20<=b[0]<b[2]<=w-5 and 5<=b[1]<b[3]<=hp-5
    def overlap(a,b):return max(a[0],b[0])<min(a[2],b[2])-1e-8 and max(a[1],b[1])<min(a[3],b[3])-1e-8
    reserved=record.get('reserved',[])
    if not all(bbox(x) for x in reserved):raise ValueError('Некорректная зарезервированная область.')
    coverage={c:set() for c in candidates}
    for c,r in candidates.items():
        if r['kind'] not in KINDS or not bbox(r['bbox_mm']):raise ValueError('Неизвестный вид/геометрия размещения.')
        dep=r.get('requires',[])
        if not isinstance(dep,list) or not all(isinstance(k,str) for k in dep) or len(dep)!=len(set(dep)) or c in dep or any(k not in candidates for k in dep):raise ValueError('Неизвестный опорный вид.')
        if r['kind'] in {'cut','section','detail','local_view'} and not dep:raise ValueError('Нет связи с опорным изображением.')
        if r['kind']=='combined_half_view_cut':
            # This solver consumes a previously checked, revision-bound certificate.
            # It must not infer symmetry from a view label or from a STEP filename.
            a=r.get('combination_evidence',{})
            if (not isinstance(a,dict) or a.get('step_sha256')!=h or a.get('pdf_sha256')!=p
                or a.get('status')!='pass' or a.get('view_symmetric') is not True
                or a.get('cut_symmetric') is not True
                or a.get('boundary')!='symmetry_axis'
                or a.get('contour_coincides_with_axis') is not False
                or not isinstance(a.get('address'),str) or not a['address']):
                raise ValueError('Половина вида и разреза: нет подтверждённой симметрии/границы.')
    # Dependency loops cannot be anchored by their own mutually asserted relations.
    visited=set();active=set()
    def visit(c):
        if c in active:raise ValueError('Циклическая связь изображений.')
        if c in visited:return
        active.add(c)
        for q in candidates[c].get('requires',[]):visit(q)
        active.remove(c);visited.add(c)
    for c in candidates:visit(c)
    rejected=[]
    for e in record['witnesses']:
        c,t=e['candidate'],e['target']
        if c not in candidates or t not in targets:raise ValueError('Неизвестный адрес свидетельства.')
        if e.get('step_sha256')!=h or e.get('pdf_sha256')!=p or e.get('status')!='pass' or e.get('witness_type') not in targets[t]['accepted_witnesses'] or not e.get('address'):
            rejected.append([c,t]);continue
        coverage[c].add(t)
    unrepresented=sorted(set(targets)-set().union(*coverage.values()))
    common={'target_count':len(targets),'rejected_witnesses':rejected,'missing_targets':unrepresented,'release_allowed':False,'scope':'minimum among declared evidenced candidates with declared bounding boxes only'}
    if unrepresented:return {'status':'manual','selected':[],**common}
    ids=sorted(candidates)
    for k in range(1,len(ids)+1):
        for group in combinations(ids,k):
            if main not in group or set().union(*(coverage[q] for q in group))!=set(targets):continue
            if any(not set(candidates[q].get('requires',[]))<=set(group) for q in group):continue
            boxes=[candidates[q]['bbox_mm'] for q in group]
            if any(overlap(a,b) for a,b in combinations(boxes,2)) or any(overlap(a,b) for a in boxes for b in reserved):continue
            return {'status':'selected_declared_minimum','selected':list(group),'coverage':{q:sorted(coverage[q]) for q in group},**common}
    return {'status':'manual_layout_or_dependency','selected':[],**common}
