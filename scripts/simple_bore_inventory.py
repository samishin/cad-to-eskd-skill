"""Ограниченный учёт простых сквозных цилиндров вдоль Z между заданными плоскостями."""
from collections import defaultdict
from math import cos, isclose, pi, sin


def confirmed_through_z(body, z0, z1):
    """Без угадывания резьбы, сложных прерываний, наклонных или ступенчатых отверстий."""
    import FreeCAD
    import Part

    if z1 <= z0 or not body.isValid() or len(body.Solids) != 1:
        raise ValueError("BORE_INVENTORY_SCOPE")
    v=FreeCAD.Vector
    groups=defaultdict(list)
    for face in body.Faces:
        a=face.Surface
        if not isinstance(a,Part.Cylinder) or abs(abs(a.Axis.z)-1)>1e-10:
            continue
        limits=face.BoundBox
        if not (isclose(limits.ZMin,z0,abs_tol=1e-5) and isclose(limits.ZMax,z1,abs_tol=1e-5)):
            continue
        key=tuple(round(k,6) for k in (a.Center.x,a.Center.y,a.Radius))
        groups[key].append(face.Area)

    result=[]
    length=z1-z0
    for (x,y,r),areas in sorted(groups.items()):
        # Сложение площадей не даёт доказательства при раздвоенных
        # поверхностях с разными осевыми границами; их здесь не соединяем.
        if r<=0 or not isclose(sum(areas),2*pi*r*length,rel_tol=1e-6,abs_tol=1e-6):
            continue
        # Цилиндрическая стенка сама может окружать материал (бобышка).
        # Контрольный более узкий цилиндр должен проходить сквозь деталь.
        core=Part.makeCylinder(r*.9,length,v(x,y,z0))
        if body.common(core).Volume>1e-6:
            continue
        mid=z0+length/2
        test_r=r+min(.015,r*.02)
        if not all(body.isInside(v(x+test_r*cos(k*pi/4),y+test_r*sin(k*pi/4),mid),1e-6,True)
                   for k in range(8)):
            continue
        result.append({"center_xy_mm":[x,y],"diameter_mm":2*r,
                       "ends_z_mm":[z0,z1],"wall_faces":len(areas)})
    return result
