"""Граница Ⓜ: только осепараллельная сквозная эллиптическая экструзия."""
from math import isfinite

def containment_max(rx,ry,shift_x,disk_radius):
    """Максимум уравнения эллипса по окружности фиксированного диска."""
    if not all(isfinite(x) for x in (rx,ry,shift_x,disk_radius)) or min(rx,ry)<=0 or disk_radius<0:
        raise ValueError("Неверное сечение.")
    r,e=disk_radius,shift_x
    q=r*r*(1/rx**2-1/ry**2);p=-2*r*e/rx**2
    c=e*e/rx**2+r*r/ry**2
    tests=[-1,1]
    if q<0 and abs(p/(2*q))<1:tests.append(-p/(2*q))
    return max(q*t*t+p*t+c for t in tests)

def evaluate(rx,ry,shift_x,limits,position_tol,*, radial_uncertainty=None):
    """Не переносить на наклон, нелинейную ось или неизвестную систему баз."""
    lo,hi=limits
    if not all(isfinite(x) for x in (lo,hi,position_tol)) or not 0<=position_tol<lo<=hi:
        raise ValueError("Неверные пределы размера или позиционный допуск.")
    radius=(lo-position_tol)/2
    q=containment_max(rx,ry,shift_x,radius)
    sizes=(2*min(rx,ry),2*max(rx,ry))
    sizes_ok=lo-1e-12<=sizes[0]<=sizes[1]<=hi+1e-12
    if radial_uncertainty is None:
        state="unverified"
    elif not isfinite(radial_uncertainty) or radial_uncertainty<0:
        raise ValueError("Некорректная радиальная неопределённость.")
    elif not sizes_ok:
        state="nominal_size_outside"
    elif containment_max(rx,ry,shift_x,max(0,radius-radial_uncertainty))>1+1e-12:
        state="synthetic_interference"
    elif containment_max(rx,ry,shift_x,radius+radial_uncertainty)<=1-1e-12:
        state="synthetic_clearance"
    else:
        state="inconclusive"
    return {"boundary_diameter_mm":2*radius,"diameter_interval_mm":sizes,"max_ellipse_q":q,
            "nominal_center_sizes_ok":sizes_ok,"state":state,"manufacturing_release_allowed":False}
