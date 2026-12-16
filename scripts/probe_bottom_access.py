"""Идеальный шар над круглой лункой. Не метрологическое решение о годности."""
from decimal import Decimal, localcontext

FIELDS=("ball_diameter_um","recess_diameter_um","axis_offset_max_um",
        "target_depth_below_ring_um")

def evaluate(data):
    if not isinstance(data,dict):
        raise ValueError("Ожидается объект JSON.")
    base={"manufacturing_release_allowed":False,"measurement_performed":False}
    if data.get("scope")!="vertical_ball_round_recess":
        return dict(base,result="not_verified",missing=["supported_scope"])
    missing=[k for k in FIELDS if data.get(k) is None]
    if missing:
        return dict(base,result="not_verified",missing=missing)
    ball,recess,offset,h=(data[k] for k in FIELDS)
    if any(type(n) is not int for n in (ball,recess,offset,h)) or min(ball,recess,h)<=0 or offset<0:
        raise ValueError("Указать целые мкм: диаметры и глубина > 0, смещение ≥ 0.")
    # Удвоенные радиусы. При равенстве — касание, а не гарантированный зазор.
    a=recess-2*offset
    chord_sq=4*h*(ball-h) if 2*h<ball else ball*ball
    clear=a>0 and a*a>chord_sq
    if a>ball:
        capacity=None  # В этой 2D осевой модели край не ограничивает наконечник.
    elif a<=0:
        capacity="0"
    else:
        with localcontext() as ctx:
            ctx.prec=28
            stop=(Decimal(ball)-Decimal(ball*ball-a*a).sqrt())/2
            capacity=format(stop.quantize(Decimal("0.000001")),"f")
    return dict(base,result="ideal_tip_clearance" if clear else "target_zone_not_proven",
                rim_limited_penetration_um=capacity)


if __name__=="__main__":
    import argparse
    import json
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",type=Path)
    try:
        r=evaluate(json.loads(p.parse_args().input.read_text(encoding="utf-8")))
    except (ValueError,OSError) as exc:
        p.exit(2,f"Ошибка исходных данных: {exc}\n")
    print(json.dumps(r,ensure_ascii=False))
    raise SystemExit({"ideal_tip_clearance":0,"target_zone_not_proven":1,"not_verified":2}[r["result"]])
