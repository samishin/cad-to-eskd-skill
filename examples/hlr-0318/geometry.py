from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,closed_loops
from oblique_section import oblique_cut
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def frame(p,q,sign):
    dx=q[0]-p[0];dy=q[1]-p[1];L=math.hypot(dx,dy);ex=dx/L;ey=dy/L
    return {'origin':p,'e':(ex,ey),'n':(-sign*ey,sign*ex),'L':L}
def xy(f,s,n=0):
    return tuple(f['origin'][i]+s*f['e'][i]+n*f['n'][i] for i in range(2))
def point(f,s,n,z):return V(*xy(f,s,n),z)
def wire_polygon(q):
    p=[V(*s) for s in q];return cq.Wire.makePolygon(p+[p[0]])
def planar_prism(q,t):
    return cq.Solid.extrudeLinear(wire_polygon([(x,y,0) for x,y in q]),[],V(0,0,t))
def params(mut=None):
    v=[(-30,-24),(30,-24),(18,24),(-24,24)]
    if mut=='parallel_axes':v[2]=(36,24) # matching +6 delta on both axes
    if mut=='left_vertical_axis':v[3]=(-30,24)
    if mut=='corner_shift':v[2]=(19,24)
    l=frame(v[0],v[3],1);r=frame(v[1],v[2],-1)
    t=2.2 if mut=='thickness' else 2
    for f,side,sg,rad,flange in [(l,'left',1,4,14),(r,'right',-1,6,10)]:
        f.update(side=side,bend_sign=sg,inner=rad,flange=flange,theta=90,depth=5)
        if mut==side+'_radius':f['inner']+=1
        if mut==side+'_flange':f['flange']+=1
        if mut==side+'_angle':f['theta']=80
        if mut==side+'_relief_depth':f['depth']=4
    if mut=='same_bend_sign':r['bend_sign']=1
    l.update(relief=(3,9),interval=(9,l['L']-3));r.update(relief=(r['L']-9,r['L']-3),interval=(3,r['L']-9))
    if mut=='left_axial_shift':l['interval']=(10,l['L']-2)
    if mut=='right_axial_shift':r['interval']=(2,r['L']-10)
    if mut=='left_relief_shift':l['relief']=(2,8)
    if mut=='right_relief_width':r['relief']=(r['L']-10,r['L']-3)
    return v,l,r,t
def notch(f):
    a,b=f['relief'];return xy(f,a),xy(f,(a+b)/2,-f['depth']),xy(f,b)
def central(v,l,r,t,mut):
    # The outline is a trapezoid, with a genuine inward V at each near-bend-end address.
    rv=notch(r) if mut not in ('right_relief_missing','both_relief_missing') else ()
    lv=notch(l)[::-1] if mut not in ('left_relief_missing','both_relief_missing') else ()
    return planar_prism([v[0],v[1],*rv,v[2],v[3],*lv],t)
def bend_profile(f,t):
    R=f['inner'];sg=f['bend_sign'];zc=t+R if sg>0 else -R;angle=math.radians(f['theta']);a,b=f['interval']
    def p(rad,theta):return point(f,a,rad*math.sin(theta),zc-sg*rad*math.cos(theta))
    def end(rad):
        q=p(rad,angle);return q+V(f['n'][0]*math.cos(angle)*f['flange'],f['n'][1]*math.cos(angle)*f['flange'],sg*math.sin(angle)*f['flange'])
    # Shared start radial face at n=0 spans the central sheet's exact z0..t.
    o0,o1,o2=p(R+t,0),p(R+t,angle/2),p(R+t,angle);i0,i1,i2=p(R,0),p(R,angle/2),p(R,angle)
    edges=[cq.Edge.makeThreePointArc(o0,o1,o2),cq.Edge.makeLine(o2,end(R+t)),cq.Edge.makeLine(end(R+t),end(R)),cq.Edge.makeLine(end(R),i2),cq.Edge.makeThreePointArc(i2,i1,i0),cq.Edge.makeLine(i0,o0)]
    w=cq.Wire.assembleEdges(edges);return cq.Solid.extrudeLinear(w,[],V(f['e'][0]*(b-a),f['e'][1]*(b-a),0))
def build(mut=None):
    v,l,r,t=params(mut);s=central(v,l,r,t,mut)
    if mut!='left_bend_missing':s=s.fuse(bend_profile(l,t))
    if mut!='right_bend_missing':s=s.fuse(bend_profile(r,t))
    return s.clean()
def make_model(path,mut=None):
    s=build(mut);assert s.isValid() and len(s.Solids())==1,'one actual valid body';cq.exporters.export(s,str(path));return s
def read(p):return cq.importers.importStep(str(p)).val()
def section_frame(f,s):
    # Observer for a normal cut, n × e sign chosen so view Y is world +Z.
    x=(*f['n'],0);e=(*f['e'],0);sign=1 if e[0]*x[1]-e[1]*x[0]>0 else -1
    normal=tuple(sign*v for v in e);p=(*xy(f,s),0)
    return p,normal,x
def views(s):
    v,l,r,t=params();return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),oblique_cut(s,*section_frame(l,16)),oblique_cut(s,*section_frame(r,r['L']-16))
if __name__=='__main__':make_model(ROOT/'SPURV-0318.step')
