"""Проверка итоговых позиций, связей выносок и ячеек спецификации."""
import csv
import json
from pathlib import Path
import re
import tempfile
from xml.etree import ElementTree as ET
from academic_audit import Gray, local_words, pdf_words, PT_PER_MM, poppler, sha, to_words

# Эта схема зон опирается на проверенный макет, не на распарсенные позиции PDF.
TABLE_CELLS=(("position",36,45),("designation",45,95),("name",95,160),("quantity",160,172))
FIXED={1:(294,157),2:(229,54),3:(317,54),4:(385,102),5:(252,54)}
def near(a,b,t=.22):
    return abs(a[0]-b[0])<t and abs(a[1]-b[1])<t

def point(path,x,y):
    if (t:=path.get("transform")):
        a,b,c,d,e,f=map(float,re.split(r"[, ]+",t[7:-1]))
        x,y=a*x+c*y+e,b*x+d*y+f
    return x/PT_PER_MM,y/PT_PER_MM

def signature(pdf):
    with tempfile.TemporaryDirectory() as work:
        p=Path(work)/"sheet.svg"
        poppler("pdftocairo","-svg",str(pdf),str(p))
        shape=ET.parse(p)
    lines=[];dots=[]
    for p in shape.findall(".//{*}path"):
        for attr,t in (("stroke",lines),("fill",dots)):
            rgb=[float(x) for x in re.findall(r"([0-9.]+)%",p.get(attr,""))]
            if len(rgb)!=3 or not all(abs(v-13.7255)<.02 for v in rgb):
                continue
            if attr=="stroke":
                m=re.search(r"M ([-0-9.e]+) ([-0-9.e]+) L ([-0-9.e]+) ([-0-9.e]+)",p.get("d",""))
                if m:
                    a,b,c,d=map(float,m.groups())
                    t.append((point(p,a,b),point(p,c,d)))
            else:
                m=re.search(r"M ([-0-9.e]+) ([-0-9.e]+) C",p.get("d",""))
                if m:
                    x,y=point(p,*map(float,m.groups()))
                    t.append((x-.69,y))
    return lines,dots

def audit(sheet,spec,csvpath,g):
    checks=[]
    def record(id,ok,**d):
        checks.append({"check":id,"pass":ok,**d})
    views=pdf_words(sheet);specpages=pdf_words(spec)
    def format_ok(pages,w,h):
        return len(pages)==1 and all(abs(float(pages[0].get(k))/PT_PER_MM-v)<.4 for k,v in (("width",w),("height",h)))
    ok=format_ok(views,420,297) and format_ok(specpages,210,297)
    record("separate_a3_a4",ok,assembly_pages=len(views),specification_pages=len(specpages))
    if ok:
        dw=to_words(views[0]);sw=to_words(specpages[0])
        record("document_pair",local_words(dw,(290,244,355,252))==g["designation"]+" СБ"
               and local_words(sw,(47,68,95,78))==g["designation"]+" СБ"
               and local_words(sw,(68,22,157,31))==g["designation"]+" · Роликовая опора")
        record("section_label",local_words(dw,(294,34,312,43))=="А–А")
        segments,dots=signature(sheet)
        def segment(a,b):
            return any((near(a,c) and near(b,d)) or (near(a,d) and near(b,c)) for c,d in segments)
        lookup={r["position"]:r["label_target_xz_mm"] for r in g["instances"] if r["label_target_xz_mm"] is not None}
        record("position_set",len(lookup)==5 and len(dots)==5 and len(segments)==10)
        for pos,(x,y) in FIXED.items():
            value=local_words(dw,(x,y-6,x+9,y-.5))
            ox,oz=lookup[pos];tip=(222+ox,141-oz)
            record(f"position_{pos}",value==str(pos) and any(near(tip,p) for p in dots)
                   and segment(tip,(x,y)) and segment((x,y),(x+9,y)),
                   observed_position=value)
        raster=Gray(sheet)
        for key,box,low,high in (
            ("shaft_not_hatched",(282,91,303,95),0,.017),
            ("roller_hatched",(278,77,290,84),.028,.24),
            ("frame_hatched",(250,133,271,139),.027,.24),
        ):
            ink=raster.ratio(box)
            record(key,low<=ink<=high,ink_ratio=round(ink,5))
        for i,row in enumerate(g["parts"]):
            observed={}
            for key,x0,x1 in TABLE_CELLS:
                observed[key]=local_words(sw,(x0,86+i*8,x1,94+i*8))
            record(f"specification_{row['position']}",observed=={k:str(row[k]) for k,_,_ in TABLE_CELLS},observed=observed)
    with csvpath.open(encoding="utf-8-sig",newline="") as stream:
        r=list(csv.reader(stream,delimiter=";"))
    expected=[["Поз.","Обозначение","Наименование","Кол."]]+[
        [str(p[k]) for k,_,_ in TABLE_CELLS] for p in g["parts"]
    ]
    record("csv_matches",r==expected)
    return {"verdict":"reference_pass" if all(c["pass"] for c in checks) else "fail",
            "checks":checks,"release_allowed":False,"assembly_hash":sha(sheet),
            "specification_hash":sha(spec),"csv_hash":sha(csvpath)}

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("geometry",type=Path);parser.add_argument("folder",type=Path)
    p=parser.parse_args()
    base=p.folder
    result=audit(base/"assembly.pdf",base/"specification.pdf",base/"specification.csv",
                 json.loads(p.geometry.read_text(encoding="utf-8")))
    print(json.dumps(result,ensure_ascii=False,indent=2))
    raise SystemExit(0 if result["verdict"]=="reference_pass" else 3)
