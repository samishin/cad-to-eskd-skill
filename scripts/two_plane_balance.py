"""Двухплоскостный перенос остаточных векторов жёсткого ротора."""

from fractions import Fraction
from math import sqrt


def _numbers(values,n):
    if not isinstance(values,(list,tuple)) or len(values)!=n:
        raise ValueError("Неверное число значений.")
    return [Fraction(str(v)) for v in values]


def evaluate(req, obs):
    out={"status":"not_established","release_allowed":False}
    keys=("designation","revision","state_id","axis_id","datum_ref","phase_ref")
    if (not isinstance(req,dict) or not isinstance(obs,dict)
            or any(not isinstance(req.get(k),str) or not req[k].strip() for k in keys)
            or any(req[k]!=obs.get(k) for k in keys)
            or req.get("behavior")!="rigid" or obs.get("behavior")!="rigid"
            or obs.get("quantity")!="residual_unbalance_vector"
            or obs.get("unit")!="g_mm" or obs.get("source_planes_mm")!=req.get("source_planes_mm")
            or obs.get("error_kind")!="bounded_vector_norm"
            or not obs.get("error_ref") or not obs.get("setup_ref")):
        return out
    try:
        p,q=_numbers(req["source_planes_mm"],2)
        a,b=_numbers(req["tolerance_planes_mm"],2)
        ua,ub=_numbers(obs["errors_g_mm"],2)
        ta,tb=_numbers(req["limits_g_mm"],2)
        x,y=(_numbers(v,2) for v in obs["vectors_g_mm"])
    except (ValueError,TypeError,KeyError,ZeroDivisionError):
        return out
    if not p<a<b<q or min(ua,ub)<0 or min(ta,tb)<=0:
        return out
    result=[]
    for c,d,limit in (((b-p)/(b-a),(b-q)/(b-a),ta),
                      ((p-a)/(b-a),(q-a)/(b-a),tb)):
        v=[c*m+d*n for m,n in zip(x,y)]
        # Не округляем на границе решения. Модуль сравнивается по квадрату.
        s=sum(k*k for k in v)
        u=abs(c)*ua+abs(d)*ub
        value=sqrt(s)
        outcome=("outside" if s>(limit+u)**2 else
                 "within" if limit>=u and s<=(limit-u)**2 else "inconclusive")
        result.append(dict(vector_g_mm=[float(k) for k in v],
                           bounded_error_g_mm=float(u),observed_g_mm=value,
                           interval_g_mm=[max(0.,value-float(u)),value+float(u)],status=outcome))
    outcomes={r["status"] for r in result}
    verdict=("outside_limit" if "outside" in outcomes else
             "within_limit" if outcomes=={"within"} else "inconclusive")
    return {"status":verdict,"release_allowed":False,"tolerance_plane_results":result,
            "resultant_g_mm":[float(m+n) for m,n in zip(x,y)],
            "first_moment_g_mm2":[float(p*m+q*n) for m,n in zip(x,y)]}
