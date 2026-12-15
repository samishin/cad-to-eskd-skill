"""Проверка расчёта и булева проверка после повторного импорта STEP."""
import json
from math import isclose,pi
from pathlib import Path
from subprocess import check_output
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from shoulder_seating import check

inputs=dict(revision_verified=True,axisymmetric_verified=True,flat_ring_entry=True,
            thread_od=20,shoulder_od=30,ring_id=22,ring_od=29,ring_thickness=4)
rounded=dict(flat_start_r=12.25,tangent_arc_r=4,groove_root_d=16.5)
r=check(**inputs,**rounded)
assert r["radial_clearance_mm"]==1 and r["state"]=="arc_collision_at_shoulder"
assert isclose(r["minimum_axial_gap_mm"],4-(16-1.25**2)**.5,abs_tol=1e-12),r
assert "geometric_contact_area_mm2" not in r and r["manufacturing_release_allowed"] is False
flat=check(**inputs,flat_start_r=10.6)
assert flat["state"]=="ideal_flat_contact" and isclose(flat["geometric_contact_area_mm2"],89.25*pi)
wide=check(**dict(inputs,ring_id=25),**rounded)
assert wide["state"]=="ideal_flat_contact" and isclose(wide["geometric_contact_area_mm2"],54*pi)
assert check(**dict(inputs,ring_id=20),**rounded)["state"]=="no_positive_radial_passage"
assert check(**dict(inputs,ring_id=31,ring_od=35),**rounded)["state"]=="no_flat_overlap"
for evidence in ("axisymmetric_verified","revision_verified","flat_ring_entry"):
    assert check(**dict(inputs,**{evidence:None}),**rounded)["state"]=="insufficient_evidence"
for edit in (dict(groove_root_d=17),dict(tangent_arc_r=None),dict(flat_start_r=float("nan"))):
    try:check(**inputs,**(rounded|edit))
    except ValueError:pass
    else:raise AssertionError(edit)

if len(sys.argv)>1:
    data=json.loads(check_output(["/usr/bin/python3","-c","""
import sys,json,tempfile,math
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import FreeCAD,Part
V=FreeCAD.Vector
axis=V(1,0,0)
def profile(points):return [Part.makeLine(a,b) for a,b in zip(points,points[1:])]
def revolved(arc):
    face=profile([V(-5,0,0),V(-5,15,0),V(0,15,0),V(0,12.25 if arc else 10.6,0)])
    if arc:
        face.append(Part.Arc(V(0,12.25,0),V(4-4/math.sqrt(2),12.25-4/math.sqrt(2),0),V(4,8.25,0)).toShape())
    else:
        face.extend(profile([V(0,10.6,0),V(.5,8.25,0),V(4,8.25,0)]))
    face.extend(profile([V(4,8.25,0),V(7.3,8.25,0),V(7.3,10,0),V(24,10,0),V(24,0,0),V(-5,0,0)]))
    return Part.Face(Part.Wire(face)).revolve(V(0,0,0),axis,360)
def ring(d):
    return Part.makeCylinder(14.5,4,V(0,0,0),axis).cut(Part.makeCylinder(d/2,4,V(0,0,0),axis))
def reopen(shape,path):
    shape.exportStep(str(path))
    model=Part.read(str(path))
    assert model.isValid() and len(model.Solids)==1
    return model
def shoulder_face(body):
    a=[f for f in body.Faces if isinstance(f.Surface,Part.Plane) and
       max(abs(f.BoundBox.XMin),abs(f.BoundBox.XMax))<1e-7]
    assert len(a)==1
    return a[0]
with tempfile.TemporaryDirectory() as work:
    p=Path(work)
    body=reopen(revolved(True),p/'round.step')
    other=reopen(revolved(False),p/'relief.step')
    ref=reopen(ring(22),p/'ring.step')
    wide=reopen(ring(25),p/'wide.step')
    def shift(x):
        a=ref.copy();a.translate(V(x,0,0));return a
    print(json.dumps({
        "collision":body.common(ref).Volume,
        "near_collision":body.common(shift(.19)).Volume,
        "clear_at_021":body.common(shift(.21)).Volume,
        "flat_volume":other.common(ref).Volume,
        "flat_area":shoulder_face(other).common(shoulder_face(ref)).Area,
        "wide_volume":body.common(wide).Volume,
        "wide_area":shoulder_face(body).common(shoulder_face(wide)).Area,
    }))
""",sys.argv[1]]))
    assert isclose(data["collision"],5.871398,abs_tol=1e-5),data
    assert data["near_collision"]>1e-5,data
    assert max(map(abs,(data["clear_at_021"],data["flat_volume"],data["wide_volume"])))<1e-8,data
    assert isclose(data["flat_area"],flat["geometric_contact_area_mm2"],abs_tol=1e-7),data
    assert isclose(data["wide_area"],wide["geometric_contact_area_mm2"],abs_tol=1e-7),data
    print("B-Rep после переимпорта:",data)
print("PASS: различены радиальный проход, коллизия у бурта и контакт плоского торца.")
