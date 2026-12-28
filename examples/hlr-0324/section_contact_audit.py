"""Actual retained halfspaces and non-adhesive mounting contact; no fake section-only negatives."""
import math,json
import numpy as np
from geometry import ROOT,sha,read_occurrences,full_cut
from check_model import cylface
def audit(step):
 a,d=read_occurrences(step)
 base=d['P1_BASE'];supp=d['P3_SUPPORT']
 f=cylface(base,(100,40),11,(4,8));g=cylface(supp,(100,40),11,(4,8))
 cyl=f.intersect(g);exp_c=2*math.pi*11*4;assert abs(cyl.Area()-exp_c)<.001
 def disk(sh,z,xy):
  fs=[f for f in sh.Faces() if f.geomType()=='PLANE' and abs(f.BoundingBox().zmin-z)<1e-6 and abs(f.BoundingBox().zmax-z)<1e-6 and abs(f.Center().x-xy[0])<1e-6 and abs(f.Center().y-xy[1])<1e-6]
  assert len(fs)==1;return fs[0]
 floor=disk(base,4,(100,40)).intersect(disk(supp,4,(100,40)));exp_f=math.pi*11**2;assert abs(floor.Area()-exp_f)<.001
 expected=[{ 'P1_BASE':115*80*8+math.pi*15**2*22/2-math.pi*11**2*4,'P2_WRAP':math.pi*(20**2-15**2)*17*70/360},
           {'P1_BASE':50*80*8-math.pi*11**2*4/2,'P3_SUPPORT':math.pi*(11**2*4+9**2*17)/2,'P4_SECTOR':math.pi*(14**2-9**2)*11*55/360}]
 rows=[];negative=[]
 for coord,ex in zip([35,100],expected):
  full,sec=full_cut(d,coord);assert sec.keys()==ex.keys()
  actual={n:v['remaining_volume_mm3'] for n,v in sec.items()};assert all(abs(actual[n]-ex[n])<.001 for n in ex)
  # Full projection and section boundary can coincide if the rear geometry is occluded.
  lines=np.array([(x,y) for z in sec.values() for l in z['section'] for x,y in zip(l,l[1:])]);av=lines[:,0];vv=lines[:,1]-av;gaps=[]
  for l in full['sharp']+full['silhouette']:
   for x,y in zip(l,l[1:]):
    q=(np.array(x)+np.array(y))/2;dv=q-av;t=np.clip(np.sum(dv*vv,axis=1)/np.maximum(np.sum(vv*vv,axis=1),1e-20),0,1);dist=float(np.min(np.linalg.norm(dv-vv*t[:,None],axis=1)))
    if dist>.05:gaps.append(dist)
  rows.append({'coordinate_mm':coord,'actual_remaining_volumes_mm3':actual,'analytic_remaining_volumes_mm3':ex,'visible_full_only_midpoints_beyond_0p05_mm':len(gaps),'removed_only_negative_counted':False})
  for shift in (-1,1):
   _,bad=full_cut(d,coord+shift);bad_vol={n:v['remaining_volume_mm3'] for n,v in bad.items()};assert bad_vol.keys()==ex.keys() and all(abs(bad_vol[n]-actual[n])>.1 for n in ex)
   negative.append({'intended_plane_mm':coord,'actual_wrong_plane_mm':coord+shift,'actual_wrong_retained_volumes_mm3':bad_vol,'correct_retained_volumes_mm3':ex,'rejected':True})
 return {'step_sha256':sha(step),'actual_nonadhesive_mount_contact':{'cylindrical_area_mm2':cyl.Area(),'floor_area_mm2':floor.Area(),'adherence_not_assigned':True},'actual_correct_sections':rows,'actual_wrong_sections':negative,'negative_count':len(negative),'manufacturing_release_allowed':False}
if __name__=='__main__':
 r=audit(ROOT/'SPURV-0324.step');(ROOT/'section-contact-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(r)
