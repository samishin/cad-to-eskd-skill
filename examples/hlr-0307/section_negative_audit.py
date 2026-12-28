"""Actual wrong plane/feature substitutes on unchanged imported solid, independent locus gate."""
import math,json
from geometry import ROOT,sha,read,V,normal_section,closed_loops
from check_model import sdf,area,EXPECTED
def audit(step):
 s=read(step);th=math.radians(10);out={}
 cases=[('oblique_first',V(37.5,0,0),V(math.cos(th),math.sin(th),0),V(-math.sin(th),math.cos(th),0),0),
        ('oblique_second',V(90,67.5,0),V(math.sin(th),math.cos(th),0),V(-math.cos(th),math.sin(th),0),2),
        ('shifted_first',V(40,0,0),V(1,0,0),V(0,1,0),0),
        ('shifted_second',V(90,70,0),V(0,1,0),V(-1,0,0),2),
        ('connector_substituted',V(90,42.5,0),V(0,1,0),V(-1,0,0),0)]
 for name,p,n,u,i in cases:
  g=normal_section(s,p,n,u);ls=sorted(closed_loops(g['section']),key=area,reverse=True)
  errs=[max(abs(sdf(q,sh)) for q in l) for l,sh in zip(ls,EXPECTED[i])]
  assert max(errs)>.01,('wrong section falsely matches',name,errs)
  out[name]={'actual_normal':n.toTuple(),'actual_center':p.toTuple(),'expected_index':i,'actual_max_locus_errors_mm':errs}
 return {'step_sha256':sha(step),'actual_negative_sections':out,'negative_count':len(out),'manufacturing_release_allowed':False}
if __name__=='__main__':
 r=audit(ROOT/'SPURV-0307.step');(ROOT/'section-negatives.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print('PASS',r['negative_count'],[(k,v['actual_max_locus_errors_mm']) for k,v in r['actual_negative_sections'].items()])
