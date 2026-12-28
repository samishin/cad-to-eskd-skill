"""Civil educational fixture bolt: real asymmetrical head and turned root; symbolic thread envelope."""
from pathlib import Path
import copy,json,sys,math
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def make_model(path,mutation=None):
    k=copy.deepcopy(R);h=k['head'];n=k['shank'];g=k['groove'];t=k['thread']
    if mutation=='head_length':h['length']+=.3
    if mutation=='head_left':h['negative_y']+=.3
    if mutation=='head_right':h['positive_y']+=.3
    if mutation=='head_height':h['height_z']+=.3;h['positive_end_radius']=h['height_z']/2
    if mutation=='head_chamfer':h['negative_end_chamfer']+=.3
    if mutation=='shank_d':n['diameter']+=.2
    if mutation=='shank_length':n['length_from_head']+=.3
    if mutation=='root_radius':n['root_radius']-=.3
    if mutation=='groove_d':g['diameter']+=.2
    if mutation=='groove_length':g['length']+=.3
    if mutation=='thread_d':t['major_diameter']+=.3
    if mutation=='thread_length':t['length_from_tip']+=.3
    if mutation=='tip_chamfer':t['tip_chamfer']+=.2
    a=h['negative_y'];b=h['positive_y'];r=h['height_z']/2;c=h['negative_end_chamfer'];L=h['length']
    profile=cq.Workplane('YZ').moveTo(-a,-r+c).lineTo(-a+c,-r).lineTo(b-r,-r).threePointArc((b,0),(b-r,r)).lineTo(-a+c,r).lineTo(-a,r-c).close()
    head=profile.extrude(L).val()
    z=n['diameter']/2;rr=n['root_radius'];x1=L+n['length_from_head'];x2=x1+g['length'];x3=x2+t['length_from_tip'];rt=t['major_diameter']/2;ch=t['tip_chamfer']
    center=(L+rr,z+rr)
    vec=lambda q:cq.Vector(q[0],q[1],0)
    edges=[]
    def line(p,q):edges.append(cq.Edge.makeLine(vec(p),vec(q)))
    def arc_point(deg):a=math.radians(deg);return (center[0]+rr*math.cos(a),center[1]+rr*math.sin(a))
    line((L,0),arc_point(180))
    edges.append(cq.Edge.makeThreePointArc(vec(arc_point(180)),vec(arc_point(225)),vec(arc_point(270))))
    for p,q in zip([(L+rr,z),(x1,z),(x1,g['diameter']/2),(x2,g['diameter']/2),(x2,rt),(x3-ch,rt),(x3,rt-ch),(x3,0)],[(x1,z),(x1,g['diameter']/2),(x2,g['diameter']/2),(x2,rt),(x3-ch,rt),(x3,rt-ch),(x3,0),(L,0)]):line(p,q)
    s=head.fuse(cq.Solid.revolve(cq.Wire.assembleEdges(edges),[],360,cq.Vector(),cq.Vector(1,0,0))).clean()
    if mutation=='mirror':s=s.mirror('XZ')
    if mutation=='head_rotation':s=s.rotate(cq.Vector(),cq.Vector(1,0,0),180)
    if mutation=='shift':s=s.translate(cq.Vector(0,0,.2))
    assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def views(s):
    return [hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),hlr(s,(1,0,0),(0,1,0)),cut_projection(s,0,5,1,(0,1,0))]
if __name__=='__main__':make_model(ROOT/'SPURV-0146.step')
