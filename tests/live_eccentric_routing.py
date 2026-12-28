"""Live eccentric_bush preflight: exact feature declaration only, actual STEP gate mandatory."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from profile_preflight import route
base={'solid','stepped_outer','eccentric_bore','thin_wall_counterbore','through_bore'}
r=route('bushing',list(base));assert r['route']=='draft' and r['auto_draft_candidate'] and 'eccentric_bush' in r['draft_entrypoint'] and not r['release_allowed'],r
for f in (base|{'cross_hole'},base|{'chamfer'},base|{'thread'},base|{'ring_groove'},base-{'through_bore'},base-{'stepped_outer'}):
    r=route('bushing',list(f));assert not r['auto_draft_candidate'] and r['route']=='manual' and not r['release_allowed'],r
print("PASS: 1 exact eccentric candidate, 6 manual routes for missing or extra declared geometry.")
