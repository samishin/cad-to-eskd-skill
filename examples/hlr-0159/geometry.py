"""Civil educational polygonal adapter; separate transverse channels and two opposite blind mounts."""
from pathlib import Path
import copy,json,sys,math
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    k=copy.deepcopy(R);f=k['flange'];b=k['body'];s0=k['flat_step'];k1,k2=k['channels'];m1,m2=k['mounts'];L=k['length']
    if mutation=='length':L+=.3
    if mutation=='flange_length':f['length']+=.3
    if mutation=='flange_corner':f['vertices_yz'][2][0]+=.4
    if mutation=='body_corner':b['vertices_yz'][4][1]+=.4
    if mutation=='step_x':s0['start_x']+=.3
    if mutation=='step_z':s0['floor_z']+=.3
    if mutation=='channel1_x':k1['center_xz'][0]+=.4
    if mutation=='channel1_z':k1['center_xz'][1]+=.4
    if mutation=='channel1_d':k1['diameter']+=.3
    if mutation=='channel2_x':k2['center_xy'][0]+=.4
    if mutation=='channel2_y':k2['center_xy'][1]+=.4
    if mutation=='channel2_d':k2['diameter']+=.3
    if mutation=='channel1_blind':end=15
    else:end=65
    if mutation=='mount1_y':m1['center_yz'][0]+=.4
    if mutation=='mount1_z':m1['center_yz'][1]+=.4
    if mutation=='mount1_depth':m1['depth']+=.4
    if mutation=='mount1_d':m1['diameter']+=.3
    if mutation=='mount2_y':m2['center_yz'][0]+=.4
    if mutation=='mount2_depth':m2['depth']+=.4
    if mutation=='mount2_d':m2['diameter']+=.3
    if mutation=='cb_d':m2['counterbore_diameter']+=.3
    if mutation=='cb_depth':m2['counterbore_depth']+=.3
    def prism(v,a,b):return cq.Workplane('YZ',origin=(a,0,0)).polyline(v).close().extrude(b-a).val()
    s=prism(f['vertices_yz'],0,f['length']).fuse(prism(b['vertices_yz'],f['length'],L)).clean()
    s=s.cut(cq.Solid.makeBox(L-s0['start_x']+1,60,30,cq.Vector(s0['start_x'],-30,s0['floor_z'])))
    x,z=k1['center_xz'];s=s.cut(cq.Solid.makeCylinder(k1['diameter']/2,end,cq.Vector(x,-21,z),cq.Vector(0,1,0)))
    x,y=k2['center_xy'];s=s.cut(cq.Solid.makeCylinder(k2['diameter']/2,50,cq.Vector(x,y,-20),cq.Vector(0,0,1)))
    y,z=m1['center_yz'];s=s.cut(cq.Solid.makeCylinder(m1['diameter']/2,m1['depth']+1,cq.Vector(-1,y,z),cq.Vector(1,0,0)))
    y,z=m2['center_yz'];s=s.cut(cq.Solid.makeCylinder(m2['diameter']/2,m2['depth']+1,cq.Vector(L+1,y,z),cq.Vector(-1,0,0)))
    s=s.cut(cq.Solid.makeCylinder(m2['counterbore_diameter']/2,m2['counterbore_depth']+1,cq.Vector(L+1,y,z),cq.Vector(-1,0,0))).clean()
    if mutation=='mirror':s=s.mirror('XZ')
    if mutation=='shift':s=s.translate(cq.Vector(0,0,.2))
    assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def views(s):
    return [hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(1,0,0),(0,1,0)),cut_projection(s,0,8,1,(0,1,0)),cut_projection(s,0,50,1,(0,1,0)),cut_projection(s,1,-12,-1,(1,0,0)),cut_projection(s,1,12,1,(-1,0,0))]
if __name__=='__main__':make_model(ROOT/'SPURV-0159.step')
