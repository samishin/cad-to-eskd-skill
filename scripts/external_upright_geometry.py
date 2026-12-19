"""Reopen the original STEP; separate outer fillets, through cores and process notes."""
from pathlib import Path
from collections import Counter
import argparse,hashlib,json,math,sys

def evaluate(s,req):
 def near(a,b):return abs(a-b)<1e-5
 if not s.isValid() or len(s.Solids)!=1:raise ValueError("MEC003_BODY")
 b=s.optimalBoundingBox()
 coords=(b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax)
 if not all(near(a,b) for a,b in zip(coords,(240,300,834,1174,-30,30))):
  raise ValueError("MEC003_BBOX")
 if req["faces"]!={"А":834,"Б":1174} or req["role"]["value"]!="M8–6H" or req["role"]["work_length_mm"]!=20:
  raise ValueError("MEC003_PASSPORT")
 expected={tuple(v) for v in req["axes"].values()}
 if len(expected)!=4:raise ValueError("MEC003_AXES")
 two_halves=Counter((round(a.Center.x,6),round(a.Center.z,6)) for f in s.Faces if
                    isinstance(a:=f.Surface,Part.Cylinder) and near(a.Radius,3.4) and abs(a.Axis.y)>.99999
                    and near(f.BoundBox.YMin,834) and near(f.BoundBox.YMax,1174))
 if set(two_halves)!=expected or set(two_halves.values())!={2}:raise ValueError("MEC003_THROUGH_CORE")
 def curves(edges,transform):
  return [[list(transform(p)) for p in (e.discretize(Deflection=.035))] for e in edges]
 v=TechDraw.projectEx(s,FreeCAD.Vector(1,0,0))[0]
 side=curves(v.Edges,lambda p:(p.y+1174,30-p.x))
 ends=[]
 for y in (834,1174):
  f,=[f for f in s.Faces if f.BoundBox.YLength<1e-5 and near(f.BoundBox.YMin,y)]
  hits=Counter()
  for w in f.Wires:
   for e in w.Edges:
    k=e.Curve
    if isinstance(k,Part.Circle) and near(k.Radius,3.4):
     if w.isSame(f.OuterWire) or not w.isClosed() or not near(w.Length,2*math.pi*3.4):
      raise ValueError("MEC003_END_CORE")
     hits[(round(k.Center.x,6),round(k.Center.z,6))]+=1
  if set(hits)!=expected or set(hits.values())!={2}:raise ValueError("MEC003_END_AXIS")
  q=lambda p:(p.x-240,30-p.z) if y==834 else (300-p.x,30-p.z)
  ends.append(curves(f.OuterWire.Edges,q))
 if len(side)!=20 or any(len(e)!=88 for e in ends):raise ValueError("MEC003_PROJECTED_CONTOUR")
 # Validate independent fixed sheet zones against the measured physical address.
 by_n={}
 for side_no,name in enumerate(("А","Б")):
  for n,a,b,lx,ly in req["sheet_addresses"][4*side_no:4*(side_no+1)]:
   if n not in req["axes"] or (n,name) in by_n:raise ValueError("MEC003_SHEET_ADDRESS")
   x,z=req["axes"][n]
   if (x,z) not in expected or not near(a,81+2*(x-240) if side_no==0 else 271+2*(300-x)) or not near(b,152+2*(30-z)):
    raise ValueError("MEC003_SHEET_ADDRESS")
   by_n[n,name]=a,b
 if len(by_n)!=8:raise ValueError("MEC003_SHEET_ADDRESS")
 return dict(axes=sorted(expected),side=side,ends=ends)

if __name__=="__main__":
 cli=argparse.ArgumentParser()
 cli.add_argument("step",type=Path);cli.add_argument("requirements",type=Path)
 cli.add_argument("--freecad-lib",type=Path,required=True)
 args=cli.parse_args()
 sys.path.insert(0,str(args.freecad_lib))
 import FreeCAD,Part,TechDraw
 req=json.loads(args.requirements.read_text())
 if hashlib.sha256(args.step.read_bytes()).hexdigest()!=req["step_sha256"]:raise ValueError("MEC003_SOURCE_REVISION")
 print(json.dumps(evaluate(Part.read(str(args.step)),req)))
