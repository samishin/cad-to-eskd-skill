"""Reopen the part; separately validate four manifest envelopes (not assembly BREP)."""
import argparse,hashlib,json,math,sys
from pathlib import Path
T=1e-5
eq=lambda x,y:abs(x-y)<T
def measure(s,req):
 if not s.isValid() or len(s.Solids)!=1:raise ValueError("MEC022_BODY")
 b=s.optimalBoundingBox()
 if not all(eq(x,y) for x,y in zip((b.XLength,b.YLength,b.ZLength),(228,10,149.6))):
  raise ValueError("MEC022_BBOX")
 holes={};ramps=[]
 for f in s.Faces:
  surface=f.Surface
  b0=f.optimalBoundingBox()
  if isinstance(surface,Part.Cylinder):
   if abs(surface.Axis.y)<=.99999 or not (eq(b0.YMin,282) and eq(b0.YMax,292)):
    raise ValueError("MEC022_CYLINDER")
   a=(round(surface.Center.x,5),round(surface.Center.z,5))
   if a in holes:raise ValueError("MEC022_DUPLICATE_AXIS")
   holes[a]=round(2*surface.Radius,5)
  elif isinstance(surface,Part.Plane) and eq(abs(surface.Axis.y),math.sqrt(.5)):
   if not (eq(b0.YMin,291) and eq(b0.YMax,292) and (eq(b0.XLength,1) or eq(b0.ZLength,1))):
    raise ValueError("MEC022_BEVEL_SIDE")
   ramps.append([round(b0.XLength,5),round(b0.ZLength,5)])
 if sorted(ramps)!=[[1,149.6],[1,149.6],[228,1],[228,1]]:raise ValueError("MEC022_BEVELS")
 groups=req["groups"]
 decl={tuple(p):v["diameter"] for v in groups.values() for p in v["axes"]}
 if decl!=holes or len(holes)!=8:raise ValueError("MEC022_PART_ROLE")
 if groups["wire_insert"]["installer"]!="assembly" or groups["wire_insert"]["design"]!="M8 × 1,25, 1d":
  raise ValueError("MEC022_OWNERSHIP")
 target={p for p,d in holes.items() if d==8.3}
 inserts=req["insert_envelopes"]
 if {tuple(v["xz"]) for v in inserts}!=target or len(inserts)!=4:
  raise ValueError("MEC022_INSERT_AXIS")
 for v in inserts:
  lo,hi=v["y"]
  if not (eq(hi-lo,8) and v["variants"]==[1,1]):raise ValueError("MEC022_INSERT_LENGTH")
  if not (eq(lo-282,.5) and eq(292-hi,1.5)):raise ValueError("MEC022_INSERT_SIDE")
 return dict(holes=[(*a,d) for a,d in sorted(holes.items())],inserts=inserts,chamfers_1mm=ramps)

if __name__=="__main__":
 cli=argparse.ArgumentParser()
 cli.add_argument("step",type=Path);cli.add_argument("requirements",type=Path)
 cli.add_argument("--freecad-lib",type=Path,required=True)
 args=cli.parse_args()
 sys.path.insert(0,str(args.freecad_lib))
 import FreeCAD,Part
 req=json.loads(args.requirements.read_text())
 if hashlib.sha256(args.step.read_bytes()).hexdigest()!=req["step_sha256"]:
  raise ValueError("MEC022_SOURCE_REVISION")
 print(json.dumps(measure(Part.read(str(args.step)),req)))
