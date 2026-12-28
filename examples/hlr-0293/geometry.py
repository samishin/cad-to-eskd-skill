"""Civil educational fixture block. Real planar dovetail flanks."""
from pathlib import Path
import math,json,hashlib,sys
import cadquery as cq
ROOT=Path(__file__).parent;sys.path.append(str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector;R=json.loads((ROOT/'requirements.json').read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def prism(axis,start,end,c,m,w,d):
 # actual XY points at the requested longitudinal start, z=32 mouth.
 if axis=='X':pts=[V(start,c-m/2,32),V(start,c-w/2,32-d),V(start,c+w/2,32-d),V(start,c+m/2,32)];v=V(end-start,0,0)
 else:pts=[V(c-m/2,start,32),V(c-w/2,start,32-d),V(c+w/2,start,32-d),V(c+m/2,start,32)];v=V(0,end-start,0)
 wire=cq.Wire.makePolygon(pts+[pts[0]]);return cq.Solid.extrudeLinear(wire,[],v)
def model(path,mut=None):
 slots=[['X',0,68,20,8,16,8],['Y',0,40,95,12,20,10],['X',80,106,70,10,22,12],['X',106,120,70,10,18,8]]
 changes={'p1_length':(0,2,69),'p1_center':(0,3,21),'p1_mouth':(0,4,9),'p1_root':(0,5,15),'p1_depth':(0,6,9),'p2_center':(1,3,94),'p2_depth':(1,6,9),'p2_length':(1,2,41),'p3_transition':(2,2,104),'p3_deep':(2,6,11),'p3_shallow':(3,6,9),'p3_root':(3,5,19),'p3_closed':(3,2,119)}
 if mut in changes:i,j,v=changes[mut];slots[i][j]=v
 s=cq.Solid.makeBox(120,90,32)
 for i,row in enumerate(slots):
  if i==0 and mut=='no_p1':continue
  if i==3 and mut=='no_shallow':continue
  s=s.cut(prism(*row))
 if mut=='connect12':s=s.cut(prism('X',67,96,20,8,16,8))
 if mut=='hidden_hole':s=s.cut(cq.Solid.makeBox(2,2,2,V(70,50,5)))
 s=s.clean();assert s.isValid() and len(s.Solids())==1;cq.exporters.export(s,str(path),exportType='STEP')
def read(path):
 shapes=cq.importers.importStep(str(path)).vals();assert len(shapes)==1 and shapes[0].isValid() and len(shapes[0].Solids())==1
 return shapes[0].Solids()[0]
def stepped(s):
 # Actual material sliced into two disjoint y intervals; sections share the
 # artificial join at y45 and are fused in projection before hatching.
 slabs=[s.intersect(cq.Solid.makeBox(122,46,34,V(-1,-1,-1))).clean(),s.intersect(cq.Solid.makeBox(122,46,34,V(-1,45,-1))).clean()]
 pieces=[cut_projection(q,0,x,-1,(0,-1,0)) for q,x in zip(slabs,(35,98))]
 faces=[cq.Face.makeFromWires(cq.Wire.makePolygon([V(*q,0) for q in l])) for v in pieces for l in closed_loops(v['section'])]
 section=[];join=[]
 for v in pieces:
  for l in v['section']:
   if all(abs(q[0]+45)<1e-6 for q in l):join.append(l)
   else:section.append(l)
 assert len(join)==2 and len(closed_loops(section))==1 and all(abs(max(q[1] for q in l)-32)<1e-6 and abs(min(q[1] for q in l))<1e-6 for l in join)
 boxes=[cq.Solid.makeBox(86,46,34,V(35,-1,-1)),cq.Solid.makeBox(23,46,34,V(98,45,-1))]
 remain=s.intersect(boxes[0].fuse(boxes[1])).clean();assert remain.isValid() and len(remain.Solids())==1
 full=hlr(remain,(-1,0,0),(0,-1,0))
 # Transition y=45 is not a feature; only the projected artificial vertical
 # boundary on the stepped cut can be suppressed (all other CAD paths kept).
 removed=[]
 for mode in ('sharp','silhouette'):
  kept=[]
  for l in full[mode]:
   if all(abs(q[0]+45)<1e-6 for q in l):removed.append(l)
   else:kept.append(l)
  full[mode]=kept
 return {'section':section,'full':full,'removed_artificial_join':removed,'piece_areas':[f.Area() for f in faces],'remaining_volume_mm3':remain.Volume()}
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(-1,0,0),(0,-1,0)),stepped(s),cut_projection(s,1,20,-1,(1,0,0)),cut_projection(s,0,110,-1,(0,-1,0))
if __name__=='__main__':model(ROOT/'SPURV-0293.step')
