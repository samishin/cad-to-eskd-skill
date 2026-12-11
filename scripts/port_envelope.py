"""Предельные перемычки вертикального ступенчатого отверстия в прямоугольной плите."""
from fractions import Fraction
import re


def nominal_mm(value):
    if not re.fullmatch(r"\d+(,\d+)?", value):
        raise ValueError(f"Недопустимый номинал: {value!r}.")
    return Fraction(value.replace(",", "."))


def limits_mm(nominal, deviation):
    """Только форматы учебного профиля: ±a и +a с нижним отклонением 0."""
    match = re.fullmatch(r"([±+])(\d+(,\d+)?)", deviation)
    if not match:
        raise ValueError(f"Не подтверждены предельные отклонения: {deviation!r}.")
    offset = nominal_mm(match[2])
    lower = nominal-offset if match[1]=="±" else nominal
    if lower<=0:
        raise ValueError("Неположительный нижний предел рабочего размера.")
    return lower,nominal+offset


def ligaments(size, xy, counter_diameter, counter_depth, blind_depth):
    """Независимые линейные пределы; не учитывает допуски формы/ориентации."""
    length,width,thickness=size
    x,y=xy
    radius=counter_diameter[1]/2
    result={
        "x_near":x[0]-radius, "x_far":length[0]-x[1]-radius,
        "y_near":y[0]-radius, "y_far":width[0]-y[1]-radius,
        "under_counterbore":thickness[0]-counter_depth[1],
    }
    if blind_depth is not None:
        result["under_blind_floor"]=thickness[0]-blind_depth[1]
    return result
