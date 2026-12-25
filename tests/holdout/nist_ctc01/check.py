"""Diagnostic for NIST CTC-01, original pinned AP242e1. Not a general STEP parser."""
import collections
import hashlib
import json
import math
from decimal import Decimal
from pathlib import Path
import re
import sys
import tempfile

sys.path.insert(0,sys.argv[2] if len(sys.argv)>2 else "/usr/lib/freecad/lib")
import FreeCAD as App
import Part

HASHES = {
 "authority.stp":"85a5752da05f53c456ca3a9e038c90358e1d5a3141d1f0d6e5f0970f2356e821",
 "geometry.stp":"e081d518484d5c708c6729353237f94a7d97da2b74a10d60d4c0d146d67a5855",
 "definition.stp":"bd5a73c58880ba9093f8dc653c87f4224d6a795459e7fb64f6fdc22ba76a02d3",
 "graphical-only.stp":"a3058f47323c7e0e24249eeaa19939867e66b243058805f67cd1b93c41f6c806",
 "definition.pdf":"ba763b97ef7f8f0cf812702d4de94861fbd55a4aad44ebfaae394e41b8e9e03a",
 "definition-ids.pdf":"035649f82dddb469832657b9c2a76be67172f568691682ee9d21391def2535c6",
 "definition.xlsx":"ed90df9e6055387ded030f350efcd9725fb6c1a790e80df2af0ab72dcf11eb90",
 "step-archive.pdf":"5f71e173eff4381afb5dc79d9ff44d213f436a59519bd2142746f378f7d70e93",
}
# Visually read from author definition (D2/D3) and independently link leader tips
# to the two geometry axes. All values in this fixture are mm.
EXPECTED = {-30:(Decimal("20"),Decimal("-0.10"),Decimal("0.05")),
             30:(Decimal("20"),Decimal("-0.05"),Decimal("0.10"))}

def need(ok,reason):
    if not ok:
        raise ValueError(reason)
def sha(b):return hashlib.sha256(b).hexdigest()
def refs(r):return [int(x) for x in re.findall(r'#(\d+)',r)]
def records(s):
    pairs=re.findall(r'(?m)^#(\d+)\s*=\s*(.*?);',s,re.S)
    need(len(pairs)==len({i for i,_ in pairs}),"duplicate id")
    return {int(i):r for i,r in pairs}
def find(r,kind):
    return {i:v for i,v in r.items() if v.startswith(kind+"(")}
def one(xs,why):
    xs=list(xs);need(len(xs)==1,why);return xs[0]
def vec(r,n,kind):
    m=re.fullmatch(kind+r"\('',\(([^()]*)\)\)",r[n])
    need(m is not None, "invalid vector")
    return App.Vector(*map(float,m[1].split(",")))
def frame(r,n):
    need(r[n].startswith("AXIS2_PLACEMENT_3D("),"bad frame")
    o,z,x=refs(r[n])
    z=vec(r,z,"DIRECTION");x=vec(r,x,"DIRECTION")
    need(abs(z.Length-1)<1e-8 and abs(x.Length-1)<1e-8 and abs(z.dot(x))<1e-8,"invalid axes")
    return App.Placement(vec(r,o,"CARTESIAN_POINT"),App.Rotation(x,z.cross(x),z,"ZXY"))
def measure(r,n):
    # NIST archive input uses complex entities; also verify the linked unit.
    m=re.search(r"MEASURE_WITH_UNIT\(LENGTH_MEASURE\(([^()]+)\),#(\d+)\)",r[n])
    need(m is not None,"missing length measure")
    need("SI_UNIT(.MILLI.,.METRE.)" in r[int(m[2])] and "LENGTH_UNIT()" in r[int(m[2])],"unconfirmed mm")
    return Decimal(m[1])

def face_target(r,face):
    need(r[face].startswith("ADVANCED_FACE(") and r[face].endswith(".F.)"),"unsupported face")
    surf=refs(r[face])[-1];m=re.fullmatch(r"CYLINDRICAL_SURFACE\('',#(\d+),([^()]+)\)",r[surf])
    need(m is not None and abs(float(m[2])-10)<1e-8,"wrong cylinder")
    p=frame(r,int(m[1]));o=p.Base;axis=p.Rotation.multVec(App.Vector(0,0,1))
    need(abs(abs(axis.y)-1)<1e-8 and abs(o.y+125)<1e-8 and abs(o.z+25)<1e-8,"wrong hole axis")
    return one((x for x in EXPECTED if abs(o.x-x)<1e-8),"unresolved hole")

