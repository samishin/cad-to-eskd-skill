"""Actual intermediate normal sections along two independent loft axes; not inferred tolerances."""
import json,math
from geometry import ROOT,sha,read,V,normal_section,closed_loops
from check_model import area
def audit(step):
 s=read(step);rows=[]
 for name,origin,n,u,coords in [('X',(0,0,0),(1,0,0),(0,1,0),(20.5,28.75,37.5,46.25,54.5)),('Y',(90,0,0),(0,1,0),(-1,0,0),(50.5,58.75,67.5,76.25,84.5))]:
  for x in coords:
   c=V(*origin)+V(*n)*x;g=normal_section(s,c,V(*n),V(*u));ls=sorted(closed_loops(g['section']),key=area,reverse=True)
   assert len(ls)==2
   data=[]
   for l in ls:
    b=[min(p[0] for p in l),max(p[0] for p in l),min(p[1] for p in l),max(p[1] for p in l)]
    data.append({'bounds_uv_mm':b,'sampled_area_mm2':area(l),'sampled_perimeter_mm':sum(math.dist(a,b) for a,b in zip(l,l[1:]))})
   assert data[0]['sampled_area_mm2']>data[1]['sampled_area_mm2']
   rows.append({'transition_axis':name,'station_mm':x,'outer_inner':data})
 # Witness actual distinct cross-family extents at near-end planes; not a claim
 # that arbitrary intermediate profiles are rounded rectangles or circles.
 def sizes(r):p=r['outer_inner'][0]['bounds_uv_mm'];return (p[1]-p[0],p[3]-p[2])
 a,b=sizes(rows[0]),sizes(rows[4]);c,d=sizes(rows[5]),sizes(rows[-1])
 assert abs(a[0]-a[1])<.3 and b[0]-b[1]>5.2 and c[0]-c[1]>5.2 and abs(d[0]-d[1])<.4
 return {'step_sha256':sha(step),'actual_intermediate_sections':rows,'profile_families_change_witness_mm':[a,b,c,d],'manufacturing_release_allowed':False}
if __name__=='__main__':
 r=audit(ROOT/'SPURV-0307.step');(ROOT/'transition-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print('PASS',r['profile_families_change_witness_mm'])
