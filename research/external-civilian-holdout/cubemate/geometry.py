"""Read-only, source-specific probe. No thread reconstruction."""
import json, sys, math
sys.path.insert(0, "/usr/lib/freecad/lib")
import FreeCAD as A
import Part as P

def near(a,b,t=1e-4):
    return abs(a-b)<t

def read(part):
    s=P.read(part+".step")
    assert s.isValid() and len(s.Solids)==1
    bbox=s.optimalBoundingBox(False,False)
    side={}
    ring=[]
    asym=[]
    for f in s.Faces:
        u=f.Surface
        if not isinstance(u,P.Cylinder):
            continue
        x,y,z=u.Center
        ax,ay,az=u.Axis
        bb=f.BoundBox
        if near(u.Radius,1.65) and near(abs(ax)+abs(ay),1) and near(az,0):
            # Source-specific orientation from the asymmetric face pattern, not the filename alone.
            sign=1 if part=="RA" else -1
            if abs(ax)>.999:
                view="right" if sign*ax>0 else "left"
                along=-sign*y # down on sheet
                span=bb.XLength
            else:
                view="top" if sign*ay>0 else "bottom"
                along=sign*x # right on sheet
                span=bb.YLength
            assert abs(along-round(along))<.002 and abs(z-5)<.002
            key=f"{view}:{round(along)}"
            assert key not in side
            side[key]={"diameter_mm":2*u.Radius,"wall_span_mm":round(span,6),
                      "axis":list(u.Axis),"center":list(u.Center),"z_mm":z}
        if near(abs(az),1) and near(math.hypot(x,y),32.5):
            ring.append({"xy":[x,y],"diameter_mm":2*u.Radius})
        if near(abs(az),1) and near(u.Radius,1.5):
            asym.append([x,y])
    assert len(ring)==6 and len(asym)==5
    return {"valid":True,"faces":len(s.Faces),"solid_count":1,"bbox_mm":[bbox.XLength,bbox.YLength,bbox.ZLength],
            "side":side,"ring":ring,"asymmetric_centers":asym}

if __name__=="__main__":
    print(json.dumps({p:read(p) for p in ("RA","DEC")},indent=2))
