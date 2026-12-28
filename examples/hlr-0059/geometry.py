"""Авторская учебная втулка с лысками и продольным фрезерованным пазом."""
import cadquery as cq
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Pln,gp_Pnt,gp_Dir
from pathlib import Path
import math
ROOT=Path(__file__).parent
outer=[(0,19),(1,20),(20,20),(20,18.5),(24,18.5),(24,24),(66,24),(66,40),(68,42),(86,42),(88,40)]
inner=[(88,15.5),(86.5,14),(58,14),(58,10),(1,10),(0,11)]
def make_model(path,slot_shift=0,flat_shift=0,hole_shift=0):
    s=cq.Workplane("XY").polyline(outer+inner).close().revolve(360,(0,0),(1,0)).val()
    for y in (-20,20):
        for z in (-20,20):
            s=s.cut(cq.Solid.makeCylinder(4,22,cq.Vector(66,y+(hole_shift if y==20 and z==20 else 0),z),cq.Vector(1,0,0)))
    # two longitudinal flats, clipping the flange only
    s=s.cut(cq.Solid.makeBox(24,30,100,cq.Vector(65,35+flat_shift,-50)))
    s=s.cut(cq.Solid.makeBox(24,30,100,cq.Vector(65,-65+flat_shift,-50)))
    cutter=cq.Workplane("XY").center(45+slot_shift,0).slot2D(30,8,0).extrude(15).translate((0,0,21)).val()
    s=s.cut(cutter)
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
if __name__=="__main__":
    s=make_model(ROOT/"SPURV-0059.step")
    for name,p,n in [("A",(0,0,0),(0,1,0)),("B",(45,0,0),(1,0,0))]:
        ss=section(s,p,n);print(name,len(ss),[(e.geomType(),round(e.Length(),4)) for e in ss]); print("loops",list(map(len,loops(ss))))
    print("volume",s.Volume())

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

def end_projection(s):
    """Projection from +X. Omit only the author-confirmed, conventional
    thread-mouth chamfer circle, not other circular edges."""
    keep=[];omitted=[]
    for e in visible_edges(s,(1,0,0),(0,1,0)):
        b=e.BoundingBox()
        if e.geomType()=="CIRCLE" and max(abs(b.xmin+15.5),abs(b.xmax-15.5),abs(b.ymin+15.5),abs(b.ymax-15.5))<1e-5:
            omitted.append(e)
        else:keep.append(e)
    assert len(omitted)==1,"thread chamfer not uniquely addressed"
    return keep
