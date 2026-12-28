"""Authored civil alignment washer; actual analytical spherical BRep."""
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
    r=copy.deepcopy(R);b,s,o,c=r['body'],r['sphere'],r['bore'],r['lower_counterbore']
    if mutation=='outer_diameter':b['outer_diameter']+=.5
    if mutation=='height':b['overall_height']+=.5
    if mutation=='outer_bevel':b['outer_bottom_chamfer']+=.2
    if mutation=='sphere_radius':s['radius']+=2
    if mutation=='sphere_boundary':s['upper_boundary_diameter']+=.6
    if mutation=='bore':o['diameter']+=.4
    if mutation=='bore_bevel':o['upper_chamfer']+=.2
    if mutation=='counterbore':c['diameter']+=.6
    if mutation=='counter_depth':c['depth']+=.4
    if mutation=='counter_bevel':c['entry_chamfer']+=.2
    h=b['overall_height'];ro=b['outer_diameter']/2;ch=b['outer_bottom_chamfer'];R0=s['radius'];rt=s['upper_boundary_diameter']/2
    zc=h-math.sqrt(R0**2-rt**2);zl=zc+math.sqrt(R0**2-ro**2)
    # Meridional circular arc centred on the revolution axis. OCCT produces
    # an analytic SPHERE (not a fitted spline or torus) for this revolved arc.
    rm=(ro+rt)/2;zm=zc+math.sqrt(R0**2-rm**2)
    if mutation=='sphere_fake':zm+=.4  # same endpoints, nonconcentric meridional arc (not sphere)
    nut=(cq.Workplane('XZ').moveTo(0,0).lineTo(ro-ch,0).lineTo(ro,ch).lineTo(ro,zl)
         .threePointArc((rm,zm),(rt,h)).lineTo(0,h).close().revolve(360,(0,0),(0,1)).val())
    ri=o['diameter']/2;k=o['upper_chamfer'];rc=c['diameter']/2;j=c['entry_chamfer'];d=c['depth'];off=.3 if mutation=='bore_eccentric' else 0
    nut=nut.cut(cq.Solid.makeCylinder(ri,h+2,V(off,0,-1)))
    nut=nut.cut(cq.Solid.makeCylinder(rc,d+1,V(off,0,-1)))
    nut=nut.cut(cq.Solid.makeCone(rc+j,rc,j,V(off,0,0)))
    nut=nut.cut(cq.Solid.makeCone(ri,ri+k,k,V(off,0,h-k)))
    nut=nut.clean();assert nut.isValid() and len(nut.Solids())==1
    cq.exporters.export(nut,str(path));return nut
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0087.step')
