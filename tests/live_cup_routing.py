import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from profile_preflight import route
good={'solid','stepped_outer','stepped_coaxial_through_bore','internal_ring_groove','four_axial_through_holes'}
assert route('bushing',list(good))['draft_entrypoint'].endswith('spurv.py draw --profile bearing_cup')
for k in ('solid','stepped_outer','stepped_coaxial_through_bore'):
 assert route('bushing',list(good-{k}))['route']=='manual'
for k in ('gdt','heat_treatment','chamfer','clocking_hole','unknown'):
 assert route('bushing',list(good|{k}))['route']=='manual'
print('1 draft candidate, 8 manual')
