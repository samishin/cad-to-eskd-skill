"""Selected existing live_cup_cli cases on real original STEP; no GD&T claims."""
import sys,json,hashlib,tempfile,subprocess
from pathlib import Path
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT/'base/tests'));sys.path.insert(0,str(ROOT/'base/scripts'))
from live_cup_cli import run,write,LIB,CAD,sha
from bearing_cup_live_contract import *
BASELINE=ROOT.parent/'preview29-integration-check'
def baseline(args,expect):
 p=subprocess.run([sys.executable,str(BASELINE/'scripts/spurv.py'),*map(str,args)],cwd=BASELINE,capture_output=True,text=True,timeout=180);assert p.returncode==expect,(args,p.returncode,p.stdout[-1200:],p.stderr[-1200:]);return json.loads(p.stdout)
historical=json.loads((ROOT/'historical-live.json').read_text())
ref={r['case']:r for r in historical['positive']}
step=ROOT/'base/examples/bearing-cup/cup.step';deps=['--freecad-lib',LIB,'--cad-python',CAD]
report={'positive':[],'negative':[],'manufacturing_release_allowed':False,'scope':'existing live profile no GD&T/HT unchanged'}
with tempfile.TemporaryDirectory() as td:
 tmp=Path(td)
 q=run(['prepare',step,'--profile','bearing_cup',*deps],3);assert q['status']=='needs_input' and q['requirements_template']['functional_scope'] is None and all(v is None for v in q['requirements_template']['deviations'].values())
 report['negative'].append('missing_requirements_prepare')
 r=q['requirements_template'];r.update(source='Авторское учебное задание',designation='LIVE.CUP.1',revision='01',title=NAME,material='Сталь 45 ГОСТ 1050-2013',orientation=ORIENT,functional_scope=SCOPE,seat_fit='H7')
 r['deviations']={k:{'lower':'-0,1','upper':'+0,1'} for k in FIELDS};r['deviations']['rear']={'lower':'-0,12','upper':'0'}
 r['deviations']['seat']={'lower':'0','upper':'+0,025'};r['deviations']['groove_width']={'lower':'0','upper':'+0,1'}
 r['roughness']={k:'0,8' if k=='seat' else '3,2' if k!='general' else '6,3' for k in RA}
 rp=write(tmp/'original.json',r);out=tmp/'original';run(['prepare',step,'--profile','bearing_cup',*deps,'--requirements',rp],0);run(['draw',step,'--profile','bearing_cup',*deps,'--requirements',rp,'--out',out],0);assert run(['verify',out],0)['status']=='hashes_match'
 row={'case':'original','step_sha256':sha(step),'pdf_sha256':sha(out/'drawing.pdf'),'requirement_sha256':sha(out/'requirements.json')};unchanged=tmp/'baseline-original';baseline(['draw',BASELINE/'examples/bearing-cup/cup.step','--profile','bearing_cup',*deps,'--requirements',rp,'--out',unchanged],0);assert baseline(['verify',unchanged],0)['status']=='hashes_match';assert sha(unchanged/'drawing.pdf')==row['pdf_sha256'] and sha(unchanged/'requirements.json')==row['requirement_sha256'];row['historical_same']=all(row[k]==ref['original'][k] for k in row);row['current_unchanged_baseline_exact']=True;report['positive'].append(row)
 bad=tmp/'unknown-gdt.json';write(bad,{**r,'gdt':{'datum':'A'}});dest=tmp/'blocked-gdt'
 run(['draw',step,'--profile','bearing_cup',*deps,'--requirements',bad,'--out',dest],3);assert not dest.exists();report['negative'].append('unknown_gdt')
 demo=tmp/'demo';run(['demo','--profile','bearing_cup',*deps,'--out',demo],0);assert run(['verify',demo],0)['status']=='hashes_match';row={'case':'demo','pdf_sha256':sha(demo/'drawing.pdf')};same=tmp/'baseline-demo';baseline(['demo','--profile','bearing_cup',*deps,'--out',same],0);assert baseline(['verify',same],0)['status']=='hashes_match';assert sha(same/'drawing.pdf')==row['pdf_sha256'];row['historical_same']=row['pdf_sha256']==ref['demo']['pdf_sha256'];row['current_unchanged_baseline_exact']=True;report['positive'].append(row)
report['current_unchanged_baseline_pdf_outputs_byte_exact']=True
(ROOT/'live-smoke-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report,ensure_ascii=False,indent=2))
