"""Civilian exhibition geometry, no performance, load or manufacturing claim."""
import cadquery as cq,json,math
from pathlib import Path
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def blank(mut=''):
 r=19;phase=15 if mut=='hex_rotate' else 0
 pts=[(r*math.cos(math.radians(phase+60*i)),r*math.sin(math.radians(phase+60*i))) for i in range(6)]
 return cq.Workplane('XY').polyline(pts).close().extrude(8).val().fuse(cq.Solid.makeCylinder(11,48,V(0,0,8))).clean()
def make_model(path,mut=''):
 s=blank(mut)
 if mut!='no_slot':
  s=s.cut(cq.Solid.makeBox(15 if mut=='slot_blind' else 30,6,19 if mut=='slot_closed' else 22,V(-15,-2 if mut=='slot_shift' else -3,34)))
 if mut!='no_root':
  s=s.cut(cq.Solid.makeCylinder(4 if mut=='root_radius' else 5,30,V(-15,1 if mut=='root_y' else 0,25 if mut=='root_disjoint' else 36 if mut=='root_z' else 34),V(1,0,0)))
 if mut!='no_head':
  s=s.cut(cq.Solid.makeCylinder(3,3 if mut=='blind_depth' else 12 if mut=='blind_through' else 4,V(-8 if mut=='blind_mirror' else 8,0,0)))
 s=s.clean();assert s.isValid() and len(s.Solids())==1
 cq.exporters.export(s,str(path),exportType='STEP')
def read_model(path):
 got=cq.importers.importStep(str(path)).vals();assert len(got)==1 and got[0].isValid() and len(got[0].Solids())==1
 return got[0].Solids()[0]
def views(s):
 g=dict(F=hlr(s,(1,0,0),(0,1,0)),S=hlr(s,(0,-1,0),(1,0,0)),D=hlr(s,(0,0,-1),(1,0,0)),A=cut_projection(s,0,0,1,(0,1,0)),B=cut_projection(s,1,0,-1,(1,0,0)),C=cut_projection(s,2,36,1,(1,0,0)))
 # The bottom face occludes all rear arcs outside the blind mouth. OCC HLR
 # sometimes projects two rear cylinder fragments there; prove actual near-face material.
 d=g['D'];false=[row for row in d['sharp'] if len(row)>2 and max(math.dist(p,(8,0)) for p in row)>3.01]
 assert len(false)==2
 for row in false:
  for x,y in row:
   if math.dist((x,y),(8,0))>3.01:assert s.isInside(V(x,-y,.1),1e-7)
 d['false_rear']=false;d['sharp']=[row for row in d['sharp'] if row not in false]
 # Complete root arc is already represented by exact radius5 paths. Remove only
 # coincident fragments, not alternate silhouette or a distinct visible edge.
 for k,keep in [('F',64),('A',126)]:
  q=g[k] if k=='F' else g[k]['full'];radial=[row for row in q['sharp'] if len(row)>2 and max(abs(math.dist(p,(0,34))-5) for p in row)<1e-5]
  good=[row for row in radial if len(row)==keep];assert len(good)==(2 if k=='F' else 1)
  q['coincident_arc_fragments']=[row for row in radial if row not in good]
  q['sharp']=[row for row in q['sharp'] if row not in q['coincident_arc_fragments']]
 return g
if __name__=='__main__':make_model(ROOT/'SPURV-0394.step')
