"""Проверка пользовательского интерфейса в чистом проекте, включая настоящий импорт STEP."""
import hashlib,json,os,pathlib,shutil,subprocess,sys,tempfile
from concurrent.futures import ThreadPoolExecutor
ROOT=pathlib.Path(__file__).resolve().parents[1]
PY=sys.executable
LIB=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else '/usr/lib/freecad/lib')
CAD=sys.argv[2] if len(sys.argv)>2 else '/usr/bin/python3'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False),encoding='utf-8')

def main():
    report=[]
    with tempfile.TemporaryDirectory(prefix='spurv-entry-test-') as tmp:
        temp=pathlib.Path(tmp);project=temp/'Проект с пробелами';package=project/'.agents/skills/spurv-cad-to-eskd';package.parent.mkdir(parents=True)
        shutil.copytree(ROOT,package,ignore=shutil.ignore_patterns('__pycache__','.git'))
        command=package/'scripts/spurv.py'
        e={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}
        def call(*args,code=0):
            c=subprocess.run([PY,str(command),*map(str,args)],cwd=project,capture_output=True,text=True,env=e,timeout=240)
            assert c.returncode==code,(args,c.returncode,c.stdout,c.stderr)
            return json.loads(c.stdout)
        def success(label):report.append({'case':label,'status':'passed'})
        deps=['--freecad-lib',LIB,'--cad-python',CAD]
        assert call('doctor',*deps)['status']=='ready';success('doctor')
        assert call('doctor','--freecad-lib',temp/'nonexistent','--cad-python',temp/'not-python',code=2)['status']=='missing_dependencies';success('doctor missing CAD')
        assert len(call('profiles'))==17 and {'slotted_plate','eccentric_bush','conical_sleeve','polar_flange','bearing_cup','dovetail_guide','stepped_section','bent_section','arc_slot_plate','spherical_plate','dual_cone_shaft','opposed_inner_cone_spindle'}<=set(call('profiles'));success('profiles')
        listed=call('examples');registered=read(package/'examples/corpus-v1.json')['sheets']
        assert listed['registered_examples']==len(registered) and {r['id'] for r in listed['sheets']}=={r['id'] for r in registered} and len(registered)>=63
        success(f'{len(registered)} registered examples')
        r=call('review-example','0066',*deps);assert r['verified_training_sheets']==1 and r['sheets'][0]['id']=='СПУРВ.0066' and not r['manufacturing_release_allowed'];success('review one exact training sheet')
        r=call('review-example','0074',*deps);evidence=r['sheets'][0]['evidence']['evidence']
        assert r['verified_training_sheets']==1 and {'specification.pdf','specification.csv'}==set(evidence['linked_sha256']);success('review assembly and linked specification')
        r=call('review-example','0078',*deps);assert r['verified_training_sheets']==1 and not r['manufacturing_release_allowed'];success('review tangent arc cam')
        r=call('inspect',package/'examples/hlr-0066/SPURV-0066.step','--candidates')
        assert len(r['cylindrical_candidates']['axis_groups'])==1 and len(r['cylindrical_candidates']['axis_groups'][0]['faces'])==5 and not r['feature_inventory_confirmed'];success('cylindrical candidates without invented requirements')
        r=call('normcheck',package/'examples/hlr-0065/SPURV-0065.pdf')
        assert r['status']=='screening_only_not_release' and not r['findings'] and not r['manufacturing_release_allowed'];success('normcheck current corrected PDF')
        assert call('review-example','9999',*deps,code=2)['status']=='blocked';success('unregistered example blocked')
        def demo(p):
            out=project/('Проверка '+p);r=call('demo','--profile',p,'--out',out,*deps)
            assert r['manufacturing_release_allowed'] is False and r['demo'] is True
            assert (out/'drawing.pdf').is_file() and (out/'source.step').is_file()
            assert call('verify',out)['status']=='hashes_match'
            if p in ['shaft','bushing','manifold']:assert (out/'drawing.FCStd').is_file()
            return p
        with ThreadPoolExecutor(max_workers=2) as ex:
            for p in ex.map(demo,['flange','pocket','slotted_plate','eccentric_bush','conical_sleeve','polar_flange','bearing_cup','dovetail_guide','stepped_section','bent_section','arc_slot_plate','spherical_plate','dual_cone_shaft','opposed_inner_cone_spindle']):success('generate and verify '+p)
        # Native FreeCAD/Qt headless export is validated serially. Parallel
        # execution is not an established capability: an overloaded 86-sheet
        # run observed a bounded bushing timeout; isolated repeat succeeded.
        for p in ['shaft','bushing']:success('generate and verify '+demo(p))
        assert call('demo','--profile','manifold','--out',project/'experimental',*deps,code=2)['status']=='blocked';assert not (project/'experimental').exists();success('experimental manifold blocked by default')
        source=package/'examples/flange/flange.step'; req=package/'examples/flange/requirements.json'; original=sha(source)
        out=project/'нет результата';prefix=['draw',source,'--profile','flange','--out',out,*deps]
        r=call('prepare',source,'--profile','flange',code=3);assert len(r['missing'])==13;r=call(*prefix,code=3);assert not out.exists();success('missing requirements, no output')
        rr=read(req);rr.pop('material');partial=project/'partial.json';write(partial,rr)
        r=call('prepare',source,'--profile','flange','--requirements',partial,code=3);assert [x['field'] for x in r['missing']]==['material'];success('ask only missing supplied field')
        rr=read(req);rr['step_sha256']='a'*64;write(partial,rr);r=call(*prefix,'--requirements',partial,code=3);assert r['blocked'] and not out.exists();success('wrong revision rejected')
        rr=read(req);rr['unhandled_thread']={'size':'M8'};write(partial,rr);assert call(*prefix,'--requirements',partial,code=3)['blocked'] and not out.exists();success('unsupported requirement not discarded')
        rr=read(req);rr['roughness_um']['bore_ra']=True;write(partial,rr);assert call(*prefix,'--requirements',partial,code=3)['blocked'];success('invalid number rejected')
        partial.write_text('{"designation":"first","designation":"second"}');assert call(*prefix,'--requirements',partial,code=2)['status']=='blocked';success('duplicate JSON key rejected')
        wrong=package/'examples/pocket/pocket.step';rr=read(req);rr['step_sha256']=sha(wrong);write(partial,rr)
        assert call('draw',wrong,'--profile','flange','--requirements',partial,'--out',out,*deps,code=2)['status']=='blocked' and not out.exists();success('different shape despite rebinding rejected')
        # Новый номинал в известном гражданском семействе, не архивный STEP.
        new=project/'Новый фланец.step'; code='''import sys,math;sys.path.insert(0,sys.argv[1]);import FreeCAD as A,Part;V=A.Vector;b=Part.makeCylinder(59,15).fuse(Part.makeCylinder(33,13,V(0,0,15))).cut(Part.makeCylinder(24,28));\nfor i in range(6):\n t=i*math.tau/6;b=b.cut(Part.makeCylinder(4,15,V(46*math.cos(t),46*math.sin(t),0)))\nb.removeSplitter().exportStep(sys.argv[2])'''
        subprocess.run([CAD,'-c',code,str(LIB),str(new)],check=True,capture_output=True,timeout=60)
        rr=read(req);rr.update(step_sha256=sha(new),designation='СПУРВ.ТЕСТ.ФЛ',source='Учебная ревизия нового фланца');write(partial,rr)
        r=call('draw',new,'--profile','flange','--requirements',partial,'--out',out,*deps);d=read(out/'geometry.json')
        assert r['demo'] is False and d['diameters']=={'outer':118.0,'hub':66.0,'bore':48.0,'holes':8.0,'pcd':92.0} and d['plate']==15.0
        success('new STEP, new measured nominals')
        h=sha(out/'drawing.pdf');assert call('draw',new,'--profile','flange','--requirements',partial,'--out',out,*deps,code=2)['status']=='blocked';assert sha(out/'drawing.pdf')==h;success('existing output not overwritten')
        copy=project/'changed';shutil.copytree(out,copy);(copy/'drawing.pdf').write_bytes(b'changed');assert call('verify',copy,code=2)['status']=='blocked';success('modified PDF rejected')
        copy=project/'missing';shutil.copytree(out,copy);(copy/'source.step').unlink();assert call('verify',copy,code=2)['status']=='blocked';success('missing source rejected')
        assert sha(source)==original;success('source byte-identical')
    print(json.dumps({'passed':len(report),'cases':report,'manufacturing_release_allowed':False},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
