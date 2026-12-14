"""Эталонные поля, локальная толщина и протокол после покрытия."""
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from zinc_flake_thread import STD,evaluate

REQ={"designation":"учебная шпилька", "revision":"A", "thread_ref":"М10, конец 1",
     "standard":STD,"system":"non_electrolytic_zinc_flake",
     "product":"external_iso_metric_steel_fastener","diameter_um":10000,
     "pitch_um":1500,"precoat_field":"6g","lot_id":"П1"}
KEY={k:REQ[k] for k in ("designation","revision","thread_ref","lot_id")}
T={**KEY,"upper_um":10,"evidence_ref":"синтетический максимум",
   "basis":"local_total_effective_flank_upper_bound"}
G={**KEY,"stage":"after_coating","method":"iso_1502_go_ring","position":"h","gauge_id":"К1",
   "pitch_um":1500,"diameter_um":10000,"go_passed":True,
   "max_torque_mNm_bounds":[950,1000],"torque_scope_from_thread_end_um":[0,10000],
   "evidence_ref":"учебный протокол"}
L={**KEY,"upper_pitch_diameter_um":8982,"stage":"before_coating","evidence_ref":"контроль партии",
   "basis":"confirmed_lot_upper_bound"}


def check():
    for field,pitch,t,lot,result in (
        ("6g",1500,10,None,-8),("6f",1500,10,None,5),("6g",1500,7,None,4),
        ("6g",1500,8,None,0),("6g",1500,9,None,-4),
        ("6g",1500,10,L,4),("6g",1000,7,None,-2)):
        r=evaluate(REQ|{"precoat_field":field,"pitch_um":pitch},T|{"upper_um":t},precoat_lot=lot)
        assert not r["release_allowed"] and not r["field_change_authorized"]
        assert r["prediction"]["margin_um"]==result,r
    r=evaluate(REQ,T,G)
    assert r["prediction"]["coated_upper_pitch_diameter_um"]==9034
    assert r["prediction"]["status"]=="no_guaranteed_reserve"
    assert 9026-(8994+2*10)==12  # Ложный результат правила для гладкого диаметра.
    assert r["gauge"]["status"]=="recorded_gauge_criterion_met"
    for patch in ({"basis":"xrf_basecoat_only"},{"basis":"nominal"},{"revision":"B"},
                  {"thread_ref":"гладкий поясок"},{"upper_um":None}):
        rr=evaluate(REQ,T|patch,G)
        assert rr["prediction"]["status"]=="not_established"
        assert rr["gauge"]["status"]=="recorded_gauge_criterion_met"
    assert evaluate(REQ,T,precoat_lot=L|{"lot_id":"П2"})["prediction"]["status"]=="not_established"
    for patch in ({"stage":"before_coating"},{"position":"g"},{"method":"unspecified_nut"},
                  {"lot_id":"П2"},{"pitch_um":1000},{"torque_scope_from_thread_end_um":[0,8000]}):
        assert evaluate(REQ,T,G|patch)["gauge"]["status"]=="not_established"
    assert evaluate(REQ,T,G|{"max_torque_mNm_bounds":[1090,1110]})["gauge"]["status"]=="outside_recorded_gauge_criterion"
    assert evaluate(REQ,T,G|{"max_torque_mNm_bounds":[990,1010]})["gauge"]["status"]=="inconclusive"
    assert evaluate(REQ,T,G|{"go_passed":False})["gauge"]["status"]=="outside_recorded_gauge_criterion"
    assert evaluate(REQ|{"system":"цинк"},T,G)["reason"]=="scope_or_system"
    print("PASS: семь полей и толщин, граница, локальность, калибр h и интервалы момента.")


if __name__=="__main__":
    check()
