"""Civil educational three-lobed shaft, six actual mutually tangent alternating curvature arcs."""
from pathlib import Path
import copy,json,sys,math
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def lobe_arcs(k):
    r=k['convex_radius'];v=k['concave_radius'];a=k['convex_center_distance'];n=k['count'];phase=math.radians(k['phase_deg'])
    spacing=2*math.pi/n;half=spacing/2
    b=a*math.cos(half)+math.sqrt((r+v)**2-a*a*math.sin(half)**2)
    unit=lambda t:(math.cos(t),math.sin(t))
    mul=lambda p,k:(p[0]*k,p[1]*k)
    plus=lambda p,q:(p[0]+q[0],p[1]+q[1])
    convex=[mul(unit(phase+i*spacing),a) for i in range(n)]
    concave=[mul(unit(phase+(i+.5)*spacing),b) for i in range(n)]
    def tangent(c,d):return plus(mul(c,v/(r+v)),mul(d,r/(r+v)))
    L=[];V=[]
    for i in range(n):
        c=convex[i];d=concave[i];t0=tangent(c,concave[(i-1)%n]);t1=tangent(c,d);t2=tangent(convex[(i+1)%n],d)
        L.append((t0,plus(c,mul(unit(phase+i*spacing),r)),t1,c,r))
        V.append((t1,plus(d,mul(unit(phase+(i+.5)*spacing),-v)),t2,d,v))
    return [q for p in zip(L,V) for q in p]
def make_model(path,mutation=None):
    k=copy.deepcopy(R);l=k['lobed'];m=k['round'];g=k['groove'];e=k['end'];h=k['cross_hole']
    if mutation=='lobe_length':l['length']+=.3
    if mutation=='convex_r':l['convex_radius']+=.3
    if mutation=='concave_r':l['concave_radius']+=.3
    if mutation=='center_distance':l['convex_center_distance']+=.3
    if mutation=='phase':l['phase_deg']=15
    if mutation=='lobe_count':l['count']=4
    if mutation=='round_d':m['diameter']+=.3
    if mutation=='round_length':m['length']+=.3
    if mutation=='groove_d':g['diameter']+=.3
    if mutation=='groove_length':g['length']+=.3
    if mutation=='end_d':e['diameter']+=.3
    if mutation=='end_length':e['length']+=.3
    if mutation=='chamfer':e['chamfer']+=.3
    if mutation=='hole_x':h['x']+=.4
    if mutation=='hole_d':h['diameter']+=.3
    arcs=lobe_arcs(l);V=lambda p:cq.Vector(0,p[0],p[1]);edges=[cq.Edge.makeThreePointArc(V(p),V(q),V(r)) for p,q,r,_,_ in arcs]
    wire=cq.Wire.assembleEdges(edges);solid=cq.Solid.extrudeLinear(wire,[],cq.Vector(l['length'],0,0))
    x0=l['length'];x1=x0+m['length'];x2=x1+g['length'];x3=x2+e['length'];a=cq.Vector(1,0,0)
    def cyl(d,lo,hi):return cq.Solid.makeCylinder(d/2,hi-lo,cq.Vector(lo,0,0),a)
    solid=solid.fuse(cyl(m['diameter'],x0,x1)).fuse(cyl(g['diameter'],x1,x2)).fuse(cyl(e['diameter'],x2,x3-e['chamfer']))
    solid=solid.fuse(cq.Solid.makeCone(e['diameter']/2,e['diameter']/2-e['chamfer'],e['chamfer'],cq.Vector(x3-e['chamfer'],0,0),a))
    if mutation=='hole_axis':tool=cq.Solid.makeCylinder(h['diameter']/2,40,cq.Vector(h['x'],-20,0),cq.Vector(0,1,0))
    else:tool=cq.Solid.makeCylinder(h['diameter']/2,40,cq.Vector(h['x'],0,-20),cq.Vector(0,0,1))
    solid=solid.cut(tool).clean()
    if mutation=='shift':solid=solid.translate(cq.Vector(0,0,.2))
    assert solid.isValid() and len(solid.Solids())==1
    cq.exporters.export(solid,str(path));return solid
def views(s):
    return [hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,0,14,1,(0,1,0)),cut_projection(s,0,46,-1,(0,-1,0))]
if __name__=='__main__':make_model(ROOT/'SPURV-0156.step')
