"""Первичная проверка геометрии опор регистрации; не оценка точности облака."""
from itertools import combinations
from math import dist,hypot,isfinite

def points(cloud):
    p=tuple(tuple(q) for q in cloud)
    if any(len(q)!=3 or not all(isfinite(x) for x in q) for q in p):
        raise ValueError("Точки должны содержать конечные координаты X, Y, Z.")
    return p

def anchor_altitude(anchors):
    """Наибольшая из высот к длиннейшей стороне каждой тройки."""
    best=0.
    for a,b,c in combinations(points(anchors),3):
        length,p,q,t=max(((dist(a,b),a,b,c),(dist(a,c),a,c,b),(dist(b,c),b,c,a)),key=lambda e:e[0])
        if length:
            u,v,w=((y-x)/length for x,y in zip(p,q))
            x,y,z=(y-x for x,y in zip(p,t))
            best=max(best,hypot(v*z-w*y,w*x-u*z,u*y-v*x))
    return best

def registration_gate(anchors, witness_expected, witness_observed, *, min_altitude_mm=None, max_witness_error_mm=None):
    """Отклоняет слабый вход, не присваивая статус годности детали."""
    if min_altitude_mm is None or max_witness_error_mm is None:
        return "unverified"
    if not (isfinite(min_altitude_mm) and min_altitude_mm>0
            and isfinite(max_witness_error_mm) and max_witness_error_mm>=0):
        raise ValueError("Нужны обоснованные пороги в миллиметрах.")
    a=points(anchors)
    p,q=points(witness_expected),points(witness_observed)
    if anchor_altitude(a)<min_altitude_mm:
        return "insufficient_anchor_geometry"
    if not p or len(p)!=len(q) or any(t in a for t in p):
        return "unverified"
    if any(dist(s,t)>max_witness_error_mm for s,t in zip(p,q)):
        return "independent_check_failed"
    return "training_input_gate_passed"
