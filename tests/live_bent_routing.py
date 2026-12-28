"""The narrow preflight is not a STEP classifier."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from profile_preflight import route
fs={'solid','round_outline','bent_cut','through_hole','blind_flat_hole','counterbore'}
a=route('plate',fs);assert a['route']=='draft' and a['auto_draft_candidate'] and 'bent_section' in a['draft_entrypoint'] and not a['release_allowed']
for f in ({'extra_hole'},{'chamfer'},{'thread'},{'tilted_hole'}):
    a=route('plate',fs|f);assert a['route']=='manual' and not a['auto_draft_candidate']
for f in ('solid','through_hole','blind_flat_hole','counterbore'):
    a=route('plate',fs-{f});assert a['route']=='manual'
print('1 exact candidate, 8 manual')
