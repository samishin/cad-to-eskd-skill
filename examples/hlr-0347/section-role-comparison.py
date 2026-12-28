"""Selected actual HLR role distinction for A/B/V; same appearance cannot prove A role."""
from geometry import *
s=cq.importers.importStep(str(ROOT/'SPURV-0347.step')).val();g=views(s)
def keys(rr):return {tuple(sorted((tuple(round(x,5) for x in a),tuple(round(x,5) for x in b)))) for ln in rr for a,b in zip(ln,ln[1:]) if math.dist(a,b)>1e-8}
rows=[]
for label,q in zip(('A','B','V'),g[2:]):
 a=keys(q['section']);b=keys(q['full']['sharp']+q['full']['silhouette']);rows.append({'id':label,'actual_section_segments':len(a),'actual_full_cut_segments':len(b),'actual_rear_only_segments':len(b-a),'section_segments_missing_in_full':len(a-b),'appearance_can_distinguish':a!=b})
assert [x['actual_rear_only_segments'] for x in rows]==[0,110,182]
(ROOT/'section-role-comparison.json').write_text(json.dumps({'scope':'selected actual sampled segment endpoint sets; A removed section and hypothetical full cut look identical in uniform region; B/V full cuts actual rear contours, role not inferred from appearance alone','step_sha256':sha(ROOT/'SPURV-0347.step'),'rows':rows,'manufacturing_release_allowed':False},ensure_ascii=False,indent=2)+'\n')
