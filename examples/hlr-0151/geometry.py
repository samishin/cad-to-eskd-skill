"""Civil educational fixture housing with real intersecting blind pockets and open cylindrical saddle."""
from pathlib import Path
import copy,json,sys,math
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    k=copy.deepcopy(R);p=k['block'];v=k['vertical_pocket'];h=k['horizontal_pocket'];a=k['saddle'];m=k['mount']
    if mutation=='length':p['length']+=.3
    if mutation=='width':p['width']+=.3
    if mutation=='height':p['height']+=.3
    if mutation=='v_x':v['center'][0]+=.4
    if mutation=='v_y':v['center'][1]+=.4
    if mutation=='v_d':v['diameter']+=.4
    if mutation=='v_depth':v['depth']+=.4
    if mutation=='h_y':h['center_yz'][0]+=.4
    if mutation=='h_z':h['center_yz'][1]+=.4
    if mutation=='h_d':h['diameter']+=.4
    if mutation=='h_depth':h['depth_x']+=.4
    if mutation=='no_intersection':h['depth_x']=15
    if mutation=='saddle_x':a['center_x']+=.4
    if mutation=='saddle_r':a['radius']+=.4
    if mutation=='saddle_depth':a['depth']+=.4
    if mutation=='mount_x':m['center'][0]+=.4
    if mutation=='mount_y':m['center'][1]+=.4
    if mutation=='mount_d':m['diameter']+=.4
    if mutation=='cb_d':m['counterbore_diameter']+=.4
    if mutation=='cb_depth':m['counterbore_depth']+=.4
    H=p['height'];s=cq.Solid.makeBox(p['length'],p['width'],H)
    x,y=v['center'];s=s.cut(cq.Solid.makeCylinder(v['diameter']/2,v['depth']+1,cq.Vector(x,y,H-v['depth']),cq.Vector(0,0,1)))
    y,z=h['center_yz'];s=s.cut(cq.Solid.makeCylinder(h['diameter']/2,h['depth_x']+1,cq.Vector(-1,y,z),cq.Vector(1,0,0)))
    z=H+a['radius']-a['depth'];s=s.cut(cq.Solid.makeCylinder(a['radius'],p['width']+2,cq.Vector(a['center_x'],-1,z),cq.Vector(0,1,0)))
    x,y=m['center'];s=s.cut(cq.Solid.makeCylinder(m['diameter']/2,H+2,cq.Vector(x,y,-1),cq.Vector(0,0,1)))
    z=0 if mutation=='cb_side' else H-m['counterbore_depth']
    s=s.cut(cq.Solid.makeCylinder(m['counterbore_diameter']/2,m['counterbore_depth']+(0 if mutation=='cb_side' else 1),cq.Vector(x,y,z),cq.Vector(0,0,1))).clean()
    if mutation=='shift':s=s.translate(cq.Vector(.2,0,0))
    assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def views(s):
    return [hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(-1,0,0),(0,-1,0)),cut_projection(s,1,35,-1,(1,0,0)),cut_projection(s,0,30,1,(0,1,0)),cut_projection(s,1,12,-1,(1,0,0))]
if __name__=='__main__':make_model(ROOT/'SPURV-0151.step')
