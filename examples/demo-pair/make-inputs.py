import hashlib,json,sys
from pathlib import Path
sys.path.insert(0,"/usr/lib/freecad/lib")
import FreeCAD as A
import Part
root=Path(sys.argv[1])
V=A.Vector
shaft=[(0,0),(0,17),(2,19),(23,19),(23,24),(41,24),(41,21),
       (49,21),(49,28),(78,28),(78,20),(125,20),(126,19),(126,0),(0,0)]
s=Part.Face(Part.makePolygon([V(x,0,z) for x,z in shaft])).revolve(V(),V(1,0,0),360).removeSplitter()
h=Part.makeBox(138,92,56).cut([
    Part.makeCylinder(13,138,V(0,39,26),V(1,0,0)),
    Part.makeCylinder(4,40,V(73,0,26),V(0,1,0)),
    Part.makeCylinder(4.5,14,V(26,0,44),V(0,1,0)),
    Part.makeCylinder(4,9,V(98,92,43),V(0,-1,0)),
    Part.makeCylinder(5,22,V(39,70,56),V(0,0,-1)),
    Part.makeCylinder(9,6,V(39,70,56),V(0,0,-1)),
]).removeSplitter()
for key,shape,params in (
    ("shaft",s,dict(designation="СПУРВ.0010",title="Вал с кольцевой канавкой",
                    material="Сталь 40Х ГОСТ 4543-2016",shaft_fits={"D1":"h7","D5":"k6"})),
    ("housing",h,dict(designation="СПУРВ.0011",title="Корпус каналов",
                    material="Сталь 45 ГОСТ 1050-2013",housing_roughness=[
                    {"hole":2,"parameter":"Ra","value_um":1.6},{"hole":4,"parameter":"Rz","value_um":12.5}],
                    housing_notes=["Проверить свободный проход между каналами 2 и 4."])),
):
    assert shape.isValid() and len(shape.Solids)==1
    step=root/(key+".step")
    shape.exportStep(str(step))
    params["step_sha256"]=hashlib.sha256(step.read_bytes()).hexdigest()
    params["source"]="Учебная КД СПУРВ, ред. А"
    (root/(key+".json")).write_text(json.dumps(params,ensure_ascii=False,indent=2)+"\n")
