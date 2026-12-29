"""Actual independent readback of source-planned address traps; additional proof not additional negative count."""
import json,tempfile
from pathlib import Path
import cadquery as cq
from geometry import make_model
from check import ROOT,PROOF,need,sha
nominal=cq.importers.importStep(str(ROOT/'SPURV-0384.step')).val()
cases={}
with tempfile.TemporaryDirectory()as d:
 for mode,key in [('slope_y','reverse_slope_azimuth'),('T_shift','shift_T_same_x'),('B_shift','shift_B'),('B_through','B_through'),('mirror_all','mirror_all_xy')]:
  path=Path(d)/'mutated.step';make_model(path,mode);s=cq.importers.importStep(str(path)).val()
  delta=s.Volume()-nominal.Volume();proof=PROOF['mutations'][key]
  need(s.isValid()and len(s.Solids())==1 and (abs(delta)<1e-5)==proof['equal_volume'],'actual expected volume relation')
  probes=[]
  for p in proof['changed_address_probes']:
   a=nominal.isInside(cq.Vector(*p['xyz']),1e-8);b=s.isInside(cq.Vector(*p['xyz']),1e-8)
   need(a==p['nominal']and b==p['mutated']and a!=b,('actual predicted address witness',mode,p,a,b))
   probes.append({'xyz':p['xyz'],'nominal':a,'mutated':b})
  cases[mode]={'volume_delta_mm3':delta,'actual_valid_STEP':True,'actual_changed_address_probes':probes}
  path.unlink()
(ROOT/'address-trap-proof.json').write_text(json.dumps({'scope':'supplemental actual readback of already counted five STEP negatives; no additional negative count','step_sha256':sha(ROOT/'SPURV-0384.step'),'cases':cases},indent=2,ensure_ascii=False)+'\n')
print('PASS',sum(len(q['actual_changed_address_probes'])for q in cases.values()))
