"""Проверка полости только этого семейства учебного корпуса."""
import math
import FreeCAD as App
import Part

V = App.Vector

def check(solid):
    def near(a,b):
        return abs(a-b) < .001

    def intervals(start,end,axis):
        cut = solid.common(Part.makeLine(V(*start),V(*end)))
        if not cut.isValid() or any(len(e.Vertexes)!=2 for e in cut.Edges):
            raise ValueError("Полость: не подтверждён пересекающий её промер.")
        return sorted(tuple(sorted(getattr(v.Point,axis) for v in edge.Vertexes))
                      for edge in cut.Edges)

    x=intervals((-1,85,118),(281,85,118),"x")
    y=intervals((120,-1,118),(120,171,118),"y")
    z=intervals((120,85,-1),(120,85,126),"z")
    if len(x)!=2 or len(y)!=2 or len(z)!=1:
        raise ValueError("Полость: ожидаются две стенки и одно дно.")
    measured=(x[0][1],x[1][0],y[0][1],y[1][0],z[0][1])
    if not all(near(a,b) for a,b in zip(measured,(36,243,32,138,23))):
        raise ValueError(f"Полость: координаты стенок или дна отличаются: {measured}.")
    expected={(49,45),(49,125),(230,45),(230,125)}
    found=set()
    for face in solid.Faces:
        c=face.Surface
        b=face.BoundBox
        if not (isinstance(c,Part.Cylinder) and near(abs(c.Axis.z),1) and near(c.Radius,13)
                and near(b.ZMin,23) and near(b.ZMax,125)
                and near(face.Area,math.pi/2*13*102)):
            continue
        found.update((dx,dy) for dx,dy in expected if near(c.Center.x,dx) and near(c.Center.y,dy))
    if found!=expected:
        raise ValueError("Полость: не подтверждены четыре угла R13.")
    return {"x_mm":[36,243],"y_mm":[32,138],"floor_z_mm":23,"corner_r_mm":13,"corners":4,
            "limited_scope":"Проверены указанные промеры и четыре угла, не вся геометрия отливки."}
