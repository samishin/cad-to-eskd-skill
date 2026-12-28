"""Measure the X-axis rotational profile of the two pinned 4Pi-SMS adapter STEP files."""
import argparse,json,math,sys
from pathlib import Path
from collections import defaultdict

def measure(path):
    import FreeCAD as A, Part as P
    s=P.read(str(path))
    if not s.isValid() or len(s.Solids)!=1:
        raise ValueError("Invalid or non-single solid")
    s.check(True)
    bbox=s.optimalBoundingBox(False,False)
    x0,x1=bbox.XMin,bbox.XMax
    def rd(x):return round(x,6)
    bands=defaultdict(list)
    for f in s.Faces:
        u=f.Surface
        if isinstance(u,P.Plane):
            if abs(abs(u.Axis.x)-1)>1e-7:raise ValueError("Unexpected planar face orientation")
            continue
        if not isinstance(u,P.Cylinder) or abs(abs(u.Axis.x)-1)>1e-7 or math.hypot(u.Center.y,u.Center.z)>1e-6:
            raise ValueError("Unexpected cylindrical axis or surface type")
        b=f.optimalBoundingBox(False,False)
        if b.XLength<=0:raise ValueError("Empty axial span")
        bands[(rd(2*u.Radius),rd(b.XMin-x0),rd(b.XMax-x0))].append(f.Area)
    # Split half-cylinder faces are not two physical holes/bands.
    for (diam,a,b),areas in bands.items():
        if abs(sum(areas)-math.pi*diam*(b-a))>1e-4:
            raise ValueError("Incomplete cylindrical circumference")
    bore=[(a,b) for d,a,b in bands if d==24]
    land=[(a,b) for d,a,b in bands if d==30.5]
    if bore!=[(0,rd(x1-x0))] or len(land)!=1:
        raise ValueError("Ambiguous bore or land")
    a,b=land[0]
    # Verify material on each side of the bore and the outer band at the
    # interior station of every cylindrical outer zone.
    outer=sorted((lo,hi,d) for d,lo,hi in bands if d!=24)
    if outer[0][0]!=0 or outer[-1][1]!=rd(x1-x0) or any(t[1]!=n[0] for t,n in zip(outer,outer[1:])):
        raise ValueError("Gaps/overlaps in outer profile")
    for lo,hi,d in outer:
        x=x0+(lo+hi)/2
        for sign in (-1,1):
            if (s.isInside(A.Vector(x,sign*11.99,0),1e-7,False)
                    or not s.isInside(A.Vector(x,sign*12.01,0),1e-7,False)
                    or not s.isInside(A.Vector(x,0,sign*(d/2-.01)),1e-7,False)
                    or s.isInside(A.Vector(x,0,sign*(d/2+.01)),1e-7,False)):
                raise ValueError("Material probes failed")
    # Three lengths explicitly printed in PDF, with their individual endpoints.
    return {"solid_count":len(s.Solids),"face_count":len(s.Faces),"volume_mm3":s.Volume,
            "diameters_mm":sorted({d for d,_,_ in bands}),"outer_bands_mm":outer,
            "start_stations_mm":[q[0] for q in outer]+[outer[-1][1]],
            "overall_mm":rd(x1-x0),"land_mm":rd(b-a),"right_from_end_mm":rd(x1-x0-b),
            "left_from_end_mm":a,"bore_mm":24,
            "thread_end_bands":[q for q in outer if q[2]==26.289],
            "manufacturing_release_allowed":False}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("step",type=Path);p.add_argument("--freecad-lib",required=True)
    a=p.parse_args();sys.path.insert(0,a.freecad_lib);print(json.dumps(measure(a.step)))
