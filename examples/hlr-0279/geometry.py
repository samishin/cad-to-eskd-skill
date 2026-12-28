"""One real constant-section conical spiral with unequal smooth pitch ramps."""
from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def parameters(mut=None):
    v=[14,27,3,4.25,1,6,3.5,4.5,.35,.65]
    delta={'start_radius':(0,14.4),'end_radius':(1,26.5),'wire':(2,3.2),'turns':(3,4.0),'hand':(4,-1),'mid_pitch':(5,6.2),'start_pitch':(6,3.8),'end_pitch':(7,4.2),'start_ramp':(8,.50),'end_ramp':(9,.50)}
    if mut in delta:i,x=delta[mut];v[i]=x
    if mut=='inverse':v[0],v[1]=v[1],v[0]
    if mut=='swap_end_ramps':v[6],v[7],v[8],v[9]=v[7],v[6],v[9],v[8]
    return v
def model(path,mut=None):
    r0,r1,d,N,h,p,p0,p1,a,b=parameters(mut)
    k=(r1-r0)/N
    def q(u):return u**3-.5*u**4
    def sm(u):return 3*u*u-2*u**3
    Z=p*N-(p-p0)*a/2-(p-p1)*b/2
    def z(t):
        if t<=a:return p0*t+(p-p0)*a*q(t/a)
        if t>=N-b:
            u=(N-t)/b;return Z-(p1*(N-t)+(p-p1)*b*q(u))
        return p*t-(p-p0)*a/2
    def dz(t):
        if t<=a:return p0+(p-p0)*sm(t/a)
        if t>=N-b:return p1+(p-p1)*sm((N-t)/b)
        return p
    def ctr(t):
        rr=r0+k*t;th=h*2*math.pi*t
        zz=z(t)
        if mut=='redistributed':zz+=.23*math.sin(math.pi*t/N)**2*math.sin(2*math.pi*t/N)
        return V(rr*math.cos(th),rr*math.sin(th),zz)
    def tan(t):
        rr=r0+k*t;th=h*2*math.pi*t;w=h*2*math.pi
        return V(k*math.cos(th)-w*rr*math.sin(th),k*math.sin(th)+w*rr*math.cos(th),dz(t))
    n=round(N*96);ts=sorted(set([i*N/n for i in range(n+1)]+[a,N-b]));pts=[ctr(t) for t in ts]
    spine=cq.Edge.makeSpline(pts,tangents=(tan(0),tan(N)),parameters=ts,scale=False)
    # Plane perpendicular to exact tangent at the first endpoint.
    tv=tan(0).normalized();xd=tv.cross(V(0,0,1)).normalized()
    profile=cq.Workplane(cq.Plane(origin=pts[0],xDir=xd,normal=tv)).circle(d/2).val()
    s=cq.Solid.sweep(profile,[],cq.Wire.assembleEdges([spine]),makeSolid=True,isFrenet=True,transitionMode='transformed').clean()
    assert s.isValid() and len(s.Solids())==1,'invalid sweep'
    cq.exporters.export(s,str(path));return s
def read(p):return cq.importers.importStep(str(p)).val()
def views(s):return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0))
if __name__=='__main__':model(ROOT/'SPURV-0279.step')
