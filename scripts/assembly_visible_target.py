"""Опора позиционной выноски внутри обычного ортогонального вида +Z."""
from math import isfinite


def visible_target(instances, expected_ids, xy, *, position, tolerance=1e-6):
    """instances: проверенные позиционированные B-rep в единой системе, без пропусков."""
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    from OCP.IntCurvesFace import IntCurvesFace_ShapeIntersector
    from OCP.TopAbs import TopAbs_IN
    from OCP.gp import gp_Dir, gp_Lin, gp_Pnt

    base={"manufacturing_release_allowed":False}
    expected=set(expected_ids)
    if not expected or set(instances)!=expected or position not in expected:
        return dict(base,result="not_verified",reason="assembly_incomplete")
    if len(xy)!=2 or not all(isfinite(a) for a in (*xy,tolerance)) or tolerance<=0:
        raise ValueError("Нужны конечные XY и положительная численная точность.")
    box=Bnd_Box()
    for shape in instances.values():
        if shape is None or shape.IsNull():
            return dict(base,result="not_verified",reason="assembly_incomplete")
        BRepBndLib.Add_s(shape,box)
    if box.IsVoid() or box.IsOpen():
        return dict(base,result="not_verified",reason="assembly_envelope")
    _,_,low,_,_,high=box.Get()
    ray=gp_Lin(gp_Pnt(*xy,high+1),gp_Dir(0,0,-1))
    hits=[]
    for name,obj in instances.items():
        intersector=IntCurvesFace_ShapeIntersector()
        intersector.Load(obj,tolerance)
        intersector.Perform(ray,0,high-low+2)
        if not intersector.IsDone():
            return dict(base,result="not_verified",reason="intersection_failed")
        hits.extend((intersector.WParameter(i),name,intersector.State(i)==TopAbs_IN)
                    for i in range(1,intersector.NbPnt()+1))
    if not hits:
        return dict(base,result="no_visible_surface")
    first=min(a for a,_,_ in hits)
    front=[(name,interior) for a,name,interior in hits if abs(a-first)<=tolerance]
    owners={name for name,_ in front}
    if len(owners)!=1 or not all(interior for _,interior in front):
        return dict(base,result="not_verified",reason="boundary_or_tied_surface")
    seen=next(iter(owners))
    return dict(base,result="target_matches" if seen==position else "wrong_visible_target",
                visible_instance=seen,hit_z_mm=round(high+1-first,8))
