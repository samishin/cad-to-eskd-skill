"""Два несовпадающих условия для идеального линейного конуса (мм)."""
from fractions import Fraction as F

DIAMETER = "diameter_at_fixed_plane"
POSITION = "plane_for_fixed_diameter"


def evaluate(large_d, small_d, length, *, mode, diameter, plane, half_tolerance):
    if mode not in {DIAMETER,POSITION}:
        raise ValueError("TAPER_CONTRACT: требуется подтверждённый тип допуска.")
    large,small,L,d,l,t=map(lambda x:F(str(x)), (large_d,small_d,length,diameter,plane,half_tolerance))
    if not (0<small<large and L>0 and small<=d<=large and 0<=l<=L and t>=0):
        raise ValueError("TAPER_RANGE: сечение вне конечного подтверждённого конуса.")
    slope=(large-small)/L
    actual,nominal=(large-slope*l,d) if mode==DIAMETER else ((large-d)/slope,l)
    return {"quantity":"diameter_mm" if mode==DIAMETER else "plane_mm",
            "actual_mm":actual,"delta_mm":actual-nominal,"pass":abs(actual-nominal)<=t}
