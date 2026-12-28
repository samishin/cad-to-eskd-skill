"""Actual shifted equal-volume walls and actual connected-corner mutations."""
from pathlib import Path
import tempfile,json
from geometry import ROOT,sha,read,model
from check_model import check_model
def audit(step):
 s=read(step);results={}
 with tempfile.TemporaryDirectory() as d:
  for key in ['east_shift','west_shift','join_NE','join_NW']:
   f=Path(d)/(key+'.step');model(f,key);m=read(f);delta=m.Volume()-s.Volume()
   if 'shift' in key:assert abs(delta)<1e-5
   else:assert delta>1
   try:check_model(f)
   except (AssertionError,ValueError) as e:results[key]={'delta_volume_mm3':delta,'reason':str(e)[:250] or 'assertion'}
   else:raise AssertionError('accepted '+key)
 return {'step_sha256':sha(step),'additional_negatives':results,'count':len(results)}
if __name__=='__main__':
 r=audit(ROOT/'SPURV-0298.step');(ROOT/'corner-negatives.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(r)
