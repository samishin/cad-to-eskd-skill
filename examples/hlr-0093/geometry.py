"""A civil double-groove pulley; exact revolved planar/conical/cylindrical BRep."""
from pathlib import Path
import math,json,copy,sys
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=ROOT.parents[1]/'scripts'
if not SCRIPTS.exists():SCRIPTS=ROOT.parents[2]/'cad-skill-user-work'/'scripts'
assert SCRIPTS.exists(),SCRIPTS
sys.path.append(str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def make_model(path,mutation=None):
    r=copy.deepcopy(R);b,o,k=r['body'],r['bore'],r['keyway'];g=r['grooves']
    for label,i,key in [('g1_start',0,'start_z_mm'),('g2_start',1,'start_z_mm'),('g1_mouth',0,'mouth_width_mm'),('g2_mouth',1,'mouth_width_mm'),('g1_root',0,'root_width_mm'),('g2_root',1,'root_width_mm'),('g1_diameter',0,'root_diameter_mm'),('g2_diameter',1,'root_diameter_mm')]:
        if mutation==label:g[i][key]+=.4
    if mutation=='outer_diameter':b['outer_diameter_mm']+=.5
    if mutation=='width':b['width_mm']+=.4
    if mutation=='edge_chamfer':b['edge_chamfer_mm']+=.2
    if mutation=='bore':o['diameter_mm']+=.4
    if mutation=='bore_chamfer':o['entry_chamfer_mm']+=.2
    if mutation=='key_width':k['width_mm']+=.3
    if mutation=='key_depth':k['opposite_bore_to_floor_mm']+=.3
    ro=b['outer_diameter_mm']/2;h=b['width_mm'];c=b['edge_chamfer_mm'];ri=o['diameter_mm']/2;bc=o['entry_chamfer_mm']
    p=[(ri+bc,0),(ro-c,0),(ro,c)]
    for i,gg in enumerate(g):
        a=gg['start_z_mm'];mw=gg['mouth_width_mm'];rw=gg['root_width_mm'];r0=gg['root_diameter_mm']/2;q=(mw-rw)/2
        if mutation=='unequal_flanks' and i==1:q+=.25
        p.extend([(ro,a),(r0,a+q),(r0,a+q+rw),(ro,a+mw)])
    p.extend([(ro,h-c),(ro-c,h),(ri+bc,h),(ri,h-bc),(ri,bc)])
    solid=cq.Workplane('XZ').polyline(p).close().revolve(360,(0,0),(0,1)).val()
    a=k['opposite_bore_to_floor_mm']-ri;w=k['width_mm'];off=.25 if mutation=='key_offset' else 0
    key=cq.Solid.makeBox(a,w,h+2,V(0,-w/2+off,-1));solid=solid.cut(key).clean()
    if mutation=='shift':solid=solid.translate(V(0,0,.4))
    assert solid.isValid() and len(solid.Solids())==1
    cq.exporters.export(solid,str(path));return solid
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0093.step')
