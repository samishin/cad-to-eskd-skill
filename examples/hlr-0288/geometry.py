from pathlib import Path
import math,json,hashlib,sys
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.append(str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector;R=json.loads((ROOT/'requirements.json').read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def box(x,y,z0,z1):return cq.Solid.makeBox(x,y,z1-z0,V(-x/2,-y/2,z0))
def rectangle_wire(x,y,z):
 p=[V(-x/2,-y/2,z),V(x/2,-y/2,z),V(x/2,y/2,z),V(-x/2,y/2,z)];return cq.Wire.makePolygon(p+[p[0]])
def draft_body(angle=5):
 # Four analytic planar halfspace trims, rather than a B-spline ruled loft.
 # Start from an enclosing prism and cut four exterior wedges. Same exact
 # authored draft plane in both independently declared states.
 s=box(100,80,6,38);k=math.tan(math.radians(angle))
 def wedge(h):
  pts=[V(h,-60,6),V(h-32*k,-60,38),V(70,-60,38),V(70,-60,6)]
  return cq.Solid.extrudeLinear(cq.Wire.makePolygon(pts+[pts[0]]),[],V(0,120,0))
 for h,az in ((44,0),(44,180),(32,90),(32,270)):
  s=s.cut(wedge(h).rotate(V(0,0,0),V(0,0,1),az))
 return s.clean()
def cavity(z0,z1,r=4,x=50,y=34):
 return cq.Workplane("XY",origin=(0,0,z0)).placeSketch(cq.Sketch().rect(x,y).vertices().fillet(r)).extrude(z1-z0).val()
def state(kind,mut=None):
 # Individually declared geometry states; no stock reconstruction from finish STEP.
 assert kind in ('FIN','RAW')
 z0,z1=R['finished_state']['lower_flange_z_mm'][0],R['finished_state']['upper_flange_z_mm'][1]
 if kind=='RAW':z0,z1=R['raw_state']['lower_flange_z_mm'][0],R['raw_state']['upper_flange_z_mm'][1]
 if mut=='swap_stock':z0,z1=-3.5,46
 if mut=='lower_stock':z0=-2.5
 if mut=='upper_stock':z1=47
 if mut=='no_lower_stock':z0=0
 if mut=='no_upper_stock':z1=44
 if mut=='shift_state':z0+=1;z1+=1
 if mut=='finish_as_raw':z0,z1=0,44
 if mut=='raw_as_finish':z0,z1=-2,47.5
 body=draft_body(4 if mut=='wrong_draft' else -5 if mut=='reverse_draft' else 5)
 f1=box(104 if mut!='extra_side_stock' else 105,76,z0,6)
 f2=box(94 if mut!='wrong_top_width' else 95,74,38,z1)
 s=f1.fuse(body,f2)
 s=s.cut(cavity(z0-1,z1+1,3 if mut=='wrong_cavity_R' else 4,49 if mut=='wrong_cavity_size' else 50))
 for x in (-48,48):
  xx=x+1 if mut=='bottom_hole_shift' else x
  if mut!='missing_bottom_holes':s=s.cut(cq.Solid.makeCylinder(2.5 if mut!='bottom_hole_d' else 3,6-z0+.1,V(xx,0,z0-.05)))
 for y in (-33,33):
  yy=y+1 if mut=='upper_hole_shift' else y
  if mut!='missing_upper_holes':s=s.cut(cq.Solid.makeCylinder(2.5 if mut!='upper_hole_d' else 3,z1-38+.1,V(0,yy,37.95)))
 if mut=='hidden_stock':
  s=s.fuse(cq.Solid.makeBox(2,10,8,V(43,-5,9)))
 if mut=='extra_hole':
  s=s.cut(cq.Solid.makeCylinder(2,7,V(37,20,z0-.5)))
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 return s
def model(path,kind,mut=None):cq.exporters.export(state(kind,mut),str(path),exportType='STEP')
def read(path):
 xs=cq.importers.importStep(str(path)).vals();assert len(xs)==1 and xs[0].isValid() and len(xs[0].Solids())==1
 return xs[0].Solids()[0]
def views(s):
 return hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(1,0,0)),hlr(s,(0,-1,0),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,0,0,1,(0,1,0))
if __name__=='__main__':
 model(ROOT/'SPURV-0288.step','FIN');model(ROOT/'RAW-0288.step','RAW')
