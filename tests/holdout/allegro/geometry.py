"""Source-specific inspection of an imported rotational adapter; no thread inference."""
import argparse,json,math,sys
from pathlib import Path
from collections import defaultdict

def rd(x):return round(x,6)
def measure(s):
    import Part as P,FreeCAD as A
    if not s.isValid() or len(s.Solids)!=1:raise ValueError("ALLEGRO_SOLID")
    s.check(True)
    box=s.optimalBoundingBox(False,False)
    dims=[rd(x) for x in (box.XMin,box.YMin,box.ZMin,box.XMax,box.YMax,box.ZMax)]
    if dims!=[-37.5,-37.5,-3.5,37.5,37.5,50]:raise ValueError("ALLEGRO_BOUNDS")
    groups=defaultdict(list)
    for f in s.Faces:
        u=f.Surface
        if not isinstance(u,P.Cylinder):continue
        if abs(abs(u.Axis.z)-1)>1e-7:raise ValueError("ALLEGRO_AXIS")
        b=f.optimalBoundingBox(False,False)
        groups[(rd(2*u.Radius),rd(u.Center.x),rd(u.Center.y),rd(b.ZMin),rd(b.ZMax))].append(f.Area)
    holes={}
    for (d,x,y,a,b),areas in groups.items():
        if d in (6.4,11.5,2.5):
            if abs(sum(areas)-math.pi*d*(b-a))>1e-4:raise ValueError("ALLEGRO_HOLE_CIRCUMFERENCE")
            holes.setdefault(d,[]).append([x,y,a,b])
    for a in holes.values():a.sort()
    R25=sorted([[-17.67767,-17.67767],[17.67767,-17.67767],[-17.67767,17.67767],[17.67767,17.67767],[0,25]])
    R15=sorted([[-10.606602,-10.606602],[-10.606602,10.606602],[10.606602,-10.606602],[10.606602,10.606602],[-15,0],[15,0]])
    if len(holes.get(6.4,[]))!=5 or len(holes.get(11.5,[]))!=5:raise ValueError("ALLEGRO_PASSAGE_COUNT")
    if [q[:2] for q in holes[6.4]]!=R25 or [q[:2] for q in holes[11.5]]!=R25:raise ValueError("ALLEGRO_COUNTERBORE_ADDRESS")
    if holes[6.4]!=[p+[0,5] for p in R25] or holes[11.5]!=[p+[5,10] for p in R25]:
        raise ValueError("ALLEGRO_COUNTERBORE_SPAN")
    if holes.get(2.5)!=[p+[40,50] for p in R15]:raise ValueError("ALLEGRO_SMALL_BORE_SPAN")
    # Real material probes, not just trimmed face bounding boxes.
    for x,y in R25:
        for xx,yy,z,inside in ((x,y,2,False),(x,y,7,False),(x+4,y,2,True),(x+4,y,7,False)):
            if s.isInside(A.Vector(xx,yy,z),1e-7,False)!=inside:raise ValueError("ALLEGRO_PASSAGE_PROBE")
    for x,y in R15:
        for xx,yy,z,inside in ((x,y,39,True),(x,y,41,False),(x+1.4,y,45,True)):
            if s.isInside(A.Vector(xx,yy,z),1e-7,False)!=inside:raise ValueError("ALLEGRO_BLIND_PROBE")
    # Seat, external flange and center passage are different cylinders. Ø38
    # consists of two partial cylindrical faces, not a fully round diameter.
    if (63,0,0,-3.5,0) not in groups or (75,0,0,-3.5,0) not in groups or (75,0,0,0,10) not in groups:
        raise ValueError("ALLEGRO_SEAT")
    if (22,0,0,0,10) not in groups or (22,0,0,10,50) not in groups:
        raise ValueError("ALLEGRO_CENTER")
    if (38,0,0,10,50) not in groups or len(groups[(38,0,0,10,50)])!=2:raise ValueError("ALLEGRO_FLATS")
    for z in (-2,2,20,49):
        if s.isInside(A.Vector(0,0,z),1e-7,False):raise ValueError("ALLEGRO_CENTER_PROBE")
    if s.isInside(A.Vector(31.4,0,-2),1e-7,False) or not s.isInside(A.Vector(31.6,0,-2),1e-7,False):
        raise ValueError("ALLEGRO_SEAT_PROBE")
    return {"solid_count":1,"face_count":len(s.Faces),"bbox_mm":dims,"volume_mm3":s.Volume,
            "passages":holes,"seat_mm":[63,-3.5,0],"central_bore_bands_mm":[[22,0,10],[22,10,50]],
            "diameter38_partial_patches":len(groups[(38,0,0,10,50)]),"manufacturing_release_allowed":False}

