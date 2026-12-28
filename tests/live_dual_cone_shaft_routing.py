import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from profile_preflight import route
marker='opposed_dual_cone_shaft_open_round_end_keyway_relief'
fs={'solid',marker,'two_opposed_cones','independent_conical_angles','round_end_keyway','annular_relief','signed_opposed_cones','verified_open_round_end_slot','independent_station_addresses'}
for family in ('shaft','special'):
 a=route(family,fs);assert a['route']=='draft' and a['auto_draft_candidate'] and 'dual_cone_shaft' in a['draft_entrypoint'] and not a['release_allowed']
for f in ({'extra_hole'},{'thread'},{'tilted_hole'},{'true_torus'}):
 a=route('shaft',fs|f);assert a['route']=='manual' and not a['auto_draft_candidate']
for f in fs-{marker}:
 a=route('shaft',fs-{f});assert a['route']=='manual' and not a['auto_draft_candidate']
assert route('shaft',{'solid',marker,'two_opposed_cones','independent_conical_angles','round_end_keyway','annular_relief'})['route']=='reference'
print('2 exact candidates, 12 manual, legacy fixed reference')
