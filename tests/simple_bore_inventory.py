"""Нативные STEP: два фрагмента на стенке не равны двум отверстиям."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[sys.argv[1] if len(sys.argv)>1 else "/usr/lib/freecad/lib",str(ROOT/"scripts")]
import FreeCAD
import Part
from simple_bore_inventory import confirmed_through_z

v=FreeCAD.Vector
base=Part.makeBox(40,30,10)
at=v(10,12,0)
axis=v(0,0,1)
a=Part.makeCylinder(3,10,at,axis,180)
b=a.copy()
b.rotate(at,axis,180)
body=base.cut(a).cut(b)
blind=base.cut(Part.makeCylinder(3,4,at)).cut(Part.makeCylinder(3,4,v(10,12,6)))
plain=base.cut(Part.makeCylinder(3,10,at))
partial=base.cut(a)
boss=Part.makeCylinder(3,10,at)
pair=body.cut(Part.makeCylinder(3,10,v(24,12,0)))
with TemporaryDirectory() as work:
    for label,model,expected in [("split",body,[([10,12],2)]),
                                 ("plain",plain,[([10,12],1)]),
                                 ("pair",pair,[([10,12],2),([24,12],1)]),
                                 ("opposed_blind",blind,[]),("partial",partial,[]),("boss",boss,[])]:
        path=Path(work)/f"{label}.step"
        model.exportStep(str(path))
        reread=Part.read(str(path))
        rows=confirmed_through_z(reread,0,10)
        assert [(a["center_xy_mm"],a["wall_faces"]) for a in rows]==expected,(label,rows)
        assert all(r["diameter_mm"]==6 and r["ends_z_mm"]==[0,10] for r in rows),rows
print("PASS: фрагменты 2→1; два отверстия 3→2; глухая пара, полуцилиндр и бобышка не засчитаны.")
