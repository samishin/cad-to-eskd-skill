"""Actual circular-arc Reuleaux outline; no motion or load calculations."""
from pathlib import Path
import math,json,sys,copy
import cadquery as cq
ROOT=Path(__file__).resolve().parent
for candidate in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts'):
 if candidate.is_dir():sys.path.insert(1,str(candidate));break
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
 r=copy.deepcopy(R);o=r['outline'];holes=r['holes'];L=o['side_mm'];H=o['thickness_mm']
 if mutation=='side':L+=.5
 if mutation=='thickness':H+=.3
 A=(-L/2,0);B=(L/2,0);C=(0,L*math.sqrt(3)/2)
 mid0=(0,C[1]-L+(.4 if mutation=='arc0' else 0))
 mid1=(-L/2+L*math.sqrt(3)/2,L/2+(.4 if mutation=='arc1' else 0))
 mid2=(L/2-L*math.sqrt(3)/2,L/2+(.4 if mutation=='arc2' else 0))
 if mutation=='vertex':C=(.4,C[1])
 s=(cq.Workplane('XY').moveTo(*A).threePointArc(mid0,B).threePointArc(mid1,C).threePointArc(mid2,A).close().extrude(H)).val()
 for h in holes:
  i=h['id'];x,y=h['xy'];d=h['diameter'];offset=.3 if mutation==f'hole{i}_x' else 0;x+=offset
  if mutation==f'hole{i}_y':y+=.3
  if mutation==f'hole{i}_d':d+=.3
  s=s.cut(cq.Solid.makeCylinder(d/2,H+2,cq.Vector(x,y,-1)))
  if i==1:
   D=h['counterbore']+(.4 if mutation=='cb_d' else 0);dep=h['depth']+(.3 if mutation=='cb_depth' else 0)
   if mutation=='cb_offset':x+=.4
   z=H-dep if mutation=='cb_top' else -1
   s=s.cut(cq.Solid.makeCylinder(D/2,dep+(0 if mutation=='cb_top' else 1),cq.Vector(x,y,z)))
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path));return s
def views(s):
 return hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,0,-1),(-1,0,0)),cut_projection(s,1,20,-1,(1,0,0)),cut_projection(s,1,9,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0187.step')
