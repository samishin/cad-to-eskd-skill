"""One-piece special shouldered fixture screw: hex head, relief and symbolic thread."""
from pathlib import Path
import math,json,copy,sys
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(1,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr
R=json.loads((ROOT/'requirements.json').read_text())
def hex_pts(af):
    radius=af/math.sqrt(3)
    return [(radius*math.cos(math.radians(30+60*k)),radius*math.sin(math.radians(30+60*k))) for k in range(6)]
def make_model(path,mutation=None):
    r=copy.deepcopy(R);h,p,g,t=(r[k] for k in ('head','shoulder','groove','thread'))
    if mutation=='hex_size':h['across_flats']+=.2
    if mutation=='head_chamfer':h['top_chamfer']+=.2
    if mutation=='head_thickness':h['thickness']+=.2
    if mutation=='shoulder_dia':p['diameter']+=.1
    if mutation=='groove_shift':p['length']+=.3;t['cylindrical_envelope_length']-=.3
    if mutation=='groove_width':g['width']+=.2;t['cylindrical_envelope_length']-=.2
    if mutation=='groove_dia':g['diameter']+=.2
    if mutation=='thread_major':t['major_diameter']+=.2
    if mutation=='end_chamfer':t['end_chamfer']+=.2;t['cylindrical_envelope_length']-=.2
    # Plane YZ normal +X, xDir +Y. Exact planar chamfers on six top edges.
    c=h['top_chamfer'];H=h['thickness'];x1=H+p['length'];x2=x1+g['width'];x3=x2+t['cylindrical_envelope_length'];x4=x3+t['end_chamfer']
    pl=cq.Plane(origin=(0,0,0),xDir=(0,1,0),normal=(1,0,0))
    head=cq.Workplane(pl).polyline(hex_pts(h['across_flats'])).close().extrude(H).val()
    top_edges=[e for e in head.Edges() if abs(e.BoundingBox().xmin)<1e-6 and abs(e.BoundingBox().xmax)<1e-6]
    assert len(top_edges)==6
    head=head.chamfer(c,None,top_edges)
    rp=p['diameter']/2;rg=g['diameter']/2;rt=t['major_diameter']/2
    shank=cq.Workplane('XY').polyline([(H,0),(H,rp),(x1,rp),(x1,rg),(x2,rg),(x2,rt),(x3,rt),(x4,rt-t['end_chamfer']),(x4,0)]).close().revolve(360,(0,0),(1,0)).val()
    a=head.fuse(shank).clean()
    assert a.isValid() and len(a.Solids())==1
    cq.exporters.export(a,str(path));return a
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(1,0,0),(0,1,0)),hlr(s,(-1,0,0),(0,-1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0073.step')
