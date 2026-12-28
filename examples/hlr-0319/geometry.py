"""One sector, two distinct true partial toroidal bends, nominal ideal shape."""
from pathlib import Path
import math,json,hashlib,sys
import cadquery as cq
ROOT=Path(__file__).parent;sys.path.append(str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector;R=json.loads((ROOT/'requirements.json').read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def line(a,b):return cq.Edge.makeLine(V(a[0],0,a[1]),V(b[0],0,b[1]))
def arc(c,r,a,b):
 def p(t):return V(c[0]+r*math.cos(math.radians(t)),0,c[1]+r*math.sin(math.radians(t)))
 return cq.Edge.makeThreePointArc(p(a),p((a+b)/2),p(b))
def spin(edges,start,angle):
 wire=cq.Wire.assembleEdges(edges);s=cq.Solid.revolve(wire,[],angle,(0,0,0),(0,0,1))
 return s.rotate((0,0,0),(0,0,1),start)
def base(ri=35,ro=90,th=2,angle=110):
 p=[(ri,0),(ro,0),(ro,th),(ri,th)];return spin([line(a,b) for a,b in zip(p,p[1:]+p[:1])],0,angle)
def outer(ro=90,th=2,r=3,start=12,end=42,height=16):
 c=(ro,th+r);R=r+th;z=c[1]
 es=[arc(c,R,-90,0),line((ro+R,z),(ro+R,height)),line((ro+R,height),(ro+r,height)),line((ro+r,height),(ro+r,z)),arc(c,r,0,-90),line((ro,th),(ro,0))]
 return spin(es,start,end-start)
def inner(ri=35,th=2,r=3,start=64,end=92,height=-13):
 c=(ri,-r);R=r+th;z=c[1]
 es=[arc(c,r,90,180),line((ri-r,z),(ri-r,height)),line((ri-r,height),(ri-R,height)),line((ri-R,height),(ri-R,z)),arc(c,R,180,90),line((ri,th),(ri,0))]
 return spin(es,start,end-start)
def model(path,mut=None):
 ri=35+(mut=='base_inner');ro=90+(mut=='base_outer');th=2+.3*(mut=='wrong_thickness');a=110+(mut=='sector_angle')
 s=base(ri,ro,th,a)
 if mut!='no_outer':
  out=outer(ro,th,3+(mut=='outer_R'),12+(mut=='outer_start'),42+(mut=='outer_end'),16+(mut=='outer_height'))
  if mut=='outer_wrong_side':out=out.mirror('XY',(0,0,th/2))
  s=s.fuse(out)
 if mut!='no_inner':
  ins=inner(ri,th,3+(mut=='inner_R'),64+(mut=='inner_start'),92+(mut=='inner_end'),-13-(mut=='inner_height'))
  if mut=='inner_wrong_side':ins=ins.mirror('XY',(0,0,th/2))
  s=s.fuse(ins)
 if mut=='joined_angles':s=s.fuse(outer(ro,th,3,42,92,16))
 if mut=='mirror':s=s.mirror('XY',(0,0,th/2))
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
def read(path):
 ss=cq.importers.importStep(str(path)).vals();assert len(ss)==1 and ss[0].isValid() and len(ss[0].Solids())==1
 return ss[0].Solids()[0]
def cut(s,a):
 rot=s.rotate((0,0,0),(0,0,1),-a);r=cut_projection(rot,1,0,-1,(1,0,0));r['azimuth_deg']=a
 return r
def views(s):return hlr(s,(0,0,1),(1,0,0)),cut(s,27),cut(s,78)
if __name__=='__main__':model(ROOT/'SPURV-0319.step')
