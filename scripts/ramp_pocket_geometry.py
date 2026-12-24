"""Fixed training fixture: blind rounded pocket with a sloping planar floor."""
import argparse,json,sys,math
from pathlib import Path
from hashlib import sha256
ID="СПУРВ.0055"
REQ={"designation":ID,"revision":"01","blank":[90,55,30],"pocket":[15,12.5,60,30,5],
     "depth_left":8,"depth_right":20,"tol_linear":.2,"tol_depth":.1,"tol_radius":.1,
     "floor_ra":1.6,"wall_ra":3.2,"other_ra":6.3,"material":None,"manufacturing_release_allowed":False}
def validate(r):
    if any(r.get(k)!=v for k,v in REQ.items()) or r.get("manufacturing_release_allowed") is not False:
        raise ValueError("RAMP_REQUIREMENTS")
def fixture(P,V,mode=""):
    from pocket_geometry import rounded_tool
    radius=4 if mode=="radius" else 5
    plan=rounded_tool(P,V,15,12.5,0,60,30,31,radius,0)
    left,right=(10,22) if mode=="deep" else (20,8) if mode=="reverse" else (8,20)
    if mode=="transverse":
        coords=[V(-1,12.5,22),V(-1,42.5,10),V(-1,42.5,31),V(-1,12.5,31)]
        wedge=P.Face(P.makePolygon(coords+[coords[0]])).extrude(V(92,0,0))
    else:
        coords=[V(15,-1,30-left),V(75,-1,30-right),V(75,-1,31),V(15,-1,31)]
        wedge=P.Face(P.makePolygon(coords+[coords[0]])).extrude(V(0,57,0))
    return P.makeBox(90,55,30).cut(plan.common(wedge)).removeSplitter()
def read(step,r):
    import FreeCAD as A,Part as P
    V=A.Vector
    validate(r)
    if sha256(step.read_bytes()).hexdigest()!=r["step_sha256"]:raise ValueError("RAMP_STEP_HASH")
    s=P.read(str(step))
    if not s.isValid() or len(s.Solids)!=1:raise ValueError("RAMP_SOLID")
    b=s.optimalBoundingBox(False,False)
    if any(abs(a-b)>1e-6 for a,b in zip((b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax),(0,0,0,90,55,30))):
        raise ValueError("RAMP_BOUNDS")
    top=[f for f in s.Faces if f.BoundBox.ZLength<1e-7 and abs(f.BoundBox.ZMin-30)<1e-7]
    if len(top)!=1 or len(top[0].Wires)!=2:raise ValueError("RAMP_MOUTH")
    mouth=next(w for w in top[0].Wires if not w.isSame(top[0].OuterWire))
    box=mouth.optimalBoundingBox(False,False)
    if any(abs(a-b)>1e-6 for a,b in zip((box.XMin,box.YMin,box.XLength,box.YLength),(15,12.5,60,30))):
        raise ValueError("RAMP_MOUTH")
    radii=[e.Curve.Radius for e in mouth.Edges if isinstance(e.Curve,P.Circle)]
    if len(mouth.Edges)!=8 or len(radii)!=4 or any(abs(a-5)>1e-6 for a in radii):
        raise ValueError("RAMP_RADIUS")
    floors=[f for f in s.Faces if isinstance(f.Surface,P.Plane) and
            f.BoundBox.ZMin>1e-6 and f.BoundBox.ZMax<30-1e-6]
    if len(floors)!=1:raise ValueError("RAMP_FLOOR")
    f=floors[0]
    # Query the actual sloping planar face at interior locations, not just its bbox.
    measured=[]
    for x,y,z in ((15,27.5,22),(75,27.5,10),(45,27.5,16),(45,20,16),(45,35,16)):
        probe=P.makeLine(V(x,y,0),V(x,y,30))
        hits=f.section(probe).Vertexes
        if len(hits)!=1 or abs(hits[0].Point.z-z)>1e-6:raise ValueError("RAMP_FLOOR_ADDRESS")
        measured.append([x,y,round(hits[0].Point.z,6)])
    ref=fixture(P,V)
    residual=[s.cut(ref).Volume,ref.cut(s).Volume]
    if max(residual)>1e-5:raise ValueError("RAMP_BREP")
    return {"floor_points":measured,"corner_radii":radii,"boolean_gap_mm3":residual,
            "manufacturing_release_allowed":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("step",type=Path);p.add_argument("requirements",type=Path);p.add_argument("--freecad-lib",required=True)
    a=p.parse_args();sys.path.insert(0,a.freecad_lib);print(json.dumps(read(a.step,json.loads(a.requirements.read_text()))))
