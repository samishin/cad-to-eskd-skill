"""Actual civil educational one-solid base, two independent true windows, two tapered longitudinal integral ribs."""
from pathlib import Path
import math,json,sys
import cadquery as cq
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
V=cq.Vector
def model(path,mut=''):
 s=cq.Solid.makeBox(130+(mut=='base_length'),80+(mut=='base_width'),8+(mut=='base_thickness'))
 if mut!='no_W1':
  x,y=37+(mut=='W1_x'),40+(mut=='W1_y');r=12+(.5 if mut=='W1_radius' else 0);z=1 if mut=='W1_blind' else -1
  s=s.cut(cq.Solid.makeCylinder(r,9-z,V(x,y,z)))
 if mut!='no_W2':
  x,y=76+(mut=='W2_x'),27+(mut=='W2_y');dx=36+(mut=='W2_length');dy=26+(mut=='W2_width');z=1 if mut=='W2_blind' else -1
  if mut=='W2_round':s=s.cut(cq.Solid.makeCylinder(math.sqrt(36*26/math.pi),10,V(94,40,-1)))
  else:s=s.cut(cq.Solid.makeBox(dx,dy,9-z,V(x,y,z)))
 for i,(x,y) in enumerate(((8,7),(122,7),(8,73),(122,73))):
  if mut=='no_hole'+str(i):continue
  if mut=='hole_shift'+str(i):x+=1
  s=s.cut(cq.Solid.makeCylinder(3+(.5 if mut=='hole_diameter' and i==0 else 0),10,V(x,y,-1)))
 for i,(x0,x1,y,a,b,h) in enumerate(((12,118,12,3,5,9),(20,112,68,8,6,11)),1):
  k='R'+str(i)
  if mut=='no_'+k:continue
  if mut==k+'_reverse':a,b=b,a
  if mut==k+'_constant':a=b=(a+b)/2
  if mut==k+'_shift_y':y+=1
  if mut==k+'_start':x0+=1
  if mut==k+'_end':x1-=1
  if mut==k+'_height':h+=1
  if mut==k+'_width1':a+=1
  if mut==k+'_width2':b+=1
  poly=[V(x0,y-a/2,8),V(x1,y-b/2,8),V(x1,y+b/2,8),V(x0,y+a/2,8)]
  wire=cq.Wire.makePolygon(poly+[poly[0]])
  rib=cq.Solid.extrudeLinear(wire,[],V(0,0,h))
  s=s.fuse(rib).clean()
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
def read(path):
 ss=cq.importers.importStep(str(path)).vals();assert len(ss)==1 and ss[0].isValid() and len(ss[0].Solids())==1;return ss[0].Solids()[0]
def views(s):
 return {'F':hlr(s,(0,-1,0),(1,0,0)), 'T':hlr(s,(0,0,1),(1,0,0)),
         'A':cut_projection(s,0,37,1,(0,1,0)), 'B':cut_projection(s,0,94,1,(0,1,0)),
         'C':cut_projection(s,1,12,-1,(1,0,0)), 'D':cut_projection(s,1,68,-1,(1,0,0))}
if __name__=='__main__':model(ROOT/'SPURV-0342.step')
