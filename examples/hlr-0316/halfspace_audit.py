"""Independent analytic full-cut halfspace volumes and material section areas."""
import math,json
from geometry import ROOT,sha,read,views,closed_loops
def area(l):return abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(l,l[1:])))/2
def audit(step):
 s=read(step);f,t,a,b,c=views(s)
 a1=1600-(4-math.pi)*16;a2=1600-(4-math.pi)*36
 ach=60-(4-math.pi);abr=24-(4-math.pi)/2
 v1=11*a1+10*ach+2*abr;v2=8*a2
 va=120*75*18+36*5*12+36*10*7-11*a1-8*a2-5*ach-2*abr
 vb=90*80*18+20*10*12+36*10*7-11*(a1/2+80)-8*a2-10*(ach/2+10)-2*(abr/2+4)
 vc=32*80*18+20*10*7-8*a2/2
 areas=[120*18+36*12-ach,80*18+10*12-40*11-10*10-2*4,80*18+10*7-40*8]
 out=[]
 for g,ev,ea,name in zip((a,b,c),(va,vb,vc),areas,('А','Б','В')):
  loops=closed_loops(g['section']);aa=sorted([area(l) for l in loops],reverse=True)
  # A contains one actual enclosed aperture; B has a disconnected material
  # roof in the cut plane, which is why this is full cut (ГОСТ2.305 §7.10).
  actual=aa[0]-sum(aa[1:]) if name=='А' else sum(aa)
  assert abs(g['remaining_volume_mm3']-ev)<.001,('actual retained halfspace',name,g['remaining_volume_mm3'],ev)
  assert abs(actual-ea)<.03,('actual section material area',name,actual,ea)
  out.append({'section':name,'actual_retained_volume_mm3':g['remaining_volume_mm3'],'analytic_retained_volume_mm3':ev,'actual_section_loop_areas_mm2':aa,'sampled_material_area_mm2':actual,'analytic_material_area_mm2':ea,'section_loops':len(loops)})
 assert out[0]['section_loops']==2 and out[1]['section_loops']==2 and out[2]['section_loops']==1,('true mandatory full-cut topology',out)
 return {'step_sha256':sha(step),'actual_cuts':out,'manufacturing_release_allowed':False}
if __name__=='__main__':
 r=audit(ROOT/'SPURV-0316.step');(ROOT/'halfspace-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(r)
