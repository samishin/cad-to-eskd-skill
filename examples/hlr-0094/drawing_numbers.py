"""Десятичная запись чисел без скрытого округления при печати чертежа."""
from decimal import Decimal


def number_text(value):
    """Сохранить числовое значение, уже прочитанное из требований или геометрии.

    Нулевые знаки после запятой не задают здесь класс общего допуска:
    его нужно передать отдельно. Для float используется десятичная запись
    Python, а не двоичный хвост Decimal(float).
    """
    if type(value) not in (int, float, Decimal):
        raise ValueError("Для подписи требуется конечное число.")
    number = Decimal(str(value))
    if not number.is_finite():
        raise ValueError("Неконечное число нельзя наносить на чертёж.")
    if number.is_zero():
        return "0"
    rendered = format(number, "f")
    if "." in rendered:
        rendered = rendered.rstrip("0").rstrip(".")
    return rendered.replace(".", ",")


def deviation_display(upper, lower, *, with_fit=False):
    """ГОСТ 2.307-2011, п. 6.3, 6.6, 6.7. Structured display, not a fit calculator.

    Inputs are confirmed numerical deviations. Keep physical zero in source
    requirements, but do not print it. For a fit+numeric stack with two
    nonzero values renderer must draw ONE common surrounding pair of parentheses.
    """
    vals=[]
    for value in (upper,lower):
        if type(value) not in (int,float,Decimal):raise ValueError("Получены неподтверждённые числовые отклонения.")
        n=Decimal(str(value))
        if not n.is_finite():raise ValueError("Неконечное отклонение.")
        vals.append(n)
    hi,lo=vals
    if hi<=lo:raise ValueError("Верхнее отклонение должно превышать нижнее.")
    if hi==-lo:
        t="±"+number_text(hi)
        return {"layout":"same_height","text":("("+t+")") if with_fit else t,"upper":"","lower":"","outer_parentheses":False}
    nonzero=[x for x in vals if not x.is_zero()]
    # Use normalized decimal precision, equal for two nonzero values.
    digits=max(max(0,-v.normalize().as_tuple().exponent) for v in nonzero)
    def signed(n):
        if n.is_zero():return ""
        t=format(n,f"+.{digits}f").replace(".",",")
        return t
    a,b=signed(hi),signed(lo)
    parens=with_fit and bool(a and b)
    if with_fit and not parens:
        a="("+a+")" if a else "";b="("+b+")" if b else ""
    return {"layout":"stack","text":"","upper":a,"lower":b,"outer_parentheses":parens}
