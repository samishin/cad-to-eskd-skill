"""Размер, разъём и съём в фиксированной установке: учебная проба §5.7."""

from stock_two_faces import integers, ref

# Вход и выход — целые нанометры. Только подтверждённые строки класса 8.
CLASS_8_ROWS = ((6_000_000, 10_000_000, 800_000),
                (10_000_000, 16_000_000, 900_000),
                (63_000_000, 100_000_000, 1_400_000))


def limits(record):
    """Опора для выбора строки: только тончайшая стенка данного разъёма."""
    if (record.get("standard") != "ГОСТ Р 53464-2009"
            or type(record.get("casting_class")) is not int
            or record.get("casting_class") != 8
            or record.get("coverage") != "complete_for_split"
            or not ref(record.get("split_ref"))):
        return None
    walls = record.get("walls")
    if not isinstance(walls, list) or not walls:
        return None
    chosen, seen = [], set()
    for w in walls:
        if not isinstance(w, dict):
            return None
        name, t, meets = (w.get(k) for k in ("id", "thickness_nm", "meets_split"))
        if (not ref(name) or name in seen or type(t) is not int or t <= 0
                or type(meets) is not bool or w.get("split_ref") != record["split_ref"]
                or not ref(w.get("evidence_ref"))):
            return None
        seen.add(name)
        if meets:
            chosen.append((t, name))
    if not chosen:
        return None
    t = min(w[0] for w in chosen)
    for lower, upper, tolerance in CLASS_8_ROWS:
        if lower < t <= upper:
            return dict(walls=sorted(name for v, name in chosen if v == t),
                        thickness_nm=t, diametral_limit_nm=tolerance)
    return None


def _absolute(lo, hi):
    return min(abs(lo), abs(hi)) if lo * hi > 0 else 0, max(abs(lo), abs(hi))


def evaluate(contract, sample):
    """Два полуцилиндра R40, общий участок, параллельные оси; не контроль отливки."""
    result = {"diameter": "not_established", "split": "not_established",
              "stock": "not_established", "release_allowed": False}
    if (sample.get("model") != "synthetic_two_equal_half_cylinders"
            or not all(ref(contract.get(k)) and sample.get(k) == contract[k]
                       for k in ("designation", "revision", "split_ref", "zone_ref"))
            or not ref(sample.get("frame_ref"))
            or not ref(sample.get("blank_id"))
            or sample.get("unit") != "nm"):
        return result
    c = sample.get("centers_nm")
    if (not isinstance(c, (tuple, list)) or len(c) != 2 or
            not all(integers(x, 2) and -5_000_000 <= x[0] <= x[1] <= 5_000_000 for x in c)):
        return result
    a, b = c
    s0, s1 = _absolute(a[0] - b[1], a[1] - b[0])
    result["observed_diameter_extremes_nm"] = [[80_000_000 - s1, 80_000_000 - s0],
                                               [80_000_000 + s0, 80_000_000 + s1]]
    # Именно явно заданное учебное поле, не правило симметрии для всех отливок.
    if contract.get("raw_diameter_limits_nm") == [79_300_000, 80_700_000]:
        result["diameter"] = ("within" if s1 <= 700_000 else
                              "outside" if s0 > 700_000 else "inconclusive")
    selected = limits(contract)
    if selected:
        limit = selected["diametral_limit_nm"]
        result.update(split_basis=selected, diametral_shift_nm=[2*s0, 2*s1],
                      split=("within" if 2*s1 <= limit else
                             "outside" if 2*s0 > limit else "inconclusive"))
    if (ref(contract.get("machining_datum_ref"))
            and sample.get("frame_ref") == contract["machining_datum_ref"]
            and sample.get("frame_kind") == "fixed_not_fitted_to_blank"
            and contract.get("finished_radius_nm") == 39_200_000):
        ca, cb = _absolute(*a), _absolute(*b)
        gap = [800_000 - max(ca[1], cb[1]), 800_000 - max(ca[0], cb[0])]
        result.update(radial_margin_nm=gap,
                      stock=("contains_nominal" if gap[0] >= 0 else
                             "breakthrough" if gap[1] < 0 else "inconclusive"))
    return result
