import math,hashlib,json
from pathlib import Path
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent; V=cq.Vector;RAW_SHA='6a12b901ea490c981c2265187a3062220829397661e6e55caa5ca52645a4b05e'
def validate_authority(path=ROOT/'requirements.json'):
 raw=Path(path).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=RAW_SHA:raise ValueError('raw authority SHA mismatch: manual review')
 return json.loads(raw)
def make_model(path,m=None,authority_path=ROOT/'requirements.json'):
 r=validate_authority(authority_path)['geometry'];ao,bo=(52,32);ai,bi=(40,20);ox,ix=0,0
 if m=='outer_circle':bo=52
 if m=='inner_circle':bi=40
 if m=='outer_axes':ao,bo=51,33
 if m=='inner_axes':ai,bi=39,21
 if m=='inner_shift':ix=1
 if m=='inner_b':ai,bi=40,20 # this is already source axis reductions but not constant normal; change b to 21
 if m=='inner_b':bi=21
 y=-8 if m=='arch_width'else -7;h=16 if m=='arch_width'else 14
 def p(x,z):return V(x,y,z)
 def line(x,z,X,Z):return cq.Edge.makeLine(p(x,z),p(X,Z))
 def ell(a,b,x):
  if m=='polygon':
   pts=[p(x+a*math.cos(math.pi*k/20),10+b*math.sin(math.pi*k/20))for k in range(21)]
   return [cq.Edge.makeLine(u,v)for u,v in zip(pts,pts[1:])]
  return [cq.Edge.makeEllipse(a,b,p(x,10),V(0,-1,0),V(1,0,0),0,180)]
 es=ell(ao,bo,ox)+[line(-ao+ox,10,-ao+ox,0),line(-ao+ox,0,-ai+ix,0),line(-ai+ix,0,-ai+ix,10)]+ell(ai,bi,ix)+[line(ai+ix,10,ai+ix,0),line(ai+ix,0,ao+ox,0),line(ao+ox,0,ao+ox,10)]
 w=cq.Wire.assembleEdges(es);s=cq.Solid.extrudeLinear(w,[],V(0,h,0))
 pads=[(-60,-14,24,28,6),(36,-10,28,20,4)]
 if m=='pad_L_height':pads[0]=(-60,-14,24,28,7)
 if m=='pad_R_height':pads[1]=(36,-10,28,20,5)
 if m=='pad_L_width':pads[0]=(-60,-13,24,26,6)
 if m=='pad_R_width':pads[1]=(36,-11,28,22,4)
 if m=='pad_swap':pads=[(-64,-10,28,20,4),(36,-14,24,28,6)]
 if m=='closed_bottom':s=s.fuse(cq.Solid.makeBox(80,h,4,V(-40,y,0)))
 for x,y0,w,d,z in pads:s=s.fuse(cq.Solid.makeBox(w,d,z,V(x,y0,0)))
 for id,x,y0,rad,z in [('L1',-56,0,2.5,6),('L2',-46,10,2,6),('R1',59,0,3,4)]:
  if m==id+'_missing':continue
  if m=='L2_mirror'and id=='L2':y0=-10
  if m=='L2_shift'and id=='L2':x+=1
  if m=='L1_shift'and id=='L1':x-=1
  if m=='L1_into_arch'and id=='L1':x=-49;z=42
  if m=='R1_shift'and id=='R1':y0=1
  if m=='R1_diameter'and id=='R1':rad=2.5
  if m=='L2_blind'and id=='L2':s=s.cut(cq.Solid.makeCylinder(rad,z+1,V(x,y0,2)));continue
  s=s.cut(cq.Solid.makeCylinder(rad,z+2,V(x,y0,-1)))
 s=s.clean();assert s.isValid()and len(s.Solids())==1,'one actual civil educational body';cq.exporters.export(s,str(path),exportType='STEP')
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(-1,0,0),(0,-1,0)),cut_projection(s,1,0,1,(-1,0,0)),cut_projection(s,0,-46,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0368.step')
