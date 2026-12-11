"""Предварительный отсев для обычного прямолинейного проволочного XY-реза."""
from fractions import Fraction


def assess(termination, radius_limits_mm, installed_wire_mm):
    if termination not in {"through","blind","unknown"}:
        raise ValueError("Неизвестный тип окончания.")
    lo,hi=(Fraction(str(v)) for v in radius_limits_mm)
    if not 0<lo<=hi:
        raise ValueError("Не подтверждены пределы радиуса.")
    wire=None if installed_wire_mm is None else Fraction(str(installed_wire_mm))
    if wire is not None and wire<=0:
        raise ValueError("Неположительный диаметр проволоки.")
    budget=None if wire is None else hi-wire/2
    if termination=="blind":
        verdict="blind_excludes_through_cut"
    elif termination=="unknown" or wire is None:
        verdict="unverified_input"
    elif budget<0:
        verdict="installed_wire_excluded"
    elif budget==0:
        verdict="no_positive_gap"
    else:
        verdict="geometry_only_requires_confirmation"
    return {"verdict":verdict,"max_radial_gap_budget_mm":budget,
            "process_confirmed":False,"cycle_time_min":None}
