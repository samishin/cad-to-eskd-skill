from pathlib import Path
import math,json,copy
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).resolve().parent
R=json.loads((ROOT/'requirements.json').read_text())
def model(path,mutation=None):
 n=copy.deepcopy(R['nominal'])
 for k,v in {'length':79,'left_diameter':29,'left_length':19,'triangle_length':25,'right_diameter':25,'chamfer_left':1.5,'chamfer_right':1.5}.items():
  if mutation==k:n[k]=v
 if mutation=='tri_width':n['triangle_vertices'][0][0]=-17
 if mutation=='tri_height':n['triangle_vertices'][2][1]=21
 if mutation=='tri_shift':n['triangle_vertices']=[[y,z+1] for y,z in n['triangle_vertices']]
 if mutation=='tri_flip':n['triangle_vertices']=[[y,-z] for y,z in n['triangle_vertices']]
 if mutation=='tri_tip':n['triangle_vertices'][2][0]=1
 for key,k,v in [('groove','x_start',50),('groove','width',5),('groove','diameter',21),('blind','diameter',11),('blind','depth',21),('blind','counterbore_diameter',17),('blind','counterbore_depth',6)]:
  if mutation==key+'_'+k:n[key][k]=v
 L=n['length'];a=n['left_length'];b=a+n['triangle_length'];r=n['left_diameter']/2;rr=n['right_diameter']/2;cl=n['chamfer_left'];cr=n['chamfer_right']
 V=cq.Vector;d=V(1,0,0)
 def cyl(r,x,l,y=0,z=0):return cq.Solid.makeCylinder(r,l,V(x,y,z),d)
 s=cq.Solid.makeCone(r-cl,r,cl,V(0,0,0),d).fuse(cyl(r,cl,a-cl))
 q=cq.Workplane('YZ').workplane(offset=a).polyline(n['triangle_vertices']).close().extrude(n['triangle_length']).val()
 s=s.fuse(q).fuse(cyl(rr,b,L-b-cr)).fuse(cq.Solid.makeCone(rr,rr-cr,cr,V(L-cr,0,0),d)).clean()
 g=n['groove'];s=s.cut(cyl(rr+2,g['x_start'],g['width']).cut(cyl(g['diameter']/2,g['x_start'],g['width'])))
 h=n['blind'];y=1 if mutation=='bore_offset' else 0
 if mutation=='bore_other_end':
  s=s.cut(cyl(h['diameter']/2,-1,h['depth']+1,y)).cut(cyl(h['counterbore_diameter']/2,-1,h['counterbore_depth']+1,y))
 else:s=s.cut(cyl(h['diameter']/2,L-h['depth'],h['depth']+1,y)).cut(cyl(h['counterbore_diameter']/2,L-h['counterbore_depth'],h['counterbore_depth']+1,y))
 s=s.clean();assert len(s.Solids())==1 and s.isValid();cq.exporters.export(s,str(path));return s
def views(s):
 return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,0,30,1,(0,1,0)),hlr(s,(1,0,0),(0,1,0))
if __name__=='__main__':model(ROOT/'SPURV-0184.step')
