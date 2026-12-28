from pathlib import Path
import json,subprocess,sys,tempfile
R=Path(__file__).parent.parent;E=R/'evidence';sys.path.insert(0,str(R/'scripts'))
from seal_journal_measure import evaluate
from seal_journal_sheet import draw,audit
root=R/'examples/seal-journal';req=json.loads((root/'requirements.json').read_text());g=json.loads((E/'0039-geometry.json').read_text());audit(root/'drawing.pdf',g,req)
data=json.loads((root/'protocol.json').read_text());res=[]
for case in data['cases']:
 x=evaluate(case['observation']);assert x['status']==case['expected'] and not x['release_allowed'];res.append(x)
assert [r['lead_mm'] for r in res[:3]]==[0,.132,-.132]
assert .06018<res[1]['angle_deg']<.06019 and res[2]['angle_deg']==-res[1]['angle_deg']
assert abs(min(r['ra_range_um'][0] for r in res[:3])-.25464)<.00003
assert max(r['ra_range_um'][1] for r in res[:3])-min(r['ra_range_um'][0] for r in res[:3])<.00003
obs=data['cases'][1]['observation'];patches=({'angular_traces':[0,360]},{'surface':'neck_x34_x57'},{'revision':'02'},{'common_axial_reference':False},{'state':'before_finishing'})
for patch in patches:assert evaluate(obs|patch)['status']=='not_established'
negative=[]
with tempfile.TemporaryDirectory() as td:
 t=Path(td)
 for option,code in (('wrong_zone','PDF_ZONE'),('angle','PDF_TT'),('drop_control','PDF_TT')):
  q=t/(option+'.pdf');draw(q,g,req,option)
  try:audit(q,g,req)
  except ValueError as exc:assert str(exc)==code,exc;negative.append([option,code])
  else:raise AssertionError(code)
 q=t/'wrong.step';script='''import sys,pathlib,json,hashlib;sys.path.insert(0,sys.argv[1]);sys.path.insert(0,sys.argv[2]);from seal_journal_geometry import OUTER,audit,solid;from pathlib import Path;path=Path(sys.argv[3]);r=json.loads(Path(sys.argv[4]).read_text());outline=[(x,(z+.1 if x==1 or (x,z)==(30,20) else z)) for x,z in OUTER];solid(outline).exportStep(str(path));r['step_sha256']=hashlib.sha256(path.read_bytes()).hexdigest();\ntry:audit(path,r)\nexcept ValueError as e:assert str(e)=="STEP_FORM",e;print("STEP_FORM")\nelse:raise AssertionError("STEP_FORM accepted")'''
 c=subprocess.run(['/usr/bin/python3','-c',script,str(R/'scripts'),'/usr/lib/freecad-python3/lib',str(q),str(root/'requirements.json')],capture_output=True,text=True,check=True);assert 'STEP_FORM' in c.stdout;negative.append(['wrong_STEP','STEP_FORM'])
print(json.dumps({'status':'PASS','original_protocol_cases':len(res),'original_protocol_violation_tests':len(patches),'original_pdf_step_negatives':negative},ensure_ascii=False,indent=2))
