"""Два проверенных интервала ГОСТ 25347-2013, таблицы 6, 21 и 26."""
from decimal import Decimal
def limits(nominal_mm,hole,shaft):
    d=Decimal(str(nominal_mm))
    if not d.is_finite() or not (18<d<=50) or hole!="H7" or shaft not in {"g6","p6"}:
        raise ValueError("Номинал или поле допусков не покрыты двумя проверенными строками.")
    table=((-20,-7),(22,35),21) if d<=30 else ((-25,-9),(26,42),25)
    h=(0,table[2]);s=table[0 if shaft=="g6" else 1]
    sv=(h[0]-s[1],h[1]-s[0])
    kind="зазор" if sv[0]>0 else "натяг" if sv[1]<0 else "переходная"
    magnitudes=sv if kind=="зазор" else [-sv[1],-sv[0]] if kind=="натяг" else sv
    return {"hole_um":list(h),"shaft_um":list(s),"signed_clearance_um":list(sv),
            "kind":kind,"magnitudes_um":list(magnitudes)}

def number(v):return f"+{v}" if v>0 else str(v).replace("-","−")
def range_text(seq):return f"{number(seq[0])}…{number(seq[1])}"
