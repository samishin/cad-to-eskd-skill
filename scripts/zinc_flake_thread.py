"""Две независимые оценки для наружной М10 с цинк-ламельным покрытием."""
from stock_two_faces import integers, ref

STD = "ГОСТ Р ИСО 10683-2020"
# Основной d₂ и минимальный теоретический зазор по положению поля, мкм.
ROWS = {(1500,"6g"):(9026,32), (1500,"6f"):(9026,45),
        (1000,"6g"):(9350,26), (1000,"6f"):(9350,40)}
ID = ("designation", "revision", "thread_ref")
LOT_ID = (*ID, "lot_id")


def _same(expected, observed, keys):
    return isinstance(observed, dict) and all(ref(expected.get(k)) and observed.get(k)==expected[k] for k in keys)


def evaluate(contract, thickness=None, gauge=None, precoat_lot=None):
    """Расчётное размещение равномерного слоя и ограниченная сверка протокола."""
    base={"prediction":{"status":"not_established"}, "gauge":{"status":"not_established"},
          "release_allowed":False, "field_change_authorized":False}
    if (not all(ref(contract.get(k)) for k in ID)
            or contract.get("standard")!=STD
            or contract.get("system")!="non_electrolytic_zinc_flake"
            or contract.get("product")!="external_iso_metric_steel_fastener"
            or contract.get("diameter_um")!=10_000
            or type(contract.get("pitch_um")) is not int
            or not ref(contract.get("precoat_field"))):
        return dict(base, reason="scope_or_system")
    row=ROWS.get((contract["pitch_um"],contract["precoat_field"]))
    if row is None:
        return dict(base,reason="unverified_thread_row")
    zero, clearance=row
    precoat_upper=zero-clearance
    # Для всей партии допустим только отдельно подтверждённый верхний d₂ той же партии.
    if precoat_lot is not None:
        upper=precoat_lot.get("upper_pitch_diameter_um") if isinstance(precoat_lot,dict) else None
        if (_same(contract,precoat_lot,LOT_ID) and precoat_lot.get("stage")=="before_coating"
                and precoat_lot.get("basis")=="confirmed_lot_upper_bound"
                and ref(precoat_lot.get("evidence_ref"))
                and type(upper) is int and 0<upper<=precoat_upper):
            precoat_upper=upper
        else:
            base["prediction"]["reason"]="precoat_lot_bound"
    if "reason" not in base["prediction"]:
        t=thickness.get("upper_um") if isinstance(thickness,dict) else None
        if (_same(contract,thickness,LOT_ID if precoat_lot is not None else ID)
                and thickness.get("basis")=="local_total_effective_flank_upper_bound"
                and ref(thickness.get("evidence_ref"))
                and type(t) is int and t>=0):
            predicted=precoat_upper+4*t
            reserve=zero-predicted
            base["prediction"]=dict(status="within_model" if reserve>=0 else "no_guaranteed_reserve",
                margin_um=reserve, coated_upper_pitch_diameter_um=predicted,
                precoat_upper_pitch_diameter_um=precoat_upper,
                basic_pitch_diameter_um=zero)
        else:
            base["prediction"]["reason"]="local_total_flank_bound"

    if not _same(contract,gauge,LOT_ID) or not ref(gauge.get("evidence_ref")):
        base["gauge"]["reason"]="lot_or_revision"
        return base
    if (gauge.get("stage")!="after_coating" or gauge.get("method")!="iso_1502_go_ring"
            or gauge.get("position")!="h" or not ref(gauge.get("gauge_id"))
            or gauge.get("pitch_um")!=contract["pitch_um"] or gauge.get("diameter_um")!=10000):
        base["gauge"]["reason"]="postcoat_go_h"
        return base
    torque=gauge.get("max_torque_mNm_bounds")
    if (gauge.get("torque_scope_from_thread_end_um")!=[0,10000]
            or type(gauge.get("go_passed")) is not bool
            or not integers(torque,2) or not 0<=torque[0]<=torque[1]):
        base["gauge"]["reason"]="pass_or_torque_evidence"
        return base
    status=("outside_recorded_gauge_criterion" if not gauge["go_passed"] or torque[0]>1000
            else "inconclusive" if torque[1]>1000 else "recorded_gauge_criterion_met")
    base["gauge"]=dict(status=status,torque_max_allowed_mNm=1000)
    return base
