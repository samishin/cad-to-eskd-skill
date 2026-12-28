import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from profile_preflight import route
marker='clipped_flange_nested_spherical_seat_three_true_countersinks'
fs={'solid',marker,'clipped_corner','stepped_seat','true_sphere','three_true_countersinks','nested_sphere_step','two_negative_y_centers','signed_cartesian_addresses'}
for family in ('plate','flange','special'):
 a=route(family,fs);assert a['route']=='draft' and a['auto_draft_candidate'] and 'spherical_plate' in a['draft_entrypoint'] and not a['release_allowed']
for f in ({'extra_hole'},{'thread'},{'tilted_hole'},{'true_torus'}):
 a=route('flange',fs|f);assert a['route']=='manual' and not a['auto_draft_candidate']
for f in fs-{marker}:
 a=route('flange',fs-{f});assert a['route']=='manual' and not a['auto_draft_candidate']
assert route('flange',{'solid',marker,'clipped_corner','stepped_seat','true_sphere','three_true_countersinks'})['route']=='reference'
print('3 exact candidates, 12 manual, legacy fixed reference')
