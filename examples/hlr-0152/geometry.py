"""Civil educational straight involute sector with unequal mount bores.
Actual ideal flanks above base circle, not a standardized rack-generated gear."""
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
    m,z,a=g['module'],g['reference_teeth'],math.radians(g['alpha_deg'])
    rp=m*z/2;rb=rp*math.cos(a);ra=rp+m*g['addendum_factor'];rf=rp-m*(g['addendum_factor']+g['clearance_factor']);assert rf>rb
    return m,z,a,rp,rb,ra,rf,g['pitch_thickness_factor']*m
def half_angle(r,rb,a,rp,st):return st/(2*rp)+involute(a)-involute(math.acos(rb/r))
def pt(r,p,z=0):return cq.Vector(r*math.cos(p),r*math.sin(p),z)
def make_model(path,mutation=None):
    r=copy.deepcopy(R);g,p,h=[r[k] for k in ('gear','primary','secondary')];tail=copy.deepcopy(r['tail']['vertices'])
    changes={'pressure':(g,'alpha_deg',.2),'teeth_ref':(g,'reference_teeth',1),'teeth_actual':(g,'sector_teeth',-2),'tooth_thickness':(g,'pitch_thickness_factor',.03),'width':(g,'width',.3),'tip':(g,'addendum_factor',.04),'root':(g,'clearance_factor',-.04),'primary_d':(p,'d',.2),'counterbore_d':(p,'counterbore',.2),'counterbore_depth':(p,'depth',.4),'secondary_d':(h,'d',.2)}
    if mutation in changes:k,key,v=changes[mutation];k[key]+=v
    if mutation=='tail_shift':tail[2][0]-=.5
    if mutation=='tail_chamfer':tail[4][1]+=.5
    m,z,a,rp,rb,ra,rf,st=params(g);period=2*math.pi/z;n=g['sector_teeth'];half=n*period/2
    hf=half_angle(rf,rb,a,rp,st);ha=half_angle(ra,rb,a,rp,st);t0=math.sqrt((rf/rb)**2-1);t1=math.sqrt((ra/rb)**2-1)
    def flank(ang,side,start,end):
        pts=[]
        for j in range(25):
            t=start+(end-start)*j/24;r=rb*math.sqrt(1+t*t);da=half_angle(r,rb,a,rp,st)
            if mutation=='not_involute':da+=.0008*math.sin(math.pi*j/24)
            pts.append(pt(r,ang+side*da))
        return cq.Edge.makeSpline(pts,tol=1e-8)
    E=[];centers=[(j-(n-1)/2)*period+(math.radians(.4) if mutation=='tooth_phase' else 0) for j in range(n)]
    def arc(r,a,b):return cq.Edge.makeThreePointArc(pt(r,a),pt(r,(a+b)/2),pt(r,b))
    E.append(arc(rf,-half,centers[0]-hf))
    for j,ang in enumerate(centers):
        E.extend([flank(ang,-1,t0,t1),arc(ra,ang-ha,ang+ha),flank(ang,1,t1,t0)])
        E.append(arc(rf,ang+hf,(centers[j+1]-hf if j+1<n else half)))
    P=[pt(rf,half)]+[cq.Vector(x,y,0) for x,y in tail]+[pt(rf,-half)]
    E.extend(cq.Edge.makeLine(a,b) for a,b in zip(P,P[1:]))
    wire=cq.Wire.assembleEdges(E);assert wire.IsClosed() and wire.isValid()
    H=g['width'];s=cq.Solid.extrudeLinear(wire,[],cq.Vector(0,0,H))
    if mutation=='primary_shift':p['center'][0]+=.4
    if mutation=='secondary_shift':h['center'][1]+=.4
    x,y=p['center'];cbdx=.4 if mutation=='counterbore_shift' else 0
    s=s.cut(cq.Solid.makeCylinder(p['d']/2,H,cq.Vector(x,y,0)),cq.Solid.makeCylinder(p['counterbore']/2,p['depth'],cq.Vector(x+cbdx,y,H-p['depth'])),cq.Solid.makeCylinder(h['d']/2,H,cq.Vector(*h['center'],0))).clean()
    assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path));return s
def section_edges(s,z0):
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
    from OCP.gp import gp_Pnt,gp_Dir,gp_Pln
    op=BRepAlgoAPI_Section(s.wrapped,gp_Pln(gp_Pnt(0,0,z0),gp_Dir(0,0,1)),False);op.Build();assert op.IsDone()
    return cq.Shape.cast(op.Shape()).Edges()
def views(s):
    f=hlr(s,(0,0,1),(1,0,0));a=cut_projection(s,1,0,-1,(1,0,0));b=cut_projection(s,1,-12,-1,(1,0,0));return f,a,b
if __name__=='__main__':make_model(ROOT/'SPURV-0152.step')
