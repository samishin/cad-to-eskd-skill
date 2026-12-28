"""Orthogonal view / removed section / full view after cutting.
Geometry only. For a solid part, not assembly section conventions or released KD.
"""
import math
import cadquery as cq
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Pnt,gp_Dir,gp_Pln,gp_Ax2
from OCP.HLRBRep import HLRBRep_Algo,HLRBRep_HLRToShape
from OCP.HLRAlgo import HLRAlgo_Projector

def basis(normal,xdir):
    n=cq.Vector(*normal);x=cq.Vector(*xdir)
    if abs(n.Length-1)>1e-8 or abs(x.Length-1)>1e-8 or abs(n.dot(x))>1e-8:raise ValueError('Ортонормированный базис обязателен.')
    return n,x,n.cross(x)

def sample(edge):
    if edge.geomType()=='LINE':return [edge.startPoint(),edge.endPoint()]
    n=max(32,math.ceil(edge.Length()/.2))
    if n>10000:raise ValueError('Слишком сложная кривая для диагностической аппроксимации.')
    return [edge.positionAt(i/n) for i in range(n+1)]

def hlr(solid,normal,xdir):
    basis(normal,xdir)
    algo=HLRBRep_Algo();algo.Add(solid.wrapped)
    algo.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(0,0,0),gp_Dir(*normal),gp_Dir(*xdir))))
    algo.Update();algo.Hide();result=HLRBRep_HLRToShape(algo)
    out={}
    for label,method in [('sharp','VCompound'),('silhouette','OutLineVCompound'),('smooth','Rg1LineVCompound'),('seam','RgNLineVCompound')]:
        v=getattr(result,method)()
        out[label]=[] if v.IsNull() else [[(p.x,p.y) for p in sample(e)] for e in cq.Shape.cast(v).Edges()]
    return out

def cut_projection(solid,axis,coord,observer,xdir):
    """axis is X/Y/Z; observer +1 looks toward negative axis.
    Section uses the intersection with the plane; full cut uses visibility
    on the actual remaining solid, not a mirrored copy of section contours.
    """
    if not solid.isValid() or len(solid.Solids())!=1:raise ValueError('Нужно одно корректное тело.')
    if axis not in (0,1,2) or observer not in (-1,1) or not math.isfinite(coord):raise ValueError('Некорректная секущая.')
    b=solid.BoundingBox();lo=[b.xmin,b.ymin,b.zmin];hi=[b.xmax,b.ymax,b.zmax]
    if not lo[axis]+1e-6<coord<hi[axis]-1e-6:raise ValueError('Секущая должна проходить внутри габарита.')
    normal=tuple(observer if k==axis else 0 for k in range(3));n,x,y=basis(normal,xdir)
    pt=[0.,0.,0.];pt[axis]=coord
    op=BRepAlgoAPI_Section(solid.wrapped,gp_Pln(gp_Pnt(*pt),gp_Dir(*normal)),False);op.Build()
    if not op.IsDone():raise ValueError('Не вычислено пересечение.')
    edges=cq.Shape.cast(op.Shape()).Edges()
    if not edges:raise ValueError('Пустое сечение.')
    section=[[(p.dot(x),p.dot(y)) for p in sample(e)] for e in edges]
    pad=max(1.,b.DiagonalLength*.1)
    lower=[v-pad for v in lo];upper=[v+pad for v in hi]
    if observer==1:upper[axis]=coord
    else:lower[axis]=coord
    box=cq.Solid.makeBox(*(upper[k]-lower[k] for k in range(3)),cq.Vector(*lower))
    remain=solid.intersect(box).clean()
    if not remain.isValid() or not remain.Solids() or remain.Volume()<=0:raise ValueError('Не получена сохраняемая половина.')
    return {'normal':normal,'plane_coord_mm':coord,'axis':axis,'xdir':xdir,'section':section,'full':hlr(remain,normal,xdir),
            'remaining_volume_mm3':remain.Volume(),'remaining_solids':len(remain.Solids())}

def closed_loops(polys,tol=1e-5):
    """For hatch only. No repair or swallowing disconnected open boundaries."""
    todo=[list(p) for p in polys];loops=[]
    while todo:
        chain=todo.pop(0)
        while math.dist(chain[0],chain[-1])>tol:
            for i,seg in enumerate(todo):
                if math.dist(chain[-1],seg[0])<tol:chain.extend(seg[1:]);todo.pop(i);break
                if math.dist(chain[-1],seg[-1])<tol:chain.extend(seg[-2::-1]);todo.pop(i);break
            else:raise ValueError('Не замкнут контур сечения.')
        loops.append(chain)
    return loops

def inspect_section(path,axis,coord,observer,expected_sha=None):
    """Entry point for local, explicit section geometry; reject multiple roots."""
    import tempfile,hashlib
    from pathlib import Path
    p=Path(path);data=p.read_bytes();h=hashlib.sha256(data).hexdigest()
    if expected_sha is not None and h!=expected_sha:raise ValueError('Не совпадает ревизия STEP.')
    with tempfile.TemporaryDirectory(prefix='spurv-section-') as td:
        snap=Path(td)/'source.step';snap.write_bytes(data)
        shapes=cq.importers.importStep(str(snap)).vals()
    if len(shapes)!=1 or len(shapes[0].Solids())!=1:raise ValueError('Нужно одно тело и один результат STEP.')
    # Preserve upward +Z for vertical viewing planes; for horizontal use +X.
    if axis==0:xdir=(0,observer,0)
    elif axis==1:xdir=(-observer,0,0)
    else:xdir=(1,0,0)
    r=cut_projection(shapes[0],axis,coord,observer,xdir)
    # Detect unclosed contours before handing off hatching to drafter.
    r['closed_section_loops']=len(closed_loops(r['section']))
    if hashlib.sha256(p.read_bytes()).hexdigest()!=h:raise ValueError('STEP изменился при анализе.')
    return {'status':'section_geometry_only','step_sha256':h,**r,'manufacturing_release_allowed':False}

if __name__=='__main__':
    import sys,json
    from pathlib import Path
    try:r=inspect_section(sys.argv[1],int(sys.argv[3]),float(sys.argv[4]),int(sys.argv[5]),sys.argv[6] or None)
    except Exception as e:r={'status':'blocked','reason':str(e)}
    Path(sys.argv[2]).write_text(json.dumps(r,allow_nan=False,ensure_ascii=False),encoding='utf-8')
