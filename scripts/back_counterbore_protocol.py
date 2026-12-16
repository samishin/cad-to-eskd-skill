"""Учебный расчёт: осевая плоскость пересекает огибающую раскрытия."""
from hashlib import sha256
import json


def outcome(limit, origin, swing, allowance):
    # Все входы в целых мкм, без линейных приближений двойной точности.
    if any(type(n) is not int or n <= 0 for n in (origin,swing,allowance)):
        raise ValueError("COUNTERBORE_SETUP_INPUT")
    if limit is None:
        return None,"not_verified"
    if type(limit) is not int or limit <= 0:
        raise ValueError("COUNTERBORE_SETUP_LIMIT")
    raw=limit-origin-swing
    free=raw-allowance
    return free, ("envelope_not_verified" if raw<0 else
                  "clearance_not_guaranteed" if free<0 else "clearance_only")


def audit(path,req):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=req["protocol_sha256"]:
        raise ValueError("COUNTERBORE_STALE_PROTOCOL")
    d=json.loads(raw)
    if (d.get("designation"),d.get("revision"),d.get("manufacturing_release_allowed"))!=(
        req["designation"],req["revision"],False):
        raise ValueError("COUNTERBORE_SETUP_REVISION")
    if d["evidence"]!="training_plane_intersecting_swing_envelope_only" or (
        d["max_exit_um"],d["swing_um"],d["clearance_um"])!=(30200,22500,2000):
        raise ValueError("COUNTERBORE_PROTOCOL_SCOPE")
    if [q["limit_um"] for q in d["cases"]]!=[58000,51500,53000,None]:
        raise ValueError("COUNTERBORE_PROTOCOL_CASES")
    results=[]
    for q in d["cases"]:
        actual=outcome(q["limit_um"],d["max_exit_um"],d["swing_um"],d["clearance_um"])
        if actual!=(q["margin_um"],q["status"]):
            raise ValueError("COUNTERBORE_PROTOCOL_RESULT")
        results.append(q)
    return results
