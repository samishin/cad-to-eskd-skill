"""Два прямых круглых отверстия, один допустимый сдвиг вдоль Y, размеры в мкм."""
from fractions import Fraction


def frame_roles(*, association_verified, cells):
    """Адаптер для уже проверенных ячеек; не OCR и не разбор произвольной рамки."""
    if association_verified is not True:
        raise ValueError("FRAME_ASSOCIATION_UNVERIFIED")
    possibilities = {
        ("позиция", "⌀0,10 Ⓜ", "А", "Б", "В Ⓜ"): (True, True),
        ("позиция", "⌀0,10", "А", "Б", "В Ⓜ"): (False, True),
        ("позиция", "⌀0,10 Ⓜ", "А", "Б", "В"): (True, False),
        ("позиция", "⌀0,10", "А", "Б", "В"): (False, False),
    }
    try:
        return possibilities[tuple(cells)]
    except KeyError:
        raise ValueError("FRAME_UNSUPPORTED") from None


def shared_setup(*, feature_m, datum_m, slot_limits_um, slot_actual_um,
                 hole_limits_um, diameter_tol_um, actual_diameters_um, offsets_y_um):
    """Проверка идеализированной группы: А и Б фиксируют всё, кроме Y.

    Паз симметричен относительно номинала, не имеет отдельного геометрического
    допуска. Нулевая ошибка X, отсутствуют наклон, деформация и неопределённость.
    """
    smin, smax = slot_limits_um
    hmin, hmax = hole_limits_um
    d1, d2 = actual_diameters_um
    y1, y2 = offsets_y_um
    if not (type(feature_m) is type(datum_m) is bool
            and all(type(n) is int for n in
                    (smin,smax,hmin,hmax,slot_actual_um,diameter_tol_um,d1,d2,y1,y2))
            and 0 < smin <= smax and 0 < hmin <= hmax
            and 0 <= diameter_tol_um < hmin and min(slot_actual_um,d1,d2)>0):
        raise ValueError("UNSUPPORTED_IDEAL_MODEL_INPUT")
    result = {"state":"size_out_of_limits", "virtual_pin_diameter_um":None,
              "datum_window_um":None, "individual_windows_um":None,
              "shared_window_um":None, "separation_um":None,
              "manufacturing_release_allowed":False}
    if not (smin<=slot_actual_um<=smax and hmin<=d1<=hmax and hmin<=d2<=hmax):
        return result

    def intersect(*windows):
        return max(a for a,_ in windows),min(b for _,b in windows)

    def valid(window):
        return window if window[0]<=window[1] else None

    half_shift = Fraction(slot_actual_um-smin,2) if datum_m else Fraction(0)
    datum = (-half_shift, half_shift)
    virtual_pin = hmin-diameter_tol_um if feature_m else None
    radii = [Fraction(d-virtual_pin if feature_m else diameter_tol_um,2) for d in (d1,d2)]
    holes = tuple((y-r,y+r) for y,r in zip((y1,y2),radii))
    lo,hi = intersect(datum,*holes)
    return dict(result, state="no_shared_setup" if lo>hi else
                "ideal_single_setup" if lo==hi else "ideal_setup_range",
                virtual_pin_diameter_um=virtual_pin, datum_window_um=datum,
                individual_windows_um=tuple(valid(intersect(datum,h)) for h in holes),
                shared_window_um=valid((lo,hi)), separation_um=max(Fraction(0),lo-hi))
