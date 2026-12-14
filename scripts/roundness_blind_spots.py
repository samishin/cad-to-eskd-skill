"""Ограниченный учебный эталон круглости по опорной функции выпуклого сечения."""
from math import cos, pi, sin

from stock_two_faces import ref

R_UM = 20000
SUPPORTED = (3, 5, 7)


def synthetic(n, a_um):
    """Точный результат минимальной зоны для одной нечётной гармоники."""
    if (type(n) is not int or n not in SUPPORTED or type(a_um) is not int
            or a_um < 0 or a_um*(n*n-1) >= R_UM):
        raise ValueError("ROUND_MODEL: ожидается выпуклый эталон одной нечётной гармоники.")
    return {"minimum_zone_um":2*a_um, "two_flat_contact_width_um":2*R_UM,
            "v_block_ranges_um": {v:round(2*a_um*abs(1+cos(n*(90+v/2)*pi/180)/sin(v*pi/360)),9)
                                  for v in (60,90,120)}}


def evaluate(contract, report):
    """Синтетический сертификат модели, не проверка неизвестного реального профиля."""
    out={"status":"not_established","release_allowed":False}
    keys=("designation","revision","surface_ref","section_ref")
    if not all(ref(contract.get(k)) and report.get(k)==contract[k] for k in keys):
        return dict(out,reason="section_binding")
    tol=contract.get("max_zone_um")
    if (type(tol) is not int or tol<=0 or contract.get("characteristic")!="roundness"
            or contract.get("datum") is not None):
        return dict(out,reason="requirement_not_roundness")
    if report.get("method")!="synthetic_full_support_profile" or report.get("association")!="minimum_zone":
        return dict(out,reason="method_or_association")
    if (report.get("coverage_deg")!=360 or report.get("filter")!="synthetic_unfiltered_exact_model"
            or report.get("radial_contact")!="synthetic_exact"
            or report.get("linear_unit")!="um" or report.get("profile_frame")!="common_plane"):
        return dict(out,reason="coverage_or_settings")
    try:
        shape=synthetic(report.get("harmonic"),report.get("amplitude_um"))
    except ValueError:
        return dict(out,reason="synthetic_model")
    bound=report.get("zone_error_bound_um")
    if type(bound) is not int or bound<0:
        return dict(out,reason="zone_error_bound")
    z=shape["minimum_zone_um"]
    lo,hi=max(0,z-bound),z+bound
    return dict(out, **shape, zone_bounds_um=[lo,hi],
                status="outside" if lo>tol else "within" if hi<=tol else "inconclusive")