def presentation(r,callout):
    # Fixed tessellated presentation pattern as observed in the pinned source:
    # four items, one small triangular arrow head, text outlines/facets.
    need(r[callout].startswith("DRAUGHTING_CALLOUT("),"not a callout")
    occ=one(refs(r[callout]),"ambiguous callout")
    need(r[occ].startswith("TESSELLATED_ANNOTATION_OCCURRENCE("),"not tessellated")
    item=refs(r[occ])[-1]
    frameid=int(one(re.findall(r"REPOSITIONED_TESSELLATED_ITEM\(#(\d+)\)",r[item]),"no presentation placement"))
    p=frame(r,frameid)
    items=[int(x) for x in one(re.findall(r"TESSELLATED_GEOMETRIC_SET\(\(([^()]*)\)\)",r[item]),"no tessellation").replace("#","").split(",")]
    arrow=one((v for v in items if re.match(r"COMPLEX_TRIANGULATED_SURFACE_SET\('diameter dimension',#\d+,3,",r[v])),"no unique arrow triangle")
    coord=one(refs(r[arrow]),"arrow coordinates")
    triples=re.findall(r"\(([-+0-9.Ee]+),([-+0-9.Ee]+),([-+0-9.Ee]+)\)",r[coord])
    need(len(triples)==3,"bad arrow")
    points=[p.multVec(App.Vector(*map(float,t))) for t in triples]
    i,j=min(((i,j) for i in range(3) for j in range(i+1,3)),key=lambda ij:(points[ij[0]]-points[ij[1]]).Length)
    tip=points[3-i-j]
    # Arrow in these files may be slightly offset from the face plane.
    need(abs(tip.y+125)<0.05,"arrow not on selected face")
    target=one((x for x in EXPECTED if abs(math.hypot(tip.x-x,tip.z+25)-10)<0.05),"unresolved arrow target")
    # This digest only checks unchanged graphical glyph geometry in this fixture;
    # it does not recognize glyphs or claim text semantics.
    stack=[callout];closure={}
    while stack:
        n=stack.pop()
        if n not in closure:
            closure[n]=r[n];stack.extend(refs(r[n]))
    digest=sha(json.dumps(closure,sort_keys=True).encode())
    return target,tuple(round(v,7) for v in tip),digest

def selected(r):
    out={}
    shell=set(refs(r[3566]))
    for d,entry in find(r,"DIMENSIONAL_SIZE").items():
        if d not in (122,123):continue # pinned two selected source requirements only
        if not entry.endswith(",'diameter')"):continue
        dr=one((v for v in find(r,"DIMENSIONAL_CHARACTERISTIC_REPRESENTATION").values() if refs(v)[0]==d),"no unique nominal")
        rep=refs(dr)[1];nom=measure(r,refs(r[rep])[0])
        if nom!=20:continue
        root=one(refs(entry),"missing size target")
        parts=[refs(q)[-1] for q in find(r,"SHAPE_ASPECT_RELATIONSHIP").values() if refs(q)[0]==root]
        need(len(parts)==2 and len(set(parts))==2,"incomplete split aspect")
        targets=[]
        for a in parts:
            usage=one((refs(q) for q in find(r,"GEOMETRIC_ITEM_SPECIFIC_USAGE").values() if refs(q)[0]==a),"missing face association")
            need(usage[1]==643 and usage[2] in shell,"face outside body")
            targets.append(usage[2])
        need(len(set(targets))==2,"duplicate split face")
        x=one(set(face_target(r,f) for f in targets),"faces target different holes")
        need(x not in out,"duplicate hole")
        tol=one((refs(q)[0] for q in find(r,"PLUS_MINUS_TOLERANCE").values() if refs(q)[1]==d),"missing tolerance")
        lower,upper=map(lambda n:measure(r,n),refs(r[tol]))
        call=one((refs(q)[-1] for q in find(r,"DRAUGHTING_MODEL_ITEM_ASSOCIATION").values() if refs(q)[0]==d),"missing presentation link")
        gx,tip,digest=presentation(r,call)
        out[x]={"dimension":d,"faces":sorted(targets),"values":(nom,lower,upper),"graphic_target":gx,"tip":tip,"graphic_digest":digest}
    need(set(out)==set(EXPECTED),"two addressed diameter requirements not established")
    return out

def solid_probe(path):
    s=Part.read(str(path))
    need(len(s.Solids)==1,"one solid required")
    b=s.Solids[0];need(b.isValid(),"invalid solid")
    faces=collections.defaultdict(list)
    for f in b.Faces:
        u=f.Surface
        if type(u).__name__!="Cylinder" or abs(u.Radius-10)>1e-6 or abs(abs(u.Axis.y)-1)>1e-6:continue
        if abs(u.Center.z+25)>1e-6 or abs(abs(u.Center.x)-30)>1e-6:continue
        need(abs(f.BoundBox.YMin+125)<1e-6 and abs(f.BoundBox.YMax+80)<1e-6,"unexpected cylinder span")
        faces[round(u.Center.x)].append(f)
    need(set(faces)==set(EXPECTED),"missing geometry")
    for x,fs in faces.items():
        need(abs(sum(f.Area for f in fs)-2*math.pi*10*45)<1e-5,"incomplete cylindrical wall")
        need(not b.isInside(App.Vector(x,-100,-25),1e-6,False) and b.isInside(App.Vector(x+11,-100,-25),1e-6,False),"not internal hole")
    box=b.BoundBox
    return {"volume":b.Volume,"solids":1,"faces":len(b.Faces),"bounds":[box.XMin,box.YMin,box.ZMin,box.XMax,box.YMax,box.ZMax],
            "wall_patches":{x:len(fs) for x,fs in faces.items()}}

