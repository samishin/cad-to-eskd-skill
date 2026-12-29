"""Узкий профиль проверки графы 5 по ГОСТ Р 2.109-2023, п. 5.17."""

from decimal import Decimal, DecimalException, InvalidOperation, ROUND_HALF_UP, localcontext
import re


def positive(data, key):
    """Десятичные значения передаются строками без двоичной погрешности."""
    try:
        if not isinstance(data[key], str) or not re.fullmatch(r"[0-9]{1,14}(?:\.[0-9]{1,10})?", data[key]):
            raise ValueError
        value = Decimal(data[key])
        if not value.is_finite() or value <= 0:
            raise ValueError
        return value
    except (KeyError, ValueError, InvalidOperation) as exc:
        raise ValueError(f"MASS_VALUE: нужен положительный десятичный параметр {key}.") from exc


def has_ref(value):
    return isinstance(value, str) and bool(value.strip())


def check_mass(data, *, designation, revision):
    """Сверяет данные из уже подтверждённых источников, не удостоверяет документы."""
    if not isinstance(data, dict):
        raise ValueError("MASS_CONTEXT: нужен паспорт проверки массы.")
    if not all(map(has_ref, (designation, revision))) or (
        data.get("designation"), data.get("revision")
    ) != (designation, revision):
        raise ValueError("MASS_BINDING: масса относится к другому обозначению или версии.")
    stage, kind = data.get("stage"), data.get("drawing_kind")
    source = data.get("source")
    if kind not in ("part", "assembly", "installation", "outline") or not has_ref(data.get("context_ref")):
        raise ValueError("MASS_CONTEXT: подтвердите тип чертежа и применимость правила.")
    if stage not in ("prototype", "O1_or_later") and kind in ("part", "assembly"):
        raise ValueError("MASS_CONTEXT: подтвердите стадию КД; версия не заменяет литеру.")
    basis = data.get("exception")
    allowed_basis = ("one_off", "heavy", "oversize", "weighing_difficult")
    if basis is not None and (basis not in allowed_basis or not has_ref(data.get("exception_ref"))):
        raise ValueError("MASS_EXCEPTION: нет подтверждённого основания исключения.")
    if source == "omission_allowed":
        if kind in ("installation", "outline") or (
            kind == "part" and (stage == "prototype" or basis == "one_off")
        ):
            return {"source": source, "display": "", "approval_checked": False}
        raise ValueError("MASS_REQUIRED: для этого чертежа отсутствие массы не разрешено.")
    if source not in ("calculated", "weighed"):
        raise ValueError("MASS_SOURCE: нужен расчёт или результат взвешивания, а не число из CAD/PDF.")
    if stage not in ("prototype", "O1_or_later"):
        raise ValueError("MASS_CONTEXT: для указанной массы подтвердите стадию КД.")
    if source == "calculated":
        if stage == "O1_or_later" and basis is None:
            raise ValueError("MASS_SOURCE: с О₁ требуется взвешивание без подтверждённого исключения.")
        if basis is not None and (
            type(data.get("state_customer")) is not bool
            or data["state_customer"] and not has_ref(data.get("customer_approval_ref"))
        ):
            raise ValueError("MASS_EXCEPTION: подтвердите статус госзаказа и при необходимости согласование.")
        if not has_ref(data.get("volume_ref")) or not has_ref(data.get("density_ref")):
            raise ValueError("MASS_SOURCE: нужны источники объёма и плотности.")
        with localcontext(prec=60):
            kg = (positive(data, "volume_mm3") * positive(data, "density_kg_m3")).scaleb(-9)
    else:
        if stage == "prototype":
            raise ValueError("MASS_SOURCE: для данного опытного чертежа ожидается расчётная масса.")
        if not has_ref(data.get("weighing_ref")):
            raise ValueError("MASS_SOURCE: нужен источник взвешивания того же изделия и версии.")
        shift = {"кг": 0, "г": -3, "т": 3}
        unit = data.get("weighed_unit")
        if not isinstance(unit,str) or unit not in shift:
            raise ValueError("MASS_VALUE: у результата взвешивания нужна известная единица.")
        kg = positive(data, "weighed_value").scaleb(shift[unit])
    # Единица и округление определяются проектом, не п. 5.17.
    display_unit, places = data.get("display_unit"), data.get("decimal_places")
    shift = {"кг": 0, "г": 3, "т": -3}
    if not isinstance(display_unit,str) or display_unit not in shift or type(places) is not int or not 0 <= places <= 6:
        raise ValueError("MASS_DISPLAY: укажите кг, г или т и точность записи (0–6 знаков).")
    try:
        with localcontext(prec=60):
            value = kg.scaleb(shift[display_unit]).quantize(Decimal(1).scaleb(-places),
                                                             rounding=ROUND_HALF_UP)
    except DecimalException as exc:
        raise ValueError("MASS_DISPLAY: значение вне диапазона проверяемого формата.") from exc
    if value == 0:
        raise ValueError("MASS_DISPLAY: точность записи округляет положительную массу до нуля.")
    label = format(value, "f").replace(".", ",")
    if display_unit != "кг":
        label += " " + display_unit
    return {"source": source, "display": label, "mass_kg": format(kg, "f"),
            "approval_checked": False}
