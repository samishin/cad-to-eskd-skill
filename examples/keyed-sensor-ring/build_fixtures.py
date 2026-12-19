from math import cos, sin, radians, isclose
from pathlib import Path
import FreeCAD, Part
V = FreeCAD.Vector
P = Path(__file__).resolve().parent
section = Part.Face(Part.makePolygon([
    V(-45,0,-1), V(45,0,-1), V(45,0,13), V(-45,0,13), V(-45,0,-1)
]))
volume = None
for phase, expected in ((15,558.0), (5,557.6913124143252), (0,509.0)):
    body = Part.makeCylinder(42,12)
    body = body.cut(Part.makeCylinder(18,14,V(0,0,-1)))
    body = body.cut(Part.makeCylinder(21,4,V(0,0,9)))
    body = body.cut(Part.makeBox(5,7,14,V(-2.5,17,-1)))
    for i in range(7):
        a = radians(phase + 360*i/7)
        x,y = 32*cos(a),32*sin(a)
        body = body.cut(Part.makeCylinder(2,14,V(x,y,-1)))
        body = body.cut(Part.makeCone(2,3,1,V(x,y,11)))
    body = body.removeSplitter()
    assert body.isValid() and len(body.Solids) == 1
    dest = P / f"training-keyed-ring-phase-{phase:02}.step"
    body.exportStep(str(dest))
    restored = Part.read(str(dest))
    assert restored.isValid() and len(restored.Solids) == 1
    cut = restored.common(section)
    assert cut.isValid() and isclose(cut.Area,expected,rel_tol=0,abs_tol=1e-4)
    if volume is None:
        volume = restored.Volume
    assert isclose(restored.Volume,volume,rel_tol=0,abs_tol=1e-4)
    print(phase, len(cut.Faces), cut.Area, restored.Volume)

