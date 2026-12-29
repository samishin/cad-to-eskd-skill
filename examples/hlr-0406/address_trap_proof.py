"""Actual equal-volume CAD readback, not additional counted failures."""
import tempfile,json,hashlib,math
from pathlib import Path
import cadquery as cq
from geometry import ROOT,make_model
P=json.loads((ROOT/'analytic-source-proof.json').read_bytes())
def expected(p,mut):
 x,y,z=p
 if not 0<y<80:return False
 flats=any(a<x<b and abs(z-h)<1 for a,b,h in ((0,12,0),(-10,12,20),(-10,4,44)))
 a=math.degrees(math.atan2(z-10,x-12));b=math.degrees(math.atan2(z-32,x+10))%360
 A=x>=12 and 9**2<(x-12)**2+(z-10)**2<11**2
 B=x<=-10 and 11**2<(x+10)**2+(z-32)**2<13**2
 wa=(-40,-10);ya=(20,45);wb=(130,170);yb=(0,14)
 if mut=='A_angle': wa=(0,30)
 if mut=='A_y':ya=(32,57)
 if mut=='B_angle':wb=(185,225)
 if mut=='B_closed':yb=(32,46)
 if mut=='A_edge_open':ya=(0,25)
 return flats or (A and not(wa[0]<a<wa[1] and ya[0]<y<ya[1])) or (B and not(wb[0]<b<wb[1] and yb[0]<y<yb[1]))
def main():
 p=ROOT/'SPURV-0406.step';s=cq.importers.importStep(str(p)).val();out={}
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
 (ROOT/'address-trap-proof.json').write_text(json.dumps({'scope':'supplemental actual readback already counted five equal-volume negatives; no extra count','step_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'cases':out},ensure_ascii=False,indent=2)+'\n')
 print([(k,len(v['actual_changed_address_probes']))for k,v in out.items()])
if __name__=='__main__':main()
