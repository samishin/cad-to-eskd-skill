"""Повторно измеряет STEP направляющей с отверстиями с противоположных сторон."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys


def profile(d):
    b, t, n, h, s = (d[k] for k in ("base", "crown", "neck", "height", "shelf"))
    return [(-b/2, 0), (b/2, 0), (b/2, s), (n/2, s), (t/2, h),
            (-t/2, h), (-n/2, s), (-b/2, s)]


def build(Part, v, r):
    d = r["size"]
    p = profile(d)
    body = Part.Face(Part.makePolygon([v(x, 0, z) for x, z in p + p[:1]])).extrude(v(0, d["length"], 0))
    for hole in r["holes"]:
        y, rad, depth = hole["station"], hole["diameter"]/2, hole["depth"]
        if hole["kind"] == "top_step":
            body = body.cut(Part.makeCylinder(rad, d["height"]+2, v(0, y, -1)))
            body = body.cut(Part.makeCylinder(hole["step_diameter"]/2, depth+1, v(0, y, d["height"]-depth)))
        elif hole["kind"] == "bottom_blind":
            body = body.cut(Part.makeCylinder(rad, depth+1, v(0, y, -1)))
        else:
            raise ValueError("GUIDE_ROLE: неизвестный тип отверстия.")
    return body.removeSplitter()


def read(path, r, lib, create=False):
    sys.path.insert(0, str(lib))
    import FreeCAD, Part
    v = FreeCAD.Vector
    ideal = build(Part, v, r)
    if create:
        if path.exists():
            raise ValueError("STEP уже существует.")
        ideal.exportStep(str(path))
    body = Part.read(str(path))
    if not body.isValid() or len(body.Solids) != 1:
        raise ValueError("GUIDE_SOLID: нужно одно валидное тело.")
    if body.cut(ideal).Volume + ideal.cut(body).Volume > 1e-6:
        raise ValueError("GUIDE_SHAPE: геометрия STEP не соответствует требованиям.")
    q = lambda n: round(n, 7)
    d = r["size"]
    expected = []
    for h in r["holes"]:
        y, diameter, depth = h["station"], h["diameter"], h["depth"]
        floor = d["height"]-depth
        if h["kind"] == "top_step":
            expected.extend([(y, diameter, 0, floor), (y, h["step_diameter"], floor, d["height"])])
        else:
            expected.append((y, diameter, 0, depth))
    found = []
    for f in body.Faces:
        a = f.Surface
        if isinstance(a, Part.Cylinder):
            if q(a.Center.x) or q(abs(a.Axis.z)) != 1:
                raise ValueError("GUIDE_AXIS: ось цилиндра вне плоскости симметрии или наклонена.")
            found.append((q(a.Center.y), q(a.Radius*2), q(f.BoundBox.ZMin), q(f.BoundBox.ZMax)))
        elif not isinstance(a, Part.Plane):
            raise ValueError("GUIDE_SURFACE: неподдерживаемая форма поверхности.")
    if sorted(expected) != sorted(found):
        raise ValueError("GUIDE_HOLES: устья, диаметры или окончания не совпали.")

    def section(corners, longitudinal):
        vertices = [v(*p) for p in corners + corners[:1]]
        cut = body.common(Part.Face(Part.makePolygon(vertices)))
        polygons = []
        for f in cut.Faces:
            if len(f.Wires) != 1:
                raise ValueError("GUIDE_SECTION: непредусмотренный внутренний контур.")
            points = [(q(k.Point.y if longitudinal else k.Point.x), q(k.Point.z))
                      for k in f.OuterWire.OrderedVertexes]
            polygons.append(min(tuple(p[i:] + p[:i]) for p in (points, points[::-1]) for i in range(len(p))))
        return sorted(polygons)

    l, h = d["length"]+1, d["height"]+1
    w = d["base"]/2+1
    a = section([(0,-1,-1),(0,l,-1),(0,l,h),(0,-1,h)], True)
    b = section([(-w,28,-1),(w,28,-1),(w,28,h),(-w,28,h)], False)
    if len(a) != 3 or len(b) != 1 or len(b[0]) != 8:
        raise ValueError("GUIDE_SECTION: не подтверждены области материала в А–А и Б–Б.")
    return dict(a=a, b=b, cylinders=sorted(found), step_sha256=sha256(path.read_bytes()).hexdigest())


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("step", type=Path)
    cli.add_argument("requirements", type=Path)
    cli.add_argument("--freecad-lib", type=Path, required=True)
    cli.add_argument("--create-training", action="store_true")
    args = cli.parse_args()
    print(json.dumps(read(args.step, json.loads(args.requirements.read_text()),
                          args.freecad_lib, args.create_training), ensure_ascii=False))
