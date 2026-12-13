"""Раздельная приёмка технологического DXF и направления гибов в STEP."""
from math import isfinite, radians
import ezdxf
from z_bracket_model import HOLES,LENGTHS,R,S,TURNS,W

def expected(k):
    if len(k)!=2 or not all(isfinite(x) and 0<=x<=1 for x in k):
        raise ValueError("DXF_K")
    a,b=(radians(abs(t))*(R+S*f) for t,f in zip(TURNS,k))
    l,m,n=LENGTHS
    ends=(0,l+a,l+a+m+b)
    length=ends[2]+n
    holes=[(offset+x,y,d/2) for offset,(x,y,d) in zip(ends,HOLES)]
    folds=[l+a/2,ends[1]+m+b/2]
    return length,holes,folds

def draw(path,k,defect=""):
    doc=ezdxf.new("R2010",units=4)
    for layer in ("CUT","BEND"):doc.layers.new(layer)
    m=doc.modelspace()
    l,holes,folds=expected(k)
    l=round(l,9)
    m.add_lwpolyline([(0,0),(l,0),(l,W),(0,W)],close=True,dxfattribs={"layer":"CUT"})
    for i,(x,y,r) in enumerate(holes):
        m.add_circle((x+(.5 if defect=="middle" and i==1 else 0),y),r,dxfattribs={"layer":"CUT"})
    for i,x in enumerate(folds):
        x+=.5 if defect=="fold" and i==1 else 0
        m.add_line((x,0),(x,W),dxfattribs={"layer":"CUT" if defect=="layer" and i==1 else "BEND"})
    doc.saveas(path)

def audit(path,k):
    doc=ezdxf.readfile(path)
    if doc.units!=4:raise ValueError("DXF_UNITS")
    if doc.audit().has_errors:raise ValueError("DXF_STRUCTURE")
    m=doc.modelspace()
    pathes=list(m.query('LWPOLYLINE[layer=="CUT"]'))
    holes=list(m.query('CIRCLE[layer=="CUT"]'))
    folds=list(m.query('LINE[layer=="BEND"]'))
    if (len(m),len(pathes),len(holes),len(folds))!=(6,1,3,2):
        raise ValueError("DXF_LAYER_ROLES")
    l,h,f=expected(k)
    p=pathes[0]
    points=list(p.get_points("xyseb"))
    def close(a,b):
        return len(a)==len(b) and all(abs(x-y)<=.002 for x,y in zip(a,b))
    corners=[(0,0),(l,0),(l,W),(0,W)]
    if not (p.closed and len(points)==4 and p.dxf.elevation==0 and p.dxf.extrusion==(0,0,1)
            and p.dxf.const_width==0 and all(tuple(row[2:])==(0,0,0) for row in points)
            and any(all(close(a[:2],b) for a,b in zip(points,v[i:]+v[:i])) for v in (corners,corners[::-1]) for i in range(4))):
        raise ValueError("DXF_CONTOUR")
    hh=sorted((tuple(c.dxf.center),c.dxf.radius,tuple(c.dxf.extrusion)) for c in holes)
    for ((pt,r,n),(x,y,rr)) in zip(hh,h):
        if not (close(pt,(x,y,0)) and close((r,),(rr,)) and n==(0,0,1)):
            raise ValueError("DXF_HOLE_POSITION")
    ends=sorted(sorted((tuple(e.dxf.start),tuple(e.dxf.end))) for e in folds)
    for (a,b),x in zip(ends,f):
        if not (close(a,(x,0,0)) and close(b,(x,W,0))):
            raise ValueError("DXF_BEND_POSITION")
    return {"length_mm":l,"holes":h,"bend_centers_mm":f,"machine_ready":False}
