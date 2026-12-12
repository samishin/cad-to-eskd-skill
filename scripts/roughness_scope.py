"""Два явно выбранных профиля правил для вспомогательного знака «по контуру»."""

from datetime import date
from decimal import Decimal

START = date(2027, 10, 1)


def contour_range(edition, on, *, early_authorized=False):
    """Дата не выбирает редакцию за заказчика; специальное основание для старой проверяется отдельно."""
    if edition == "2.309-73":
        return Decimal("4"), Decimal("5")
    if edition == "Р 2.309-2026" and (on >= START or early_authorized is True):
        return Decimal("3"), Decimal("5")
    raise ValueError("RA_EDITION: редакция не задана либо досрочное применение не подтверждено.")


def in_range(diameter_mm, limits):
    d = Decimal(str(diameter_mm))
    return d.is_finite() and limits[0] <= d <= limits[1]


def verify_binding(expected, actual):
    """Сверка уже выделенных и привязанных граней, не распознавание PDF/STEP."""
    if not expected or len(set(expected)) != len(expected) or len(set(actual)) != len(actual):
        raise ValueError("RA_SCOPE: пустая область или повтор поверхности.")
    if set(expected) != set(actual):
        raise ValueError("RA_SCOPE: обозначение привязано не к установленной группе поверхностей.")
