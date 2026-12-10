"""Два геометрических испытания на зафиксированных внешних STEP (не ЕСКД)."""
import argparse
from collections import defaultdict
from pathlib import Path
import json
import math
import sys


def measure(cap_path, left_path, mirror_path):
    import FreeCAD as A
    import Part
    v=A.Vector

    def load(p):
        s=Part.read(str(p))
        if not s.isValid() or len(s.Solids)!=1:
            raise ValueError(f"{p.name}: требуется одно корректное тело.")
        return s

    cap,left,right=map(load,(cap_path,left_path,mirror_path))
    axes=defaultdict(list)
    for face in cap.Faces:
        c=face.Surface
        if not isinstance(c,Part.Cylinder) or abs(c.Radius-1.7)>1e-6 or abs(abs(c.Axis.z)-1)>1e-6:
            continue
        key=(round(c.Center.x,6),round(c.Center.y,6))
        box=face.BoundBox
        axes[key].append((box.ZMin,box.ZMax,face.Area))
    if len(axes)!=9 or any(abs(math.hypot(*p)-36.5)>1e-5 for p in axes):
        raise ValueError("Шаблон отверстий не совпадает с опорным случаем.")
    flange=(-3.05+6.1,7.05)
    for (x,y),faces in axes.items():
        lo,hi=faces[0][:2]
        if len(faces)!=2 or any(abs(lo-a)>1e-6 or abs(hi-b)>1e-6 for a,b,_ in faces):
            raise ValueError("Сонаправленные грани имеют различный протяжённый участок.")
        if abs(sum(area for *_,area in faces)-2*math.pi*1.7*(hi-lo))>1e-5:
            raise ValueError("Две грани не дают полной цилиндрической стенки.")
        if cap.common(Part.makeLine(v(x,y,flange[0]-.1),v(x,y,flange[1]+.1))).Edges:
            raise ValueError("Ось отверстия не свободна через весь фланец.")
        # 2.4 мм: между наибольшим радиусом устья и наружной кромкой фланца.
        if not all(cap.isInside(v(x+2.4*math.cos(alpha),y+2.4*math.sin(alpha),z),1e-7,False)
                   for z in (flange[0]+.01,sum(flange)/2,flange[1]-.01)
                   for alpha in (0, math.pi/2, math.pi, 3*math.pi/2)):
            raise ValueError("Не подтверждён локальный материал вокруг отверстия.")
    reflect=left.mirror(v(),v(0,0,1))
    if not reflect.isValid():
        raise ValueError("Отражение не дало корректное тело.")
    diffs=[a.cut(b,1e-5) for a,b in ((reflect,right),(right,reflect))]
    if not all(t.isValid() for t in diffs):
        raise ValueError("Некорректная булева разность для отражения.")
    def points(s,factor=1):
        return {(round(v.Point.x,5),round(v.Point.y,5),round(v.Point.z*factor,5)) for v in s.Vertexes}
    lp,rp=points(left),points(right)
    if points(left,-1)!=rp or lp==rp or max(abs(t.Volume) for t in diffs)>1e-3:
        raise ValueError("Зеркальное соответствие не подтверждено.")
    return {"freecad":".".join(A.Version()[:3]),
            "cap":{"faces":len(cap.Faces),"raw_bore_faces":sum(map(len,axes.values())),
                   "axes_xy_mm":sorted(axes),"dia_mm":3.4,"pitch_dia_mm":73,
                   "cylindrical_spans_mm":sorted({round(faces[0][1]-faces[0][0],5) for faces in axes.values()}),
                   "through_count":len(axes)},
            "mirror":{"faces":[len(left.Faces),len(right.Faces)],"fixed_frame_vertices":[len(lp),len(rp)],
                      "direct_vertex_matches":len(lp&rp),"z_reflected_vertex_matches":len(rp),
                      "boolean_difference_each_way_mm3":[abs(t.Volume) for t in diffs],
                      "reported_volume_delta_mm3":round(abs(left.Volume-right.Volume),8),
                      "proper_rigid_equivalence_not_checked":True}}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("cap","left","mirror"):p.add_argument(name,type=Path)
    p.add_argument("--freecad-lib",type=Path,required=True)
    arg=p.parse_args()
    sys.path.insert(0,str(arg.freecad_lib))
    print(json.dumps(measure(arg.cap,arg.left,arg.mirror),ensure_ascii=False,indent=2))
