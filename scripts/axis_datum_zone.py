"""Учебный расчёт: два конца уже установленной прямой средней линии."""
from math import hypot,isfinite

def straight_axis_zone(start,end,normal):
    """Диаметр минимальной зоны со свободным поперечным положением оси."""
    if any(len(v)!=3 or not all(isfinite(x) for x in v) for v in (start,end,normal)):
        raise ValueError("Ожидаются конечные X, Y, Z.")
    n=hypot(*normal)
    if not n:raise ValueError("Нулевая нормаль базы.")
    u,v,w=(b-a for a,b in zip(start,end))
    if not hypot(u,v,w):raise ValueError("Концы прямой оси должны различаться.")
    x,y,z=(t/n for t in normal)
    return hypot(v*z-w*y,w*x-u*z,u*y-v*x)

def guarded_status(diameter,tolerance,uncertainty=None):
    if not isfinite(diameter) or diameter<0 or not isfinite(tolerance) or tolerance<=0:
        raise ValueError("Неверные диаметр зоны или допуск.")
    if uncertainty is None:return "unverified"
    if not isfinite(uncertainty) or uncertainty<0:raise ValueError("Неверная неопределённость.")
    if diameter-uncertainty>tolerance:return "outside"
    if diameter+uncertainty<=tolerance:return "inside_training_interval"
    return "inconclusive"
