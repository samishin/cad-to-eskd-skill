"""Independent actual halfspace falsification: same local section, wrong radial locus."""
import math,json
from geometry import ROOT,sha,read,cut,closed_loops
def area(l):return abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(l,l[1:])))/2
def audit(step):
 s=read(step);A=4*math.pi;j=98/3;b=90**2-35**2
 o=90*A+j+((95**2-93**2)/2)*11;i=35*A-j+((32**2-30**2)/2)*10
 def expected(ang):
  ov=max(0,42-max(ang,12));iv=max(0,92-max(ang,64))
  return math.radians(110-ang)*b+math.radians(ov)*o+math.radians(iv)*i
 rows=[]
 for intended,bad in [(27,26),(27,28),(78,77),(78,79)]:
  g=cut(s,bad);actual=g['remaining_volume_mm3'];ev=expected(intended);bad_ev=expected(bad)
  actual_area=area(closed_loops(g['section'])[0]);target=110+A+(22 if intended==27 else 20)
  assert abs(actual_area-target)<.03,('same physical local section',bad,actual_area,target)
  assert abs(actual-bad_ev)<.001 and abs(actual-ev)>.1,('address halfspace',bad,actual,ev)
  rows.append({'intended_azimuth_deg':intended,'actual_wrong_azimuth_deg':bad,'actual_cut_area_mm2':actual_area,'correct_area_mm2':target,'actual_wrong_halfspace_mm3':actual,'analytic_wrong_halfspace_mm3':bad_ev,'correct_halfspace_mm3':ev,'actual_address_rejected':True})
 return {'step_sha256':sha(step),'negative_count':len(rows),'actual_wrong_sections':rows,'manufacturing_release_allowed':False}
if __name__=='__main__':
 r=audit(ROOT/'SPURV-0319.step');(ROOT/'section-address-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(r)
