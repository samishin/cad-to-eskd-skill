"""Educational cam: true eccentric, rotated elliptic boundary curves, variable width."""
from pathlib import Path
import math,json,sys,hashlib,copy
import cadquery as cq
ROOT=Path(__file__).resolve().parent
SCRIPTS=next(p for p in (ROOT.parents[1]/'scripts',ROOT.parent/'spurv-wave-candidate-133'/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts') if (p/'section_geometry.py').is_file() and (p/'roughness_symbol.py').is_file())
sys.path.insert(1,str(SCRIPTS))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
V=cq.Vector
def ellipse(a,b,z0,z1,xy,phi):
    return cq.Workplane("XY",origin=(0,0,z0)).ellipse(a,b).extrude(z1-z0).val().rotate(V(0,0,0),V(0,0,1),phi).translate(V(*xy,0))
def hole(d,xy,z0,z1):return cq.Solid.makeCylinder(d/2,z1-z0,V(*xy,z0))
def make_model(path,mutation=None):
    r=copy.deepcopy(R);g=r['groove'];h=r['holes'];t=r['height_mm'];xy=g['center_xy_mm'];phi=g['angle_deg'];aa=g['outer_semiaxes_mm'];bb=g['inner_semiaxes_mm'];z=t-g['depth_mm']
    if mutation=='outer_dia':r['outer_radius_mm']+=.3
    if mutation=='thickness':t+=.4
    if mutation=='bore_dia':r['bore_diameter_mm']+=.4
    if mutation=='groove_x':xy[0]+=.5
    if mutation=='groove_y':xy[1]+=.5
    if mutation=='groove_angle':phi+=5
    if mutation=='groove_mirror':phi=-phi
    if mutation=='outer_a':aa[0]+=.4
    if mutation=='outer_b':aa[1]+=.4
    if mutation=='inner_a':bb[0]+=.4
    if mutation=='inner_b':bb[1]+=.4
    if mutation=='groove_depth':z-=.4
    if mutation=='hole1_x':h[0]['xy_mm'][0]+=.4
    if mutation=='hole2_y':h[1]['xy_mm'][1]+=.4
    if mutation=='hole_swap':h[0]['diameter_mm'],h[1]['diameter_mm']=h[1]['diameter_mm'],h[0]['diameter_mm']
    s=hole(2*r['outer_radius_mm'],(0,0),0,t).cut(hole(r['bore_diameter_mm'],(0,0),-1,t+1))
    for k in h:s=s.cut(hole(k['diameter_mm'],k['xy_mm'],-1,t+1))
    s=s.cut(ellipse(*aa,z,t+1,xy,phi).cut(ellipse(*bb,z-1,t+2,xy,phi))).clean()
    assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
    xy=R['groove']['center_xy_mm'];phi=R['groove']['angle_deg'];local=s.translate(V(-xy[0],-xy[1],0)).rotate(V(0,0,0),V(0,0,1),-phi)
    return hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,1,0),(1,0,0)),cut_projection(local,1,0,-1,(1,0,0)),cut_projection(local,0,0,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0175.step')
