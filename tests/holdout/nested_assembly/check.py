"""Own AP214 assembly fixture, FreeCAD 1.0; do not use as a general STEP parser."""
import collections
import json
import math
from pathlib import Path
import re
import sys
import tempfile

sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else "/usr/lib/freecad/lib")
import FreeCAD as App
import Import
import Part

EPS = 1e-6

def placement(x, y, z, angle=0):
    return App.Placement(App.Vector(x, y, z), App.Rotation(App.Vector(0, 0, 1), angle))

def require(condition, reason):
    if not condition:
        raise ValueError(reason)

def fixture(path, mode):
    d = App.newDocument("Source")
    try:
        def part(name):
            obj = d.addObject("App::Part", name)
            obj.Label = name
            return obj
        def leaf(name, shape):
            obj = d.addObject("Part::Feature", name)
            obj.Shape = shape
            return obj
        def link(parent, name, target, p):
            obj = d.addObject("App::Link", name)
            obj.setLink(target)
            obj.Label = name
            parent.addObject(obj)
            obj.LinkPlacement = p
            return obj
        pin = leaf("PinDef", Part.makeCylinder(2, 7))
        # asymmetric footprint, so turn is observable on the support block too.
        block = leaf("BlockDef", Part.makeBox(20, 12, 4))
        pair = part("PairDef")
        link(pair, "PinA", pin, placement(2, 2, 4, 90 if mode == "pin_turn" else 0))
        if mode != "missing":
            link(pair, "PinB", pin, placement(9, 3, 4))
        if mode == "additional":
            link(pair, "PinC", pin, placement(15, 3, 4))
        module = part("ModuleDef")
        link(module, "Block", block, placement(0, 0, 0))
        link(module, "Pair", pair, placement(3, 1, 0, 90))
        root = part("Root")
        left, right = placement(10, 20, 0), placement(100, 30, 0, 90)
        if mode == "swap":
            left, right = right, left
        if mode == "turn":
            right = placement(100, 30, 0, 180)
        link(root, "Left", module, left)
        link(root, "Right", module, right)
        d.recompute()
        Import.export([root], str(path))
    finally:
        App.closeDocument(d.Name)

def refs(text):
    return list(map(int, re.findall(r'#(\d+)', text)))

def fields(record, tag):
    m = re.fullmatch(tag + r'\((.*)\)', record, re.S)
    require(m is not None, "unexpected " + tag)
    return m.group(1)

def vector(records, i, tag):
    s = fields(records[i], tag)
    m = re.fullmatch(r"'',\s*\(([^()]*)\)", s)
    require(m is not None, "unsupported vector")
    xyz = tuple(float(v) for v in m.group(1).split(","))
    require(len(xyz) == 3 and all(math.isfinite(v) for v in xyz), "bad vector")
    return App.Vector(*xyz)

def axis(records, i):
    s = fields(records[i], "AXIS2_PLACEMENT_3D")
    a = refs(s)
    require(len(a) == 3, "unsupported axis")
    o = vector(records,a[0],"CARTESIAN_POINT")
    z = vector(records,a[1],"DIRECTION")
    x = vector(records,a[2],"DIRECTION")
    require(abs(z.Length-1)<EPS and abs(x.Length-1)<EPS and abs(x.dot(z))<EPS, "non-orthonormal axis")
    y = z.cross(x)
    return App.Placement(o,App.Rotation(x,y,z,"ZXY"))

