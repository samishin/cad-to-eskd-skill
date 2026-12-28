"""Declared geometry routing is conservative and does not silently drop extra features."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from profile_preflight import route
base={'solid','rectangular_outline','straight_rounded_slot'}
for f in (base,base|{'through_holes','blind_slot'},base|{'through_slot','blind_slot'}):
    r=route('plate',list(f));assert r['route']=='draft' and r['auto_draft_candidate'] and 'slotted_plate' in r['draft_entrypoint'] and not r['release_allowed'],r
for f in (base|{'chamfer'},base|{'vertical_pocket'},base|{'thread'},base|{'rear_ledge'},base|{'lower_counterbores'},base-{'rectangular_outline'}):
    r=route('plate',list(f));assert not r['auto_draft_candidate'] and r['route']=='manual' and not r['release_allowed'],r
print("PASS: 3 declared candidate variants, 6 manual routes with unknown/missing geometry; actual STEP gate remains mandatory")
