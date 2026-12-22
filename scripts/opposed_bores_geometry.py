"""Fixed training profile; validate the two axial addresses and the residual web."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ID="СПУРВ.0053"
SPEC=dict(designation=ID,outer_d=62,overall=[42,.1],nose=[54,8],
          sides=[dict(id="I",entry=0,diameters=[34,28],mouth_depth=4,depth=[17,.1],ra=1.6),
                 dict(id="II",entry=42,diameters=[30,22],mouth_depth=6,depth=[19,.1],ra=3.2)],
          required_web_min=5.5,material=None,manufacturing_release_allowed=False,
          source="Авторское учебное задание СПУРВ.0053")
def validate(req):
    if req.keys() != set(SPEC)|{'step_sha256'} or any(req[k]!=v for k,v in SPEC.items()):
        raise ValueError('BORE_UNSUPPORTED_REQUIREMENTS')
    a,b=req['sides']
    l,tl=req['overall']
    (da,ta),(db,tb)=a['depth'],b['depth']
    low=round((l-tl)-(da+ta)-(db+tb),8)
    if low<req['required_web_min']:
        raise ValueError('BORE_WEB_STACK')
    return low

def audit_shape(path,req,bind=True):
    import FreeCAD as F
    import Part
    low=validate(req)
    if bind and sha256(path.read_bytes()).hexdigest()!=req['step_sha256']:
        raise ValueError('BORE_HASH')
    s=Part.read(str(path))
    if not s.isValid() or len(s.Solids)!=1:
        raise ValueError('BORE_SOLID')
    V=F.Vector
    fmt=lambda n:round(float(n),6)
    if [fmt(v) for v in (s.BoundBox.XLength,s.BoundBox.YLength,s.BoundBox.ZMin,s.BoundBox.ZMax)]!=[62,62,0,42]:
        raise ValueError('BORE_ENVELOPE')
    # A thin through path on the axis would leave outer envelope and bottom ring faces.
    if not s.isInside(V(0,0,20),1e-7,False):
        raise ValueError('BORE_WEB_PIERCED')
    cylinders=[]
    for f in s.Faces:
        a=f.Surface
        if isinstance(a,Part.Cylinder):
            if abs(abs(a.Axis.z)-1)>1e-7 or abs(a.Center.x)>1e-7 or abs(a.Center.y)>1e-7:
                raise ValueError('BORE_COAXIAL')
            cylinders.append([fmt(a.Radius),fmt(f.BoundBox.ZMin),fmt(f.BoundBox.ZMax)])
    expect=[[27,0,8],[31,8,42],[17,0,4],[14,4,17],[15,36,42],[11,23,36]]
    if sorted(cylinders)!=sorted(expect):
        raise ValueError('BORE_CYLINDER_ADDRESS')
    floors=[]
    for side in req['sides']:
        z=side['depth'][0] if side['entry']==0 else 42-side['depth'][0]
        r=side['diameters'][1]/2
        disks=[f for f in s.Faces if isinstance(f.Surface,Part.Plane)
               and fmt(f.BoundBox.ZMin)==fmt(f.BoundBox.ZMax)==z
               and abs(f.Area-3.141592653589793*r*r)<1e-4]
        if len(disks)!=1:
            raise ValueError('BORE_FLOOR_ADDRESS')
        floors.append(z)
    plane=Part.Face(Part.makePolygon([V(-34,0,-2),V(34,0,-2),V(34,0,44),V(-34,0,44),V(-34,0,-2)]))
    sec=s.common(plane)
    if not sec.isValid() or len(sec.Faces)!=1 or len(sec.Wires)!=1:
        raise ValueError('BORE_SECTION_TOPOLOGY')
    edges=[]
    for e in sec.Wires[0].Edges:
        pts=[(fmt(k.Point.z),fmt(k.Point.x)) for k in e.Vertexes]
        if len(pts)!=2 or not isinstance(e.Curve,Part.Line):
            raise ValueError('BORE_SECTION_EDGE')
        edges.append(pts)
    # Anchor the full published section, not just its area or bounding box.
    loop=[(0,27),(8,27),(8,31),(42,31),(42,15),(36,15),(36,11),(23,11),
          (23,-11),(36,-11),(36,-15),(42,-15),(42,-31),(8,-31),(8,-27),(0,-27),
          (0,-17),(4,-17),(4,-14),(17,-14),(17,14),(4,14),(4,17),(0,17)]
    canon=lambda es:sorted(tuple(sorted(e)) for e in es)
    if canon(edges)!=canon(list(zip(loop,loop[1:]+loop[:1]))):
        raise ValueError('BORE_SECTION_MISMATCH')
    return dict(section=[list(x) for x in loop],cylinders=sorted(cylinders),
                floors=floors,web_nominal=floors[1]-floors[0],web_worst_case=low)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('step',type=Path)
    p.add_argument('requirements',type=Path)
    p.add_argument('--freecad-lib',required=True)
    a=p.parse_args()
    sys.path.insert(0,a.freecad_lib)
    print(json.dumps(audit_shape(a.step,json.loads(a.requirements.read_text())),ensure_ascii=False))