def step_graph(text):
    # Restricted to this exporter's simple ASCII fixture; reject unhandled shapes,
    # punctuation and relationships rather than treating a partial graph as success.
    require("AUTOMOTIVE_DESIGN" in text and "LENGTH_UNIT() NAMED_UNIT(*) SI_UNIT(.MILLI.,.METRE.)" in text, "unexpected schema/units")
    records = {int(i): s.strip() for i,s in re.findall(r'(?m)^#(\d+)\s*=\s*(.*?);',text,re.S)}
    require(records and len(records)==len(re.findall(r'(?m)^#\d+\s*=',text)), "unparsed record")
    by_parent = collections.defaultdict(list)
    nodes = set()
    usages = {}
    definitions = {}
    for i,r in records.items():
        if r.startswith("PRODUCT_DEFINITION("):
            form, context = refs(r)
            product = refs(fields(records[form],"PRODUCT_DEFINITION_FORMATION"))[0]
            m = re.match(r"PRODUCT\('([A-Za-z0-9_]+)','([A-Za-z0-9_]+)'",records[product])
            require(m is not None and m[1]==m[2], "unexpected product")
            definitions[i]=m[1]
        if r.startswith("NEXT_ASSEMBLY_USAGE_OCCURRENCE("):
            m = re.fullmatch(r"NEXT_ASSEMBLY_USAGE_OCCURRENCE\('[0-9]+','([A-Za-z0-9_]+)','',\s*#(\d+),#(\d+),\$\)",r)
            require(m is not None, "unsupported usage")
            label,p,c = m[1],int(m[2]),int(m[3])
            usages[i]=(label,p,c)
            nodes.update((p,c))
    require(len(set(definitions.values())) == len(definitions), "ambiguous product label")
    representation = {}
    for r in records.values():
        if r.startswith("SHAPE_DEFINITION_REPRESENTATION("):
            pd, rep = refs(r)
            target = refs(fields(records[pd], "PRODUCT_DEFINITION_SHAPE"))[-1]
            require(target not in representation, "multiple representations")
            representation[target] = rep
    require(set(representation)==nodes, "unbound definition")
    transformations={}
    for i,r in records.items():
        if not r.startswith("CONTEXT_DEPENDENT_SHAPE_REPRESENTATION("):
            continue
        rel,pds=refs(r)
        u=refs(fields(records[pds],"PRODUCT_DEFINITION_SHAPE"))[-1]
        if u not in usages:
            raise ValueError("unbound assembly placement")
        m=re.search(r'REPRESENTATION_RELATIONSHIP_WITH_TRANSFORMATION\(#(\d+)\)',records[rel])
        require(m is not None, "missing transform")
        a,b=refs(fields(records[int(m[1])],"ITEM_DEFINED_TRANSFORMATION"))
        _,parent,child=usages[u]
        rr=re.search(r"REPRESENTATION_RELATIONSHIP\('','',#(\d+),#(\d+)\)",records[rel])
        require(rr is not None and (int(rr[1]),int(rr[2]))==(representation[child],representation[parent]),"wrong representation direction")
        require(a in refs(records[representation[child]]) and b in refs(records[representation[parent]]),"axis not in linked representation")
        require(u not in transformations,"duplicate transform")
        transformations[u]=axis(records,b).multiply(axis(records,a).inverse())
    require(set(transformations)==set(usages),"unplaced usage")
    require(nodes==set(definitions),"disconnected definitions")
    for u,(label,p,c) in usages.items():
        by_parent[p].append((label,c,transformations[u]))
    for p, edges in by_parent.items():
        require(len({label for label,_,_ in edges})==len(edges),"ambiguous sibling label")
    roots=nodes-{c for _,_,c in usages.values()}
    require(len(roots)==1,"not a single assembly root")
    root=roots.pop()
    require(definitions[root]=="Root","unexpected root")
    leaves={}
    visited=set()
    def descend(node, path, world, ancestors):
        require(node not in ancestors,"cycle")
        visited.add(node)
        if node not in by_parent:
            require(path not in leaves,"repeated path")
            leaves[path]=(definitions[node],world)
            return
        for label,child,local in by_parent[node]:
            descend(child,path+"/"+label,world.multiply(local),ancestors|{node})
    descend(root,"Root", App.Placement(),set())
    require(visited==nodes,"unreachable graph")
    return leaves,{definitions[p]:collections.Counter(definitions[c] for _,c,_ in edges) for p,edges in by_parent.items()},len(usages)

def key(p):
    # 3 transformed basis vectors and origin; quaternion sign irrelevant.
    return tuple(round(v,6) for i in (App.Vector(),App.Vector(1,0,0),App.Vector(0,1,0),App.Vector(0,0,1)) for v in p.multVec(i))

def signature(shape):
    require(shape.isValid() and len(shape.Solids)==1,"invalid solid")
    b=shape.BoundBox
    return tuple(round(x,5) for x in (shape.Volume,*shape.CenterOfMass,b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax))

def independent_geometry(path, leaves):
    # Independent OCCT geometric read, deliberately not using path parser to select solids.
    imported = collections.Counter(signature(s) for s in Part.read(str(path)).Solids)
    template = {"PinDef":Part.makeCylinder(2,7),"BlockDef":Part.makeBox(20,12,4)}
    expected=[]
    for typ, p in leaves.values():
        shape=template[typ].copy()
        shape.Placement=p
        expected.append(signature(shape))
    require(imported==collections.Counter(expected),"geometry differs from composed transform witnesses")
    return imported

