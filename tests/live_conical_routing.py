"""Live conical geometry candidates; control plane is a requirement, not guessed."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from profile_preflight import route
base={'solid','external_taper','coaxial_through_bore','counterbore','flange'}
for f in (base,base|{'fixed_control_plane'}):
    r=route('bushing',list(f));assert r['route']=='draft' and r['auto_draft_candidate'] and 'conical_sleeve' in r['draft_entrypoint'] and not r['release_allowed'],r
for f in (base|{'cross_hole'},base|{'chamfer'},base|{'thread'},base|{'ring_groove'},base-{'counterbore'},base-{'coaxial_through_bore'}):
    r=route('bushing',list(f));assert not r['auto_draft_candidate'] and r['route']=='manual' and not r['release_allowed'],r
print("PASS: 2 conical candidates (with/without confirmed control plane), 6 manual routes.")
