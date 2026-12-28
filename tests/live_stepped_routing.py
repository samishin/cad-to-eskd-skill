import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from profile_preflight import route
good={'solid','rectangular_outline','offset_counterbores','stepped_cut','through_hole','blind_flat_hole'}
assert route('plate',list(good))['draft_entrypoint'].endswith('spurv.py draw --profile stepped_section')
for k in ('solid','rectangular_outline','through_hole','blind_flat_hole'):
 assert route('plate',list(good-{k}))['route']=='manual'
for k in ('gdt','functional_fit','third_hole','unknown'):
 assert route('plate',list(good|{k}))['route']=='manual'
print('1 draft candidate, 8 manual')
