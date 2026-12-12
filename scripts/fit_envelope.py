"""Две оценки гладкого трёхлепесткового учебного вала, в мкм."""
from fractions import Fraction as F

from fit_band_values import limits


def evaluate(radius_um, amplitude_um, length_um, *, envelope_required):
    """Точная модель h(t)=R+a*cos(3t), постоянной по осевой длине."""
    if type(envelope_required) is not bool:
        raise ValueError("Требование прилегания должно быть задано явно.")
    R,a,L=map(F,(radius_um,amplitude_um,length_um))
    if a<0 or R<=8*a or L<=0 or L*L<2*(R+a)**2:
        raise ValueError("Форма/длина вне доказанной области учебной модели.")
    local=2*R
    circumscribed=2*(R+a)
    data=limits(30,"H7","g6")
    hole_min=30000+data["hole_um"][0]
    shaft_min,shaft_max=(30000+v for v in data["shaft_um"])
    local_ok=shaft_min<=local<=shaft_max
    excess=circumscribed-shaft_max
    gap=hole_min-circumscribed
    return {
        "local_diameter_um":local,
        "envelope_diameter_um":circumscribed,
        "local_status":"pass" if local_ok else "fail",
        "envelope_status":("pass" if local_ok and excess<=0 else "fail") if envelope_required else "not_required",
        "envelope_excess_um":max(excess,F(0)) if envelope_required else None,
        "table_clearance_um":data["signed_clearance_um"],
        "ideal_channel_clearance_um":gap,
        "ideal_channel_status":"blocked" if gap<0 else "contact" if gap==0 else "clearance",
        "actual_assembly_status":"not_established",
    }