def native_document_probe(path, expected):
    d=App.newDocument("Reimport")
    try:
        Import.insert(str(path),d.Name)
        d.recompute()
        roots=[o for o in d.Objects if o.TypeId=="App::Part" and o.Label=="Root"]
        require(len(roots)==1,"missing native root")
        root=roots[0]
        require(collections.Counter(signature(s) for s in root.Shape.Solids)==expected,"native import geometry")
        names=[o.Label for o in root.Group]
        return {"root_child_labels":names,"original_occurrence_labels_preserved":set(names)=={"Left","Right"}}
    finally:
        App.closeDocument(d.Name)

def main():
    report={}
    snapshots={}
    with tempfile.TemporaryDirectory() as tmp:
        for mode in ("nominal","swap","turn","pin_turn","missing","additional"):
            path=Path(tmp)/f"{mode}.step"
            fixture(path,mode)
            data=path.read_text()
            leaves,local,edges=step_graph(data)
            if mode=="nominal":
                # Fail closed on incomplete or ambiguous graph, independently of
                # subsequent geometry checks. These are text-only counterexamples.
                bad={
                    "duplicate_sibling_label": (data.replace("'Right',''", "'Left',''",1),"ambiguous sibling label"),
                    "missing_transform": (re.sub(r"(?m)^#\d+ = CONTEXT_DEPENDENT_SHAPE_REPRESENTATION\([^;]+;", "", data, count=1), "unplaced usage"),
                    "non_mm_schema": (data.replace(".MILLI.,.METRE.",".CENTI.,.METRE."),"unexpected schema/units"),
                }
                report["graph_rejections"]={}
                for name,(modified,reason) in bad.items():
                    require(modified!=data, "no mutation "+name)
                    try:
                        step_graph(modified)
                        raise AssertionError("accepted "+name)
                    except ValueError as exc:
                        require(str(exc)==reason, f"{name}: {exc}")
                        report["graph_rejections"][name]=str(exc)
            solids=independent_geometry(path,leaves)
            native=native_document_probe(path,solids)
            snapshots[mode]=(leaves,local,solids)
            report[mode]={"native":native,"edges":edges,"leaves":len(leaves),"local":local,
                          "global":collections.Counter(t for t,_ in leaves.values()),
                          "paths":{k:[t,key(p)] for k,(t,p) in sorted(leaves.items())}}
    nominal,local,geometry=snapshots["nominal"]
    # Numeric oracle calculated separately: 90-degree placement composition.
    oracle={
        "Root/Left/Block":("BlockDef",(10,20,0),0),
        "Root/Left/Pair/PinA":("PinDef",(11,23,4),90),
        "Root/Left/Pair/PinB":("PinDef",(10,30,4),90),
        "Root/Right/Block":("BlockDef",(100,30,0),90),
        "Root/Right/Pair/PinA":("PinDef",(97,31,4),180),
        "Root/Right/Pair/PinB":("PinDef",(90,30,4),180),
    }
    wanted={k:(typ,key(placement(*pos,a))) for k,(typ,pos,a) in oracle.items()}
    mapping=lambda leaves:{k:(typ,key(p)) for k,(typ,p) in leaves.items()}
    require(mapping(nominal)==wanted,"nominal address oracle")
    require(local=={"Root":{"ModuleDef":2},"ModuleDef":{"BlockDef":1,"PairDef":1},"PairDef":{"PinDef":2}},"one-product local counts")
    require(report["nominal"]["global"]=={"PinDef":4,"BlockDef":2},"expanded counts")
    for mode in ("swap","turn","pin_turn","missing","additional"):
        leaves,_,solid_set=snapshots[mode]
        require(mapping(leaves)!=wanted,"mutation not rejected "+mode)
        if mode in ("swap","pin_turn"):
            require(solid_set==geometry,"unaddressed geometry changed "+mode)
        if mode=="swap":
            require(collections.Counter(mapping(leaves).values())==collections.Counter(wanted.values()),"unaddressed frames changed")
        if mode in ("missing","additional"):
            require(len(leaves)==(4 if mode=="missing" else 8),"multiplicity mismatch")
        if mode=="pin_turn":
            require(all(mapping(leaves)[k]!=wanted[k] for k in wanted if k.endswith("/PinA")),"orientation not detected")
    # Same part vs located occurrence selection.
    all_pins={k for k,(typ,_) in nominal.items() if typ=="PinDef"}
    require(len(all_pins)==4 and "Root/Right/Pair/PinA" in all_pins,"selection")
    report["manufacturing_release_allowed"]=False
    report["result"]="6 real STEP exports/reimports; expected positive and five negative address results; 3 graph-only rejections"
    print(json.dumps(report,indent=2,ensure_ascii=False))

if __name__=="__main__":
    main()
