"""Два идеальных учебных протокола с разной совместностью установки."""
from hashlib import sha256
import json
from slot_datum_group import frame_roles,shared_setup


def audit(path,r):
    if sha256(path.read_bytes()).hexdigest()!=r["protocol_sha256"]:
        raise ValueError("PLATE_PROTOCOL_HASH")
    p=json.loads(path.read_text())
    if (p["designation"],p["revision"],p["synthetic"])!=(r["designation"],r["revision"],True):
        raise ValueError("PLATE_PROTOCOL_REVISION")
    fm,dm=frame_roles(association_verified=True,cells=r["group_frame"])
    def case(key):
        return shared_setup(feature_m=fm,datum_m=dm,slot_limits_um=(10000,10200),
                            slot_actual_um=p["slot_width_um"],hole_limits_um=(8000,8200),
                            diameter_tol_um=100,actual_diameters_um=p["hole_diameters_um"],
                            offsets_y_um=p[key])
    good,bad=case("concordant_offsets_y_um"),case("opposite_offsets_y_um")
    if (good["shared_window_um"],bad["shared_window_um"],bad["individual_windows_um"])!=(
        (90,100),None,((90,100),(-100,-90))
    ):raise ValueError("PLATE_PROTOCOL_WITNESSES")
    return {"shared_setup_um":[90,100],"false_separate_pass":True,"common_setup_for_opposite":False}
