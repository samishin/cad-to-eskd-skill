"""Полные и неполные наборы признаков трёх новых точных профилей."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import profile_preflight as p
for family,features in (("plate",p.UPRIGHT_CUT_REF),("bracket",p.UPRIGHT_CUT_REF),("plate",p.EQUAL_BORE_REF),("plate",p.T_SLOT_REF),("plate",p.BEND_WINDOW_REF),("shaft",p.KEYWAY_REF),("keyway_spline",p.KEYWAY_REF),("bushing",p.HLR_BUSH_REF),("bushing",p.RADIAL_PORT_REF)):
    good=p.route(family,list(features))
    assert good["route"]=="reference" and not good["release_allowed"] and not good["auto_draft_candidate"]
    for field in features:
        result=p.route(family,list(features-{field}))
        assert result["route"]=="manual" and not result["release_allowed"],(family,field,result)
    assert p.route(family,list(features|{"unrecognized"}))["route"]=="manual"
print("PASS: fixed-reference routing, all individual missing conditions and extra features")
