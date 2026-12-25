"""Fixed training fixture: recessed island with a blind bore deeper than the pocket floor."""
import argparse,json,math,sys
from hashlib import sha256
from pathlib import Path
ID="СПУРВ.0056"
REQ={"designation":ID,"revision":"01","blank":[100,70,32],"pocket":[12,12,76,46,6],
     "axis":[42,35],"boss_diameter":26,"bore_diameter":10,"pocket_depth":20,
     "boss_recess":8,"bore_depth_from_boss":16,"tol_linear":.2,"tol_depth":.1,
     "tol_radius":.1,"tol_diameter":.05,"boss_ra":1.6,"bore_ra":.8,
     "pocket_floor_ra":3.2,"other_ra":6.3,"material":None,"manufacturing_release_allowed":False}
def validate(r):
    if any(r.get(k)!=v for k,v in REQ.items()) or r.get("manufacturing_release_allowed") is not False:
        raise ValueError("ISLAND_REQUIREMENTS")
def fixture(P,V,mode=""):
    from pocket_geometry import rounded_tool
    x=58 if mode=="mirror" else 42
    y=38 if mode=="y_shift" else 35
    floor=12
    top=26 if mode=="boss_height" else 24
    cut=rounded_tool(P,V,12,12,floor,76,46,21,5 if mode=="radius" else 6,0)
    island=P.makeCylinder(13,top-floor,V(x,y,floor))
    block=P.makeBox(100,70,32).cut(cut.cut(island))
    bx=x+2 if mode=="off_axis" else x
    bottom=16 if mode=="wrong_depth" else 0 if mode=="through" else 8
    return block.cut(P.makeCylinder(5,33-bottom,V(bx,y,bottom))).removeSplitter()
def read(step,r):
    import FreeCAD as A,Part as P
    V=A.Vector
    validate(r)
    if sha256(step.read_bytes()).hexdigest()!=r["step_sha256"]:raise ValueError("ISLAND_HASH")
    s=P.read(str(step))
    if not s.isValid() or len(s.Solids)!=1:raise ValueError("ISLAND_SOLID")
    b=s.optimalBoundingBox(False,False)
    def near(a,b):return len(a)==len(b) and max(abs(x-y) for x,y in zip(a,b))<1e-6
    if not near([b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax],[0,0,0,100,70,32]):raise ValueError("ISLAND_BOUNDS")
    top=[f for f in s.Faces if isinstance(f.Surface,P.Plane) and f.BoundBox.ZLength<1e-7 and abs(f.BoundBox.ZMin-32)<1e-7]
    if len(top)!=1 or len(top[0].Wires)!=2:raise ValueError("ISLAND_MOUTH")
    mouth=next(w for w in top[0].Wires if not w.isSame(top[0].OuterWire))
    box=mouth.optimalBoundingBox(False,False)
    arcs=[e.Curve for e in mouth.Edges if isinstance(e.Curve,P.Circle)]
    if not near([box.XMin,box.YMin,box.XLength,box.YLength],[12,12,76,46]) or len(mouth.Edges)!=8 or len(arcs)!=4 or any(abs(c.Radius-6)>1e-6 for c in arcs):
        raise ValueError("ISLAND_MOUTH")
    expected={13:(42,35,12,24),5:(42,35,8,24)}
    cylinders={}
    for f in s.Faces:
        u=f.Surface
        if not isinstance(u,P.Cylinder):continue
        for radius,target in expected.items():
            if abs(u.Radius-radius)<1e-6:
                q=f.optimalBoundingBox(False,False)
                if radius in cylinders or not near([u.Center.x,u.Center.y,q.ZMin,q.ZMax],list(target)) or abs(abs(u.Axis.z)-1)>1e-6:
                    raise ValueError("ISLAND_CYLINDER_ADDRESS")
                # Full continuous cylinder, not a sector with the same radius.
                if abs(f.Area-2*math.pi*radius*(target[3]-target[2]))>1e-5:raise ValueError("ISLAND_CYLINDER_AREA")
                cylinders[radius]=list(target)
    if set(cylinders)!=set(expected):raise ValueError("ISLAND_CYLINDER_MISSING")
    # Verify actual material transitions at interior points; bore floor is BELOW pocket floor.
    probes=[(2,2,32),(18,35,12),(70,35,12),(42,20,12),(42,50,12),(42,35,8),(50,35,24),(42,44,24)]
    for x,y,z in probes:
        hits=s.section(P.makeLine(V(x,y,-1),V(x,y,33))).Vertexes
        if not near(sorted(v.Point.z for v in hits),[0,z]):raise ValueError("ISLAND_FLOOR_ADDRESS")
    ref=fixture(P,V)
    va,vb=s.Volume,ref.Volume
    ca,cb=s.cut(ref).Volume,ref.cut(s).Volume
    common=s.common(ref).Volume;union=s.fuse(ref).Volume
    # Inconsistent kernels cannot certify equality (see separate Oxcart holdout).
    vals=[va,vb,ca,cb,common,union]
    if not all(math.isfinite(x) and x>=0 for x in vals) or max(abs(ca+common-va),abs(cb+common-vb),abs(union+common-va-vb))>1e-5:
        raise ValueError("ISLAND_BOOLEAN_INCONSISTENT")
    if max(ca,cb)>1e-5:raise ValueError("ISLAND_BREP")
    return {"cylinders":cylinders,"probes":probes,"boolean_gap_mm3":[ca,cb],"manufacturing_release_allowed":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("step",type=Path);p.add_argument("requirements",type=Path);p.add_argument("--freecad-lib",required=True)
    a=p.parse_args();sys.path.insert(0,a.freecad_lib);print(json.dumps(read(a.step,json.loads(a.requirements.read_text()))))
