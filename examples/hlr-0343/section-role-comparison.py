"""Explicit actual role distinction: identical geometry cannot prove role alone."""
from geometry import *
s=cq.importers.importStep(str(ROOT/'SPURV-0343.step')).val();g=views(s)
def keys(rr):return {tuple(sorted((tuple(round(x,5) for x in a),tuple(round(x,5) for x in b)))) for ln in rr for a,b in zip(ln,ln[1:]) if math.dist(a,b)>1e-8}
rows=[]
for label,q in zip(('A','B','V','G'),g[2:]):
 a=keys(q['section']);b=keys(q['full']['sharp']+q['full']['silhouette']);rows.append({'id':label,'actual_section_segments':len(a),'actual_full_cut_segments':len(b),'actual_rear_only_segments':len(b-a),'section_segments_missing_in_full':len(a-b),'appearance_can_distinguish':a!=b})
assert [x['actual_rear_only_segments'] for x in rows]==[0,0,6,7]
(ROOT/'section-role-comparison.json').write_text(json.dumps({'scope':'exact physical segment endpoint sets of this planar model; A/B roles given by source because their actual full cut would be geometrically identical; V/G actual full cut has rear-only geometry','step_sha256':sha(ROOT/'SPURV-0343.step'),'rows':rows,'manufacturing_release_allowed':False},ensure_ascii=False,indent=2)+'\n')
