"""Учебный интервальный критерий: общая составляющая не усредняется."""
from decimal import Decimal, localcontext
from fractions import Fraction


def _pair(values):
    lo,hi=(Fraction(str(v)) for v in values)
    if lo>hi:
        raise ValueError("Границы интервала переставлены.")
    return lo,hi


def interval_status(spec, interval):
    """Замкнутое поле. Значения сравниваются до округления."""
    lo,hi=_pair(spec)
    a,b=_pair(interval)
    if lo<=a<=b<=hi:
        return "conforms_by_interval"
    if b<lo or a>hi:
        return "does_not_conform_by_interval"
    return "inconclusive_interval"


def repeat_same_budget(spec, readings_mm, *, rule, standard_mm=None, shared_mm=None,
                       k=None, consistency_confirmed=False):
    """Среднее одного/двух результатов: одинаковая u, общий вклад со знаком +."""
    status={"state":"not_established","interval_mm":None,"release_allowed":False}
    if (rule!="closed_interval" or not consistency_confirmed
            or any(v is None for v in (standard_mm,shared_mm,k))):
        return status
    values=[Fraction(str(v)) for v in readings_mm]
    if len(values) not in (1,2):
        raise ValueError("Проба рассчитана на одно или два измерения.")
    u,shared,factor=map(lambda v:Fraction(str(v)),(standard_mm,shared_mm,k))
    if not (0<=shared<=u and factor>0):
        raise ValueError("Недопустимый бюджет измерения.")
    lo,hi=_pair(spec)
    mean=sum(values)/len(values)
    u2=factor*factor*(shared*shared+(u*u-shared*shared)/len(values))
    # Ветви решения сравнивают квадраты рационально; округление лишь для вывода.
    if lo<=mean<=hi and min(mean-lo,hi-mean)**2>=u2:
        state="conforms_by_interval"
    elif (mean<lo and (lo-mean)**2>u2) or (mean>hi and (mean-hi)**2>u2):
        state="does_not_conform_by_interval"
    else:
        state="inconclusive_interval"
    with localcontext() as ctx:
        ctx.prec=45
        mid=Decimal(mean.numerator)/Decimal(mean.denominator)
        expanded=(Decimal(u2.numerator)/Decimal(u2.denominator)).sqrt()
        return {**status,"state":state,
                "interval_mm":(str(mid-expanded),str(mid+expanded))}
