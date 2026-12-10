"""Проверенный поднабор ГОСТ для двух полей допуска учебного корпуса."""
from decimal import Decimal

# Ряд и дополнительная колонка ГОСТ 6636-69 проверены именно для этих номиналов.
# ГОСТ 25347-2013, таблица 6, свыше 50 до 80 включительно, H7: +30/0 мкм.
ROWS = {Decimal("68"): (False, 0, 30), Decimal("80"): (True, 0, 30)}

def seat_fit(diameter, fit):
    d=Decimal(str(diameter))
    if fit != "H7" or d not in ROWS:
        raise ValueError(f"Для ⌀{d} {fit} нет проверенной записи по рядам и предельным отклонениям.")
    from_series,lower_um,upper_um=ROWS[d]
    field=f"⌀{int(d)} {fit}"
    label=field if from_series else f"{field} (+{upper_um/1000:.3f})".replace(".",",")
    return {"label":label,"lower_um":lower_um,"upper_um":upper_um,
            "numeric_required_6_4_a":not from_series}
