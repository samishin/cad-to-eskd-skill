"""Ограниченная проверка фазы повторяющегося венца, не расчёт зацепления."""

import math


def handedness(samples, tooth_count, pitch_diameter_mm, max_beta_deg, phase_uncertainty_deg=.02):
    """Фазы в градусах в документированной правой системе XYZ, с возрастанием Z.

    Фаза каждого сечения определена по одному признаку на зуб и известна по
    модулю шага. Граница beta должна приходить независимо от самих отсчётов.
    """
    if (type(tooth_count) is not int or tooth_count < 2 or not (pitch_diameter_mm > 0)
            or not 0 < max_beta_deg < 90 or not 0 <= phase_uncertainty_deg or len(samples) < 3):
        raise ValueError("GEAR_INPUT: нужны границы и не менее трёх внутренних сечений.")
    all_values = [value for sample in samples for value in sample]
    if not all(map(math.isfinite, all_values)) or not all(
        map(math.isfinite, (pitch_diameter_mm,max_beta_deg,phase_uncertainty_deg))
    ):
        raise ValueError("GEAR_INPUT: нечисловое положение или неопределённость.")
    period = 360/tooth_count
    max_rate = math.degrees(2*math.tan(math.radians(max_beta_deg))/pitch_diameter_mm)
    rate_bounds = []
    shifts = []
    u = 2*phase_uncertainty_deg
    for (a, p), (b, q) in zip(samples,samples[1:]):
        span = b-a
        if span <= 0 or span*max_rate+u >= period/2:
            raise ValueError("GEAR_ALIAS: межсечённый шаг допускает подмену периода.")
        shift = (q-p+period/2)%period-period/2
        shifts.append(shift)
        rate_bounds.append(((shift-u)/span,(shift+u)/span))
    low = max(-max_rate,*(v[0] for v in rate_bounds))
    high = min(max_rate,*(v[1] for v in rate_bounds))
    if low > high:
        raise ValueError("GEAR_PHASE: измерения не подтверждают одну линию зуба.")
    if low <= 0 <= high:
        raise ValueError("GEAR_SIGN: направление не подтверждено; не считать зуб прямым.")
    def beta(rate):
        return math.degrees(math.atan(math.radians(rate)*pitch_diameter_mm/2))
    return dict(hand="правое" if low>0 else "левое", shifts_deg=shifts,
                beta_interval_deg=(beta(low),beta(high)))
