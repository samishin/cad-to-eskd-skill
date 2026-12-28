"""Civilian educational double cone shaft: actual open round-end slot."""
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
def cyl(r,a,b):return cq.Solid.makeCylinder(r,b-a,V(a,0,0),V(1,0,0))
def cone(r,t,a,b):return cq.Solid.makeCone(r,t,b-a,V(a,0,0),V(1,0,0))
def make_model(path,mutation=None):
    xx=list(R['axial_stations_mm']);a,b,c,d=R['radii_mm'];k=copy.deepcopy(R['keyway']);y=0;zsign=1
    if mutation=='cone1_extent':xx[2]+=.4
    if mutation=='cone2_extent':xx[3]+=.4
    if mutation=='cone2_end':xx[4]+=.4
    if mutation=='large_radius':a+=.3
    if mutation=='small_radius':b+=.3
    if mutation=='right_radius':c+=.3
    if mutation=='relief_radius':d+=.3
    if mutation=='relief_width':xx[5]+=.4
    if mutation=='key_width':k['width_mm']+=.4;k['radius_mm']+=.2
    if mutation=='key_length':k['round_end_center_x_mm']+=.4
    if mutation=='key_depth':k['flat_floor_z_mm']-=.4
    if mutation=='key_offset':y=.4
    if mutation=='key_mirror':zsign=-1
    s=cyl(a,*xx[:2]).fuse(cone(a,b,*xx[1:3])).fuse(cyl(b,*xx[2:4])).fuse(cone(b,c,*xx[3:5])).fuse(cyl(d,*xx[4:6])).fuse(cyl(c,*xx[5:7]))
    t=k['round_end_center_x_mm'];r=k['radius_mm'];z=k['flat_floor_z_mm'];w=k['width_mm'];lo=z if zsign>0 else -a-2;h=a+2-z
    s=s.cut(cq.Solid.makeBox(t+1,w,h,V(-1,y-w/2,lo)).fuse(cq.Solid.makeCylinder(r,h,V(t,y,lo),V(0,0,1))))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,2,0,1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0169.step')
