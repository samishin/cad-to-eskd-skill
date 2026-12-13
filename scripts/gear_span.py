"""Расчёт W в ограниченной номинальной паре одинаковых внешних венцов."""

from math import atan, cos, isfinite, pi, sin, sqrt, tan


def geometry(module_normal, teeth, alpha_normal, beta):
    if (type(teeth) is not int or teeth < 3 or
            not all(isfinite(x) for x in (module_normal,alpha_normal,beta)) or
            not (module_normal > 0 and 0 < alpha_normal < pi/2 and abs(beta) < pi/2)):
        raise ValueError("GEAR_GEOMETRY: параметры вне области расчёта.")
    module_transverse = module_normal/cos(beta)
    alpha_transverse = atan(tan(alpha_normal)/cos(beta))
    diameter = module_transverse*teeth
    return dict(module_transverse=module_transverse, alpha_transverse=alpha_transverse,
                diameter=diameter, base_diameter=diameter*cos(alpha_transverse),
                tip_diameter=diameter+2*module_normal, root_diameter=diameter-2.5*module_normal,
                lead=None if beta==0 else pi*diameter/abs(tan(beta)))


def span(module_normal, teeth, alpha_normal, beta, span_teeth, width_mm):
    """x=0, стандартная высота, равные колёса, a_w=d; без фасок и модификаций."""
    g = geometry(module_normal,teeth,alpha_normal,beta)
    if type(span_teeth) is not int or not 1 < span_teeth < teeth or not (
            isfinite(width_mm) and width_mm > 0):
        raise ValueError("GEAR_SPAN: число охваченных зубьев или ширина не подтверждены.")
    at = g["alpha_transverse"]
    base_helix = atan(tan(abs(beta))*cos(at))
    w = module_normal*cos(alpha_normal)*(pi*(span_teeth-.5)+teeth*(tan(at)-at))
    axial = w*sin(base_helix)
    rho = w/(2*cos(base_helix))
    tip = sqrt(g["tip_diameter"]**2-g["base_diameter"]**2)/2
    active_start = g["diameter"]*sin(at)-tip
    margin = width_mm-axial
    active = max(active_start,0) < rho < tip
    return dict(g, nominal_w=w, axial_span=axial, width_margin=margin,
                active_contact=active, feasible=margin>0 and active,
                contact_radius=rho, active_radius_span=(max(active_start,0),tip))
