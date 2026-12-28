"""Run both self-contained exchange regressions in temporary folders."""
import json,shutil,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def run():
  results={}
  with tempfile.TemporaryDirectory() as td:
    for name in ('dxf','bend_table'):
      target=Path(td)/name
      shutil.copytree(ROOT/name,target,ignore=shutil.ignore_patterns('__pycache__'))
      subprocess.run([sys.executable,str(target/'regression.py')],check=True)
      report=json.loads((target/'report.json').read_text())
      results[name]={k:report[k] for k in ('tests','accepted','rejected')}
      if report['tests']!=report['accepted']+report['rejected']:raise RuntimeError('Invalid report counts')
  if sum(v['tests'] for v in results.values())!=47:raise RuntimeError('Missing cases')
  print(json.dumps(results,indent=2))
if __name__=='__main__':run()
