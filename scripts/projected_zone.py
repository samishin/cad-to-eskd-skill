"""Идеальная прямая ось в фиксированном цилиндрическом поле положения."""

from fractions import Fraction


def zone_interval(*, origin_face, axis_id, frame_id, outward, offset, length):
    """Только прямая запись интервала с подтверждённым направлением s наружу."""
    ids=(origin_face,axis_id,frame_id)
    if any(not isinstance(key,str) or not key.strip() for key in ids) or outward is not True:
        raise ValueError("PROJECTED_SOURCE: не подтверждены поверхность, ось, база или направление.")
    if offset is None or length is None:
        raise ValueError("PROJECTED_SOURCE: смещение и длина должны быть заданы отдельно.")
    a,d=Fraction(str(offset)),Fraction(str(length))
    if a<0 or d<=0:
        raise ValueError("PROJECTED_INTERVAL: смещение неотрицательно, длина положительна.")
    return a,a+d


def evaluate(*, axis_xy, slope_xy, diameter, interval):
    """Компоненты от подтверждённой присоединённой оси, не от номинального STEP."""
    x,y=map(lambda a:Fraction(str(a)),axis_xy)
    u,v=map(lambda a:Fraction(str(a)),slope_xy)
    a,b=map(lambda a:Fraction(str(a)),interval)
    r=Fraction(str(diameter))/2
    if r<=0 or b<=a or u*u+v*v>=1:
        raise ValueError("PROJECTED_INPUT: недопустимое поле или продольная параметризация оси.")
    # Квадрат расстояния до номинальной оси выпуклый по s.
    q=max((x+u*s)**2+(y+v*s)**2 for s in (a,b))
    return {"status": "outside" if q>r*r else "boundary" if q==r*r else "inside",
            "max_radius_sq_mm2":q,"limit_radius_sq_mm2":r*r}
