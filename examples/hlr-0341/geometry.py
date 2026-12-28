import math,hashlib,json
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent;V=cq.Vector
RAW_SHA='92250d43dcd652bed32c577c33e283354b53e0015e54ed57076f556f8f160950'
def validate_authority(path=ROOT/'requirements.json'):
 raw=Path(path).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=RAW_SHA:raise ValueError('raw authority SHA mismatch: manual review')
 return json.loads(raw)
def polar(cx,cy,r,a,z):a=math.radians(a);return V(cx+r*math.cos(a),cy+r*math.sin(a),z)
def arc(cx,cy,r,a,b,z):return cq.Edge.makeThreePointArc(polar(cx,cy,r,a,z),polar(cx,cy,r,(a+b)/2,z),polar(cx,cy,r,b,z))
def sector(cx,cy,ri,ro,a,b,z,h):
 p,q=polar(cx,cy,ro,a,z),polar(cx,cy,ro,b,z);r,s=polar(cx,cy,ri,b,z),polar(cx,cy,ri,a,z)
 w=cq.Wire.assembleEdges([arc(cx,cy,ro,a,b,z),cq.Edge.makeLine(q,r),arc(cx,cy,ri,b,a,z),cq.Edge.makeLine(s,p)])
 return cq.Solid.extrudeLinear(w,[],V(0,0,h))
def roundrect(x0,x1,y0,y1,r,z,h):
 cx0,cx1=x0+r,x1-r;cy0,cy1=y0+r,y1-r
 edges=[cq.Edge.makeLine(V(cx0,y0,z),V(cx1,y0,z)),arc(cx1,cy0,r,-90,0,z),cq.Edge.makeLine(V(x1,cy0,z),V(x1,cy1,z)),arc(cx1,cy1,r,0,90,z),cq.Edge.makeLine(V(cx1,y1,z),V(cx0,y1,z)),arc(cx0,cy1,r,90,180,z),cq.Edge.makeLine(V(x0,cy1,z),V(x0,cy0,z)),arc(cx0,cy0,r,180,270,z)]
 return cq.Solid.extrudeLinear(cq.Wire.assembleEdges(edges),[],V(0,0,h))
def box(x0,x1,y0,y1,z0,z1):return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def make_model(path,mode=None,authority_path=ROOT/'requirements.json'):
 validate_authority(authority_path);body=cq.Solid.makeCylinder(47 if mode=='outer_d'else 46,18)
 body=body.cut(cq.Solid.makeCylinder(19 if mode=='bore_d'else 18,20,V(7 if mode=='bore_axis_shift'else 8,-5,-1)))
 body=body.cut(box(-60,-38 if mode=='F1_wrong'else -39,-60,60,-1,19))
 if mode!='F2_missing':body=body.cut(box(-60,60,40,60,9 if mode=='F2_wrong_half'else -1,19 if mode in('F2_wrong_half','F2_full')else 9))
 if mode!='A_missing':
  cx,cy=(0,0)if mode=='A_wrong_axis'else(8,-5);a,b=(-20,100)if mode=='A_phase_shift'else(-30,90)
  body=body.fuse(sector(cx,cy,24 if mode!='A_inner'else 23,32 if mode!='A_outer'else 33,a,b,18,3 if mode=='A_height'else 2))
 if mode!='B_missing':
  d=1 if mode=='B_shift'else 0;h=3 if mode=='B_height'else 2;body=body.fuse(roundrect(-27+d,-8+d,15,31,2 if mode=='B_corner'else 3,-h,h))
 body=body.clean()
 if not body.isValid()or len(body.Solids())!=1:raise ValueError('invalid single civil carrier')
 cq.exporters.export(body,str(path),exportType='STEP')
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),cut_projection(s,1,-5,1,(-1,0,0)),cut_projection(s,0,-17.5,-1,(0,-1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0341.step')
