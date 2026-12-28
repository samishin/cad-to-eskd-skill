"""Bounded parallel execution of the same archive acceptance; no shortcuts.
Independent subprocesses, one shared registry validation, native pair together,
exact source hashes before/after, cross-worker nominal-geometry uniqueness.
"""
from pathlib import Path
import argparse,concurrent.futures,hashlib,json,math,subprocess,sys,tempfile
from verify_corpus import ROOT,validate
SHA=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
NATIVE={'native_shaft','native_manifold'}
HEAVY={'two_gear_shaft':6,'involute_spur_gear':8,'native_shaft':4,'native_manifold':4}

def group_rows(rows,jobs):
    if type(jobs)is not int or not 1<=jobs<=6:raise ValueError('Неподдерживаемое число параллельных процессов; максимум 6.')
    groups=[[] for _ in range(min(jobs,len(rows)))];loads=[0]*len(groups)
    native=[r for r in rows if r['profile'] in NATIVE]
    if native:groups[0].extend(native);loads[0]+=sum(HEAVY[r['profile']] for r in native)
    for r in sorted((r for r in rows if r['profile'] not in NATIVE),key=lambda q:-HEAVY.get(q['profile'],1)):
        i=min(range(len(groups)),key=lambda k:(loads[k],k));groups[i].append(r);loads[i]+=HEAVY.get(r['profile'],1)
    return [g for g in groups if g]

def snapshot(base,rows):
    # Bind all local input and verifier resources, including FreeCAD macros,
    # SVG templates, tests, nested linked specifications and evidence. Exclude
    # bytecode/logs and hidden temporary paths, never include output reports.
    fields={}
    for dirname in ('scripts','assets','tests','examples','evidence'):
        folder=base/dirname
        for p in sorted(folder.rglob('*')):
            rel=p.relative_to(base)
            # The hosting service may regenerate its decorative interface icon.
            # It is never consumed by any CAD/verification command.
            if rel.as_posix()=='assets/icon.svg':continue
            if any(part=='__pycache__' or part.startswith('.') for part in rel.parts) or p.suffix.lower() in {'.pyc','.pyo','.log'}:continue
            if p.is_symlink():raise ValueError('Непроверенная символическая ссылка в источниках: '+str(rel))
            if p.is_file():fields[rel.as_posix()]=SHA(p)
    for row in rows:
        for k in ('step','pdf','requirements'):
            if row[k] not in fields:raise ValueError('Источник не вошёл в снимок: '+row[k])
    return fields

def combine(manifest,child_outputs):
    expected={r['id']:r for r in manifest['sheets']};seen={};signature=set();problems=[]
    for out,assigned in child_outputs:
        if out.get('target')!=manifest['target'] or out.get('manufacturing_release_allowed') is not False or out.get('complete_normative_review') is not False:
            raise ValueError('Некорректный протокол дочерней проверки.')
        data=out.get('sheets');ids=[r.get('id') for r in data] if isinstance(data,list) else []
        if len(set(ids))!=len(ids) or set(ids)!={r['id'] for r in assigned}:raise ValueError('Дочерняя проверка не совпадает с назначенными строками.')
        if sum(r.get('status')=='passed' for r in data)!=out.get('verified_training_sheets'):raise ValueError('Неверный счётчик дочерней проверки.')
        for row in data:
            k=row['id'];exp=expected[k]
            if k in seen or row.get('pdf_sha256')!=exp['pdf_sha256'] or row.get('profile')!=exp['profile']:raise ValueError('Несовпадение или повтор текущей записи.')
            if row.get('status') not in ('passed','blocked'):raise ValueError('Неизвестный результат проверки.')
            if 'elapsed_ms' in row and (type(row['elapsed_ms'])is not int or row['elapsed_ms']<0):raise ValueError('Некорректное диагностическое время.')
            if row['status']=='passed':
                ev=row.get('evidence',{});n=ev.get('shape_signature')
                if ev.get('pdf_sha256')!=exp['pdf_sha256'] or row.get('normative_screen',{}).get('complete_normative_review') is not False:raise ValueError('Отсутствует актуальное доказательство.')
                if n:
                    sig=(row['profile'],n)
                    if sig in signature:
                        row={**row,'status':'blocked','reason':'Номинальная геометрия уже зарегистрирована в другом дочернем прогоне.'};problems.append(k)
                    signature.add(sig)
            seen[k]=row
    if set(seen)!=set(expected):raise ValueError('Неполный параллельный прогон.')
    sheets=[seen[r['id']] for r in manifest['sheets']]
    return {'target':manifest['target'],'verified_training_sheets':sum(r['status']=='passed' for r in sheets),'sheets':sheets,'manufacturing_release_allowed':False,'normative_screen_flag_count':sum(len(r.get('normative_screen',{}).get('findings',[])) for r in sheets),'complete_normative_review':False,'parallel_scope':'same exact profile verifiers, bounded subprocesses; all registered source hashes checked before and after','cross_worker_duplicate_ids':problems}

