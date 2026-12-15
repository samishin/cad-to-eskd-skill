"""Идеальная соосная модель у бурта; не приёмка резьбы или соединения."""
from math import isfinite, pi, sqrt


def check(*, revision_verified, axisymmetric_verified, flat_ring_entry,
          thread_od, shoulder_od, ring_id, ring_od, ring_thickness,
          flat_start_r, tangent_arc_r=None, groove_root_d=None):
    """Без дуги вход требует подтверждённого отсутствия выступа перед торцом."""
    result={"manufacturing_release_allowed":False,"state":"insufficient_evidence"}
    if (revision_verified is not True or axisymmetric_verified is not True
            or flat_ring_entry is not True):
        return result
    common=(thread_od,shoulder_od,ring_id,ring_od,ring_thickness,flat_start_r)
    arc=(tangent_arc_r,groove_root_d)
    if not all(type(v) in (float,int) and isfinite(v) and v>0
               for v in common+tuple(v for v in arc if v is not None)):
        raise ValueError("SEATING_GEOMETRY")
    if not (ring_id<ring_od and thread_od<shoulder_od and flat_start_r<shoulder_od/2):
        raise ValueError("SEATING_GEOMETRY")
    if (tangent_arc_r is None)!=(groove_root_d is None):
        raise ValueError("SEATING_INCOMPLETE_ARC")
    if tangent_arc_r is not None and abs(flat_start_r-groove_root_d/2-tangent_arc_r)>1e-10:
        raise ValueError("SEATING_NOT_TANGENT")
    radial_clearance=(ring_id-thread_od)/2
    result.update(radial_clearance_mm=radial_clearance)
    if radial_clearance<=0:
        return dict(result,state="no_positive_radial_passage")
    inner,outer=ring_id/2,min(ring_od,shoulder_od)/2
    if tangent_arc_r is not None and inner<flat_start_r and inner<outer:
        delta=flat_start_r-inner
        if delta>tangent_arc_r:
            raise ValueError("SEATING_OUTSIDE_ARC")
        gap=delta*delta/(tangent_arc_r+sqrt(tangent_arc_r**2-delta**2))
        return dict(result,state="arc_collision_at_shoulder",minimum_axial_gap_mm=gap)
    contact_inner=max(inner,flat_start_r)
    area=pi*(outer**2-contact_inner**2) if outer>contact_inner else 0
    return dict(result,state="ideal_flat_contact" if area else "no_flat_overlap",
                geometric_contact_area_mm2=area,minimum_axial_gap_mm=None if not area else 0)
