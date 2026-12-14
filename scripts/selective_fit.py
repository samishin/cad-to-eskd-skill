"""Явная группа подбора одного элемента: спецификация, состав, локальный обмер."""
from collections import Counter


def contract(req, rows):
    """Только уже связанные и подтверждённые записи; не распознаёт ТТ."""
    names = req.get("positions")
    if (req.get("mode") != "exactly_one" or not req.get("revision") or not req.get("designation")
            or not req.get("tt_ref") or not req.get("gap_id") or not isinstance(names, dict)
            or len(names) < 2 or len(set(names.values())) != len(names)):
        raise ValueError("SELECT_CONTRACT")
    by_pos = {}
    for row in rows:
        pos = row["position"]
        if pos in by_pos or type(pos) is not int or pos <= 0:
            raise ValueError("SELECT_POSITION")
        by_pos[pos] = row
    if set(names) != {pos for pos,r in by_pos.items() if r.get("note") == "Подбор"}:
        raise ValueError("SELECT_ROWS")
    if any(by_pos[p]["designation"] != n or type(by_pos[p]["qty"]) is not int
           or by_pos[p]["qty"] != 1 for p,n in names.items()):
        raise ValueError("SELECT_ROWS")
    return set(names)


def installed(req, rows, observed, units=1):
    """Число установленных частей для принятой схемы, не закупка."""
    choices = contract(req, rows)
    if type(units) is not int or units <= 0:
        raise ValueError("SELECT_UNITS")
    if not isinstance(observed, dict) or any(type(p) is not int or type(q) is not int
                                             or q<=0 for p,q in observed.items()):
        raise ValueError("SELECT_OCCURRENCE")
    fixed = {r["position"]:r["qty"] for r in rows if r["position"] not in choices}
    if any(type(q) is not int or q<=0 for q in fixed.values()):
        raise ValueError("SELECT_ROWS")
    matched = Counter(observed)
    if {p:q for p,q in matched.items() if p not in choices} != fixed:
        raise ValueError("SELECT_FIXED")
    selected = choices.intersection(matched)
    if len(selected) != 1 or matched[next(iter(selected))] != 1:
        raise ValueError("SELECT_OCCURRENCE")
    return {"represented_position":next(iter(selected)), "rings_per_assembly":1,
            "installed_ring_total_if_units_accepted":units, "purchase_distribution":None,
            "release_allowed":False}


def _interval(measurement):
    a,b=measurement
    if any(type(v) is not int for v in (a,b)) or not 0 < a <= b:
        raise ValueError("SELECT_INTERVAL")
    return a,b


def assess(req, rows, report):
    choices = contract(req, rows)
    unknown={"state":"not_established","by_position":{},"release_allowed":False}
    keys=("designation","revision","gap_id","tt_ref")
    if (not isinstance(report,dict) or any(report.get(k)!=req[k] for k in keys)
            or report.get("rule")!="closed_interval" or not report.get("method_ref")
            or not report.get("assembly_id") or report.get("actual_measurements") is not True):
        return unknown
    items=report.get("rings",{})
    if not isinstance(items,dict) or set(items)-choices:
        raise ValueError("SELECT_MEASUREMENT_ROWS")
    a,b=_interval(req["limits_um"])
    h0,h1=_interval(report["before_ring_um"])
    seen=set()
    verdicts={}
    for pos,m in items.items():
        serial=m.get("specimen_id")
        if not serial or serial in seen or m.get("designation")!=req["positions"][pos]:
            raise ValueError("SELECT_MEASUREMENT_BINDING")
        seen.add(serial)
        t0,t1=_interval(m["thickness_um"])
        lo,hi=h0-t1,h1-t0
        state=("confirmed" if a<=lo<=hi<=b else "out_of_range" if hi<a or lo>b else "overlap")
        verdicts[pos]={"gap_um":[lo,hi],"state":state}
    options=[p for p in sorted(verdicts) if verdicts[p]["state"]=="confirmed"]
    state=("confirmed_choices" if options else "no_measured_candidate"
           if set(items)==choices and all(v["state"]=="out_of_range" for v in verdicts.values())
           else "not_established")
    return {**unknown,"state":state,"by_position":verdicts,"confirmed_positions":options}
