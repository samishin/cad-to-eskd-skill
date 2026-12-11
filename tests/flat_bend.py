"""Одна согнутая модель и две разные согласованные развёртки."""
from hashlib import sha256
import json
from pathlib import Path
from subprocess import check_output
import sys
import tempfile

import ezdxf
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from flat_bend_audit import audit


def folded(work,lib):
    # STEP фиксирует геометрию: K не участвует в построении согнутого тела.
    return json.loads(check_output(["/usr/bin/python3","-c","""
import sys,json
from hashlib import sha256
from pathlib import Path
from math import cos,sin,radians,degrees,atan2
sys.path.insert(0,sys.argv[1])
import FreeCAD,Part
v=FreeCAD.Vector
def p(r,ang):
    a=radians(ang)
    return v(r*sin(a),0,4-r*cos(a))
a,b,c=v(-40,0,0),p(4,0),p(4,60)
t=v(.5,0,sin(radians(60)))
d=c+t*30
e=p(7,60)+t*30
f,g,h=p(7,60),p(7,0),v(-40,0,-3)
line=Part.makeLine
wire=Part.Wire([line(a,b),Part.Arc(b,p(4,30),c).toShape(),line(c,d),line(d,e),line(e,f),
                Part.Arc(f,p(7,30),g).toShape(),line(g,h),line(h,a)])
body=Part.Face(wire).extrude(v(0,32,0))
for center,normal in ((v(-25,16,0),v(0,0,-1)),(c+t*18+v(0,16,0),v(sin(radians(60)),0,-.5))):
    body=body.cut(Part.makeCylinder(3,3.2,center-normal*.1,normal))
body.removeSplitter().exportStep(sys.argv[2])
solid=Part.read(sys.argv[2])
assert len(solid.Solids)==1 and solid.isValid()
radii=sorted(round(f.Surface.Radius,6) for f in solid.Faces if isinstance(f.Surface,Part.Cylinder))
assert radii==[3,3,4,7],radii
# Рёбра грани Y=0, дуга R4 и прямые участки полок.
profile=[e for e in solid.Edges if all(abs(w.Point.y)<1e-7 for w in e.Vertexes)]
arc,=[e for e in profile if isinstance(e.Curve,Part.Circle) and abs(e.Curve.Radius-4)<1e-7]
swept=round(degrees(arc.Length/arc.Curve.Radius),6)
lines=[e for e in profile if isinstance(e.Curve,Part.Line) and e.Length>10]
left,right=sorted({round(e.Length,6) for e in lines},reverse=True)
assert {left,right}=={40,30}
holes=sorted((f.Surface for f in solid.Faces if isinstance(f.Surface,Part.Cylinder)
              and abs(f.Surface.Radius-3)<1e-7),key=lambda q:q.Center.x)
offsets=[holes[0].Center.x-a.x,(d-holes[1].Center).dot(t)]
print(json.dumps({"step_sha256":sha256(Path(sys.argv[2]).read_bytes()).hexdigest(),
    "hole_edge_offsets_mm":[round(v,6) for v in offsets],
    "hole_y_mm":[round(h.Center.y,6) for h in holes],
    "hole_radii_mm":[round(h.Radius,6) for h in holes],"radius_mm":radii[-2],"thickness_mm":radii[-1]-radii[-2],
    "width_mm":round(solid.BoundBox.YLength,6),"turn_deg":swept,"straight_mm":[left,right]}))
""",lib,str(work/"folded.step")]))


def draw(path,span,right,mid):
    doc=ezdxf.new("R2010",units=4)
    for layer in ("CUT","BEND"):
        doc.layers.new(layer)
    m=doc.modelspace()
    m.add_lwpolyline([(0,0),(span,0),(span,32),(0,32)],close=True,dxfattribs={"layer":"CUT"})
    for x in (15,right):
        m.add_circle((x,16),3,dxfattribs={"layer":"CUT"})
    m.add_line((mid,0),(mid,32),dxfattribs={"layer":"BEND"})
    doc.saveas(path)


with tempfile.TemporaryDirectory() as work:
    work=Path(work)
    g=folded(work,sys.argv[1])
    assert (g["thickness_mm"],g["radius_mm"],g["turn_deg"])==(3,4,60)
    original_hash=sha256((work/"folded.step").read_bytes()).hexdigest()
    cases=((.30,75.131268,63.131268,42.565634),(.50,75.759587,63.759587,42.879793))
    contracts=[]
    for i,(k,length,right,mid) in enumerate(cases):
        loc=work/str(i)
        loc.mkdir()
        table=loc/"table.json" # Имя одинаковое, содержимое разное.
        table.write_text(json.dumps({**g,"kind":"K","units":"mm","value":k}))
        record={"step_sha256":original_hash,"embedded_table_sha256":sha256(table.read_bytes()).hexdigest(),"compare_mm":.001}
        dxf=loc/"flat.dxf"
        draw(dxf,length,right,mid)
        assert abs(audit(dxf,g,record,table)["length_mm"]-length)<1e-6
        contracts.append((dxf,record,table))
    old,rec0,tab0=contracts[0]
    new,rec1,tab1=contracts[1]
    stale_mixed=work/"mixed.dxf"
    stale_mid=work/"mid.dxf"
    bad_angle=work/"wrong-angle.dxf"
    wrong_units=work/"wrong-units.dxf"
    draw(stale_mixed,cases[0][1],cases[1][2],cases[0][3])
    draw(stale_mid,cases[0][1],cases[0][2],cases[1][3])
    draw(bad_angle,80.262536,68.262536,45.131268)
    doc=ezdxf.readfile(new)
    doc.units=1
    doc.saveas(wrong_units)
    assert round(cases[0][1]-cases[1][2],6)==11.371681
    for dxf,record,table,code in (
        (old,rec1,tab1,"FLAT_CONTOUR"),(new,rec1,tab0,"FLAT_TABLE"),
        (new,{**rec1,"step_sha256":"0"*64},tab1,"FLAT_STEP"),
        (stale_mixed,rec0,tab0,"FLAT_HOLES"),(stale_mid,rec0,tab0,"FLAT_BEND"),
        (bad_angle,rec0,tab0,"FLAT_CONTOUR"),(wrong_units,rec1,tab1,"FLAT_UNITS"),
    ):
        try:audit(dxf,g,record,table)
        except ValueError as exc:assert str(exc).startswith(code),exc
        else:raise AssertionError(code)
    assert sha256((work/"folded.step").read_bytes()).hexdigest()==original_hash
print("PASS: независимые STEP и DXF, две согласованные версии и семь подмен.")
