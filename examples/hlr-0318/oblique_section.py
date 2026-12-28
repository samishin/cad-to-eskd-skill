"""Actual arbitrary orthogonal cutting plane, full remaining-solid HLR, source only."""
import math,cadquery as cq
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Pnt,gp_Dir,gp_Pln
from section_geometry import basis,sample,hlr,closed_loops
V=cq.Vector
def oblique_cut(solid,origin,normal,xdir):
    assert solid.isValid() and len(solid.Solids())==1,'one solid'
    n,x,y=basis(normal,xdir);p=V(*origin)
    q=BRepAlgoAPI_Section(solid.wrapped,gp_Pln(gp_Pnt(*origin),gp_Dir(*normal)),False);q.Build();assert q.IsDone(),'actual section operation'
    sec=[[(v.dot(x),v.dot(y)) for v in sample(e)] for e in cq.Shape.cast(q.Shape()).Edges()]
    assert sec and closed_loops(sec),'closed actual section curves'
    b=solid.BoundingBox();D=4*(b.DiagonalLength+p.Length+10)
    vv=[p-D*x-D*y,p+D*x-D*y,p+D*x+D*y,p-D*x+D*y]
    w=cq.Wire.makePolygon(vv+[vv[0]]);half=cq.Solid.extrudeLinear(w,[],-D*n)
    rem=solid.intersect(half)
    assert rem.isValid() and rem.Solids() and rem.Volume()>0,'actual remaining half'
    return {'normal':normal,'origin':origin,'xdir':xdir,'section':sec,'full':hlr(rem,normal,xdir),'remaining_volume_mm3':rem.Volume(),'remaining_solids':len(rem.Solids())}
