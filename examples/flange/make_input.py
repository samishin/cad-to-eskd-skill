"""Авторский образец: фланец со ступицей, шесть сквозных крепёжных отверстий."""
from hashlib import sha256
from pathlib import Path
import json
from math import cos,sin,tau
import sys
sys.path.insert(0,sys.argv[1])
import FreeCAD as A
import Part
root=Path(__file__).parent
V=A.Vector
b=Part.makeCylinder(57,16).fuse(Part.makeCylinder(32,12,V(0,0,16)))
b=b.cut(Part.makeCylinder(23,28))
for i in range(6):
    t=i*tau/6
    b=b.cut(Part.makeCylinder(4.5,16,V(44*cos(t),44*sin(t),0)))
p=root/"flange.step"
b.removeSplitter().exportStep(str(p))
data={"step_sha256":sha256(p.read_bytes()).hexdigest(),"source":"Учебная КД СПУРВ.0012, ред. А",
      "designation":"СПУРВ.0012","material":"Сталь 45 ГОСТ 1050-2013",
      "tolerances_mm":{"outer":.2,"hub":.1,"bore":.03,"holes":.1,"pcd":.1,"total":.15,"plate":.1},
      "roughness_um":{"bore_ra":1.6,"back_ra":3.2}}
(root/"requirements.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
