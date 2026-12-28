"""Civil authorial analytical sphere/torus and independently milled open features."""
from pathlib import Path
import math,json,hashlib
import cadquery as cq
from section_geometry import hlr,cut_projection
ROOT=Path(__file__).parent;R=json.loads((ROOT/'requirements.json').read_text());V=cq.Vector
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def vp(q):return V(q[0],q[1],0)
def model(path,mut=None):
    fr=28;sr=16;fl=16;tx=20;tr=4;mr=20;cs=44;rs=20;join=56;end=64
    if mut=='flange_d':fr+=.4
    if mut=='torus_radius':tr=4.4;tx=fl+tr;mr=sr+tr
    if mut=='sphere_radius':rs=20.4;end=cs+rs;join=cs+math.sqrt(rs*rs-sr*sr)
    if mut=='sphere_center':cs+=.5;join+=.5;end+=.5
    start=[(0,0),(0,fr),(fl,fr),(fl,mr)];edges=[cq.Edge.makeLine(vp(a),vp(b)) for a,b in zip(start,start[1:])]
    t0=(fl,mr);t1=(tx,sr);tm=(tx-tr/math.sqrt(2),mr-tr/math.sqrt(2))
    if mut=='torus_chord':edges.append(cq.Edge.makeLine(vp(t0),vp(t1)))
    else:edges.append(cq.Edge.makeThreePointArc(vp(t0),vp(tm),vp(t1)))
    edges.append(cq.Edge.makeLine(vp(t1),vp((join,sr))))
    sm=(cs+rs*math.cos(math.atan2(sr,join-cs)/2),rs*math.sin(math.atan2(sr,join-cs)/2))
    if mut=='sphere_cone':edges.append(cq.Edge.makeLine(vp((join,sr)),vp((end,0))))
    else:edges.append(cq.Edge.makeThreePointArc(vp((join,sr)),vp(sm),vp((end,0))))
    edges.append(cq.Edge.makeLine(vp((end,0)),vp((0,0))));wire=cq.Wire.assembleEdges(edges);s=cq.Solid.revolve(wire,[],360,V(0,0,0),V(1,0,0))
    flat=25.5 if mut=='phase_flat_depth' else 25;flen=2.3 if mut=='phase_flat_length' else 2
    if mut!='missing_phase_flat':s=s.cut(cq.Solid.makeBox(flen+.5,20,70,V(-.5,flat,-35)))
    nx=3.4 if mut=='notch_station' else 3;nl=8.4 if mut=='notch_length' else 8;nw=10.4 if mut=='notch_width' else 10;nf=19.4 if mut=='notch_floor' else 19
    box=cq.Solid.makeBox(nl,20,nw,V(nx,nf,-nw/2))
    if mut=='notch_mirror':box=box.rotate((0,0,0),(1,0,0),180)
    if mut=='notch_quarter_turn':box=box.rotate((0,0,0),(1,0,0),90)
    if mut!='missing_notch':s=s.cut(box)
    w=4.3 if mut=='window_radius' else 4;x1=33.4 if mut=='window_station' else 33;x2=39.4 if mut=='window_station' else 39
    depth=15 if mut=='window_blind' else 34;z0=-1 if mut=='window_blind' else -17
    if mut=='window_square_ends':tool=cq.Solid.makeBox(x2-x1+2*w,2*w,depth,V(x1-w,-w,z0))
    else:
        tool=cq.Solid.makeBox(x2-x1,2*w,depth,V(x1,-w,z0)).fuse(cq.Solid.makeCylinder(w,depth,V(x1,0,z0))).fuse(cq.Solid.makeCylinder(w,depth,V(x2,0,z0))).clean()
    if mut=='window_quarter_turn':tool=tool.rotate((0,0,0),(1,0,0),90)
    if mut=='window_axis_45':tool=tool.rotate((0,0,0),(1,0,0),45)
    if mut!='missing_window':s=s.cut(tool)
    s=s.clean();assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path),exportType='STEP')
def views(s):
    # Main looking along +Z; top looking along +Y; independent rear end from -X.
    return hlr(s,(0,0,1),(1,0,0)),hlr(s,(0,1,0),(1,0,0)),hlr(s,(-1,0,0),(0,1,0)),cut_projection(s,0,7,1,(0,1,0)),cut_projection(s,0,36,-1,(0,1,0))
if __name__=='__main__':model(ROOT/'SPURV-0350.step')
