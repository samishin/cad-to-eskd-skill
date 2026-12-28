from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection,closed_loops
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text())
V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def patch_closed(t,mut=None):
    # The upper and lower meridians are exact signed normal offsets
    # of a tangent horizontal–arc–cone–arc–horizontal path.
    rm1,rm2,a,H,r0=4.25,6.75,30,11,10
    if mut=='form_height':H+=.3
    if mut=='form_angle':a+=2
    if mut=='form_plateau':r0+=.3
    if mut=='form_R1':rm1+=.3
    if mut=='form_R2':rm2+=.3
    th=math.radians(a);L=(H-(rm1+rm2)*(1-math.cos(th)))/math.sin(th)
    c1=(r0,H+t/2-rm1);c2=(r0+(rm1+rm2)*math.sin(th)+L*math.cos(th),t/2+rm2)
    outer=max(c2[0]+1.5,33.5)
    def pr(c,r,ang):
        an=math.radians(ang);return (c[0]+r*math.cos(an),c[1]+r*math.sin(an))
    def path(d):
        r1,r2=rm1+d,rm2-d
        if mut=='bad_form_normal' and d<0:r1-=.25 # independently changed bottom transition; maintain G1 
        # For this mutation, shift the first lower-arc center to preserve plateau, cone tangent
        # and a valid profile; move the following second arc's center accordingly along flat.
        cc1=c1;cc2=c2
        if mut=='bad_form_normal' and d<0:
            cc1=(c1[0],c1[1]+.25)
            # intersection of tangent line with a circle at fixed z, varying its radial center
            e1=pr(cc1,r1,90-a)
            dz=e1[1]-pr(c2,r2,-90-a)[1]
            cc2=(e1[0]+dz/math.tan(th)+r2*math.sin(th),c2[1])
        return [('line',(0,cc1[1]+r1),pr(cc1,r1,90)),('arc',cc1,r1,90,90-a),
                ('line',pr(cc1,r1,90-a),pr(cc2,r2,-90-a)),('arc',cc2,r2,-90-a,-90),
                ('line',pr(cc2,r2,-90),(outer,t/2+d))]
    return revolve_paths(path(t/2),path(-t/2))
def patch_collar(t,mut=None):
    ri=10;z=9;rm=4
    if mut=='collar_dia':ri+=.3
    if mut=='collar_height':z+=.4
    if mut=='collar_R':rm+=.3
    mid=ri+t/2;c=(mid+rm,t/2+rm);outer=max(c[0]+1.5,16.5)
    def pr(c,r,a):a=math.radians(a);return(c[0]+r*math.cos(a),c[1]+r*math.sin(a))
    def path(d):
        rr=rm-d
        if mut=='bad_collar_normal' and d<0:rr+=.3;c0=(c[0],c[1]+.3)
        else:c0=c
        return [('line',(c0[0]-rr,z),pr(c0,rr,180)),('arc',c0,rr,180,270),
                ('line',pr(c0,rr,270),(outer,t/2+d))]
    return revolve_paths(path(t/2),path(-t/2))
def revolve_paths(upper,lower):
    edges=[];v=lambda p:V(p[0],0,p[1])
    def p(c,r,a):a=math.radians(a);return(c[0]+r*math.cos(a),c[1]+r*math.sin(a))
    def line(a,b):
        if math.dist(a,b)>1e-8:edges.append(cq.Edge.makeLine(v(a),v(b)))
    def arc(c,r,a,b):edges.append(cq.Edge.makeThreePointArc(v(p(c,r,a)),v(p(c,r,(a+b)/2)),v(p(c,r,b))))
    def run(data,rev=False):
        for x in (reversed(data) if rev else data):
            if x[0]=='line':line(x[2],x[1]) if rev else line(x[1],x[2])
            else:arc(x[1],x[2],x[4],x[3]) if rev else arc(*x[1:])
    run(upper);line(upper[-1][2],lower[-1][2]);run(lower,True);line(lower[0][1],upper[0][1])
    wire=cq.Wire.assembleEdges(edges);return cq.Solid.revolve(wire,[],360,V(),V(0,0,1))
def make_model(path,mut=None):
    l,w,t=156,100,1.5
    if mut=='length':l+=.5
    if mut=='width':w+=.5
    if mut=='thickness':t+=.2
    ax,ay,bx,by=-38,8,40,-12
    if mut=='form_x':ax+=.5
    if mut=='form_y':ay+=.5
    if mut=='collar_x':bx+=.5
    if mut=='collar_y':by+=.5
    plate=cq.Solid.makeBox(l,w,t,V(-l/2,-w/2,0))
    p=patch_closed(t,mut).translate(V(ax,ay,0));q=patch_collar(t,mut).translate(V(bx,by,0))
    # Cut only the flat interface: all formed features are exact revolved shell profiles.
    # Radius must be outside all tangency endpoints; use actual outer patch bbox minus overlap.
    for shape,x,y in ((p,ax,ay),(q,bx,by)):
        rad=shape.BoundingBox().xlen/2-.5
        plate=plate.cut(cq.Solid.makeCylinder(rad,t+2,V(x,y,-1))).fuse(shape).clean()
    s=plate.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,0,-38,1,(0,1,0)),cut_projection(s,0,40,-1,(0,-1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0237.step')
