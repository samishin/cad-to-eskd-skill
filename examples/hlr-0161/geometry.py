"""One educational civilian adjustment screw; nominal thread region only."""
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
def cyl(r,x0,x1):return cq.Solid.makeCylinder(r,x1-x0,V(x0,0,0),V(1,0,0))
def make_model(path,mutation=None):
    r=copy.deepcopy(R);xx=r['axial_mm'];dd=r['diameters_mm'];re=r['tool_recess'];sr=r['sphere']['radius_mm']
    if mutation=='head_dia':dd[0]+=.4
    if mutation=='groove1_dia':dd[2]+=.4
    if mutation=='groove1_shift':xx[2]+=.5;xx[3]+=.5
    if mutation=='groove2_dia':dd[6]+=.4
    if mutation=='groove2_width':xx[7]+=.5
    if mutation=='thread_major':dd[4]+=.4;dd[5]+=.4
    if mutation=='thread_cyl_length':xx[5]-=.4
    if mutation=='thread_boundary':xx[4]+=.5
    if mutation=='sphere_radius':sr+=.4
    if mutation=='sphere_center':xx[8]+=.5
    if mutation=='recess_y_depth':re['branch_Y']['depth_mm']+=.5
    if mutation=='recess_z_depth':re['branch_Z']['depth_mm']+=.5
    if mutation=='recess_y_width':re['branch_Y']['width_mm']+=.4
    if mutation=='recess_z_length':re['branch_Z']['length_mm']+=.4
    if mutation=='recess_swap_depth':
        re['branch_Y']['depth_mm'],re['branch_Z']['depth_mm']=re['branch_Z']['depth_mm'],re['branch_Y']['depth_mm']
        re['branch_Y']['length_mm'],re['branch_Z']['length_mm']=re['branch_Z']['length_mm'],re['branch_Y']['length_mm']
        re['branch_Y']['width_mm'],re['branch_Z']['width_mm']=re['branch_Z']['width_mm'],re['branch_Y']['width_mm']
    s=None
    for i in (0,1,2,3,4,6,7):
        c=cyl(dd[i]/2,xx[i],xx[i+1]);s=c if s is None else s.fuse(c)
    # Actual C1x45 chamfer between major cylinder and relief groove.
    s=s.fuse(cq.Solid.makeCone(dd[5]/2,dd[5]/2-(xx[6]-xx[5]),xx[6]-xx[5],V(xx[5],0,0),V(1,0,0)))
    sphere=cq.Solid.makeSphere(sr,V(xx[8],0,0),V(1,0,0),-90,90,360).intersect(cq.Solid.makeBox(sr+1,2*sr+2,2*sr+2,V(xx[8],-sr-1,-sr-1)))
    s=s.fuse(sphere)
    y,z=re['branch_Y'],re['branch_Z']
    s=s.cut(cq.Solid.makeBox(y['depth_mm']+1,y['length_mm'],y['width_mm'],V(-1,-y['length_mm']/2,-y['width_mm']/2)))
    s=s.cut(cq.Solid.makeBox(z['depth_mm']+1,z['width_mm'],z['length_mm'],V(-1,-z['width_mm']/2,-z['length_mm']/2)))
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(-1,0,0),(0,-1,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,2,0,1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0161.step')
