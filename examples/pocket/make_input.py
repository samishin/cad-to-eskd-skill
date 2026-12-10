"""Создаёт учебную модель СПУРВ.0013 и привязанные требования."""
from pathlib import Path
from hashlib import sha256
import json
import sys
sys.path.insert(0,sys.argv[1])
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parents[1]/"scripts"))
import FreeCAD as A
import Part
from pocket_geometry import rounded_tool
src=root/"pocket.step"
tool=rounded_tool(Part,A.Vector,29,23,9,86,52,17,5,.5)
model=Part.makeBox(150,100,24).cut(tool).removeSplitter()
assert model.isValid() and len(model.Solids)==1
model.exportStep(str(src))
d={"step_sha256":sha256(src.read_bytes()).hexdigest(),"source":"Учебная КД СПУРВ.0013, ред. А","designation":"СПУРВ.0013",
   "material":"Сталь 45 ГОСТ 1050-2013",
   "tolerances_mm":{"length":.2,"width":.2,"thickness":.1,"pocket_length":.1,"pocket_width":.1,
                    "offset_x":.1,"offset_y":.1,"depth":.1,"plan_radius":.2,"floor_radius":.1},
   "roughness_um":{"floor_ra":1.6,"wall_ra":3.2}}
(root/"requirements.json").write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n")