def run(manifest_path,freecad_lib,cad_python,jobs=3,timeout=1800):
    base=ROOT.resolve();before_manifest=SHA(manifest_path);manifest=json.loads(Path(manifest_path).read_text());validate(manifest,base);before=snapshot(base,manifest['sheets']);groups=group_rows(manifest['sheets'],jobs)
    def child(group,path):
        path.write_text(json.dumps({**manifest,'sheets':group},ensure_ascii=False),encoding='utf-8')
        p=subprocess.run([sys.executable,str(base/'scripts/verify_corpus.py'),'--manifest',str(path),'--freecad-lib',str(freecad_lib),'--cad-python',str(cad_python)],capture_output=True,text=True,timeout=timeout)
        try:report=json.loads(p.stdout)
        except json.JSONDecodeError as exc:raise ValueError('Дочерняя проверка не вернула машинный протокол: '+(p.stdout+p.stderr)[-1500:]) from exc
        if p.returncode not in (0,2):raise ValueError('Неожиданный код дочерней проверки: '+str(p.returncode))
        if (p.returncode==0)!=(report.get('verified_training_sheets')==len(group)):raise ValueError('Код возврата не согласован с числом принятых строк.')
        return report,group
    with tempfile.TemporaryDirectory(prefix='spurv-parallel-') as td:
        with concurrent.futures.ThreadPoolExecutor(max_workers=len(groups)) as executor:
            futures=[executor.submit(child,g,Path(td)/f'group-{i}.json') for i,g in enumerate(groups)]
            outputs=[f.result() for f in futures]
    if SHA(manifest_path)!=before_manifest or snapshot(base,manifest['sheets'])!=before:raise ValueError('Источники изменились во время проверки.')
    report=combine(manifest,outputs)
    registered={r['id']:r for r in manifest['sheets']}
    for r in report['sheets']:
        r.update(cad_sha256=registered[r['id']]['cad_sha256'],requirements_sha256=registered[r['id']]['requirements_sha256'])
    report['manifest_sha256']=before_manifest;report['source_snapshot_sha256']=hashlib.sha256(json.dumps(before,sort_keys=True,ensure_ascii=False).encode()).hexdigest();report['source_snapshot_file_count']=len(before);report['workers']=len(groups);report['worker_sizes']=[len(g) for g in groups]
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--manifest',type=Path,default=ROOT/'examples/corpus-v1.json');p.add_argument('--freecad-lib',type=Path,required=True);p.add_argument('--cad-python',default='/usr/bin/python3');p.add_argument('--jobs',type=int,choices=(1,2,3,4,5,6),default=3);p.add_argument('--timeout',type=int,default=1800);a=p.parse_args()
    try:r=run(a.manifest,a.freecad_lib,a.cad_python,a.jobs,a.timeout)
    except (ValueError,OSError,KeyError,TypeError,subprocess.TimeoutExpired) as e:p.exit(2,f'Параллельная проверка не принята: {e}\n')
    print(json.dumps(r,ensure_ascii=False,indent=2));raise SystemExit(0 if r['verified_training_sheets']==len(r['sheets']) else 2)
