"""Поднабор ГОСТ 30893.1-2002, класс m: размеры, кромки, короткие углы."""
from decimal import Decimal
import re
import subprocess

STD="ГОСТ 30893.1-2002"
NOTE="Общие допуски по ГОСТ 30893.1 - m"


def number(value):
    v=Decimal(str(value))
    if not v.is_finite():
        raise ValueError("Нечисловое значение размера.")
    return v


def evaluate(row, declaration=None):
    if row["role"] in ("reference","theoretical_exact"):
        return {"source":"not_applicable"}
    if row["role"]!="working":
        raise ValueError("Не определена роль размера.")
    n=number(row["nominal"])
    if n<=0:raise ValueError("Номинал должен быть положительным.")
    if "deviations" in row:
        lo,hi=map(number,row["deviations"])
        if lo>=hi or n+lo<=0:raise ValueError("Недопустимый индивидуальный допуск.")
        return {"source":"individual","min":str(n+lo),"max":str(n+hi)}
    if row.get("fit"):return {"source":"fit_field","field":row["fit"]}
    if row.get("other_standard"):
        return {"source":"other_standard_review"}
    if declaration != {"standard":STD,"class":"m","process":"metal_cutting"}:
        return {"source":"unverified_general"}
    kind=row["kind"]
    if kind=="angle":
        if "short_side_mm" not in row:
            return {"source":"unverified_short_side"}
        side=number(row["short_side_mm"])
        if not (0<side<=10):
            return {"source":"unverified_short_side"}
        half,table="1",3
    elif kind in ("linear","chamfer_height","outer_edge_radius"):
        if n<Decimal(".5"):
            return {"source":"individual_required_below_0_5_mm"}
        if kind=="linear":
            thresholds=((3,"0.10"),(6,"0.10"),(30,"0.2"),(120,"0.3"),(400,"0.5"))
            for ceiling,half in thresholds:
                if n<=ceiling:break
            else:return {"source":"out_of_profile"}
            table=1
        else:
            half="0.2" if n<=3 else "0.5" if n<=6 else "1"
            table=2
    else:
        return {"source":"unverified_dimension_kind"}
    d=number(half)
    return {"source":"general_m","table":table,"min":str(n-d),"max":str(n+d)}


def verify_note(pdf):
    txt=subprocess.check_output(["pdftotext","-layout",str(pdf),"-"],
                                encoding="utf-8",timeout=25)
    hits=[line for line in txt.splitlines() if re.search(r"ГОСТ\s+30893\.1",line)]
    if len(hits)!=1 or " ".join(hits[0].split())!=NOTE:
        raise RuntimeError("В PDF не подтверждён указанный класс общих допусков.")
