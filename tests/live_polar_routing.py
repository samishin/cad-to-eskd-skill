import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from profile_preflight import route
good={'solid','round_outline','through_bore','two_circular_patterns','clocking_hole','through_holes'}
assert route('flange',list(good))['draft_entrypoint'].endswith('spurv.py draw --profile polar_flange')
for k in ('solid','round_outline','through_bore','through_holes'):
 assert route('flange',list(good-{k}))['route']=='manual'
for k in ('counterbore','chamfer','third_pattern','unknown'):
 assert route('flange',list(good|{k}))['route']=='manual'
print('1 draft candidate, 8 manual')
