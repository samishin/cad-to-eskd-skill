from pathlib import Path
import math,json,copy
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).resolve().parent
R=json.loads((ROOT/'requirements.json').read_text())
def xy(r,a):a=math.radians(a);return (r*math.cos(a),r*math.sin(a))
def model(path,mutation=None):
 n=copy.deepcopy(R['nominal'])
 for k,v in {'thickness':2.2,'angle':112,'inner_tangent':25,'outer_tangent':49,'inner_bend_r':4.5,'outer_bend_r':4.5,'inner_lip':9,'outer_lip':13}.items():
  if mutation==k:n[k]=v
 for group,k,v in [('hole1','r',33),('hole1','theta',32),('hole1','diameter',6),('hole2','r',41),('hole2','theta',82),('hole2','diameter',7)]:
  if mutation==group+'_'+k:n[group][k]=v
 t,ri,ro,bri,bro,li,lo,a=[n[k] for k in ('thickness','inner_tangent','outer_tangent','inner_bend_r','outer_bend_r','inner_lip','outer_lip','angle')]
 q=math.sqrt(.5);zi=-bri;zo=bro+t
 # Real meridian of constant gauge: two opposite quarter-circle bends, toroidal patches after revolution.
 wire=(cq.Workplane('XZ').moveTo(ri,t).lineTo(ro,t)
       .threePointArc((ro+bro*q,zo-bro*q),(ro+bro,zo))
       .lineTo(ro+bro,zo+lo).lineTo(ro+bro+t,zo+lo).lineTo(ro+bro+t,zo)
       .threePointArc((ro+(bro+t)*q,zo-(bro+t)*q),(ro,0))
       .lineTo(ri,0).threePointArc((ri-bri*q,zi+bri*q),(ri-bri,zi))
       .lineTo(ri-bri,zi-li).lineTo(ri-bri-t,zi-li).lineTo(ri-bri-t,zi)
       .threePointArc((ri-(bri+t)*q,zi+(bri+t)*q),(ri,t)).close())
 solid=wire.revolve(a,(0,0),(0,1)).val()
 for group in ('hole1','hole2'):
  h=n[group];x,y=xy(h['r'],h['theta']);solid=solid.cut(cq.Solid.makeCylinder(h['diameter']/2,t+2,cq.Vector(x,y,-1)))
 solid=solid.clean();assert len(solid.Solids())==1 and solid.isValid()
 cq.exporters.export(solid,str(path));return solid
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,0,0,1,(0,1,0)),hlr(s,(0,0,-1),(1,0,0))
if __name__=='__main__':model(ROOT/'SPURV-0182.step')
