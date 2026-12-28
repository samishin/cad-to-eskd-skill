"""One educational square instrument flange, closed non-circular groove."""
from pathlib import Path
import math,json,sys,hashlib,copy
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts') if (p/'section_geometry.py').is_file())
sys.path.insert(1,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def rounded(cx,cy,w,h,r,z0,z1):
    return cq.Workplane("XY",origin=(cx,cy,z0)).rect(w,h).extrude(z1-z0).edges("|Z").fillet(r).val()
def cylinder(x,y,d,z0,z1):return cq.Solid.makeCylinder(d/2,z1-z0,cq.Vector(x,y,z0))
def make_model(path,mutation=None):
    r=copy.deepcopy(R);g=r['groove'];holes=r['holes'];b=r['central_bore']
    if mutation=='groove_shift':g['xy'][0]+=.6
    if mutation=='groove_outer_radius':g['outer_whr_mm'][2]+=.4
    if mutation=='groove_inner_radius':g['inner_whr_mm'][2]+=.4
    if mutation=='groove_width':g['inner_whr_mm'][0]+=.5
    if mutation=='groove_depth':g['depth_mm']+=.5
    if mutation=='groove_rotation':
        for k in ('outer_whr_mm','inner_whr_mm'):g[k][0],g[k][1]=g[k][1],g[k][0]
    if mutation=='bore_down':b['counterbore_depth_mm']+=.5
    if mutation=='bore_dia':b['diameter_mm']+=.4
    if mutation=='hole_shift':holes[3]['xy'][0]+=.5
    if mutation=='hole_depth':holes[1]['depth_mm']+=.5
    if mutation=='hole_swap':
        holes[1]['depth_mm'],holes[3]['depth_mm']=holes[3]['depth_mm'],holes[1]['depth_mm']
        holes[1]['diameter_mm'],holes[3]['diameter_mm']=holes[3]['diameter_mm'],holes[1]['diameter_mm']
    if mutation=='cb_depth':holes[2]['counterbore_depth_mm']+=.5
    s=cq.Solid.makeBox(*r['blank_mm'])
    for h in [b]+holes:
        dep=h.get('depth_mm',20);x,y=h['xy'];s=s.cut(cylinder(x,y,h['diameter_mm'],20-dep if dep<20 else -1,21))
        if 'counterbore_depth_mm' in h:s=s.cut(cylinder(x,y,h['counterbore_diameter_mm'],20-h['counterbore_depth_mm'],21))
    x,y=g['xy'];z=20-g['depth_mm'];out=rounded(x,y,*g['outer_whr_mm'],z,21);inn=rounded(x,y,*g['inner_whr_mm'],z-1,22)
    s=s.cut(out.cut(inn)).clean()
    if mutation=='break_groove':
        # Fill a local interval only, preserving unconnected pocket shape elsewhere.
        s=s.fuse(cq.Solid.makeBox(4,5,3.5,cq.Vector(48,22,16.5))).clean()
    assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,50,-1,(1,0,0)),cut_projection(s,0,90,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0141.step')
