"""Original civilian nonfunctional educational plate: two exterior open cuts and a sloped blind triangular pocket."""
import cadquery as cq,json,math
from pathlib import Path
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def block():return cq.Solid.makeBox(100,70,18)
def polygon(pts):return cq.Wire.makePolygon(pts,close=True)
def tools(mut=''):
 cx=30 if mut=='C_shift' else 28;r=8 if mut=='C_radius' else 9
 p0,p1,p2=V(cx-r,0,0),V(cx, r,0),V(cx+r,0,0)
 if mut=='C_closed':p0,p1,p2=V(cx-r,2,0),V(cx,r+2,0),V(cx+r,2,0)
 c=cq.Solid.extrudeLinear(cq.Wire.assembleEdges([cq.Edge.makeThreePointArc(p0,p1,p2),cq.Edge.makeLine(p2,p0)]),[],V(0,0,18))
 tri=[(100,38),(100,58),(84,53 if mut=='V_mirror' else 43)]
 if mut=='V_shift':tri=[(x,y+3) for x,y in tri]
 if mut=='V_apex':tri[-1]=(85,43)
 v=cq.Solid.extrudeLinear(polygon([V(x,y,0) for x,y in tri]),[],V(0,0,18))
 pp=[(38,32),(62,32),(46,52)]
 if mut=='P_shift':pp=[(x,y+2) for x,y in pp]
 def floor(x):
  if mut=='P_reverse':return 2*(7+(146/3-38)*.25)-(7+(x-38)*.25)
  if mut=='P_flat':return 7+(146/3-38)*.25
  if mut=='P_through':return 0
  return 7+(x-38)*.25-(1 if mut=='P_depth' else 0)
 a=[V(x,y,floor(x)) for x,y in pp];b=[V(x,y,18) for x,y in pp]
 def face(pts):return cq.Face.makeFromWires(polygon(pts))
 p=cq.Solid.makeSolid(cq.Shell.makeShell([face(a[::-1]),face(b)]+[face([a[i],a[(i+1)%3],b[(i+1)%3],b[i]]) for i in range(3)])).clean()
 assert p.isValid()
 return dict(C=c,V=v,P=p)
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
 return dict(F=hlr(s,(0,-1,0),(1,0,0)),T=hlr(s,(0,0,1),(1,0,0)),D=hlr(s,(0,0,-1),(1,0,0)),A=cut_projection(s,0,28,-1,(0,-1,0)),B=cut_projection(s,1,43,-1,(1,0,0)),V=cut_projection(s,1,36,-1,(1,0,0)))
if __name__=='__main__':make_model(ROOT/'SPURV-0385.step')