def native(path,s):
    import zipfile,xml.etree.ElementTree as ET,tempfile
    import FreeCAD,Part as P
    with zipfile.ZipFile(path) as z, tempfile.TemporaryDirectory() as work:
        root=ET.fromstring(z.read("Document.xml"))
        types={x.get("name"):x.get("type") for x in root.findall("Objects/Object")}
        objects={x.get("name"):x for x in root.findall("ObjectData/Object")}
        def prop(obj,key):return objects[obj].find(f"Properties/Property[@name='{key}']")
        bodies={k:prop(k,"Label").find("String").get("value") for k,v in types.items() if v=="PartDesign::Body"}
        source=[v.get("value") for v in prop("ProjGroup","Source").findall("LinkList/Link")]
        if source!=["Body003"] or bodies.get("Body003")!="INRIA_custom_interface" or bodies.get("Body004")!="Allegro_deskstand":
            raise ValueError("ALLEGRO_NATIVE_SCOPE")
        tip=prop("Body003","Tip").find("Link").get("value")
        if tip!="Pocket008":raise ValueError("ALLEGRO_NATIVE_TIP")
        annotation={}
        for obj in ("Annotation","Annotation002","Annotation004","Annotation003"):
            annotation[obj]=[v.get("value") for v in prop(obj,"Text").findall("StringList/String")]
        if annotation["Annotation002"]!=["F7"] or annotation["Annotation004"]!=["H12 (Passage vis M6)"]:
            raise ValueError("ALLEGRO_NATIVE_ANNOTATION")
        result={}
        for obj in ("Body003",tip,"Body004"):
            file=prop(obj,"Shape").find("Part").get("file")
            if not file.endswith(".brp") or Path(file).name!=file:raise ValueError("ALLEGRO_NATIVE_FILE")
            p=Path(work)/file;p.write_bytes(z.read(file));b=P.read(str(p))
            if not b.isValid() or len(b.Solids)!=1:raise ValueError("ALLEGRO_NATIVE_SOLID")
            if obj=="Body004":
                result[obj]={"file":file,"volume_mm3":b.Volume,"selected":False}
                continue
            measure(b)
            va,vb=b.Volume,s.Volume
            ca,cb=b.cut(s).Volume,s.cut(b).Volume
            common,union=b.common(s).Volume,b.fuse(s).Volume
            vals=[va,vb,ca,cb,common,union]
            if not all(math.isfinite(x) and x>=0 for x in vals) or max(abs(ca+common-va),abs(cb+common-vb),abs(union+common-va-vb))>1e-5:
                raise ValueError("ALLEGRO_NATIVE_BOOLEAN")
            if max(ca,cb)>1e-5:raise ValueError("ALLEGRO_NATIVE_DIFFERENCE")
            result[obj]={"file":file,"residual_mm3":[ca,cb],"selected":True}
        return {"bodies":bodies,"drawing_source":source,"tip":tip,"annotations":annotation,"shape_checks":result}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("step",type=Path);p.add_argument("--fcstd",type=Path);p.add_argument("--freecad-lib",required=True)
    a=p.parse_args();sys.path.insert(0,a.freecad_lib)
    import FreeCAD,Part as P
    # In standalone FreeCAD, importing FreeCAD before Part initializes the API.
    s=P.read(str(a.step));r=measure(s)
    if a.fcstd:r["native"]=native(a.fcstd,s)
    print(json.dumps(r))
