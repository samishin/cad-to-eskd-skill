"""Conservative cross-sectional cutter envelope screen for SPURV.0063 fixture.
This is not CAM, not a catalog recommendation, and not a production route.
"""
from dataclasses import dataclass,asdict
from pathlib import Path
import math,json,hashlib
import cadquery as cq
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Pln,gp_Pnt,gp_Dir
TOL=1e-6

def close(a,b):return abs(a-b)<TOL
def cut(s,x):
 c=BRepAlgoAPI_Section(s.wrapped,gp_Pln(gp_Pnt(x,0,0),gp_Dir(1,0,0)),False);c.Build();assert c.IsDone();return cq.Shape.cast(c.Shape()).Edges()
def section(s,x):
 ed=cut(s,x);assert len(ed)==14 and all(e.geomType()=='LINE' for e in ed),'unsupported section topology'
 pts=[((e.startPoint().y,e.startPoint().z),(e.endPoint().y,e.endPoint().z)) for e in ed]
 zlo=min(q[1] for l in pts for q in l);zhi=max(q[1] for l in pts for q in l)
 horiz=[(u,v) for u,v in pts if close(u[1],v[1]) and zlo+TOL<u[1]<zhi-TOL]
 lvs=sorted(set(round(p[0][1],6) for p in horiz));assert len(lvs)==2,'ambiguous cavity levels';floor,lip=lvs
 def inside_span(z):
  hits=[]
  for (y0,z0),(y1,z1) in pts:
   if min(z0,z1)<z<max(z0,z1):hits.append(y0+(y1-y0)*(z-z0)/(z1-z0))
  hits.sort();assert len(hits)==4,'section has other holes/cavities';return hits[1],hits[2]
 under=inside_span((floor+lip)/2);mouth=inside_span((lip+zhi)/2)
 assert under[0]<mouth[0]<mouth[1]<under[1],'no two-sided undercut'
 return dict(mouth=list(mouth),undercut=list(under),floor_z=floor,lip_z=lip,stock_z=[zlo,zhi],height=lip-floor,lips=[mouth[0]-under[0],under[1]-mouth[1]])
def measure(step):
 s=cq.importers.importStep(str(step)).val();assert s.isValid() and len(s.Solids())==1,'one solid';b=s.BoundingBox()
 # Three internal cross-sections; only prove these sections, not a fixture-free entry path.
 w=[section(s,x) for x in (b.xmin+.1,(b.xmin+b.xmax)/2,b.xmax-.1)]
 assert w[0]==w[1]==w[2],'nonconstant cross-section; explicit manual review needed'
 return s,w[1]

def check(g,head,height,neck,*,clearance=.1,entry=None):
 # A missing measured neck is not silently replaced by the catalogue upper bound.
 if any(q is not None and (not math.isfinite(q) or q<=0) for q in (head,height,neck)) or not math.isfinite(clearance) or clearance<0:
  return {'status':'invalid_inputs','reason':'nonpositive or invalid envelope'}
 if head is None or height is None:return {'status':'insufficient_data','reason':'missing head diameter or height'}
 l,r=g['undercut'];a,b=g['mouth'];h=g['height'];result={'head_diameter':head,'height':height,'neck_diameter':neck,'reserve':clearance,'cavity':g}
 if head>r-l+TOL or height>h+TOL:return dict(result,status='incompatible',reason='head envelope exceeds lower cavity')
 if neck is None:return dict(result,status='insufficient_data',reason='actual neck not confirmed')
 if head<neck:return dict(result,status='invalid_inputs',reason='neck larger than cutting envelope')
 # To reach walls, head envelope is tangent at two specific axes. Neck must clear throat.
 endpoints=(l+head/2,r-head/2);allowed=(a+neck/2+clearance,b-neck/2-clearance)
 result.update(wall_centres=list(endpoints),allowed_centres=list(allowed),minimum_side_reserve=min(endpoints[0]-(a+neck/2),(b-neck/2)-endpoints[1]))
 if allowed[0]>allowed[1]+TOL or endpoints[0]<allowed[0]-TOL or endpoints[1]>allowed[1]+TOL:
  return dict(result,status='incompatible',reason='neck envelope cannot reach both lower walls with reserve')
 if entry is False:return dict(result,status='incompatible',reason='selected external entry is confirmed blocked; no alternative assessed')
 if entry is not True:return dict(result,status='insufficient_data',reason='no confirmed external entry/exit clearance')
 if clearance<=TOL and result['minimum_side_reserve']<=TOL:return dict(result,status='insufficient_data',reason='nominal tangency only; no positive safety reserve')
 return dict(result,status='candidate_cam_review',reason='section only; actual tool profile, reach, stock and clamping unverified')

def envelope_intersection(s,g,head,height,neck):
 # 3D nominal cylinder-envelope versus final part at x midpoint, not a swept cutter path.
 # Unknown actual tooth/corner profile, neck shape, holder, stock and clearance are deliberately excluded.
 x=(s.BoundingBox().xmin+s.BoundingBox().xmax)/2
 y0,y1=g['undercut'];z=g['floor_z'];zt=g['stock_z'][1]
 vals=[]
 for y in (y0+head/2,y1-head/2):
  h=cq.Solid.makeCylinder(head/2,height,cq.Vector(x,y,z));n=cq.Solid.makeCylinder(neck/2,max(zt-(z+height),0)+2,cq.Vector(x,y,z+height))
  vals.append({'axis_y':y,'head_overlap_mm3':h.intersect(s).Volume(),'neck_overlap_mm3':n.intersect(s).Volume()})
 return vals
