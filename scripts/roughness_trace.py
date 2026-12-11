"""Достаточность длины трассы для заданного сценария, не методика измерения."""
from decimal import Decimal as D

MECHANICAL = "ГОСТ 2789-73, приложение 1, таблица 5"
OPTICAL = "ГОСТ Р 71448-2024, таблица А.1, поправка ИУС 7-2026"


def ra_base(ra, source):
    """Только три проверенные строки справочных таблиц для Ra (мкм)."""
    if source not in {MECHANICAL, OPTICAL}:
        raise ValueError("Не подтверждена редакция таблицы Ra.")
    ra = D(str(ra))
    if ra.is_finite():
        lo = D("0.4")
        for hi, base in ((D("3.2"), D("0.8")), (D("12.5"), D("2.5")), (D("100"), D("8"))):
            if lo < ra <= hi:
                return base
            lo = hi
    raise ValueError("Ra вне проверенной части справочной таблицы.")


def check_length(ra, source, samples, limits, extra_mm="0"):
    """Геометрическая граница по заданному числу участков и всему ходу."""
    if type(samples) is not int or samples < 1:
        raise ValueError("Число базовых участков задаётся положительным целым.")
    lo, hi = (D(str(x)) for x in limits)
    extra = D(str(extra_mm))
    if not all(x.is_finite() for x in (lo, hi, extra)) or not (0 < lo <= hi and extra >= 0):
        raise ValueError("Некорректные длины трассы.")
    base = ra_base(ra, source)
    evaluation = base*samples
    needed = evaluation+extra
    status = ("insufficient_length" if needed > hi else
              "depends_on_actual_length" if needed > lo else "length_only_ok")
    return dict(ra_um=float(ra), base_mm=float(base), samples=samples,
                evaluation_mm=float(evaluation), lower_bound_travel_mm=float(needed),
                available_limits_mm=[float(lo), float(hi)], length_status=status,
                method_confirmed=False)


def cup_roughness_trace(g):
    """Расчёт для авторского СПУРВ.0018-03: осевая трасса, пробная настройка."""
    # Отклонения взяты из этого листа, не извлечены из STEP.
    a,c,d,e = (D(str(g[key])) for key in ("st","g0","g1","end"))
    groove,short,long = d-c,e-d,c-a
    total_tol, step_tol, short_tol, groove_plus = map(D, (".15", ".10", ".08", ".10"))
    # Длинный поясок = общая длина − задняя ступень − канавка − короткий поясок.
    long_tol = total_tol+step_tol+short_tol
    inputs = (
        ("groove_bottom_d48", "6.3", groove, groove+groove_plus),
        ("seat_short_d44", "0.8", short-short_tol, short+short_tol),
        ("seat_long_d44", "0.8", long-long_tol-groove_plus, long+long_tol),
    )
    return dict(source=MECHANICAL, direction="axial", profile="СПУРВ.0018-03",
                travel_excludes_unverified_runup=True,
                findings=[dict(surface=surface,**check_length(ra,MECHANICAL,5,(lo,hi)))
                          for surface,ra,lo,hi in inputs])
