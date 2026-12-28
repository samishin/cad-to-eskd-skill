"""Civil educational helical involute gear; ideal flank geometry, not rack-generated tooth roots."""
from pathlib import Path
import math,json,sys,copy
import cadquery as cq
ROOT=Path(__file__).resolve().parent
for candidate in (ROOT.parents[1]/'scripts',ROOT.parent/'cad-skill-user-work'/'scripts'):
    if candidate.is_dir():sys.path.insert(1,str(candidate));break
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def involute(a):return math.tan(a)-a
def params(g):
    mn,z,an,beta=g['normal_module'],g['teeth'],math.radians(g['normal_alpha_deg']),math.radians(g['helix_beta_deg'])
    mt=mn/math.cos(beta);a=math.atan(math.tan(an)/math.cos(beta));rp=mt*z/2;rb=rp*math.cos(a);ra=rp+mn*g['addendum_factor'];rf=rp-mn*(g['addendum_factor']+g['clearance_factor'])
    assert rf>rb,'ideal profile root must be above base'
    st=g['pitch_thickness_factor_normal']*mn/math.cos(beta)
    twist=math.degrees(g['width']*math.tan(beta)/rp)*(-1 if g['hand']=='left' else 1)
    return mn,mt,z,a,beta,rp,rb,ra,rf,st,twist
def half_angle(r,rb,a,rp,st):return st/(2*rp)+involute(a)-involute(math.acos(rb/r))
def pt(r,p,z=0):return cq.Vector(r*math.cos(p),r*math.sin(p),z)
def make_model(path,mutation=None):
    r=copy.deepcopy(R);g=r['gear'];h=r['bore']
    if mutation=='pressure':g['normal_alpha_deg']+=.5
    if mutation=='teeth':g['teeth']+=1
    if mutation=='beta':g['helix_beta_deg']+=.5
    if mutation=='wrong_hand':g['hand']='left'
    if mutation=='thickness':g['pitch_thickness_factor_normal']+=.03
    if mutation=='width':g['width']+=.3
    if mutation=='bore':h['diameter']+=.2
    if mutation=='key_width':h['keyway_width']+=.2
    if mutation=='key_floor':h['opposite_distance_to_key_floor']+=.2
    if mutation=='key_direction':h['direction']='-X'
    mn,mt,z,a,beta,rp,rb,ra,rf,st,twist=params(g);period=2*math.pi/z
    hf=half_angle(rf,rb,a,rp,st);ha=half_angle(ra,rb,a,rp,st)
    t0=math.sqrt((rf/rb)**2-1);t1=math.sqrt((ra/rb)**2-1)
    def flank(ang,side,start,end):
        samples=[]
        for j in range(25):
            t=start+(end-start)*j/24;r=rb*math.sqrt(1+t*t);da=half_angle(r,rb,a,rp,st)
            if mutation=='not_involute':da+=.0009*math.sin(math.pi*j/24)
            samples.append(pt(r,ang+side*da))
        return cq.Edge.makeSpline(samples,tol=1e-8)
    E=[]
    for i in range(z):
        ang=i*period
        E.extend([flank(ang,-1,t0,t1),cq.Edge.makeThreePointArc(pt(ra,ang-ha),pt(ra,ang),pt(ra,ang+ha)),flank(ang,1,t1,t0),cq.Edge.makeThreePointArc(pt(rf,ang+hf),pt(rf,ang+period/2),pt(rf,ang+period-hf))])
    wire=cq.Wire.assembleEdges(E);assert wire.IsClosed() and wire.isValid()
    if mutation=='straight':s=cq.Solid.extrudeLinear(wire,[],cq.Vector(0,0,g['width']))
    else:s=cq.Solid.extrudeLinearWithRotation(wire,[],(0,0,0),(0,0,g['width']),twist)
    rr=h['diameter']/2;z1=g['width'];kw=h['keyway_width'];kd=h['opposite_distance_to_key_floor']-rr
    s=s.cut(cq.Solid.makeCylinder(rr,z1+2,cq.Vector(0,0,-1))).cut(cq.Solid.makeBox(kd,kw,z1+2,cq.Vector(0 if h['direction']=='+X' else -kd,-kw/2,-1))).clean()
    assert s.isValid() and len(s.Solids())==1,'helical body invalid'
    cq.exporters.export(s,str(path));return s
def section_edges(s,z0):
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
    from OCP.gp import gp_Pnt,gp_Dir,gp_Pln
    op=BRepAlgoAPI_Section(s.wrapped,gp_Pln(gp_Pnt(0,0,z0),gp_Dir(0,0,1)),False);op.Build();assert op.IsDone()
    return cq.Shape.cast(op.Shape()).Edges()
def views(s):
    return hlr(s,(0,0,1),(-1,0,0)),cut_projection(s,0,0,1,(0,0,1))
if __name__=='__main__':make_model(ROOT/'SPURV-0133.step')