def validate(o,baseline):
    for x,v in o.items():
        need(v["values"]==EXPECTED[x],"tolerance-address")
        need(v["graphic_target"]==x,"presentation-address")
        need(v["graphic_digest"]==baseline[x]["graphic_digest"],"presentation-changed")

def replace_entity(s,n,old,new):
    pat=rf"(?m)^(#{n}\s*=\s*)({re.escape(old)});"
    out,k=re.subn(pat,lambda m:m[1]+new+";",s)
    need(k==1,"mutation not applied")
    return out

def main():
    directory=Path(sys.argv[1])
    for n,h in HASHES.items():need(sha((directory/n).read_bytes())==h,"source hash: "+n)
    source=(directory/"authority.stp").read_text()
    r=records(source);baseline=selected(r);validate(baseline,baseline)
    geom=solid_probe(directory/"authority.stp")
    need(geom["wall_patches"]=={-30:2,30:2},"unexpected split")
    report={"original":baseline,"geometry":geom,"mutations":{},"controls":{},"manufacturing_release_allowed":False}
    scripts=[
      ("swap_tolerance",[(66,"PLUS_MINUS_TOLERANCE(#61,#122)"),(67,"PLUS_MINUS_TOLERANCE(#60,#123)")],"tolerance-address"),
      ("swap_faces",[(241,r[241].replace("#816","#814")),(242,r[242].replace("#817","#815")),(243,r[243].replace("#814","#816")),(244,r[244].replace("#815","#817"))],"tolerance-address"),
      ("duplicate_face",[(242,r[242].replace("#817","#816"))],"duplicate split face"),
      ("missing_presentation",[(134,r[134].replace("#122","#120"))],"missing presentation link"),
      ("swap_presentation",[(134,r[134].replace("#609","#610")),(136,r[136].replace("#610","#609"))],"presentation-address"),
      ("replace_glyph_geometry",[(494,r[494].replace("#345","#347"))],"presentation-changed"),
      ("move_presentation",[(3944,r[3944].replace("(0.,-125.,0.)","(1.,-125.,0.)"))],"unresolved arrow target"),
    ]
    with tempfile.TemporaryDirectory() as tmp:
      for name,mutations,reason in scripts:
        s=source
        for n,new in mutations:s=replace_entity(s,n,r[n],new)
        mr=records(s)
        need({n for n in r if mr[n]!=r[n]}=={n for n,_ in mutations},"unrelated record changed")
        # No geometry records changed. Import exact mutated files independently.
        path=Path(tmp)/f"{name}.stp";path.write_text(s)
        actual=solid_probe(path)
        need(actual["wall_patches"]==geom["wall_patches"] and abs(actual["volume"]-geom["volume"])<1e-5 and actual["bounds"]==geom["bounds"],"geometry witnesses changed")
        try:
            validate(selected(mr),baseline)
            raise AssertionError("accepted "+name)
        except ValueError as exc:
            need(str(exc)==reason,f"{name}: {exc}")
            report["mutations"][name]=str(exc)
    for file in ("geometry.stp","definition.stp","graphical-only.stp"):
        rr=records((directory/file).read_text())
        need(not find(rr,"DIMENSIONAL_SIZE") and not find(rr,"PLUS_MINUS_TOLERANCE"),"unexpected semantic size in control")
        g=solid_probe(directory/file);report["controls"][file]={"geometry":g,"semantic_size":"not established","presentation_occurrences":len(find(rr,"ANNOTATION_OCCURRENCE"))}
    # Same set of nominal and limit numbers cannot preserve the acceptance
    # decision when those limit pairs are assigned to opposite holes.
    witness={x:[str(v) for v in (Decimal("19.92"),Decimal("20.08")) if nom+lo<=v<=nom+hi] for x,(nom,lo,hi) in EXPECTED.items()}
    need(witness=={-30:["19.92"],30:["20.08"]},"limit oracle")
    report["synthetic_measurement_witness"]=witness
    report["control_volume_delta"]=geom["volume"]-report["controls"]["geometry.stp"]["geometry"]["volume"]
    print(json.dumps(report,indent=2,default=str))
if __name__=="__main__":main()
