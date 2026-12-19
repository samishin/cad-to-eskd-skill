"""Measure the authored indexed sensor ring using reimported B-Rep, not CAD labels."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import sys


NOMINAL = dict(outer_diameter_mm=84, thickness_mm=12, center_diameter_mm=36,
               recess_diameter_mm=42, recess_depth_mm=3, slot_width_mm=5,
               slot_endpoint_y_mm=24, hole_count=7, hole_diameter_mm=4,
               pitch_circle_mm=64, mouth_diameter_mm=6, mouth_angle_deg=90,
               mouth_side="+Z", first_hole_deg=15, direction="+X to +Y",
               cut_plane_y_mm=0)


def cut(s, y):
    p = lambda x, z: FreeCAD.Vector(x, y, z)
    return s.common(Part.Face(Part.makePolygon([p(-45,-1),p(45,-1),p(45,13),p(-45,13),p(-45,-1)])))


def measure(s):
    if not s.isValid() or len(s.Solids) != 1:
        raise ValueError("RING_BODY")
    close = lambda a, b: abs(a-b) < 1e-5
    g = s.optimalBoundingBox()
    if not all(close(a,b) for a,b in zip((g.XMin,g.XMax,g.YMin,g.YMax,g.ZMin,g.ZMax),(-42,42,-42,42,0,12))):
        raise ValueError("RING_BBOX")
    bore, mouth, coax = {}, {}, {}
    for face in s.Faces:
        a = face.Surface
        b = face.optimalBoundingBox()
        if isinstance(a, Part.Cylinder):
            pos = tuple(round(q,6) for q in (a.Center.x,a.Center.y))
            if not close(abs(a.Axis.z),1):
                raise ValueError("RING_CYLINDER_AXIS")
            if pos == (0,0):
                k=round(a.Radius,6)
                if k in coax:
                    raise ValueError("RING_CENTER_DUPLICATE")
                coax[k] = (round(b.ZMin,6),round(b.ZMax,6))
            else:
                if pos in bore or not (close(a.Radius,2) and close(b.ZMin,0) and close(b.ZMax,11)):
                    raise ValueError("RING_CORE")
                bore[pos] = math.degrees(math.atan2(pos[1],pos[0]))%360
        if isinstance(a, Part.Cone):
            if not (close(abs(a.Axis.z),1) and close(abs(a.SemiAngle),math.pi/4) and close(b.ZMin,11) and close(b.ZMax,12)):
                raise ValueError("RING_MOUTH_SIDE")
            ends=sorted((round(e.valueAt(e.FirstParameter).z,6),round(e.Curve.Radius,6)) for e in face.Edges if isinstance(e.Curve,Part.Circle))
            if ends!=[(11,2),(12,3)]:
                raise ValueError("RING_MOUTH_RADII")
            pos = tuple(round(q,6) for q in (a.Center.x,a.Center.y))
            if pos in mouth:
                raise ValueError("RING_MOUTH_DUPLICATE")
            mouth[pos] = ends
    if coax!={18:(0,9),21:(9,12),42:(0,12)}:
        raise ValueError("RING_CENTER_DEPTH")
    if len(bore)!=7 or set(bore)!=set(mouth) or not all(close(math.hypot(*p),32) for p in bore):
        raise ValueError("RING_PATTERN")
    if not all(close(a,15+i*360/7) for i,a in enumerate(sorted(bore.values()))):
        raise ValueError("RING_INDEX")
    # Require each planar slot wall in its own coordinate interval.
    walls=set()
    for f in s.Faces:
        if not isinstance(f.Surface,Part.Plane): continue
        b=f.optimalBoundingBox()
        if not (close(b.ZMin,0) and close(b.ZMax,12)):continue
        if close(b.YMin,24) and close(b.YMax,24) and close(b.XMin,-2.5) and close(b.XMax,2.5):
            walls.add("back")
        for x in (-2.5,2.5):
            if close(b.XMin,x) and close(b.XMax,x) and close(b.YMax,24) and close(b.YMin,math.sqrt(18**2-2.5**2)):
                walls.add(x)
    if walls!={-2.5,2.5,"back"}:
        raise ValueError("RING_SLOT")
    outputs=[]
    for y,area,n in ((0,558,2),(8.2822094433,534.12075678,3)):
        d=cut(s,y)
        if not d.isValid() or not (close(d.Area,area) and len(d.Faces)==n):
            raise ValueError("RING_SECTION")
        outputs.append(d)
    def wires(shape):
        return [[[[round(q.x,7),round(q.z,7)] for q in e.discretize(Deflection=.015)]
                 for e in w.Edges] for f in shape.Faces for w in f.Wires]
    return dict(holes=sorted(bore),axial_wires=wires(outputs[0]),area=outputs[0].Area,
                substituted_wires=wires(outputs[1]),substituted_area=outputs[1].Area,
                substituted_y_mm=8.2822094433)



if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("step",type=Path)
    cli.add_argument("requirements",type=Path)
    cli.add_argument("--freecad-lib",type=Path,required=True)
    opt=cli.parse_args()
    req=json.loads(opt.requirements.read_text())
    digest=sha256(opt.step.read_bytes()).hexdigest()
    if req.get("step_sha256")!=digest or req.get("nominal")!=NOMINAL:
        raise ValueError("RING_REVISION_OR_NOMINAL")
    if req.get("manufacturing_release_allowed") is not False or any(req.get(k,"missing") is not None for k in ("material","tolerances","roughness")):
        raise ValueError("RING_RELEASE")
    sys.path.insert(0,str(opt.freecad_lib))
    import FreeCAD,Part
    print(json.dumps(measure(Part.read(str(opt.step)))))
