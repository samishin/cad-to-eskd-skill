"""Reconcile a flat BOM against explicit STEP Part 21 occurrence references.
Does not read geometry, translate designations, or certify an assembly.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys

ENTITY=re.compile(r"#(\d+)\s*=\s*(PRODUCT|PRODUCT_DEFINITION|PRODUCT_DEFINITION_FORMATION(?:_WITH_SPECIFIED_SOURCE)?|NEXT_ASSEMBLY_USAGE_OCCURRENCE)\s*\(((?:'(?:[^']|'')*'|[^';])*)\)\s*;",re.I)
TOKEN=re.compile(r"'(?:[^']|'')*'|#\d+|\$|\*|[(),.]|[^\s(),]+")
def arglist(record):
    words=TOKEN.findall(record)
    level=0; row=[]; args=[]
    for w in words:
        if w=="," and level==0:
            args.append("".join(row));row=[];continue
        row.append(w)
        if w=="(":level+=1
        if w==")":level-=1
        if level<0:raise ValueError("Malformed STEP argument list")
    if level:raise ValueError("Malformed STEP argument list")
    args.append("".join(row))
    return args

def string(w):
    if not w.startswith("'") or not w.endswith("'"):
        raise ValueError(f"Expected STEP string, got {w}")
    return w[1:-1].replace("''","'").strip()

# Только наблюдаемые маркеры. DOCUMENT_FILE может указывать на документ, не на геометрию.
# Следовательно, результат не используется как список загружаемых деталей.
STEP_STRING_OR_COMMENT=re.compile(r"'(?:[^']|'')*'|/\*[\s\S]*?\*/")
EXTERNAL_MARKERS=re.compile(
    r"#\d+\s*=\s*(DOCUMENT_FILE|APPLIED_EXTERNAL_IDENTIFICATION_ASSIGNMENT|EXTERNAL_SOURCE)\s*\(",
    re.I,
)


def external_markers(text):
    return sorted({m.upper() for m in EXTERNAL_MARKERS.findall(STEP_STRING_OR_COMMENT.sub(" ",text))})


def semantics(text,root_name):
    if not text.lstrip().startswith("ISO-10303-21;"):
        raise ValueError("Expected STEP Part 21, not a document or download pointer")
    if not re.search(r"FILE_SCHEMA\s*\(\(\s*'(?:AUTOMOTIVE_DESIGN(?:_CC2| \{ 1 0 10303 214 1 1 1 1 \})?|CONFIG_CONTROL_DESIGN)'",text,re.I):
        raise ValueError("Only the tested AP203/AP214 header spellings are supported")
    entities={}
    for number,typ,arg in ENTITY.findall(text):
        key="#"+number
        if key in entities:raise ValueError("Repeated STEP ID "+key)
        entities[key]=(typ.upper(),arglist(arg))
    def require(ref,typ,i):
        actual,params=entities[ref]
        if not actual.startswith(typ):
            raise ValueError(f"{ref}: expected {typ}, got {actual}")
        return params[i]
    def product(defref):
        formation=require(defref,"PRODUCT_DEFINITION",2)
        prod=require(formation,"PRODUCT_DEFINITION_FORMATION",2)
        return prod,string(require(prod,"PRODUCT",0))
    graph=defaultdict(list);children=set()
    for _id,(typ,args) in entities.items():
        if typ=="NEXT_ASSEMBLY_USAGE_OCCURRENCE":
            parent,child=args[3],args[4]
            product(parent);product(child)
            graph[parent].append(child);children.add(child)
    root_candidates=[r for r in graph if r not in children and product(r)[1]==root_name]
    if len(root_candidates)!=1:
        raise ValueError("No unique assembly root with the declared source designation")
    visited=set();counts=Counter();definitions=defaultdict(set)
    def walk(r,stack):
        if r in stack:raise ValueError("Cycle in assembly occurrences")
        if len(visited)>30000 or len(stack)>80:raise ValueError("Assembly limit exceeded")
        visited.add(r)
        if not graph.get(r):
            pid,name=product(r)
            if not name or "\\" in name:
                raise ValueError("Unknown or encoded leaf designation requires explicit mapping")
            definitions[name].add(pid);counts[name]+=1
            if sum(counts.values())>30000:raise ValueError("Occurrence limit exceeded")
            return
        for child in graph[r]:walk(child,stack|{r})
    walk(root_candidates[0],set())
    if not set(graph)<=visited:
        raise ValueError("Unrelated assembly roots present; not a single declared assembly")
    if any(len(s)>1 for s in definitions.values()):
        raise ValueError("Same printed designation maps to more than one STEP product")
    return counts

def read_bom(path,sheet):
    from openpyxl import load_workbook
    wb=load_workbook(path,read_only=True,data_only=True)
    try:
        ws=wb[sheet]
        rows=ws.iter_rows(min_row=1,max_col=7,values_only=True)
        header=next(rows)
        if list(header[0:6])!=["#","Product","Model No.","Material","Manufacturing","Quantitity"]:
            raise ValueError("Unsupported BOM column names; do not guess fields")
        out={}
        for row in rows:
            pos,label,model,mat,method,qty,_=row
            if pos is None and qty is None:continue
            if type(pos) not in (int,float) or not float(pos).is_integer() or pos<=0 or type(qty) not in (int,float) or qty<=0 or not float(qty).is_integer():
                raise ValueError("Unknown quantity, position, or non-part row")
            name=str(model if model and str(model).strip()!="-" else label or "").strip()
            if not name or name in out:
                raise ValueError("BOM row is missing a designation or repeats it: "+name)
            out[name]=int(qty)
        if not out:raise ValueError("Empty BOM")
        return out
    finally:
        wb.close()

def compare(counts,bom):
    return [{"designation":name,"step":counts.get(name,0),"bom":bom.get(name,0),
             "status":"match" if counts.get(name,0)==bom.get(name,0) else
             "not_in_step" if name not in counts else "not_in_bom" if name not in bom else "quantity_mismatch"}
            for name in sorted(set(counts)|set(bom))]

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("step",type=Path);cli.add_argument("bom",type=Path)
    cli.add_argument("--root",required=True);cli.add_argument("--sheet",required=True)
    p=cli.parse_args()
    try:
        if p.step.stat().st_size>64*1024*1024:raise ValueError("Input exceeds the tested parser envelope")
        text=p.step.read_text(encoding="latin-1")
        occurrence=semantics(text,p.root)
        documented=read_bom(p.bom,p.sheet)
        rows=compare(occurrence,documented)
        report={"root":p.root,"step_sha256":sha(p.step),"bom_sha256":sha(p.bom),
                "step_leaf_occurrences":sum(occurrence.values()),"bom_occurrences":sum(documented.values()),
                "positions_matched_exactly":sum(r["status"]=="match" for r in rows),
                "reconciled":all(r["status"]=="match" for r in rows),
                "comparison_scope":"logical_occurrences_only",
                "geometry_completeness":"not_verified",
                "possible_external_resource_markers":external_markers(text),
                "release_allowed":False,"rows":rows}
    except (ValueError,TypeError,KeyError,OSError,ImportError) as e:
        cli.exit(2,"STEP/BOM not reconciled: "+str(e)+"\n")
    print(json.dumps(report,ensure_ascii=False,indent=2))
    raise SystemExit(0 if report["reconciled"] else 3)
