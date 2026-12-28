"""Actual civil educational model; planar exact draft, no forming process."""
from pathlib import Path
import json,math,hashlib,copy
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def face(points):return cq.Face.makeFromWires(cq.Wire.makePolygon([V(*p) for p in points],close=True))
def model(path,m=None):
 q=copy.deepcopy(R);s=q['shell'];k=math.tan(math.radians(s['face_draft_deg']));t=s['wall_normal_thickness']*math.sqrt(1+k*k)
 if m=='draft':k=math.tan(math.radians(3));t=s['wall_normal_thickness']*math.sqrt(1+k*k)
 if m=='horizontal_thickness':t=3
 if m=='floor':s['floor_thickness']=4
 if m=='BA_shift':q['bosses'][0]['center_xy']=[-30,-18]
 if m=='BB_shift':q['bosses'][1]['center_xy']=[28,16]
 if m=='BA_depth':q['bosses'][0]['blind_bore_floor_z']=6
 if m=='BB_depth':q['bosses'][1]['blind_bore_floor_z']=8
 if m=='BA_cone':q['bosses'][0]['top_radius']=8.5
 if m=='R1_shift':q['ribs'][0]['fixed_other_axis_center']=2
 if m=='R2_shift':q['ribs'][1]['fixed_other_axis_center']=-21
 if m=='R3_shift':q['ribs'][2]['fixed_other_axis_center']=-23
 if m=='R3_thickness':q['ribs'][2]['thickness']=3
 def half(ax,z,inner=False):return s['bottom_half_'+ax]+k*z-(t if inner else 0)
 def frustum(z0,z1,inner=False):
  def lp(z):x,y=half('x',z,inner),half('y',z,inner);return [(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
  low,high=lp(z0),lp(z1);fs=[face(low[::-1]),face(high)]
  for i in range(4):j=(i+1)%4;fs.append(face([low[i],low[j],high[j],high[i]]))
  solid=cq.Solid.makeSolid(cq.Shell.makeShell(fs));assert solid.isValid() and solid.Volume()>0;return solid
 z0=s['floor_thickness'];z1=s['z_open'];body=frustum(0,z1).cut(frustum(z0,z1+.5,True))
 for r in q['ribs']:
  axis=r['wall'][0];sign=-1 if r['wall'][1]=='-' else 1;z=r['wall_top_z'];offset=r['fixed_other_axis_center']-r['thickness']/2
  p=[(sign*half(axis,z0,True),z0),(r['floor_tip'],z0),(sign*half(axis,z,True),z)]
  f=face([(x,offset,z) for x,z in p]) if axis=='x' else face([(offset,y,z) for y,z in p])
  rib=cq.Solid.extrudeLinear(f.outerWire(),[],V(0,r['thickness'],0) if axis=='x' else V(r['thickness'],0,0));body=body.fuse(rib)
 for b in q['bosses']:
  x,y=b['center_xy'];lo=b['base_z'];hi=b['top_z'];rad=b['base_radius'];srad=b['top_radius'];cone=cq.Solid.makeCone(rad,srad,hi-lo,V(x,y,lo)) if rad!=srad else cq.Solid.makeCylinder(rad,hi-lo,V(x,y,lo))
  body=body.fuse(cone);floor=b['blind_bore_floor_z'];body=body.cut(cq.Solid.makeCylinder(b['blind_bore_radius'],hi-floor+.5,V(x,y,floor)))
 body=body.clean();assert body.isValid() and len(body.Solids())==1,'one valid shell solid';cq.exporters.export(body,str(path),exportType='STEP')
def views(s):
 return (hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,-15,-1,(1,0,0)),cut_projection(s,1,16,-1,(1,0,0)),cut_projection(s,1,-2,-1,(1,0,0)),cut_projection(s,1,-18,-1,(1,0,0)),cut_projection(s,0,-20,-1,(0,-1,0)))
if __name__=='__main__':model(ROOT/'SPURV-0355.step')
