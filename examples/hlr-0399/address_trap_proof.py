"""Actual BRep readback of already counted three equal-volume negatives."""
import tempfile,json,hashlib
from pathlib import Path
import cadquery as cq
from geometry import ROOT,make_model
P=json.loads((ROOT/'analytic-source-proof.json').read_bytes())
def main():
 p=ROOT/'SPURV-0399.step';s=cq.importers.importStep(str(p)).val();out={}
 with tempfile.TemporaryDirectory()as td:
  x=Path(td)
  for m,q in P['same_volume_mutations'].items():
   f=x/(m+'.step');make_model(f,m);g=cq.importers.importStep(str(f)).val();assert g.isValid()and len(g.Solids())==1 and abs(g.Volume()-s.Volume())<1e-5
   actual=[]
   for r in q['changed_address_probes']:
    a=s.isInside(cq.Vector(*r['xyz']),1e-8);b=g.isInside(cq.Vector(*r['xyz']),1e-8);assert a==r['nominal']and b==r['mutated'] and a!=b,(m,r,a,b)
    actual.append({'xyz':r['xyz'],'nominal':a,'mutated':b})
   out[m]={'volume_delta_mm3':g.Volume()-s.Volume(),'actual_valid_STEP':True,'actual_changed_address_probes':actual}
 (ROOT/'address-trap-proof.json').write_text(json.dumps({'scope':'supplemental actual readback already counted three equal-volume negatives; no extra count','step_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'cases':out},ensure_ascii=False,indent=2)+'\n')
 print([(k,len(v['actual_changed_address_probes']))for k,v in out.items()])
if __name__=='__main__':main()
