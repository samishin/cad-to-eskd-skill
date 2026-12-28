"""Parameterized educational spur wheel: actual interpolated analytic involutes."""
from pathlib import Path
import math,json,sys,copy
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(1,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def involute(a):return math.tan(a)-a
def params(g):
    m,z,a=g['module'],g['teeth'],math.radians(g['alpha_deg'])
    rp=m*z/2;rb=rp*math.cos(a);ra=rp+m*g['addendum_factor'];rf=rp-m*(g['addendum_factor']+g['clearance_factor'])
    assert rf>rb,'This ideal-profile fixture supports root above base only.'
    return m,z,a,rp,rb,ra,rf
def half_angle(r,rb,a,rp,pitch_thickness):
    return pitch_thickness/(2*rp)+involute(a)-involute(math.acos(rb/r))
def pt(r,p,z=0):return cq.Vector(r*math.cos(p),r*math.sin(p),z)
def make_model(path,mutation=None):
    r=copy.deepcopy(R);g=r['gear'];h=r['hub']
    if mutation=='pressure':g['alpha_deg']=20.5
    if mutation=='tooth_count':g['teeth']=45
    if mutation=='tooth_thickness':g['pitch_thickness_mm']+=.15
    if mutation=='hub_diameter':h['diameter']+=.5
    if mutation=='bore':h['bore_diameter']+=.2
    if mutation=='key_width':h['keyway']['width']+=.2
    if mutation=='key_direction':h['keyway']['direction']='-X'
    if mutation=='key_depth':h['keyway']['distance_from_opposite_bore_point_to_key_floor']+=.3
    if mutation=='width':g['width']+=.5
    m,z,a,rp,rb,ra,rf=params(g);period=2*math.pi/z
    hf=half_angle(rf,rb,a,rp,g['pitch_thickness_mm']);ha=half_angle(ra,rb,a,rp,g['pitch_thickness_mm'])
    t0=math.sqrt((rf/rb)**2-1);t1=math.sqrt((ra/rb)**2-1)
    def flank(ang,side,start,end):
        samples=[]
        for j in range(21):
            t=start+(end-start)*j/20;radius=rb*math.sqrt(1+t*t);da=half_angle(radius,rb,a,rp,g['pitch_thickness_mm'])
            if mutation=='not_involute':
                # Same root/tip radii, same endpoints, wrong flank shape near pitch.
                da+=.0015*math.sin(math.pi*j/20)
            samples.append(pt(radius,ang+side*da))
        return cq.Edge.makeSpline(samples,tol=1e-8)
    E=[]
    for i in range(z):
        ang=i*period
        E.append(flank(ang,-1,t0,t1))
        E.append(cq.Edge.makeThreePointArc(pt(ra,ang-ha),pt(ra,ang),pt(ra,ang+ha)))
        E.append(flank(ang,1,t1,t0))
        E.append(cq.Edge.makeThreePointArc(pt(rf,ang+hf),pt(rf,ang+period/2),pt(rf,ang+period-hf)))
    wire=cq.Wire.assembleEdges(E);assert wire.IsClosed() and wire.isValid()
    s=cq.Solid.extrudeLinear(wire,[],cq.Vector(0,0,g['width']))
    s=s.fuse(cq.Solid.makeCylinder(h['diameter']/2,h['overall_length']-g['width'],cq.Vector(0,0,g['width'])))
    rr=h['bore_diameter']/2;ll=h['overall_length'];c=h['bore_entry_chamfer']
    s=s.cut(cq.Solid.makeCylinder(rr,ll+2,cq.Vector(0,0,-1)))
    s=s.cut(cq.Solid.makeCone(rr+c,rr,c,cq.Vector(0,0,0))).cut(cq.Solid.makeCone(rr,rr+c,c,cq.Vector(0,0,ll-c)))
    k=h['keyway'];kw=k['width'];kd=k['distance_from_opposite_bore_point_to_key_floor']-rr
    start=0 if k['direction']=='+X' else -kd
    s=s.cut(cq.Solid.makeBox(kd,kw,ll+2,cq.Vector(start,-kw/2,-1))).clean()
    assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def section_edges(s,z0):
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
    from OCP.gp import gp_Pnt,gp_Dir,gp_Pln
    op=BRepAlgoAPI_Section(s.wrapped,gp_Pln(gp_Pnt(0,0,z0),gp_Dir(0,0,1)),False);op.Build();assert op.IsDone()
    return cq.Shape.cast(op.Shape()).Edges()
def views(s):
    # Main longitudinal cut at X=0 looks toward negative X (keyway in removed half).
    return hlr(s,(0,0,1),(-1,0,0)),cut_projection(s,0,0,1,(0,0,1))
if __name__=='__main__':
    s=make_model(ROOT/'SPURV-0081.step');print(s.Volume(),len(s.Faces()))
    for v in (1,7,13):
        e=section_edges(s,v);print(v,len(e),{k:sum(l.geomType()==k for l in e) for k in ('BSPLINE','CIRCLE','LINE')})
