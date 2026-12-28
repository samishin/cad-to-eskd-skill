"""Subtract confirmed engaged axial intervals for a longitudinal section.

This is a graphic visibility operation, not thread design, interference,
tolerance, or automatic thread recognition. Call only when the matching
internal/external thread pair, viewing plane and axial reference are confirmed.
"""
import math

def visible_internal_intervals(internal, covered, *, longitudinal_confirmed, pair_confirmed):
    if longitudinal_confirmed is not True or pair_confirmed is not True:
        raise ValueError("Нужны подтверждённая продольная секущая плоскость и пара резьб.")
    def interval(x):
        if not isinstance(x,(tuple,list)) or len(x)!=2 or not all(type(v) in (float,int) and math.isfinite(v) for v in x) or x[0]>=x[1]:
            raise ValueError("Неверные границы осевого интервала.")
        return tuple(x)
    a,b=interval(internal)
    result=[]
    cursor=a
    for lo,hi in sorted(map(interval,covered)):
        lo=max(a,lo);hi=min(b,hi)
        if hi<=lo or hi<=cursor:continue
        if lo>cursor:result.append((cursor,lo))
        cursor=max(cursor,hi)
    if cursor<b:result.append((cursor,b))
    return result
