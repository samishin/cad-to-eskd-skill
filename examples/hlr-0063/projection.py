"""Common kernel projection and closed-section contour sampling."""
import cadquery as cq
import math
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Pln,gp_Pnt,gp_Dir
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

