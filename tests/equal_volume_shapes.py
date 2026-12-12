"""Две пластины одного объёма с отверстиями в разных местах."""
import math
from pathlib import Path
import sys
sys.path.insert(0,str(Path(sys.argv[1])))
import FreeCAD as App
import Part
V=App.Vector
def plate(holes,r=5):
    return Part.makeBox(120,80,12).cut([Part.makeCylinder(r,12,V(x,40,0)) for x in holes]).Solids[0]
x,y=plate([35,85]),plate([45,75])
assert abs(x.Volume-y.Volume)<1e-7
assert (x.CenterOfMass-y.CenterOfMass).Length<1e-7
assert str(x.BoundBox)==str(y.BoundBox)
different=x.cut(y).Volume+y.cut(x).Volume
assert abs(different-1200*math.pi)<1e-6,different
print(f"PASS: одинаковые объём, габарит и центр масс не доказывают совпадение. Объём несовпадающей геометрии: {different:.3f} мм³.")

# Число отверстий и сумма квадратов отступов от средней оси одинаковы.
# Поэтому совпадают в том числе площадь и полный тензор инерции, не только моменты по осям.
a,b=plate([30,50,70,90],1.5),plate([34,42,78,86],1.5)
assert a.isValid() and b.isValid()
assert abs(a.Volume-b.Volume)<1e-7 and abs(a.Area-b.Area)<1e-7
assert (a.CenterOfMass-b.CenterOfMass).Length<1e-7
assert str(a.BoundBox)==str(b.BoundBox)
assert max(abs(i-j) for i,j in zip(a.MatrixOfInertia.A,b.MatrixOfInertia.A))<1e-5
mismatch=a.cut(b).Volume+b.cut(a).Volume
assert abs(mismatch-216*math.pi)<1e-6
print(f"PASS: совпали интегральные свойства; несовпадающий объём {mismatch:.6f} мм³.")
