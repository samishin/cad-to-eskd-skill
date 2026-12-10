"""Две пластины одного объёма с отверстиями в разных местах."""
import math
from pathlib import Path
import sys
sys.path.insert(0,str(Path(sys.argv[1])))
import FreeCAD as App
import Part
V=App.Vector
def plate(holes):
    return Part.makeBox(120,80,12).cut([Part.makeCylinder(5,12,V(x,40,0)) for x in holes]).Solids[0]
x,y=plate([35,85]),plate([45,75])
assert abs(x.Volume-y.Volume)<1e-7
assert (x.CenterOfMass-y.CenterOfMass).Length<1e-7
assert str(x.BoundBox)==str(y.BoundBox)
different=x.cut(y).Volume+y.cut(x).Volume
assert abs(different-1200*math.pi)<1e-6,different
print(f"PASS: одинаковые объём, габарит и центр масс не доказывают совпадение. Объём несовпадающей геометрии: {different:.3f} мм³.")
