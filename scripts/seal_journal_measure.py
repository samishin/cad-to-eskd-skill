"""Учебный синтетический макрослед: Ra, зона и угловой подъём независимы."""

from math import atan, atan2, cos, degrees, pi, sin, tau

PERIOD_MM = .132
AMPLITUDE_UM = .4
ANGLE_LIMIT = .05
ZONE_UM = [11100, 12900]
REF = {"designation": "СПУРВ.0039", "revision": "01", "surface": "neck_x1_x30",
       "datum": "left_end", "state": "finished"}


def evaluate(r):
    out = {"status": "not_established", "release_allowed": False}
    if any(r.get(k) != v for k,v in REF.items()):
        return dict(out, reason="target_or_revision")
    if (r.get("model") != "synthetic_harmonic_constant_pitch"
            or r.get("common_axial_reference") is not True):
        return dict(out, reason="map_reference")
    extent = r.get("extent_um")
    if (not isinstance(extent,list) or len(extent)!=2 or not all(type(v) is int for v in extent)
            or not 1_000 <= extent[0] <= ZONE_UM[0] < ZONE_UM[1] <= extent[1] <= 30_000):
        return dict(out, reason="zone_coverage")
    phases = r.get("ideal_start_count")
    if type(phases) is not int or phases not in (-1,0,1) or r.get("angular_traces") != list(range(0,360,5)):
        return dict(out, reason="synthetic_model_or_angular_grid")
    # Генератор карты и оцениватель разделены: ход оцениваем по фазам трасс.
    # Периодическое окно из 12 периодов внутри заданной зоны — не реальная профильная фильтрация.
    n=4096
    base=[tau*12*j/n for j in range(n)]
    cb,sb=[cos(x) for x in base],[sin(x) for x in base]
    amplitude, angles, sums = AMPLITUDE_UM, [], []
    for deg in r["angular_traces"]:
        q=deg*pi/180
        signal=[amplitude*cos(x-phases*q) for x in base]
        mean=sum(signal)/n
        sums.append(sum(abs(y-mean) for y in signal)/n)
        angles.append(atan2(sum(y*c for y,c in zip(signal,sb)),
                            sum(y*c for y,c in zip(signal,cb))))
    steps=[(b-a+pi)%tau-pi for a,b in zip(angles,angles[1:]+angles[:1])]
    lift=PERIOD_MM*sum(steps)/tau
    angle=degrees(atan(lift/(pi*40)))
    return dict(out,status="outside" if abs(angle)>ANGLE_LIMIT else "within",
                lead_mm=round(lift,9), angle_deg=round(angle,9),
                ra_range_um=[round(min(sums),9),round(max(sums),9)])
