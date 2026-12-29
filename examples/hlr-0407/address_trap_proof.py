"""Actual BRep readback of eight already counted equal-volume negative variants."""
import tempfile,json,hashlib,math
from pathlib import Path
import cadquery as cq
from geometry import ROOT,make_model
P=json.loads((ROOT/'analytic-source-proof.json').read_bytes())
def expected(p,mut):
 x,y,z=p;r2=x*x+y*y
 if not 0<z<60:return False
 if r2 >= (14 if z<10 or z>50 else 20)**2:return False
 g1=(23+0.15*x,26+0.15*x);g2=(36-0.12*y,39-0.12*y);h=(8,0);d1=16;d2=17
 if mut=='A_mirror':g1=(23-0.15*x,26-0.15*x)
 if mut=='B_mirror':g2=(36+0.12*y,39+0.12*y)
 if mut=='A_shift':g1=(24.5+0.15*x,27.5+0.15*x)
 if mut=='B_rotate':g2=(36-0.12*x,39-0.12*x)
 if mut=='H_mirror':h=(-8,0)
 if mut=='depth_swap':d1,d2=d2,d1
 if mut=='A_flat':g1=(23,26)
 if mut=='B_flat':g2=(36,39)
 return not ((r2>d1*d1 and g1[0]<z<g1[1]) or (r2>d2*d2 and g2[0]<z<g2[1]) or (z<5 and (x-h[0])**2+(y-h[1])**2<2.5**2))
def main():
 p=ROOT/'SPURV-0407.step';s=cq.importers.importStep(str(p)).val();out={}
 with tempfile.TemporaryDirectory()as td:
  x=Path(td)
  for m,q in P['equal_volume_traps'].items():
   n=m+'_same_volume';f=x/(n+'.step');make_model(f,n);g=cq.importers.importStep(str(f)).val();assert g.isValid()and len(g.Solids())==1 and abs(g.Volume()-s.Volume())<1e-5
   actual=[]
   for r in P['probes']:
    v=cq.Vector(*r['xyz']);a=s.isInside(v,1e-8);b=g.isInside(v,1e-8);e=expected(r['xyz'],m)
    assert a==r['material']and b==e,(m,r,a,b,e)
    if a!=b:actual.append({'xyz':r['xyz'],'nominal':a,'mutated':b})
   assert len(actual)==q['changed_address_count'] and actual[:16]==q['decisive_addresses']
   out[n]={'volume_delta_mm3':g.Volume()-s.Volume(),'actual_valid_STEP':True,'actual_changed_address_probes':actual,'all_source_probes_checked':len(P['probes'])}
 (ROOT/'address-trap-proof.json').write_text(json.dumps({'scope':'supplemental actual readback already counted eight equal-volume negatives; no extra count','step_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'cases':out},ensure_ascii=False,indent=2)+'\n')
 print([(k,len(v['actual_changed_address_probes']))for k,v in out.items()])
if __name__=='__main__':main()
