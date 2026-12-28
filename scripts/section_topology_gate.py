"""Exact selected BRep section connectivity gate; ГОСТ 2.305-2008 §7.10.
Never infers applicability of special drawing conventions or PDF visibility.
"""
from pathlib import Path
import hashlib,math,tempfile
import cadquery as cq

def require(c,m):
 if not c:raise ValueError(m)
def topology(path,authority):
 p=Path(path);raw=p.read_bytes();sha=hashlib.sha256(raw).hexdigest()
 require(isinstance(authority,dict) and set(authority)=={'step_sha256','section_axis','coord_mm','observer','presentation','source'},'explicit section authority required')
 require(authority['step_sha256']==sha and isinstance(authority['source'],str) and authority['source'].strip(),'source binding missing')
 ax=authority['section_axis'];c=authority['coord_mm'];ob=authority['observer'];mode=authority['presentation'];require(ax in ('X','Y','Z') and type(c) in (float,int) and math.isfinite(c) and type(ob) is int and ob in (-1,1) and mode in ('removed','full'),'invalid section declaration')
 axis='XYZ'.index(ax)
 with tempfile.TemporaryDirectory() as td:
  q=Path(td)/'source.step';q.write_bytes(raw);roots=cq.importers.importStep(str(q)).vals()
 require(len(roots)==1 and len(roots[0].Solids())==1 and roots[0].isValid(),'single valid solid required; assembly manual review')
 s=roots[0];b=s.BoundingBox();lo=[b.xmin,b.ymin,b.zmin];hi=[b.xmax,b.ymax,b.zmax];require(lo[axis]+1e-5<c<hi[axis]-1e-5,'plane outside or on limit')
 normal=[0,0,0];normal[axis]=ob;point=[(x+y)/2 for x,y in zip(lo,hi)];point[axis]=c
 # Direct OCCT common between planar face and actual solid. No polygon nesting guesses.
 plane=cq.Face.makePlane(3*b.DiagonalLength,3*b.DiagonalLength,cq.Vector(*point),cq.Vector(*normal));common=s.intersect(plane).clean()
 fs=common.Faces();require(common.isValid() and len(fs)>0,'empty, invalid or degenerate section; manual review')
 require(all(f.geomType()=='PLANE' and f.isValid() and f.Area()>1e-6 and len(f.Wires())>=1 for f in fs),'nonplanar or tiny area; manual review')
 # Unmerged touching subfaces: fail closed rather than classify as separated.
 pairs=[]
 for i,f in enumerate(fs):
  for j,g in enumerate(fs[:i]):
   dist=f.distance(g);require(math.isfinite(dist) and dist>1e-6,'touching/overlapping material regions; resolve topology manually');pairs.append(dist)
 require(hashlib.sha256(p.read_bytes()).hexdigest()==sha,'source changed during section analysis')
 status='selected_topology_compatible' if len(fs)==1 or mode=='full' else 'requires_full_cut_or_applicable_special_rule'
 return {'step_sha256':sha,'section_axis':ax,'coord_mm':c,'observer':ob,'presentation':mode,'actual_material_components':len(fs),'boundary_wires_per_component':[len(f.Wires()) for f in fs],'component_areas_mm2':[f.Area() for f in fs],'minimum_inter_component_gap_mm':min(pairs) if pairs else None,'status':status,'scope':'selected exact BRep plane common; no section-PDF visibility, no exceptions, no manufacturing release','manufacturing_release_allowed':False}
