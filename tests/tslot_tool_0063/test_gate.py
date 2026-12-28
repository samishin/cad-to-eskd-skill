"""Actual STEP witnesses and conservative 3D envelope overlap samples."""
import argparse,sys,tempfile,json,hashlib
from pathlib import Path
from tool_gate import *
p=argparse.ArgumentParser();p.add_argument('fixture',type=Path);args=p.parse_args();root=args.fixture.resolve();sys.path.insert(0,str(root))
from geometry import make_model
step=root/'SPURV-0063.step';s,g=measure(step)
assert g['mouth']==[-4.,10.] and g['undercut']==[-10.,20.] and g['height']==10 and g['lips']==[6.,10.]
# Standard table values are source constraints, never asserted to be measured tools.
# l h12: 11 min 10.82; 32 h12 min 31.75. Even permissive tolerance stack leaves 10.3/30.1.
req_path=root/'requirements.json';req=json.loads(req_path.read_text())
assert req['designation']=='СПУРВ.0063' and req['revision']=='01' and req['manufacturing_release_allowed'] is False
r=req['requirements'];assert req['stock'][2]==g['stock_z'][1] or close(req['stock'][2],g['stock_z'][1])
assert close(req['slot']['lip_z']-req['slot']['floor_z'],g['height'])
from decimal import Decimal as D
f=lambda n:D(str(n))
H=f(req['stock'][2]);lip=f(req['stock'][2]-req['slot']['lip_z']);floor=f(req['slot']['floor_z'])
t=f(r['overall'][2])+f(r['lip_depth'])+f(r['floor_height'])
worst={'part_height_min':float(H-lip-floor-t),'part_height_max':float(H-lip-floor+t),'part_width_max':float(f(g['undercut'][1]-g['undercut'][0])+f(r['lower_width'])),'standard_14_height_min':float(D('11')-D('.18')),'standard_18_head_min':float(D('32')-D('.25'))}
assert worst['part_height_max']<worst['standard_14_height_min'] and worst['part_width_max']<worst['standard_18_head_min']
rows=[]
def case(name,g,head,h,n,expected,*,clearance=.1,entry=True,solid=None,overlap=None):
 r=check(g,head,h,n,clearance=clearance,entry=entry);assert r['status']==expected,(name,r)
 if solid is not None:
  vals=envelope_intersection(solid,g,head,h,n);r['envelope_at_wall_centres']=vals
  flag=[v['head_overlap_mm3']>1e-4 or v['neck_overlap_mm3']>1e-4 for v in vals]
  if overlap is not None:assert flag==overlap,(name,vals)
 rows.append({'test':name,**r})
case('catalog_14_nominal_height',g,25,11,None,'incompatible')
case('catalog_18_nominal_head',g,32,14,None,'incompatible')
case('head_height_10_82_tolerance_envelope',g,25,10.82,5,'incompatible',solid=s,overlap=[True,True])
case('catalog_neck_upper_bound_not_measurement',g,25,9,None,'insufficient_data')
case('neck_at_table_bound_hypothetical',g,25,9,12,'incompatible',solid=s,overlap=[False,True])
case('narrow_neck_8_hypothetical_asym',g,25,9,8,'incompatible',solid=s,overlap=[False,True])
case('tangency_zero_reserve',g,25,9,5,'insufficient_data',clearance=0,solid=s,overlap=[False,False])
case('tangency_required_reserve',g,25,9,5,'incompatible',solid=s,overlap=[False,False])
case('hypothetical_narrow_neck',g,25,9,4,'candidate_cam_review',clearance=.25,solid=s,overlap=[False,False])
case('entry_not_known',g,25,9,4,'insufficient_data',entry=None)
case('entry_confirmed_blocked',g,25,9,4,'incompatible',entry=False)
case('invalid_neck',g,25,9,0,'invalid_inputs')
with tempfile.TemporaryDirectory() as td:
 p=Path(td)/'equal.step';make_model(p,'equal_lips');q,b=measure(p)
 assert b['lips']==[8.,8.] and abs(q.Volume()-s.Volume())<1e-5
 case('actual_symmetric_step_same_volume',b,25,9,8,'candidate_cam_review',clearance=.25,solid=q,overlap=[False,False])
 p=Path(td)/'mirror.step';make_model(p,'mirror_undercut');q,b=measure(p)
 assert b['lips']==[10.,6.] and abs(q.Volume()-s.Volume())<1e-5
 case('actual_mirrored_step_same_volume',b,25,9,8,'incompatible',solid=q,overlap=[True,False])
report={'status':'local diagnostic only','source_step_sha256':hashlib.sha256(step.read_bytes()).hexdigest(),'source_requirements_sha256':hashlib.sha256(req_path.read_bytes()).hexdigest(),'measured':g,'tolerance_stack':worst,'cases':rows,'CAM_verified':False,'manufacturing_release_allowed':False,'catalog_tool_inventory_verified':False}
print(json.dumps(report,ensure_ascii=False,indent=2))
