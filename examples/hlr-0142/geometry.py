"""Civil educational C-ring: two inequivalent ears and a real one-sided hole chamfer."""
from pathlib import Path
import copy,json,sys,math
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    k=copy.deepcopy(R['ring']);a,b=copy.deepcopy(R['ears'])
    if mutation=='outer':k['outer_radius']+=.3
    if mutation=='inner':k['inner_radius']+=.3
    if mutation=='thickness':k['thickness']+=.2
    if mutation=='gap':k['gap_width']=6.4
    if mutation=='ear1_x':a['center'][0]+=.5
    if mutation=='ear2_x':b['center'][0]+=.5
    if mutation=='ear1_r':a['radius']+=.3;a['center'][1]+=.3
    if mutation=='ear2_r':b['radius']+=.3;b['center'][1]-=.3
    if mutation=='hole1_x':a['hole_center'][0]+=.4
    if mutation=='hole2_x':b['hole_center'][0]+=.4
    if mutation=='hole2_y':b['hole_center'][1]+=.4
    if mutation=='hole1_d':a['hole_diameter']+=.2
    if mutation=='hole2_d':b['hole_diameter']+=.2
    if mutation=='chamfer':a['top_chamfer']=.7
    H=k['thickness']
    def cyl(r,c,z=0,h=None):return cq.Solid.makeCylinder(r,H if h is None else h,cq.Vector(*c,z),cq.Vector(0,0,1))
    s=cyl(k['outer_radius'],(0,0)).cut(cyl(k['inner_radius'],(0,0),-1,H+2))
    for e in [a,b]:
        x,y=e['center'];rad=e['radius']
        s=s.fuse(cq.Solid.makeBox(x-22,2*rad,H,cq.Vector(22,y-rad,0))).fuse(cyl(rad,(x,y)))
    s=s.cut(cq.Solid.makeBox(50,k['gap_width'],H+2,cq.Vector(0,-k['gap_width']/2,-1)))
    for e in [a,b]:s=s.cut(cyl(e['hole_diameter']/2,e['hole_center'],-1,H+2))
    c=a['top_chamfer'];r=a['hole_diameter']/2;x,y=a['hole_center']
    if mutation=='chamfer_side':cone=cq.Solid.makeCone(r+c,r,c,cq.Vector(x,y,0),cq.Vector(0,0,1))
    else:cone=cq.Solid.makeCone(r,r+c,c,cq.Vector(x,y,H-c),cq.Vector(0,0,1))
    s=s.cut(cone).clean()
    if mutation=='mirror':s=s.mirror('XZ')
    if mutation=='shift':s=s.translate(cq.Vector(.2,0,0))
    assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def views(s):
    return [hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,-1,0),(1,0,0)),cut_projection(s,1,8,-1,(1,0,0)),cut_projection(s,1,-9,1,(-1,0,0))]
if __name__=='__main__':make_model(ROOT/'SPURV-0142.step')
