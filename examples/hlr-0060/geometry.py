"""Авторская учебная втулка с лысками и продольным фрезерованным пазом."""
import cadquery as cq
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Pln,gp_Pnt,gp_Dir
from pathlib import Path
import math
ROOT=Path(__file__).parent
# Axis Z, signed radial port addresses at +45° and -45° from the +X index flat.
outer=[(0,35),(1,36),(11,36),(12,35),(12,30),(46,30),(46,24),(59,24),(60,23)]
inner=[(60,15),(59,14),(48,14),(48,10),(1,10),(0,11)]
A=45; B=-45
def vector(angle,u,z=28):
    a=math.radians(angle);return cq.Vector(u*math.cos(a),u*math.sin(a),z)
def nrm(angle):
    a=math.radians(angle);return (math.cos(a),math.sin(a),0)
def tangent(angle):
    a=math.radians(angle);return (-math.sin(a),math.cos(a),0)
def make_model(path,swap=False,depth_shift=0,pad_shift=0,port_angle_shift=0):
    # Workplane XZ local coordinates (radius, axial height).
    s=cq.Workplane("XZ").polyline([(r,z) for z,r in outer+inner]).close().revolve(360,(0,0),(0,1)).val()
    s=s.cut(cq.Solid.makeBox(20,90,12,cq.Vector(32,-45,0))) # reference index flat
    for ang in (A,B):
        off=pad_shift if ang==A else 0
        box=cq.Solid.makeBox(20,80,20,cq.Vector(25+off,-40,18)).rotate((0,0,0),(0,0,1),ang)
        s=s.cut(box)
        # Pad normal and local address for the hole; rotational displacement is a separate fault.
        pa=ang+(port_angle_shift if ang==A else 0)
        axis=-vector(pa,1,0)
        top=25+off
        open_port=(ang==A)^swap
        bottom=8 if open_port else 15-depth_shift
        s=s.cut(cq.Solid.makeCylinder(3.5,top-.6-bottom,vector(pa,top-.6),axis))
        s=s.cut(cq.Solid.makeCone(4.1,3.5,.6,vector(pa,top),axis))
        if not open_port:
            h=3.5/math.tan(math.radians(59))
            s=s.cut(cq.Solid.makeCone(3.5,0,h,vector(pa,bottom),axis))
    assert s.isValid() and len(s.Solids())==1
    cq.exporters.export(s,str(path))
    return s
def section(s,point,normal):
    cut=BRepAlgoAPI_Section(s.wrapped,gp_Pln(gp_Pnt(*point),gp_Dir(*normal)),False);cut.Build()
    assert cut.IsDone()
    return cq.Shape.cast(cut.Shape()).Edges()
def pt(v):return (v.x,v.y,v.z)
def sample(e,tol=.03):
    if e.geomType()=="LINE":return [pt(e.startPoint()),pt(e.endPoint())]
    n=max(8,int(e.Length()/0.3)+1)
    return [pt(e.positionAt(k/n)) for k in range(n+1)]
def loops(edges):
    """Assemble by geometric endpoints, preserving non-linear profile order."""
    pending=[sample(e) for e in edges];result=[]
    while pending:
        chain=pending.pop(0)
        while math.dist(chain[0],chain[-1])>1e-5:
            for i,seg in enumerate(pending):
                if math.dist(chain[-1],seg[0])<1e-5:
                    chain+=seg[1:];pending.pop(i);break
                if math.dist(chain[-1],seg[-1])<1e-5:
                    chain+=seg[-2::-1];pending.pop(i);break
            else:raise ValueError("unclosed section")
        result.append(chain)
    return result
def visible_edges(s,normal,xdir):
    """Native hidden-line removal from BRep, returns projected 2D edges.
    Excludes tangent/seam-only edges; includes true silhouette edges.
    """
    from OCP.HLRBRep import HLRBRep_Algo,HLRBRep_HLRToShape
    from OCP.HLRAlgo import HLRAlgo_Projector
    from OCP.gp import gp_Ax2
    a=HLRBRep_Algo();a.Add(s.wrapped)
    a.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(0,0,0),gp_Dir(*normal),gp_Dir(*xdir))))
    a.Update();a.Hide();h=HLRBRep_HLRToShape(a)
    out=[]
    for c in (h.VCompound(),h.OutLineVCompound()):
        if not c.IsNull():out+=cq.Shape.cast(c).Edges()
    return out

if __name__=="__main__":
    s=make_model(ROOT/"SPURV-0060.step")
    for a in (A,B):
        edges=section(s,(0,0,0),tangent(a))
        print("section",a,len(edges),[(e.geomType(),round(e.Length(),3)) for e in edges], "loops",list(map(len,loops(edges))))
    print("volume",s.Volume())
