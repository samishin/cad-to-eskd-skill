"""Инвентаризация обнаруженных записей PMI в STEP, без заявления о полноте."""
import argparse, hashlib, json, re, sys
from collections import defaultdict
from pathlib import Path

TOKEN=re.compile(r"'(?:[^']|'')*'|\"[^\"]*\"|/\*[\s\S]*?\*/|#[0-9]+|\.[A-Z0-9_]+\.|[A-Z_][A-Z_0-9]*|[();=,]|\S",re.I)
GT_TERMS={"GEOMETRIC_TOLERANCE","ANGULARITY_TOLERANCE","CIRCULAR_RUNOUT_TOLERANCE","COAXIALITY_TOLERANCE","CONCENTRICITY_TOLERANCE","CYLINDRICITY_TOLERANCE","FLATNESS_TOLERANCE","LINE_PROFILE_TOLERANCE","PARALLELISM_TOLERANCE","PERPENDICULARITY_TOLERANCE","POSITION_TOLERANCE","ROUNDNESS_TOLERANCE","STRAIGHTNESS_TOLERANCE","SURFACE_PROFILE_TOLERANCE","SYMMETRY_TOLERANCE","TOTAL_RUNOUT_TOLERANCE"}
PI={"ANNOTATION_OCCURRENCE","ANNOTATION_PLACEHOLDER_OCCURRENCE","ANNOTATION_PLACEHOLDER_OCCURRENCE_WITH_LEADER_LINE","TESSELLATED_ANNOTATION_OCCURRENCE","DRAUGHTING_CALLOUT"}
SETS={
    "geometric_tolerance":GT_TERMS,
    "size_or_location":{"DIMENSIONAL_SIZE","DIMENSIONAL_LOCATION","DIMENSIONAL_SIZE_WITH_PATH","DIMENSIONAL_LOCATION_WITH_PATH"},
    "plus_minus":{"PLUS_MINUS_TOLERANCE"},
    "datum_feature":{"DATUM_FEATURE"},
    "datum_target":{"DATUM_TARGET","PLACED_DATUM_TARGET_FEATURE"},
    "maximum_material":{"GEOMETRIC_TOLERANCE_WITH_MODIFIERS"},
    "presentation":PI,
}
def records(data):
    s=data.decode("latin-1")
    if not s.lstrip().startswith("ISO-10303-21;"): raise ValueError("Это не открытый STEP Part 21.")
    record=[]; seen=set(); section=False;schema=None;done=False
    for m in TOKEN.finditer(s):
        w=m[0]
        if w.startswith('/*'): continue
        if w!=";":
            record.append(w);continue
        row=record;record=[]
        if not row:continue
        if row[0]=="FILE_SCHEMA":
            schema=next((v.strip("'") for v in row if v.startswith("'")),None)
        if row==["DATA"]: section=True;continue
        if row==["ENDSEC"]:
            if section:done=True
            section=False;continue
        if not section: continue
        if len(row)<4 or not row[0].startswith("#") or row[1]!="=":
            raise ValueError("Неподдерживаемая запись DATA.")
        if row[0] in seen: raise ValueError("Повтор STEP-идентификатора.")
        seen.add(row[0]);body=row[2:]
        complex_=body[0]=="("
        want=1 if complex_ else 0
        level=0;slots=[]
        for i,v in enumerate(body):
            if v=="(": level+=1
            if v==")": level-=1
            if level<0:raise ValueError("Нарушена вложенность STEP.")
            if level==want and v.isidentifier() and i+1<len(body) and body[i+1]=="(":
                slots.append((v,i))
        if level or not slots: raise ValueError("Неподдерживаемая структура сущности.")
        yield row[0],{t for t,_ in slots},body
    if not done or not schema or not seen or record: raise ValueError("Нет завершённой секции данных STEP.")

def inventory(data):
    flags={k:[] for k in SETS}
    named=defaultdict(list)
    for id_,types,body in records(data):
        for k,selected in SETS.items():
            present=types & selected
            if not present:continue
            if k=="maximum_material" and not any(b in (".MAXIMUM_MATERIAL_REQUIREMENT.",".MAXIMUM_MATERIAL_CONDITION.") for b in body):continue
            flags[k].append(id_)
        if types & GT_TERMS:
            label=next((x for x in body if x.startswith("'")), "''").strip("'")
            if label:
                named[label].append({"id":id_,"max_material":id_ in flags["maximum_material"]})
    cnt={k:len(v) for k,v in flags.items()}
    content=("semantic_records_found" if any(v for k,v in cnt.items() if k!="presentation")
             else "presentation_only_detected" if cnt["presentation"] else "no_supported_pmi_detected")
    return {"sha256":hashlib.sha256(data).hexdigest(),"found_records":cnt,"content":content,
            "record_ids":flags,"named_geometric_tolerances":named,
            "ambiguous_labels":sorted(k for k,v in named.items() if len(v)>1),
            "release_allowed":False,"limits":"Найдены записи, не доказана полнота, применимость или привязка всех требований."}

def read(f):
    if f.stat().st_size>64*1024*1024: raise ValueError("Файл превышает проверенный предел размера.")
    return inventory(f.read_bytes())

def compare(out,ref):
    delta={k:ref["found_records"][k]-v for k,v in out["found_records"].items()}
    def mmc(rows): return sum(r["max_material"] for r in rows)
    removed=sorted(k for k,v in ref["named_geometric_tolerances"].items()
                   if mmc(v)>mmc(out["named_geometric_tolerances"].get(k,[])))
    return {**out,"reference_sha256":ref["sha256"],"reference_minus_candidate":delta,
            "missing_named_mmc":removed,"known_loss":any(v>0 for v in delta.values()) or bool(removed)}

def main():
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument("step",type=Path);cli.add_argument("--against",type=Path)
    p=cli.parse_args()
    try:
        out=read(p.step)
        if p.against:
            out=compare(out,read(p.against))
        print(json.dumps(out,ensure_ascii=False,indent=2))
        return 3 if out.get("known_loss") else 0
    except (ValueError,OSError) as exc:
        print(f"PMI не классифицировано: {exc}",file=sys.stderr);return 2

if __name__=="__main__":sys.exit(main())
