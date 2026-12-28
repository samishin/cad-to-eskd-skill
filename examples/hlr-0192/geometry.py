"""Planar inclined nominal housing with actual side ribs, no manufacturing assumptions."""
from pathlib import Path
import math,json,sys,copy
import cadquery as cq
ROOT=Path(__file__).resolve().parent
for candidate in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts'):
 if candidate.is_dir():sys.path.insert(1,str(candidate));break
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def face(pts):
 return cq.Face.makeFromWires(cq.Wire.makePolygon([cq.Vector(*p) for p in pts],close=True))
def draft(x,y,w,l,z,h,angle):
 k=h*math.tan(math.radians(angle))
 bottom=[(x,y,z),(x+w,y,z),(x+w,y+l,z),(x,y+l,z)]
 top=[(x+k,y+k,z+h),(x+w-k,y+k,z+h),(x+w-k,y+l-k,z+h),(x+k,y+l-k,z+h)]
 faces=[face(bottom[::-1]),face(top)]+[face([bottom[i],bottom[(i+1)%4],top[(i+1)%4],top[i]]) for i in range(4)]
 return cq.Solid.makeSolid(cq.Shell.makeShell(faces))
def prism(poly,y,w):
 f=face([(x,y,z) for x,z in poly]);return cq.Solid.extrudeLinear(f.outerWire(),[],cq.Vector(0,w,0))
def make_model(path,mutation=None):
 r=copy.deepcopy(R);b,o,p=[r[k] for k in ('base','body','pad')]
 changes={'base_x':(b,'x',.5),'base_y':(b,'y',.5),'base_h':(b,'height',.3),'base_angle':(b,'inward_angle_deg',.5),'body_x':(o,'x0',.3),'body_y':(o,'y0',.3),'body_width':(o,'width',.3),'body_length':(o,'length',.3),'body_h':(o,'height',.3),'body_angle':(o,'inward_angle_deg',.5),'pad_x':(p,'x0',.3),'pad_y':(p,'y0',.3),'pad_width':(p,'width',.3),'pad_length':(p,'length',.3),'pad_h':(p,'height',.3)}
 if mutation in changes:q,k,v=changes[mutation];q[k]+=v
 z=b['height'];top=z+o['height'];H=top+p['height'];t=math.tan(math.radians(o['inward_angle_deg']))
 s=draft(0,0,b['x'],b['y'],0,z,b['inward_angle_deg']).fuse(draft(o['x0'],o['y0'],o['width'],o['length'],z,o['height'],o['inward_angle_deg']))
 s=s.fuse(cq.Solid.makeBox(p['width'],p['length'],p['height'],cq.Vector(p['x0'],p['y0'],top)))
 for q in r['ribs']:
  i=q['id'];x=q['toe_x']+(.3 if mutation==f'rib{i}_toe' else 0);y=q['y0']+(.3 if mutation==f'rib{i}_y' else 0);w=q['width_y']+(.3 if mutation==f'rib{i}_width' else 0);h=q['height']+(.3 if mutation==f'rib{i}_height' else 0)
  wall=o['x0'] if i==1 else o['x0']+o['width'];tip=wall+(1 if i==1 else -1)*h*t
  poly=[(x,z),(wall,z),(tip,z+h)]
  s=s.fuse(prism(poly,y,w))
 for q in r['holes']:
  i=q['id'];x,y=q['xy'];x+=.3 if mutation==f'hole{i}_x' else 0;y+=.3 if mutation==f'hole{i}_y' else 0
  d=q['diameter']+(.3 if mutation==f'hole{i}_d' else 0);dep=q['depth']+(.3 if mutation==f'hole{i}_depth' else 0)
  s=s.cut(cq.Solid.makeCylinder(d/2,dep+1,cq.Vector(x,y,H-dep)))
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path));return s
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,29,-1,(1,0,0)),cut_projection(s,1,41,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0192.step')
