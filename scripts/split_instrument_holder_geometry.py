"""Independently reopen the slot-connected holder and measure its two local sections."""
import argparse,hashlib,json,math,sys
from pathlib import Path

SPEC=dict(size=[90,64,24],bore_center=[45,31],bore_d=30,slot_width=3,
          sections=[dict(id="А",x=68,z=12,bore=5,spotface=8,depth=10,entry_y=64),
                    dict(id="Б",x=82,z=12,bore=5,spotface=8,depth=7,entry_y=64)])
eq=lambda a,b:abs(a-b)<1e-6

def measure(s):
 if not s.isValid() or len(s.Solids)!=1:raise ValueError("HOLDER_BODY")
 b=s.optimalBoundingBox()
 if not all(eq(a,b) for a,b in zip((b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax),(0,90,0,64,0,24))):
  raise ValueError("HOLDER_BOUNDS")
 for x in (61,72,89):
  for z in (4,20):
   if [s.isInside(V(x,y,z),1e-7,False) for y in (28,30,32,34)] != [True,False,False,True]:
    raise ValueError("HOLDER_SLOT_CONTINUITY")
 bore=[];slot=[];holes={}
 for f in s.Faces:
  a=f.Surface; b=f.optimalBoundingBox()
  if isinstance(a,Part.Plane) and eq(b.YMin,b.YMax) and any(eq(b.YMin,y) for y in (29.5,32.5)):
   if eq(b.XMin,45+math.sqrt(15**2-1.5**2)) and eq(b.XMax,90) and eq(b.ZMin,0) and eq(b.ZMax,24):
    slot.append(round(b.YMin,5))
  if not isinstance(a,Part.Cylinder):continue
  if eq(abs(a.Axis.z),1):
   if not all(eq(a,b) for a,b in zip((a.Center.x,a.Center.y,a.Radius,b.ZMin,b.ZMax),(45,31,15,0,24))):
    raise ValueError("HOLDER_AXIAL_BORE")
   bore.append(f.Area)
  elif eq(abs(a.Axis.y),1):
   key=(round(a.Center.x,5),round(a.Center.z,5),round(2*a.Radius,5))
   limits=(round(b.YMin,5),round(b.YMax,5))
   # STEP may split each circular wall at seams; the expected range is checked
   # below and the actual union area rules out missing coverage.
   holes.setdefault(key,{}).setdefault(limits,0.)
   holes[key][limits]+=f.Area
  else:raise ValueError("HOLDER_HOLE_AXIS")
 if abs(sum(bore)-24*15*(2*math.pi-2*math.asin(.1)))>1e-4 or sorted(slot)!=[29.5,32.5]:
  raise ValueError("HOLDER_BORE_SLOT_LINK")
 views=[]
 for h in SPEC["sections"]:
  x,z,d=h["x"],h["z"],h["depth"]
  ref={5:{(0.,29.5),(32.5,64.-d)},8:{(64.-d,64.)}}
  for diam,expected in ref.items():
   seen=holes.pop((x,z,diam),{})
   if set(seen)!=expected or any(abs(area-math.pi*diam*(hi-lo))>1e-4 for (lo,hi),area in seen.items()):
    raise ValueError("HOLDER_BORE_"+h["id"])
  p=lambda y,z:V(x,y,z)
  section=s.common(Part.Face(Part.makePolygon([p(-1,-1),p(65,-1),p(65,25),p(-1,25),p(-1,-1)])))
  expected_area=24*61-5*(61-d)-8*d
  if len(section.Faces)!=4 or abs(section.Area-expected_area)>1e-5:
   raise ValueError("HOLDER_SECTION_"+h["id"])
  wires=[[[[round(q.y,6),round(q.z,6)] for q in (e.valueAt(e.FirstParameter), e.valueAt(e.LastParameter))]
           for e in w.Edges] for f in section.Faces for w in f.Wires]
  views.append(dict(**h,area=section.Area,wires=wires))
 if holes:raise ValueError("HOLDER_EXTRA_HOLES")
 return dict(volume=s.Volume,sections=views)

def validate(req,digest):
 if req.get("nominal")!=SPEC or req.get("step_sha256")!=digest or req.get("designation")!="СПУРВ.0051":
  raise ValueError("HOLDER_REQUIREMENTS")
 if req.get("manufacturing_release_allowed") is not False or any(req.get(k,"missing") is not None for k in ("material","tolerances","roughness")):
  raise ValueError("HOLDER_RELEASE")

if __name__=="__main__":
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("step",type=Path);p.add_argument("req",type=Path)
 p.add_argument("--freecad-lib",type=Path,required=True)
 a=p.parse_args()
 sys.path.insert(0,str(a.freecad_lib))
 import FreeCAD,Part
 V=FreeCAD.Vector
 validate(json.loads(a.req.read_text()),hashlib.sha256(a.step.read_bytes()).hexdigest())
 print(json.dumps(measure(Part.read(str(a.step)))))
