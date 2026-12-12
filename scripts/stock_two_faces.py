"""Припуск на две плоскости при фиксированных участке, базе и ориентации."""

import argparse
import json
from pathlib import Path


def integers(values, size):
    return isinstance(values,(list,tuple)) and len(values)==size and all(type(v) is int for v in values)


def ref(value):
    return isinstance(value,str) and bool(value.strip())


def evaluate(contract):
    """Проверяет только геометрическое размещение параллельных плоскостей."""
    report={"stock_id":contract.get("stock_id"),"release_allowed":False}
    if contract.get("source") not in ("registered_map","synthetic_map"):
        return dict(report,status="unconfirmed",reason="Нет карты конкретной заготовки.")
    if not all(ref(contract.get(k)) for k in ("stock_id","common_datum_ref","orientation_ref",
                                              "state_ref","coverage_ref","allowance_ref")):
        return dict(report,status="unconfirmed",reason="Нужны идентификатор, общая база, ориентация, состояние и подтверждение полноты карты и основания съёма.")
    if contract.get("coverage")!="bounded_grid_surfaces":
        return dict(report,status="unconfirmed",reason="Экстремумы между узлами участка не подтверждены.")
    roi=contract.get("roi_um")
    removed=contract.get("minimum_removal_um")
    bound=contract.get("surface_bound_um")
    target=contract.get("target_thickness_um")
    if (not integers(roi,4) or roi[0]>=roi[2] or roi[1]>=roi[3]
        or not integers(removed,2) or min(removed)<0 or not integers(bound,2)
        or min(bound)<0 or type(target) is not int or target<=0):
        raise ValueError("STOCK_INPUT: проверьте границы участка, толщину, съём и оговорку в целых мкм.")
    nodes={}
    samples=contract.get("nodes_um",[])
    if not isinstance(samples,(tuple,list)):
        raise ValueError("STOCK_NODE: ожидается список узлов карты.")
    for p in samples:
        if not integers(p,4):
            raise ValueError("STOCK_NODE: нужны x, y, z нижней и z верхней в одной базе.")
        x,y,b,t=p
        if (x,y) in nodes or t-b<=sum(bound):
            raise ValueError("STOCK_NODE: повтор узла или не подтверждено разделение поверхностей.")
        nodes[x,y]=(b,t)
    if not nodes:
        return dict(report,status="unconfirmed",reason="Нет узлов обеих поверхностей.")
    xs,ys=(sorted({p[i] for p in nodes}) for i in (0,1))
    if (xs[0],ys[0],xs[-1],ys[-1])!=tuple(roi) or len(nodes)!=len(xs)*len(ys):
        return dict(report,status="unconfirmed",reason="Карта не полностью покрывает заданный прямоугольник.")
    b_max=max(b for b,t in nodes.values())
    t_min=min(t for b,t in nodes.values())
    z0=b_max+removed[0]
    z1=t_min-target-removed[1]
    db,dt=bound
    guaranteed=(z0+db,z1-dt)
    possible=(z0-db,z1+dt)
    gap=guaranteed[1]-guaranteed[0]
    status=("verified_for_setup" if gap>=0 else
            "insufficient_for_setup" if possible[0]>possible[1] else "unconfirmed")
    return dict(report,status=status,nominal_envelope_um=t_min-b_max,
                local_thickness_range_um=[min(t-b for b,t in nodes.values()),
                                          max(t-b for b,t in nodes.values())],
                nominal_lower_plane_interval_um=[z0,z1],
                guaranteed_lower_plane_interval_um=list(guaranteed) if gap>=0 else None,
                cannot_exceed_margin_um=possible[1]-possible[0],
                guaranteed_margin_um=gap,
                **({"reason":"Границы карты не подтверждают ни запас, ни нехватку."}
                   if status=="unconfirmed" else {}))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("contract",type=Path)
    p=cli.parse_args()
    try:
        contract=json.loads(p.contract.read_text(encoding="utf-8"))
        if not isinstance(contract,dict):
            raise ValueError("STOCK_INPUT: ожидается JSON-объект.")
        report=evaluate(contract)
    except (OSError,ValueError) as exc:
        cli.exit(2,str(exc)+"\n")
    print(json.dumps(report,ensure_ascii=False,indent=2))
