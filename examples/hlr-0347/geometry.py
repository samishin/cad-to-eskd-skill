"""Civil educational exact normal-offset panel; true cylinders and toroidal caps, no forming process."""
from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def flat_section(lr,rr,ll,rl):
 def p(y,z):return V(0,y,z)
 E=cq.Edge;line=lambda a,b:E.makeLine(p(*a),p(*b));arc=lambda a,m,b:E.makeThreePointArc(p(*a),p(*m),p(*b));k=math.sqrt(.5)
 lo,li=lr+1,lr-1;ro,ri=rr+1,rr-1
 e=[line((0,1),(90,1)),arc((90,1),(90+ro*k,-rr+ro*k),(90+ro,-rr)),line((90+ro,-rr),(90+ro,-rr-rl)),line((90+ro,-rr-rl),(90+ri,-rr-rl)),line((90+ri,-rr-rl),(90+ri,-rr)),arc((90+ri,-rr),(90+ri*k,-rr+ri*k),(90,-1)),line((90,-1),(0,-1)),arc((0,-1),(-li*k,-lr+li*k),(-li,-lr)),line((-li,-lr),(-li,-lr-ll)),line((-li,-lr-ll),(-lo,-lr-ll)),line((-lo,-lr-ll),(-lo,-lr)),arc((-lo,-lr),(-lo*k,-lr+lo*k),(0,1))]
 return cq.Solid.extrudeLinear(cq.Wire.assembleEdges(e),[],V(150,0,0))
def bump(x0,x1,y0,sign=1,a=5,midr=3,m=None):
 # True normal offset profile: top radii r+1/r-1; bottom inverse. Exact tangent arcs by common z center.
 rt,rb=midr+sign,midr-sign;zbase=sign;zcrest=2*midr+sign;outer=a+2*midr;k=math.sqrt(.5);E=cq.Edge
 def profile(p,half=False):
  line=lambda a,b:E.makeLine(p(*a),p(*b));arc=lambda a,m,b:E.makeThreePointArc(p(*a),p(*m),p(*b))
  def side(s):
   # crown→foot; actual opposing curvature transitions, shared tangent vertical.
   a0=(s*a,zcrest);b0=(s*(a+rt),midr);c0=(s*outer,zbase)
   if m=='chord':return [line(a0,b0),line(b0,c0)]
   return [arc(a0,(s*(a+rt*k),midr+rt*k),b0),arc(b0,(s*(outer-rb*k),midr-rb*k),c0)]
  if half:e=[line((0,zbase),(0,zcrest)),line((0,zcrest),(a,zcrest))]+side(1)+[line((outer,zbase),(0,zbase))]
  else:
   # wire order unimportant: assembleEdges forms continuous loop.
   e=side(-1)+[line((-outer,zbase),(outer,zbase))]+side(1)+[line((-a,zcrest),(a,zcrest))]
  return cq.Wire.assembleEdges(e)
 barrel=cq.Solid.extrudeLinear(profile(lambda d,z:V(x0,y0+d,z)),[],V(x1-x0,0,0))
 caps=[]
 for xc in (x0,x1):caps.append(cq.Solid.revolve(profile(lambda d,z:V(xc+d,y0,z),True),[],360,V(xc,y0,0),V(xc,y0,1)))
 return barrel.fuse(*caps).clean()
def build_solid(m=None):
 lr,rr,ll,rl=4,6,12,20;x0,x1,y=40,110,45;a=5;midr=3
 if m=='flange_width_swap':ll,rl=rl,ll
 if m=='flange_mirror':lr,rr,ll,rl=rr,lr,rl,ll
 if m=='left_radius':lr=4.5
 if m=='right_radius':rr=6.5
 if m=='left_width':ll=13
 if m=='right_width':rl=21
 if m=='rib_shift_X':x0+=2;x1+=2
 if m=='rib_shift_Y':y+=2
 if m=='rib_length':x1=112
 if m=='crown_radius':a=5.5
 if m=='rib_height':midr=3.25
 s=flat_section(lr,rr,ll,rl);top=bump(x0,x1,y,1,a,midr,'chord' if m=='chord' else None);bottom=bump(x0,x1,y,-1,a,midr,'chord' if m=='chord' else None)
 if m!='missing_rib':
  s=s.fuse(top)
  if m!='solid_boss':
   if m=='vertical_offset':bottom=top.translate((0,0,-2))
   if m=='bottom_shift':bottom=bottom.translate((0.3,0,0))
   if m=='bottom_raise':bottom=bottom.translate((0,0,.2))
   s=s.cut(bottom)
 if m=='crown_hole':s=s.cut(cq.Solid.makeCylinder(1,20,V(75,45,-5)))
 s=s.clean();return s
def model(path,m=None):
 s=build_solid(m);assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,0,20,1,(0,1,0)),cut_projection(s,0,75,-1,(0,-1,0)),cut_projection(s,1,45,-1,(1,0,0))
if __name__=='__main__':model(ROOT/'SPURV-0347.step')
