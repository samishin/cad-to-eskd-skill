"""Доказательная проверка минимальной полосы на одном 2D-профиле."""

from collections import deque
from fractions import Fraction


def q(value):
    return Fraction(str(value))


def profile(points):
    pts=tuple((q(x),q(z)) for x,z in points)
    if len(pts)<2 or any(a[0]>=b[0] for a,b in zip(pts,pts[1:])):
        raise ValueError("STRAIGHT_PROFILE: нужны возрастающие координаты подтверждённой ломаной.")
    return pts


def cross(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def convex_hull(points):
    def chain(pts):
        ans=[]
        for p in pts:
            while len(ans)>=2 and cross(ans[-2],ans[-1],p)<=0:
                ans.pop()
            ans.append(p)
        return ans[:-1]
    return chain(points)+chain(reversed(points))


def strip_sq(points):
    """Точный квадрат ширины полосы. Минимум достигается на нормали к ребру оболочки."""
    hull=convex_hull(points)
    if len(hull)<=2:
        return Fraction(0)
    return min(max(cross(a,b,p) for p in hull)**2/((b[0]-a[0])**2+(b[1]-a[1])**2)
               for a,b in zip(hull,hull[1:]+hull[:1]))


def clip(points, left, right):
    left,right=q(left),q(right)
    if not points[0][0]<=left<right<=points[-1][0]:
        raise ValueError("STRAIGHT_WINDOW: участок выходит за пределы профиля.")
    out=[]
    for a,b in zip(points,points[1:]):
        x0,x1=max(left,a[0]),min(right,b[0])
        if x1<=x0:
            continue
        for x in (x0,x1):
            if not out or out[-1][0]!=x:
                out.append((x,a[1]+(b[1]-a[1])*(x-a[0])/(b[0]-a[0])))
    return out


def evaluate(points, *, mode, limit, length=None, segment=None, budget=4096):
    """Величина длины задана по оси профиля. Результат только для заданной геометрии."""
    pts=profile(points)
    limit=q(limit)
    if limit<0 or type(budget) is not int or budget<1:
        raise ValueError("STRAIGHT_LIMIT: недопустимый допуск или бюджет расчёта.")
    lim=limit**2
    lo,hi=pts[0][0],pts[-1][0]
    if mode=="whole" and length is None and segment is None:
        z=strip_sq(pts)
        return {"status":"pass" if z<=lim else "fail","width_sq_mm2":z}
    if mode=="fixed" and length is None and segment is not None:
        z=strip_sq(clip(pts,*segment))
        return {"status":"pass" if z<=lim else "fail","width_sq_mm2":z}
    if mode!="any" or segment is not None or length is None or not 0<q(length)<=hi-lo:
        raise ValueError("STRAIGHT_SCOPE: область должна быть задана однозначно.")
    L=q(length)

    def range_sq(a,b):
        return strip_sq(clip(pts,a,b))

    # Критические начала у вершины или длиной раньше неё ускоряют поиск свидетеля.
    # Они не считаются исчерпывающими для сертификации прохода.
    starts={lo,hi-L}
    for x,_ in pts[1:-1]:
        starts.update(s for s in (x,x-L,x-L/2) if lo<=s<=hi-L)
    deferred=max(0,len(starts)-budget)
    for s in sorted(starts)[:budget]:
        z=range_sq(s,s+L)
        if z>lim:
            return {"status":"fail","witness_window_mm":(s,s+L),"width_sq_mm2":z}
    if deferred:
        return {"status":"unconfirmed","reason":"Исчерпан бюджет перебора окон."}
    pending=deque([(lo,hi-L)])
    cert=0
    for _ in range(budget-len(starts)):
        if not pending:
            break
        a,b=pending.popleft()
        if range_sq(a,b+L)<=lim:
            cert+=1
            continue
        mid=(a+b)/2
        z=range_sq(mid,mid+L)
        if z>lim:
            return {"status":"fail","witness_window_mm":(mid,mid+L),"width_sq_mm2":z}
        pending.extend(((a,mid),(mid,b)))
    if pending:
        return {"status":"unconfirmed","reason":"Не доказано покрытие всех положений окна."}
    return {"status":"pass","certified_start_intervals":cert}
