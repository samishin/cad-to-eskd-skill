from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
from profile_preflight import route,BATCH_27DEC_FIXED
valid=[('shaft',['solid','stepped_cylinders','end_chamfers_45','ring_groove']),('bushing',['solid','coaxial_through_bore','counterbore']),('flange',['solid','coaxial_hub','through_bore','single_equal_bolt_circle']),('plate',['solid','rectangular_outline','blind_rounded_pocket','pocket_floor_fillet'])]
for family,f in valid:
 assert route(family,f)['auto_draft_candidate']
 # Pocket requires its specific pair to select route; missing it falls back to geometry/manual.
 for i in range(len(f)):
  q=route(family,f[:i]+f[i+1:]);assert not q['auto_draft_candidate'],(family,f[i],q)
 assert not route(family,f+['unknown'])['auto_draft_candidate']
assert not route('plate',['straight_rounded_slot'])['auto_draft_candidate']
assert route('plate',['solid','rectangular_outline','straight_rounded_slot','through_holes'])['auto_draft_candidate']
h=route('manifold',['solid','orthogonal_channels','intersecting_channels','blind_counterbore']);assert h['route']=='experimental' and not h['auto_draft_candidate']
for marker,(families,sid,need) in BATCH_27DEC_FIXED.items():
 family=sorted(families)[0];good=route(family,list(need));assert good['route']=='reference' and not good['release_allowed']
 missing=sorted(need-{marker})[0];bad=route(family,list(need-{missing}));assert bad['route']=='manual' and missing in bad['missing_required_features']
 assert route(family,list(need|{'unknown'}))['route']=='manual'
print('PASS: complete geometric draft routes, required features, experimental manifold, every fixed route + missing/extra')
