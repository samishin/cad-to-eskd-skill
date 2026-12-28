"""Civil educational three-lobed internal passage; true tangency and a clipped arc cap."""
from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def polar(c,r,t):return (c[0]+r*math.cos(t),c[1]+r*math.sin(t))
def angle(p,c):return math.atan2(p[1]-c[1],p[0]-c[0])
def tangent(a,b,r,s):return tuple((s*x+r*y)/(r+s) for x,y in zip(a,b))
def nominal_arcs(k):
    r=k['convex_radius_mm'];s=k['concave_radius_mm'];a=k['convex_center_distance_mm'];phase=math.radians(k['phase_deg']);n=k['count'];pitch=2*math.pi/n;half=pitch/2
    b=a*math.cos(half)+math.sqrt((r+s)**2-a*a*math.sin(half)**2)
    cv=[polar((0,0),a,phase+j*pitch) for j in range(n)];cc=[polar((0,0),b,phase+(j+.5)*pitch) for j in range(n)]
    out=[]
    for j in range(n):
        c,d=cv[j],cc[j];p=tangent(c,cc[(j-1)%n],r,s);q=tangent(c,d,r,s);e=tangent(cv[(j+1)%n],d,r,s)
        out.append({'kind':'arc','side':'convex','id':f'v{j}','center':c,'r':r,'a':p,'m':polar(c,r,phase+j*pitch),'b':q})
        out.append({'kind':'arc','side':'concave','id':f'c{j}','center':d,'r':s,'a':q,'m':polar(d,s,phase+(j+.5)*pitch+math.pi),'b':e})
    return out
def local_flat(arcs,k,flat_at,index=0):
    # Clip only the selected convex arc apex with a chord normal to lobe phase.
    i=2*index;arc=arcs[i];c=arc['center'];r=arc['r'];phi=math.radians(k['phase_deg'])+index*2*math.pi/k['count'];a=k['convex_center_distance_mm']
    ang=math.acos((flat_at-a)/r);p=polar(c,r,phi-ang);q=polar(c,r,phi+ang)
    a0=angle(arc['a'],c)-phi;a1=angle(arc['b'],c)-phi
    while a0>0:a0-=2*math.pi
    while a1<0:a1+=2*math.pi
    assert a0<-ang<ang<a1
    v1=dict(arc,a=arc['a'],m=polar(c,r,phi+(a0-ang)/2),b=p,id=arc['id']+'a')
    v2=dict(arc,a=q,m=polar(c,r,phi+(a1+ang)/2),b=arc['b'],id=arc['id']+'b')
    return arcs[:i]+[v1,{'kind':'line','a':p,'b':q,'id':'flat'},v2]+arcs[i+1:]
def tool(arcs,z,h):
    def pp(q):return V(q[0],q[1],z)
    e=[]
    for q in arcs:
        if q['kind']=='arc':e.append(cq.Edge.makeThreePointArc(pp(q['a']),pp(q['m']),pp(q['b'])))
        else:e.append(cq.Edge.makeLine(pp(q['a']),pp(q['b'])))
    wire=cq.Wire.assembleEdges(e);assert wire.IsClosed()
    return cq.Solid.extrudeLinear(wire,[],V(0,0,h))
def make_model(path,mut=None):
    k=dict(R['void_profile'])
    if mut=='convex_radius':k['convex_radius_mm']+=.3
    if mut=='concave_radius':k['concave_radius_mm']+=.4
    if mut=='center_distance':k['convex_center_distance_mm']+=.25
    if mut=='phase':k['phase_deg']=5
    rr=35.5 if mut=='outer_d' else 35;flat=32.4 if mut=='outer_flat' else 32;L=50.5 if mut=='length' else 50;z=22.5 if mut=='station' else 22
    s=cq.Solid.makeCylinder(rr,L).cut(cq.Solid.makeBox(20,90,L+2,V(flat,-45,-1)))
    arcs=nominal_arcs(k)
    if mut=='wrong_tangent':arcs[3]=dict(arcs[3],m=add(arcs[3]['m'],(.35,0)))
    cap=21.4 if mut=='chord_position' else 21
    upper=arcs if mut=='chord_missing' else local_flat(arcs,k,cap,1 if mut=='chord_wrong_lobe' else 0)
    lower=upper if mut=='chord_both' else arcs
    s=s.cut(tool(lower,-1,z+1)).cut(tool(upper,z,L-z+1)).clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,2,11,1,(1,0,0)),cut_projection(s,2,36,1,(1,0,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0325.step')
