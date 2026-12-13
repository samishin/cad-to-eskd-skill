"""Учебный оптический расчёт; только заданная ортографическая модель цилиндра."""

from math import asin, atan2, degrees, isfinite


def acute(angle):
    """Отдельный острый угол пересечения не идентифицирует направление."""
    if not 0 < angle < 90:
        raise ValueError("Ожидается угол к окружному направлению в (0; 90).")
    return min(2*angle,180-2*angle)


def orthographic_angle(points, radius, *, model_confirmed=False):
    """Точки (экранное x, осевое z), мм после калибровки, одна видимая ветвь."""
    if model_confirmed is not True:
        return None
    if not isfinite(radius) or radius<=0 or len(points)!=2:
        raise ValueError("Не подтверждён радиус либо геометрия пары точек.")
    (x1,z1),(x2,z2)=points
    if not all(map(isfinite,(x1,z1,x2,z2))) or max(abs(x1),abs(x2))>=radius or x1==x2:
        raise ValueError("За пределами модели или нулевой окружной интервал.")
    # Две точки отсортированы по окружной координате; знак угла сохраняется.
    if x1>x2:
        x1,x2,z1,z2=x2,x1,z2,z1
    ds=radius*(asin(x2/radius)-asin(x1/radius))
    return degrees(atan2(z2-z1,ds))


def nominal_band_test(angles,target,tolerance,uncertainty=None):
    """Результат только для угла, не для шероховатости или фактической детали."""
    if (uncertainty is None or any(a is None for a in angles) or len(angles)!=2):
        return "unverified"
    if (not all(isfinite(x) for x in (*angles,target,tolerance,uncertainty))
            or not 0<tolerance<target<90 or target+tolerance>=90 or uncertainty<0):
        raise ValueError("Не подтверждены угол, допуск или неопределённость.")
    observed=sorted(angles)
    intervals=((-target-tolerance,-target+tolerance),(target-tolerance,target+tolerance))
    guarded=[(a-uncertainty,a+uncertainty) for a in observed]
    if any(hi<lo_req or lo>hi_req for (lo,hi),(lo_req,hi_req) in zip(guarded,intervals)):
        return "outside"
    if all(lo>=lo_req and hi<=hi_req for (lo,hi),(lo_req,hi_req) in zip(guarded,intervals)):
        return "inside_training_interval"
    return "inconclusive"
