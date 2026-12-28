"""Fixed educational double eccentric shaft, measured after actual STEP import."""
import argparse,math,json,sys
from hashlib import sha256
from pathlib import Path
ID="СПУРВ.0057"
SPEC={"designation":ID,"revision":"01","overall":[68,.1],"lengths":{"L":[22,.05],"C":[20,.05]},
      "journals":[{"id":"L","x":[0,22],"center_yz":[0,4],"diameter":[24,.02],"offset":[4,.05],"ra":.8},
                  {"id":"C","x":[22,42],"center_yz":[0,0],"diameter":[44,.1],"ra":3.2},
                  {"id":"R","x":[42,68],"center_yz":[4,0],"diameter":[24,.03],"offset":[4,.05],"ra":1.6}],
      "phase_clockwise_from_right":[90,.5],"general_ra":6.3,"material":None,
      "manufacturing_release_allowed":False,"source":"Авторское учебное задание СПУРВ.0057"}
def validate(r):
    if set(r)!=set(SPEC)|{"step_sha256"} or any(r[k]!=v for k,v in SPEC.items()):
        raise ValueError("ECC_REQUIREMENTS")
def fixture(P,V,mode=""):
    left=(0,4);right=(4,0);x1=22;x2=42;rad=12
    if mode=="phase_reverse":right=(-4,0)
    if mode=="parallel":right=(0,4)
    if mode=="phase_45":right=(math.sqrt(8),math.sqrt(8))
    if mode=="offset":right=(5,0)
    if mode=="phase_swap":left,right=right,left
    if mode=="station_shift":x1+=.5;x2+=.5
    if mode=="diameter":rad=12.1
    s=P.makeCylinder(22,x2-x1,V(x1,0,0),V(1,0,0))
    s=s.fuse(P.makeCylinder(12,x1,V(0,*left),V(1,0,0)))
    s=s.fuse(P.makeCylinder(rad,68-x2,V(x2,*right),V(1,0,0))).removeSplitter()
    if mode=="extra_hole":s=s.cut(P.makeCylinder(1,5,V(0,*left),V(1,0,0)))
    return s
def audit_shape(path,r,bind=True):
    import FreeCAD as F,Part
    validate(r)
    if bind and sha256(path.read_bytes()).hexdigest()!=r["step_sha256"]:raise ValueError("ECC_HASH")
    s=Part.read(str(path))
    if len(s.Solids)!=1 or not s.isValid() or s.check(True):raise ValueError("ECC_SOLID")
    V=F.Vector; rd=lambda x:round(float(x),6)
    if len(s.Faces)!=7:raise ValueError("ECC_FACE_COUNT")
    if [rd(x) for x in (s.BoundBox.XMin,s.BoundBox.XMax,s.BoundBox.YMin,s.BoundBox.YMax,s.BoundBox.ZMin,s.BoundBox.ZMax)]!=[0,68,-22,22,-22,22]:raise ValueError("ECC_ENVELOPE")
    cylinders=[];planes=[]
    for f in s.Faces:
        a=f.Surface
        if isinstance(a,Part.Cylinder):
            if abs(abs(a.Axis.x)-1)>1e-8:raise ValueError("ECC_AXIS")
            x0,x1=rd(f.BoundBox.XMin),rd(f.BoundBox.XMax)
            y,z,rad=rd(a.Center.y),rd(a.Center.z),rd(a.Radius)
            if abs(f.Area-2*math.pi*rad*(x1-x0))>1e-3:raise ValueError("ECC_CYLINDER_COVERAGE")
            cylinders.append([x0,x1,y,z,rad])
        elif isinstance(a,Part.Plane):
            if abs(abs(a.Axis.x)-1)>1e-8 or rd(f.BoundBox.XLength)!=0:raise ValueError("ECC_PLANE")
            planes.append([rd(f.BoundBox.XMin),rd(f.Area)])
        else:raise ValueError("ECC_UNSUPPORTED_FACE")
    cylinders.sort()
    expected=[[*q["x"],*q["center_yz"],q["diameter"][0]/2] for q in r["journals"]]
    if cylinders!=expected:raise ValueError("ECC_CYLINDER_ADDRESS")
    exp_area=[(0,math.pi*144),(22,math.pi*(484-144)),(42,math.pi*(484-144)),(68,math.pi*144)]
    if len(planes)!=4 or any(abs(x-X)>1e-6 or abs(a-A)>1e-3 for (x,a),(X,A) in zip(sorted(planes),exp_area)):raise ValueError("ECC_SHOULDER")
    # Independent section witnesses at actual axial stations: a single disk; verify
    # centre, full area and planar contour, not just bounding box or volume.
    sec=[]
    for x0,x1,y,z,rad in cylinders:
        x=(x0+x1)/2
        plane=Part.Face(Part.makePolygon([V(x,-25,-25),V(x,25,-25),V(x,25,25),V(x,-25,25),V(x,-25,-25)]))
        q=s.common(plane)
        if not q.isValid() or len(q.Faces)!=1 or len(q.Faces[0].Wires)!=1 or abs(q.Area-math.pi*rad*rad)>1e-3:
            raise ValueError("ECC_SECTION")
        cm=q.CenterOfMass
        if max(abs(cm.y-y),abs(cm.z-z))>1e-6:raise ValueError("ECC_SECTION_CENTER")
        # At witness station verify actual cross section boundary in 16 directions.
        for k in range(16):
            ca,sa=math.cos(k*math.pi/8),math.sin(k*math.pi/8)
            if not s.isInside(V(x,y+(rad-.05)*ca,z+(rad-.05)*sa),1e-7,False) or s.isInside(V(x,y+(rad+.05)*ca,z+(rad+.05)*sa),1e-7,False):
                raise ValueError("ECC_VOID_PROBE")
        sec.append([rd(x),rd(cm.y),rd(cm.z),rd(q.Area)])
    _,_,yl,zl,_=cylinders[0];_,_,yr,zr,_=cylinders[2]
    phase=(math.degrees(math.atan2(yr,zr)-math.atan2(yl,zl))%360)
    if abs(phase-r["phase_clockwise_from_right"][0])>1e-8:raise ValueError("ECC_PHASE")
    total=sum(math.pi*e[4]**2*(e[1]-e[0]) for e in cylinders)
    if abs(total-s.Volume)>1e-4:raise ValueError("ECC_VOLUME")
    # With all independent nominal addresses checked, test BRep overlap with the
    # independently reconstructed fixture; inconsistent boolean identities never pass.
    ref=fixture(Part,V)
    common=s.common(ref).Volume; union=s.fuse(ref).Volume
    diffs=[s.cut(ref).Volume,ref.cut(s).Volume];tol=1e-4
    if (not all(math.isfinite(a) and a>=-tol for a in [common,union,*diffs]) or
        abs(common+union-s.Volume-ref.Volume)>tol or abs(diffs[0]+common-s.Volume)>tol or abs(diffs[1]+common-ref.Volume)>tol or max(diffs)>tol):
        raise ValueError("ECC_BREP_MISMATCH")
    return dict(cylinders=cylinders,sections=sec,phase=phase,volume=s.Volume,
                right_nominal=cylinders[2][1]-cylinders[2][0],manufacturing_release_allowed=False)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("step",type=Path);p.add_argument("requirements",type=Path);p.add_argument("--freecad-lib",required=True)
    a=p.parse_args();sys.path.insert(0,a.freecad_lib)
    print(json.dumps(audit_shape(a.step,json.loads(a.requirements.read_text())),ensure_ascii=False))
