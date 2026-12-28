import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from profile_preflight import route
fs={'solid','rotary_plate_two_true_arc_slots','two_true_arc_slots','single_flat','coaxial_through_bore','two_entry_chamfers_45','two_addressed_counterbores','angular_address'}
a=route('plate',fs);assert a['route']=='draft' and a['auto_draft_candidate'] and 'arc_slot_plate' in a['draft_entrypoint'] and not a['release_allowed']
for f in ({'extra_hole'},{'thread'},{'ellipse'},{'tilted_hole'}):
    a=route('plate',fs|f);assert a['route']=='manual' and not a['auto_draft_candidate']
for f in ('solid','single_flat','coaxial_through_bore','two_entry_chamfers_45','two_addressed_counterbores'):
    assert route('plate',fs-{f})['route']=='manual'
assert route('plate',{'solid','rotary_plate_two_true_arc_slots','arc_slot','angular_address','counterbore'})['route']=='reference'
print('1 exact candidate, 9 manual, legacy reference')
