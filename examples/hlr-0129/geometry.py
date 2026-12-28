"""Civilian training variable-pitch spring, true swept circular wire, no force design."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts') if (p/'section_geometry.py').is_file());sys.path.append(str(SCRIPTS))
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector

def smooth_integral(u):return u**3-u**4/2

def law(t,edge=3.5,middle=7.5,turns=6):
 """Integral of positive C1 pitch law (turn-based), symmetric end ramps."""
 if t<=1:return edge*t
 if t<=1.5:
  u=2*(t-1);return edge*t+(middle-edge)*.5*smooth_integral(u)
 if t<=turns-1.5:return edge*1.5+(middle-edge)*.25+middle*(t-1.5)
 total=2*edge+middle*(turns-3)+(edge+middle)/2
 return total-law(turns-t,edge,middle,turns)

def pitch(t,edge=3.5,middle=7.5,turns=6):
 q=min(t,turns-t)
 if q<=1:return edge
 if q>=1.5:return middle
 u=2*(q-1);return edge+(middle-edge)*(3*u*u-2*u*u*u)

def center(t,r=10,edge=3.5,middle=7.5,turns=6,hand=1):
 angle=hand*2*math.pi*t
 return V(r*math.cos(angle),r*math.sin(angle),law(t,edge,middle,turns))

def model(path,mutation=None):
 radius=10 if mutation!='mean_diameter' else 10.3;diameter=2.5 if mutation!='wire_diameter' else 2.7
 edge=3.5 if mutation!='end_pitch' else 4.;middle=7.5 if mutation!='middle_pitch' else 7.25;turns=6 if mutation!='turn_count' else 5
 hand=-1 if mutation=='left_hand' else 1
 if mutation=='equal_pitch':edge=middle=35/6
 # Uniform turn parameter explicitly retained in interpolation; 72 points/turn.
 params=[i/72 for i in range(turns*72+1)];pts=[center(t,radius,edge,middle,turns,hand) for t in params]
 if mutation=='pitch_redistribution':
  # Same end pitch, count, envelope and total rise; smooth internal pitch error.
  pts=[v+V(0,0,.25*math.sin(math.pi*(t-1.5)/3)**2*math.sin(2*math.pi*(t-1.5)/3)) if 1.5<t<4.5 else v for t,v in zip(params,pts)]
 tangents=(V(0,hand*2*math.pi*radius,edge),V(0,hand*2*math.pi*radius,edge))
 edge_curve=cq.Edge.makeSpline(pts,tangents=tangents,parameters=params,scale=False)
 spine=cq.Wire.assembleEdges([edge_curve]);plane=cq.Plane(origin=pts[0],xDir=V(1,0,0),normal=tangents[0]);wire=cq.Workplane(plane).circle(diameter/2).val()
 shape=cq.Solid.sweep(wire,[],spine,makeSolid=True,isFrenet=True)
 if mutation=='axial_shift':shape=shape.translate(V(0,0,1))
 assert shape.isValid() and len(shape.Solids())==1,'invalid sweep'
 cq.exporters.export(shape,str(path));return shape

def read(path):return cq.importers.importStep(str(path)).val()
if __name__=='__main__':
 s=model(ROOT/'SPURV-0129.step');b=s.BoundingBox();print('volume',s.Volume(),'faces',len(s.Faces()),'bbox',b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)

# Extracted actual CAD contours, not a reconstruction from a parameter table.
from functools import lru_cache
import hashlib

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
@lru_cache(maxsize=4)
def _section_cached(path,digest):
 from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
 from OCP.gp import gp_Pln,gp_Pnt,gp_Dir
 assert sha(path)==digest,'changed STEP before section'
 solid=read(path);op=BRepAlgoAPI_Section(solid.wrapped,gp_Pln(gp_Pnt(0,0,0),gp_Dir(1,0,0)),False);op.Build();assert op.IsDone(),'real section failed'
 edges=cq.Shape.cast(op.Shape()).Edges();wires=cq.Wire.combine(edges,1e-5);rows=[]
 for w in wires:
  assert w.IsClosed() and len(w.Edges())==1,'unsupported actual section loop'
  e=w.Edges()[0];b=w.BoundingBox();points=[(p.z,p.y) for p in (e.positionAt(i/96) for i in range(97))]
  assert math.dist(points[0],points[-1])<1e-5
  rows.append({'center':[(b.zmin+b.zmax)/2,(b.ymin+b.ymax)/2],'bounds':[b.zmin,b.zmax,b.ymin,b.ymax],'points':points})
 assert sha(path)==digest,'changed STEP after section'
 return sorted(rows,key=lambda x:x['center'][0])
def section_rows(path):return _section_cached(str(Path(path).resolve()),sha(path))
