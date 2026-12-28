"""Actual constant-normal-thickness civilian panel; analytic tangent offsets, no forming process."""
from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent
R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def unit(a):m=math.hypot(*a);return tuple(v/m for v in a)
def normal(a):return (-a[1],a[0])
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def rotate(a,t):return (a[0]*math.cos(t)-a[1]*math.sin(t),a[0]*math.sin(t)+a[1]*math.cos(t))
def box(x0,y0,z0,x1,y1,z1):return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def midcurve(vertices,radius):
    """Return straight / arc pieces in true tangent order."""
    vertices=[tuple(v) for v in vertices];parts=[];prev=vertices[0]
    for i,c in enumerate(vertices[1:-1],1):
        a,b=vertices[i-1],vertices[i+1];u=unit(sub(c,a));v=unit(sub(b,c))
        turn=math.atan2(cross(u,v),sum(x*y for x,y in zip(u,v)));assert abs(turn)>1e-5
        sign=math.copysign(1,turn);setback=radius*math.tan(abs(turn)/2)
        p=add(c,u,-setback);q=add(c,v,setback);oc=add(p,normal(u),radius*sign)
        assert math.dist(oc,add(q,normal(v),radius*sign))<1e-9 and math.dist(oc,p)>0
        assert sum(x*y for x,y in zip(sub(p,prev),u))>0,'non-overlapping bends'
        parts.append({'kind':'line','a':prev,'b':p,'d':u})
        parts.append({'kind':'arc','a':p,'b':q,'center':oc,'r':radius,'turn':turn,'sign':sign,'u':u,'v':v})
        prev=q
    d=unit(sub(vertices[-1],prev));parts.append({'kind':'line','a':prev,'b':vertices[-1],'d':d})
    return parts
def length(parts):return sum(math.dist(q['a'],q['b']) if q['kind']=='line' else q['r']*abs(q['turn']) for q in parts)
def offset_arc(part,offset,phase):
    assert part['kind']=='arc'
    a=rotate(sub(part['a'],part['center']),phase*part['turn'])
    r=part['r']-part['sign']*offset;assert r>0
    return add(part['center'],unit(a),r)
def station(part,t):
    if part['kind']=='line':return add(part['a'],sub(part['b'],part['a']),t),normal(part['d'])
    q=offset_arc(part,0,t);d=rotate(part['u'],t*part['turn']);return q,normal(d)
def bridge_solid(parts,t,y0,y1):
    def v(q):return V(q[0],y0,q[1])
    def edge(p,o,reverse=False):
        if p['kind']=='line':
            a,b=(add(q,normal(p['d']),o) for q in (p['a'],p['b']))
            return cq.Edge.makeLine(v(b if reverse else a),v(a if reverse else b))
        a,m,b=[offset_arc(p,o,k) for k in (0,.5,1)]
        return cq.Edge.makeThreePointArc(v(b if reverse else a),v(m),v(a if reverse else b))
    edges=[edge(p,t/2) for p in parts]
    a=parts[-1]['b'];n=normal(parts[-1]['d'])
    edges.append(cq.Edge.makeLine(v(add(a,n,t/2)),v(add(a,n,-t/2))))
    edges.extend(edge(p,-t/2,True) for p in reversed(parts))
    a=parts[0]['a'];n=normal(parts[0]['d'])
    edges.append(cq.Edge.makeLine(v(add(a,n,-t/2)),v(add(a,n,t/2))))
    w=cq.Wire.assembleEdges(edges);assert w.IsClosed()
    return cq.Solid.extrudeLinear(w,[],V(0,y1-y0,0))
def nominal_parts():return midcurve(R['bridge']['midcurve_vertices_xz_mm'],R['bridge']['midcurve_bend_radius_mm'])
def make_model(path,m=None):
    L=131 if m=='length' else 130;W=81 if m=='width' else 80;t=2.2 if m=='thickness' else 2
    xlo=27 if m=='window_x' else 26;xhi=104
    yl=21 if m=='window_first' else 20;yh=(60 if m=='equal_windows' else (65 if m=='window_second' else 66))
    y0=31.5 if m=='bridge_shift' else 31;y1=49.5 if m=='bridge_shift' else (48 if m=='bridge_width' else 49)
    verts=[list(v) for v in R['bridge']['midcurve_vertices_xz_mm']]
    if m=='low_height':verts[2][1]+=.8
    if m=='high_height':verts[3][1]-=.8
    if m=='swap_heights':verts[2][1],verts[3][1]=verts[3][1],verts[2][1]
    if m=='separate_bridge':verts[0][0]=26.2;verts[-1][0]=103.8
    radius=4.4 if m=='bend_radius' else 4
    parts=midcurve(verts,radius)
    base=box(0,0,-t/2,L,W,t/2).cut(box(xlo,yl,-5,xhi,yh,5))
    bridge=bridge_solid(parts,2.4 if m=='bridge_thickness' else t,y0,y1)
    if m=='bridge_missing':s=base
    elif m=='separate_bridge':s=cq.Compound.makeCompound([base,bridge])
    else:s=base.fuse(bridge)
    if m=='window_filled':s=s.fuse(box(26,20,-t/2,104,31,t/2))
    s=s.clean();assert s.isValid()
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
    return hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,40,-1,(1,0,0)),cut_projection(s,0,64,1,(0,1,0))
if __name__=='__main__':make_model(ROOT/'SPURV-0320.step')
