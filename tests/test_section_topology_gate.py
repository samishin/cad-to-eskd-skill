from pathlib import Path
import json,hashlib,tempfile,copy
from section_topology_gate import topology
import cadquery as cq
R=Path(__file__).resolve().parents[1]/'examples'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def case(p,axis,c,mode):return {'step_sha256':sha(p),'section_axis':axis,'coord_mm':c,'observer':1,'presentation':mode,'source':'own synthetic source/actual registered educational model'}
out=[]
for sid,ax,z,n,w in [('0099','Y',15,2,[1,1]),('0147','Z',21,6,[1]*6),('0264','Z',15,1,[2]),('0264','Z',33,1,[2])]:
 p=R/f'hlr-{sid}'/f'SPURV-{sid}.step';r=topology(p,case(p,ax,z,'removed'));assert r['actual_material_components']==n and sorted(r['boundary_wires_per_component'])==w;assert (r['status']=='selected_topology_compatible')==(n==1);out.append({'id':sid,**r})
 if n>1:
  t=topology(p,case(p,ax,z,'full'));assert t['status']=='selected_topology_compatible' and t['actual_material_components']==n;out.append({'id':sid,**t})
with tempfile.TemporaryDirectory() as td:
 p=Path(td)/'u.step';u=cq.Solid.makeBox(30,8,4).fuse(cq.Solid.makeBox(5,8,16)).fuse(cq.Solid.makeBox(5,8,16,cq.Vector(25,0,0))).clean();assert len(u.Solids())==1;cq.exporters.export(u,str(p),exportType='STEP');a=case(p,'Z',10,'removed');t=topology(p,a);assert t['actual_material_components']==2 and t['status'].startswith('requires');out.append({'synthetic':'single body U',**t})
 for mut in ['wrong_hash','bad_mode','no_authority','out_of_range','tangent_boundary','bool_coord','wrong_obs','unknown_field']:
  q=copy.deepcopy(a)
  if mut=='wrong_hash':q['step_sha256']='0'*64
  if mut=='bad_mode':q['presentation']='section'
  if mut=='no_authority':q['source']=''
  if mut=='out_of_range':q['coord_mm']=20
  if mut=='tangent_boundary':q['coord_mm']=16
  if mut=='bool_coord':q['coord_mm']=True
  if mut=='wrong_obs':q['observer']=0
  if mut=='unknown_field':q['exception']='manual'
  try:topology(p,q)
  except ValueError as ex:out.append({'negative':mut,'reason':str(ex)})
  else:raise AssertionError(mut)
print(json.dumps({'scope':'exact physical plane common, no CAD output, no PDF approval','cases':out,'manufacturing_release_allowed':False},ensure_ascii=False,indent=2))
