"""Original civilian nonfunctional educational plate: true opposite tapers, independent blind pocket."""
import cadquery as cq,json,math
from pathlib import Path
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def block():return cq.Solid.makeBox(100,60,16)
def sqwire(side,z,angle=30,center=(25,25)):
 a=math.radians(angle);c,s=math.cos(a),math.sin(a);h=side/2
 return cq.Wire.makePolygon([V(center[0]+x*c-y*s,center[1]+x*s+y*c,z) for x,y in [(-h,-h),(h,-h),(h,h),(-h,h)]],close=True)
def rounded(x0,y0,r,z,depth):
 # Arc centers and exact tangent endpoints, straight sides.
 x1=x0+20;y1=y0+10
 w=[];P=lambda x,y:V(x,y,z);q=r/math.sqrt(2)
 for a,b,center,v0,v1 in [
 ((x0+r,y0),(x1-r,y0),(x1-r,y0+r),(0,-r),(r,0)),
 ((x1,y0+r),(x1,y1-r),(x1-r,y1-r),(r,0),(0,r)),
 ((x1-r,y1),(x0+r,y1),(x0+r,y1-r),(0,r),(-r,0)),
 ((x0,y1-r),(x0,y0+r),(x0+r,y0+r),(-r,0),(0,-r))]:
  w.append(cq.Edge.makeLine(P(*a),P(*b)));cx,cy=center
  w.append(cq.Edge.makeThreePointArc(P(cx+v0[0],cy+v0[1]),P(cx+(v0[0]+v1[0])/math.sqrt(2),cy+(v0[1]+v1[1])/math.sqrt(2)),P(cx+v1[0],cy+v1[1])))
 return cq.Solid.extrudeLinear(cq.Wire.assembleEdges(w),[],V(0,0,depth))
def tools(mut=''):
 lo,hi=(20,12) if mut=='P_reverse' else (12,20)
 if mut=='P_side':hi=19
 angle=math.radians(-30 if mut=='P_angle' else 30)
 def pts(side,z):
  h=side/2;return [V(25+x*math.cos(angle)-y*math.sin(angle),25+x*math.sin(angle)+y*math.cos(angle),z) for x,y in [(-h,-h),(h,-h),(h,h),(-h,h)]]
 a,b=pts(lo,0),pts(hi,16)
 def face(v):return cq.Face.makeFromWires(cq.Wire.makePolygon(v,close=True))
 faces=[face(a[::-1]),face(b)]+[face([a[i],a[(i+1)%4],b[(i+1)%4],b[i]]) for i in range(4)]
 p=cq.Solid.makeSolid(cq.Shell.makeShell(faces)).clean();assert p.isValid() and p.Volume()>0
 a,b=(6,10) if mut=='Q_reverse' else (10,6)
 if mut=='Q_top':b=7
 q=cq.Solid.makeCone(a,b,16,V(71 if mut=='Q_shift' else 70,25,0))
 z=9 if mut=='C_depth' else 0 if mut=='C_through' else 10
 c=rounded(46 if mut=='C_shift' else 45,43,2 if mut=='C_radius' else 3,z,16-z)
 return dict(P=p,Q=q,C=c)
def make_model(path,mut=''):
 s=block()
 for n,t in tools(mut).items():
  if mut!='no_'+n:s=s.cut(t)
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
def read_model(path):
 got=cq.importers.importStep(str(path)).vals();assert len(got)==1 and got[0].isValid() and len(got[0].Solids())==1
 return got[0].Solids()[0]
def views(s):
 p=s.translate(V(-25,-25,0)).rotate(V(0,0,0),V(0,0,1),-30)
 return dict(F=hlr(s,(0,-1,0),(1,0,0)),T=hlr(s,(0,0,1),(1,0,0)),D=hlr(s,(0,0,-1),(1,0,0)),A=cut_projection(p,1,0,-1,(1,0,0)),B=cut_projection(s,1,25,-1,(1,0,0)),V=cut_projection(s,0,55,-1,(0,-1,0)))
if __name__=='__main__':make_model(ROOT/'SPURV-0383.step')
