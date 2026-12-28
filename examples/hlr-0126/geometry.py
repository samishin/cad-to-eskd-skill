"""Civil educational three-lobed tangent-arc packaging cam. No motion design."""
from pathlib import Path
import copy,json,sys,math
import cadquery as cq
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
from section_geometry import hlr,cut_projection,closed_loops
R=json.loads((ROOT/'requirements.json').read_text())
def tangent(ci,cj):
    dx=cj['x']-ci['x'];dy=cj['y']-ci['y'];L=math.hypot(dx,dy);ux,uy=dx/L,dy/L;k=(ci['radius']-cj['radius'])/L
    n=(k*ux+math.sqrt(1-k*k)*uy,k*uy-math.sqrt(1-k*k)*ux)
    def p(c):return (c['x']+c['radius']*n[0],c['y']+c['radius']*n[1])
    return p(ci),p(cj),math.atan2(n[1],n[0])
def contour(arcs):
    t=[tangent(arcs[i],arcs[(i+1)%3]) for i in range(3)];rows=[]
    for i,c in enumerate(arcs):
        a0=t[(i-1)%3][2];a1=t[i][2]
        while a1<=a0:a1+=2*math.pi
        assert 0<a1-a0<math.pi,'convex arc required'
        def p(a):return(c['x']+c['radius']*math.cos(a),c['y']+c['radius']*math.sin(a))
        rows.append((p(a0),p((a0+a1)/2),p(a1),t[i][1],a0,a1))
    return rows
def make_model(path,mutation=None):
    r=copy.deepcopy(R);cs=r['contour']['arcs'];h=r['holes'];t=r['base_thickness'];b=r['bore'];hub=r['hub'];k=r['keyway']
    if mutation=='arc1_radius':cs[0]['radius']+=.3
    if mutation=='arc2_radius':cs[1]['radius']+=.3
    if mutation=='arc3_radius':cs[2]['radius']+=.3
    if mutation=='arc1_center':cs[0]['x']+=.5
    if mutation=='arc2_center':cs[1]['y']+=.5
    if mutation=='arc3_center':cs[2]['x']+=.5
    if mutation=='thickness':t+=.3
    if mutation=='hub_d':hub['diameter']+=.3
    if mutation=='hub_height':hub['height_total']+=.4
    if mutation=='bore_d':b['diameter']+=.2
    if mutation=='keyway_width':k['width']+=.3
    if mutation=='keyway_floor':k['floor_x']+=.3
    if mutation=='hole1_d':h[0]['diameter']+=.2
    if mutation=='hole2_d':h[1]['diameter']+=.2
    if mutation=='cb_d':h[1]['cb_diameter']+=.3
    if mutation=='cb_depth':h[1]['cb_depth']+=.3
    edges=[];v=lambda p:cq.Vector(*p,0)
    for i,(p0,pm,p1,p2,_,_) in enumerate(contour(cs)):
        if mutation=='arc3_chord' and i==2:edges.append(cq.Edge.makeLine(v(p0),v(p1)))
        else:edges.append(cq.Edge.makeThreePointArc(v(p0),v(pm),v(p1)))
        edges.append(cq.Edge.makeLine(v(p1),v(p2)))
    wire=cq.Wire.assembleEdges(edges);s=cq.Solid.extrudeLinear(wire,[],cq.Vector(0,0,t))
    s=s.fuse(cq.Solid.makeCylinder(hub['diameter']/2,hub['height_total']-t,cq.Vector(0,0,t)))
    s=s.cut(cq.Solid.makeCylinder(b['diameter']/2,hub['height_total']+2,cq.Vector(0,0,-1)))
    key=cq.Solid.makeBox(k['floor_x']-6,k['width'],hub['height_total']+2,cq.Vector(6,-k['width']/2,-1))
    if mutation=='keyway_side':key=key.rotate((0,0,0),(0,0,1),180)
    s=s.cut(key)
    for i,p in enumerate(h):
        c=cs[i];x=c['x']+(.5 if mutation=='hole1_shift' and i==0 else 0);y=c['y']+(.5 if mutation=='hole2_shift' and i==1 else 0)
        s=s.cut(cq.Solid.makeCylinder(p['diameter']/2,t+2,cq.Vector(x,y,-1)))
        if i==1:
            z=-1 if mutation=='cb_side' else t-p['cb_depth']
            depth=p['cb_depth']+1
            s=s.cut(cq.Solid.makeCylinder(p['cb_diameter']/2,depth,cq.Vector(x,y,z)))
    s=s.clean();assert len(s.Solids())==1 and s.isValid()
    cq.exporters.export(s,str(path));return s
def views(s):
    return [hlr(s,(0,-1,0),(1,0,0)),hlr(s,(0,0,1),(1,0,0)),cut_projection(s,1,0,-1,(1,0,0)),cut_projection(s,1,-6,1,(-1,0,0))]
if __name__=='__main__':make_model(ROOT/'SPURV-0126.step')
