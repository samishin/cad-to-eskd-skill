"""Civil educational sensor adaptor housing, analytically swept curved void."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=ROOT.parents[1]/'scripts'
if not SCRIPTS.exists():SCRIPTS=ROOT.parents[2]/'cad-skill-user-work'/'scripts'
assert SCRIPTS.exists(),SCRIPTS;sys.path.append(str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def box(x0,x1,y0,y1,z0,z1):return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def zc(d,z0,z1,x,y):return cq.Solid.makeCylinder(d/2,z1-z0,V(x,y,z0))
def xc(d,x0,x1,y,z):return cq.Solid.makeCylinder(d/2,x1-x0,V(x0,y,z),V(1,0,0))
def channel_tool(y=34,r=18,d=10,x=32,z=12):
 # Concentric constant-radius elbow, tangent to two straight segments.
 # Two straight swept portions and a true toroidal quarter bend from circular wire.
 cx=x+r;cz=z+r
 v0,v1,v2,v3=V(x,y,49),V(x,y,cz),V(cx,y,z),V(117,y,z)
 mid=V(cx-r/math.sqrt(2),y,cz-r/math.sqrt(2))
 path=cq.Wire.assembleEdges([cq.Edge.makeLine(v0,v1),cq.Edge.makeThreePointArc(v1,mid,v2),cq.Edge.makeLine(v2,v3)])
 profile=cq.Wire.makeCircle(d/2,v0,V(0,0,1))
 return cq.Solid.sweep(profile,[],path,True,False,transitionMode='transformed').clean()
def make_model(path,m=None):
 base=box(0,108,0,72,0,40)
 base=base.fuse(box(12+(1 if m=='top_pad_shift' else 0),54+(1 if m=='top_pad_shift' else 0),16,52,40,48))
 base=base.fuse(box(108,116,16,52,3-(.25 if m=='side_pad_shift' else 0),27-(.25 if m=='side_pad_shift' else 0)))
 base=base.cut(box(68+(1 if m=='step_x' else 0),108,0,20+(1 if m=='step_y' else 0),22,41))
 y=34+(1 if m=='channel_shift' else 0);r=18+(1 if m=='bend_radius' else 0);d=10+(1 if m=='channel_diameter' else 0)
 base=base.cut(channel_tool(y,r,d))
 if m=='straight_instead_elbow':
  # Add an unwanted straight crossing passage, not a closed quarter bend.
  base=base.cut(xc(10,31,117,34,30))
 td=20+(1 if m=='top_seat_diameter' else 0);th=5+(1 if m=='top_seat_depth' else 0)
 sd=16+(1 if m=='side_seat_diameter' else 0);sh=4+(1 if m=='side_seat_depth' else 0)
 base=base.cut(zc(td,48-th,49,32,y)).cut(xc(sd,116-sh,117,y,12))
 ch=.8+(.2 if m=='top_chamfer' else 0);ch2=.5+(.2 if m=='side_chamfer' else 0)
 base=base.cut(cq.Solid.makeCone(td/2,td/2+ch,ch,V(32,y,48-ch),V(0,0,1)))
 base=base.cut(cq.Solid.makeCone(sd/2,sd/2+ch2,ch2,V(116-ch2,y,12),V(1,0,0)))
 for i,(x,yy) in enumerate(((12,10),(94,62))):
  if i==1 and m=='mount_missing':continue
  x+=1 if i==1 and m=='mount_shift' else 0
  dd=7+(1 if i==0 and m=='mount_diameter' else 0)
  base=base.cut(zc(dd,-1,41,x,yy))
  if not (i==1 and m=='mount_chamfer_missing'):base=base.cut(cq.Solid.makeCone(dd/2,dd/2+.5,.5,V(x,yy,39.5),V(0,0,1)))
 if m=='shift':base=base.translate(V(1,0,0))
 base=base.clean();assert base.isValid() and len(base.Solids())==1
 cq.exporters.export(base,str(path));return base
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(1,0,0),(0,1,0)),cut_projection(s,1,34,-1,(1,0,0)),cut_projection(s,0,32,1,(0,1,0)),cut_projection(s,0,90,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0173.step')
