"""Diagnostic 1:1 flat layout; no controller assumptions, no toolpath."""
from pathlib import Path
import math
import ezdxf
from geometry import ROOT,flat

def create(path, *, layout=False, mutation=None):
    f=flat()
    if mutation=="shift":f["x0"]+=.5;f["x1"]+=.5
    if mutation=="wrong_K":f["length"]+=math.pi*.2/2;f["x1"]+=math.pi*.2/4
    if mutation=="wrong_window":f["x1"]-=.3
    d=ezdxf.new("R2013",setup=False)
    d.units=1 if mutation=="inch" else 4;d.header["$MEASUREMENT"]=1
    d.layers.new("CUT",dxfattribs={"color":7})
    if layout or mutation=="bend_in_cut":
        d.layers.new("BEND",dxfattribs={"color":5,"plot":0})
    m=d.modelspace()
    o=[(0,0),(f["length"],0),(f["length"],f["width"]),(0,f["width"])]
    h=[(f["x0"],f["y0"]),(f["x1"],f["y0"]),(f["x1"],f["y1"]),(f["x0"],f["y1"])]
    m.add_lwpolyline(o,close=True,dxfattribs={"layer":"CUT"})
    m.add_lwpolyline(h,close=mutation!="open",dxfattribs={"layer":"CUT"})
    if layout:
        x=f["bend_center"]
        if mutation=="duplicate":m.add_line((x,0),(x,f["width"]),dxfattribs={"layer":"BEND"})
        elif mutation=="partial_duplicate":
            m.add_line((x,0),(x,f["y0"]+.4),dxfattribs={"layer":"BEND"})
            m.add_line((x,f["y1"]),(x,f["width"]),dxfattribs={"layer":"BEND"})
        else:
            m.add_line((x,0),(x,f["y0"]),dxfattribs={"layer":"CUT" if mutation=="wrong_layer" else "BEND"})
            m.add_line((x,f["y1"]),(x,f["width"]),dxfattribs={"layer":"BEND"})
    if mutation=="bend_in_cut":m.add_line((f["bend_center"],0),(f["bend_center"],f["width"]),dxfattribs={"layer":"BEND"})
    if mutation=="duplicate_cut":m.add_line(h[1],h[2],dxfattribs={"layer":"CUT"})
    d.saveas(str(path))

def close(a,b,tol=2e-6):return abs(a-b)<tol
def eqpt(a,b):return all(close(x,y) for x,y in zip(a,b))
def overlap_collinear(a,b,c,d,tol=2e-6):
    v=(b[0]-a[0],b[1]-a[1]);L=math.hypot(*v)
    if L<tol:return False
    u=(v[0]/L,v[1]/L);n=(-u[1],u[0])
    def delta(p):return (p[0]-a[0],p[1]-a[1])
    def proj(p,w):return sum(x*y for x,y in zip(delta(p),w))
    if abs(proj(c,n))>tol or abs(proj(d,n))>tol:return False
    lo,hi=sorted((proj(c,u),proj(d,u)))
    return min(L,hi)-max(0,lo)>tol

def audit(path,measured,layout=False):
    d=ezdxf.readfile(str(path)); assert d.units==4 and d.header['$MEASUREMENT']==1,"DXF units not mm"
    # Compute neutral-line geometry from actual reopened BRep witnesses and passport K, not from DXF.
    rn=measured["inner_radius"]+measured["K"]*measured["thickness"]
    ba=math.radians(measured["bend_deg"])*rn
    l1,l2=measured["legs"];w=measured["width"]
    x0=l1+measured["window_start"];x1=l1+math.radians(measured["window_ang_outer"])*rn
    y0=w/2+measured["window_y"][0];y1=w/2+measured["window_y"][1]
    end=l1+l2+ba;center=l1+ba/2
    m=d.modelspace();cut=[];bend=[];polys=[]
    for e in m:
        typ=e.dxftype();lay=e.dxf.layer
        if typ=="LWPOLYLINE" and lay=="CUT":
            assert e.closed and len(e)==4 and close(e.dxf.elevation,0),"closed planar CUT"
            pts=[tuple(q[:2]) for q in e.get_points('xyb')]
            assert all(close(q[2],0) for q in e.get_points('xyb')),"rectangular straight cuts"
            polys.append(pts);cut.extend(zip(pts,pts[1:]+pts[:1]))
        elif typ=="LINE" and lay=="BEND" and layout:
            a,b=e.dxf.start,e.dxf.end;assert close(a.z,0) and close(b.z,0)
            bend.append(((a.x,a.y),(b.x,b.y)))
        else:raise AssertionError("unexpected entity/layer in diagnostic cut set")
    assert len(polys)==2 and len(cut)==8,"two closed contours"
    def key(ps):return (min(x for x,y in ps),min(y for x,y in ps))
    p,q=sorted(polys,key=key)
    for actual,expected in [(p,[(0,0),(end,0),(end,w),(0,w)]),(q,[(x0,y0),(x1,y0),(x1,y1),(x0,y1)])]:
        assert len(actual)==4 and all(any(eqpt(a,b) for a in actual) for b in expected),"actual cut contour/address"
        for a,b in zip(actual,actual[1:]+actual[:1]):
            assert (close(a[0],b[0])^close(a[1],b[1])),"cut edge orientation"
    for i,(a,b) in enumerate(cut):
        assert not any(overlap_collinear(a,b,c,d) for c,d in cut[i+1:]),"overlapping CUT segments"
    if layout:
        # Positive-length overlap, not just endpoint contact. Both full and partial duplication fail.
        for c,d in bend:
            assert not any(overlap_collinear(a,b,c,d) for a,b in cut),"CUT/BEND segment overlap"
        assert len(bend)==2,"two bend marker runs around window"
        expected=[((center,0),(center,y0)),((center,y1),(center,w))]
        assert all(any((eqpt(a,c) and eqpt(b,d)) or (eqpt(a,d) and eqpt(b,c)) for c,d in bend) for a,b in expected),"bend marker geometry"
    else:assert not bend
    return {'units':'mm','length':end,'width':w,'window_length':x1-x0,'window_origin':[x0,y0],
            'CUT_closed':len(polys),'BEND_runs':len(bend),'cut_bend_overlap':False}
if __name__=="__main__":
    create(ROOT/'cut-only.dxf')
    create(ROOT/'layout-diagnostic.dxf',layout=True)
