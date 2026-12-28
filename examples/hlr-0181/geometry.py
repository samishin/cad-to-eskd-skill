"""Civil educational body: asymmetric opposing rounded pockets and open inclined top."""
from pathlib import Path
import math,json,sys,copy
import cadquery as cq
ROOT=Path(__file__).resolve().parent
for candidate in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts'):
 if candidate.is_dir():sys.path.insert(1,str(candidate));break
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def prism(points,y0,y1):
 wire=cq.Wire.makePolygon([cq.Vector(x,y0,z) for x,z in points],close=True)
 return cq.Solid.extrudeLinear(wire,[],cq.Vector(0,y1-y0,0))
def rounded(p,y0,y1):
 x0,z0=p['x'],p['z'];x1,z1=x0+p['width'],z0+p['height'];r=p['radius'];k=r/math.sqrt(2)
 # Construct circular corner arcs in XZ plane, world coordinates, then extrude along Y.
 V=lambda x,z:cq.Vector(x,y0,z)
 pts=[(x0+r,z0),(x1-r,z0),(x1,z0+r),(x1,z1-r),(x1-r,z1),(x0+r,z1),(x0,z1-r),(x0,z0+r)]
 mids=[(x1-r+k,z0+r-k),(x1-r+k,z1-r+k),(x0+r-k,z1-r+k),(x0+r-k,z0+r-k)]
 edges=[]
 for i in range(8):
  a,b=V(*pts[i]),V(*pts[(i+1)%8])
  edges.append(cq.Edge.makeLine(a,b) if i%2==0 else cq.Edge.makeThreePointArc(a,V(*mids[i//2]),b))
 return cq.Solid.extrudeLinear(cq.Wire.assembleEdges(edges),[],cq.Vector(0,y1-y0,0))
def make_model(path,mutation=None):
 r=copy.deepcopy(R);b,p,q=r['body'],r['front_pocket'],r['rear_pocket'];v=r['vertical_holes'];m=r['side_holes']
 changes={'body_x':(b,'x',.5),'body_y':(b,'y',.5),'body_height':(b,'height',.5),'ramp_start':(b,'ramp_start_x',.5),'ramp_angle':(b,'ramp_angle_deg',1)}
 for key,data in [('front',p),('rear',q)]:
  for k in ('x','z','width','height','radius','depth'):changes[key+'_'+k]=(data,k,.5)
 for i in range(2):
  changes[f'vertical{i+1}_d']=(v[i],'diameter',.5);changes[f'blind{i+3}_d']=(m[i],'diameter',.5);changes[f'blind{i+3}_depth']=(m[i],'depth',.5)
 if mutation in changes:k,key,d=changes[mutation];k[key]+=d
 for label,arr,i,j in [('vertical1_shift',v,0,1),('vertical2_shift',v,1,0),('blind3_shift',m,0,0),('blind4_shift',m,1,1)]:
  if mutation==label:arr[i]['xy' if label.startswith('vertical') else 'xz'][j]+=.5
 if mutation=='reversed_radii':p['radius'],q['radius']=q['radius'],p['radius']
 L,W,H,a=b['x'],b['y'],b['height'],b['ramp_angle_deg'];x=b['ramp_start_x'];z=H-(L-x)*math.tan(math.radians(a))
 s=prism([(0,0),(L,0),(L,z),(x,H),(0,H)],0,W)
 s=s.cut(rounded(p,-1,p['depth']),rounded(q,W-q['depth'],W+1))
 for d in v:
  x,y=d['xy'];s=s.cut(cq.Solid.makeCylinder(d['diameter']/2,H+1,cq.Vector(x,y,0)))
 for d in m:
  x,z=d['xz'];front=d['side']=='front';yy=p['depth'] if front else W-q['depth'];sign=1 if front else -1
  s=s.cut(cq.Solid.makeCylinder(d['diameter']/2,d['depth']+.1,cq.Vector(x,yy-.1*sign,z),cq.Vector(0,sign,0)))
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path));return s
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,1,0),(-1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,0,30,1,(0,1,0)),cut_projection(s,0,38,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0181.step')
