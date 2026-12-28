"""Independent civilian authorial plate with three noncommunicating pockets."""
from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def wirepts(pts):return cq.Wire.makePolygon([V(*p) for p in pts],close=True)
def model(path,m=None):
 s=cq.Solid.makeBox(146,96,42)
 cx=24 if m=='sector_edge' else 31;cy=35;r=13 if m=='sector_inner' else 12;rr=25;theta=180 if m=='sector_rotate' else 1 if m=='sector_shift' else 0;sw=118 if m=='sector_sweep' else 120;floor=0 if m=='sector_through' else 29
 def p(r,a):a=math.radians(a);return V(cx+r*math.cos(a),cy+r*math.sin(a),floor)
 E=cq.Edge;edges=[E.makeLine(p(r,theta),p(rr,theta)),E.makeThreePointArc(p(rr,theta),p(rr,theta+sw/2),p(rr,theta+sw)),E.makeLine(p(rr,theta+sw),p(r,theta+sw)),E.makeThreePointArc(p(r,theta+sw),p(r,theta+sw/2),p(r,theta))]
 a=cq.Solid.extrudeLinear(cq.Wire.assembleEdges(edges),[],V(0,0,43-floor))
 x0=50 if m=='D_shift' else 79;X=109;Y=68;rad=12 if m=='D_radius' else 13
 v0,v1,v2,v3=[V(x,y,0) for x,y in ((x0,Y-rad),(X,Y-rad),(X,Y+rad),(x0,Y+rad))];w=cq.Wire.assembleEdges([E.makeLine(v0,v1),E.makeThreePointArc(v1,V(X+rad,Y,0),v2),E.makeLine(v2,v3),E.makeLine(v3,v0)]);prism=cq.Solid.extrudeLinear(w,[],V(0,0,43))
 slope=math.tan(math.radians(-15 if m=='D_reverse' else 0 if m=='D_flat' else 15));mid=21 if m=='D_height' else 20
 if m=='D_slope_X':
  wedge=cq.Solid.extrudeLinear(wirepts([(70,45,mid+slope*(70-109)),(130,45,mid+slope*(130-109)),(130,45,43),(70,45,43)]),[],V(0,45,0))
 else:wedge=cq.Solid.extrudeLinear(wirepts([(40,45,mid+slope*(45-Y)),(40,90,mid+slope*(90-Y)),(40,90,43),(40,45,43)]),[],V(100,0,0))
 b=prism.intersect(wedge).clean();n0=102 if m=='notch_shift' else 92;n1=n0+16;ny=1 if m=='notch_closed' else 0;end=60 if m=='notch_connect' else 17+ny;nz=0 if m=='notch_through' else 31
 c=cq.Solid.makeBox(n1-n0,end-ny,43-nz,V(n0,ny,nz));s=s.cut(a).cut(b).cut(c).clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,0,31,1,(0,1,0)),cut_projection(s,0,97,-1,(0,-1,0)),cut_projection(s,1,68,-1,(1,0,0))
if __name__=='__main__':model(ROOT/'SPURV-0352.step')
