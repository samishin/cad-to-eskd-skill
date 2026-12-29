"""Actual source-specific equal-volume address traps; supplemental, not added count.
These are the exact planned source mutations, distinct parameter choices from some earlier main-suite mutants.
"""
import json,tempfile,re
from pathlib import Path
import cadquery as cq
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN,TopAbs_ON
from geometry import parts,read_occurrences,POSES,V,cyl,ROOT_NAME,IDS
from check import ROOT,PROOF,need,sha,check_model
def strict_inside(s,pt):
 a=BRepClass3d_SolidClassifier(s.wrapped,gp_Pnt(*pt),1e-8)
 return a.State()==TopAbs_IN,a.State()==TopAbs_ON
def generate(path,mode):
 base,p2=parts()
 if mode=='shift_base_hole':
  base=base.fuse(cyl(5,8,60,55,0)).clean().cut(cyl(5,8,60,62,0)).clean()
 if mode=='move_hole_definition':
  p2=p2.fuse(cyl(2,2,6,5,3)).clean().cut(cyl(2,2,5,5,3)).clean()
 a=cq.Assembly(name=ROOT_NAME);a.add(base,name='BASE')
 for i,n in enumerate(IDS[1:],1):
  p=list(POSES[i])
  if i==2 and mode=='misplace_B':p[1]=20
  if i==2 and mode=='rotate_B_wrong':p[0]=72;p[3]=0
  a.add(p2,loc=cq.Location(V(*p[:3]),V(0,0,1),p[3]),name=n)
 a.save(str(path),exportType='STEP',mode='default');raw=path.read_text()
 for n,d in [('BASE','P1'),('INSERT_A','P2'),('INSERT_B','P2')]:raw=re.sub(r"(PRODUCT\()'"+n+r"','"+n+r"'",r"\1'"+d+"','"+d+"'",raw)
 path.write_text(raw)
_,nom=read_occurrences(ROOT/'SPURV-0382.step');cases={}
with tempfile.TemporaryDirectory()as d:
 for mode,proof in PROOF['equal_volume_address_traps'].items():
  path=Path(d)/'mutated.step';generate(path,mode);_,mut=read_occurrences(path)
  delta=[mut[n].Volume()-nom[n].Volume()for n in IDS];need(all(mut[n].isValid() and abs(v)<1e-5 for n,v in zip(IDS,delta)),'true equal individual volumes')
  probes=[]
  for p in proof['changed_address_probes']:
   a=[strict_inside(nom[n],p['xyz'])for n in IDS];b=[strict_inside(mut[n],p['xyz'])for n in IDS]
   # Source mathematical predicates use opposite boundary conventions at bore and polygon.
   # Actual ON is a boundary witness, never silently promoted to IN/OUT or counted as a decisive volume-membership flip.
   need(all(st[1]or st[0]==want for st,want in zip(a,p['nominal']))and all(st[1]or st[0]==want for st,want in zip(b,p['mutated'])),('actual strict-interior source witness',mode,p,a,b))
   decisive=any(not u[1]and not v[1]and u[0]!=v[0]for u,v in zip(a,b))
   probes.append({'xyz':p['xyz'],'nominal':a,'mutated':b,'source_nominal':p['nominal'],'source_mutated':p['mutated'],'decisive_nonboundary_flip':decisive})
  need(any(q['decisive_nonboundary_flip']for q in probes),'at least one decisive nonboundary actual address flip')
  try:check_model(path)
  except (AssertionError,ValueError,RuntimeError)as e:reason=str(e)
  else:raise AssertionError('FALSE PASS '+mode)
  cases[mode]={'individual_volume_delta_mm3':delta,'actual_valid_STEP':True,'actual_changed_address_probes':probes,'actual_rejection':reason}
  path.unlink()
(ROOT/'address-trap-proof.json').write_text(json.dumps({'scope':'supplemental exact planned source mutations; strict IN separate from ON; no extra count','step_sha256':sha(ROOT/'SPURV-0382.step'),'cases':cases},indent=2,ensure_ascii=False)+'\n')
print('PASS',sum(sum(p['decisive_nonboundary_flip']for p in q['actual_changed_address_probes'])for q in cases.values()),'decisive /',sum(len(q['actual_changed_address_probes'])for q in cases.values()),'source probes incl boundary ON')
