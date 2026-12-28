import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from profile_preflight import route
good={'solid','dovetail_prism','opposed_hole_entries','two_top_counterbores','two_bottom_blind_flat','straight_extrusion'}
assert route('plate',list(good))['draft_entrypoint'].endswith('spurv.py draw --profile dovetail_guide')
for k in ('solid','two_top_counterbores','two_bottom_blind_flat','straight_extrusion'):
 assert route('plate',list(good-{k}))['route']=='manual'
for k in ('gdt','functional_fit','root_radius','unknown'):
 assert route('plate',list(good|{k}))['route']=='manual'
print('1 draft candidate, 8 manual')
