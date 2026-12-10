"""Полнота номиналов: читает PDF кронштейна и решает размерные цепи, не заглядывая в STEP."""
import argparse
from collections import defaultdict,deque
from fractions import Fraction
import json
from pathlib import Path
import re
import tempfile
from xml.etree import ElementTree as ET
from academic_audit import Gray, local_words,pdf_words,poppler,PT_PER_MM,sha,to_words

# Направленные размеры: начало, конец, зона числа, положение размерной линии.
# Значения не хранятся здесь: они извлекаются из PDF.
MAP={
    "length":("x0","xmax",(98,29,111,35),((44,35),(164,35))),
    "rib_toe":("x0","toe",(50,107,60,112),((44,112),(66,112))),
    "upright_location":("x0","front",(85,168,96,173),((44,173),(138,173))),
    "upright_thickness":("front","rear",(321,51,331,57),((318,57),(334,57))),
    "width":("y0","ymax",(20,93,26,102),((26,58),(26,138))),
    "rib_offset":("y0","rib0",(83,257,96,262),((72,262),(107,262))),
    "rib_thickness":("rib0","rib1",(106,190,118,196),((107,196),(117,196))),
    "height":("z0","zmax",(352,99,358,108),((358,64),(358,146))),
    "base_thickness":("z0","base",(203,135,210,143),((209,134),(209,146))),
    "rib_height":("z0","ribtop",(185,110,191,116),((191,81),(191,146))),
}
ORIGINS=("x0","y0","z0")

def solve(items):
    values={}
    graph=defaultdict(list)
    refs=[]
    for row in items:
        a,b,v=row["a"],row["b"],Fraction(str(row["mm"]))
        if a==b or v<=0:
            raise ValueError(f"{row['id']}: неверно задан размер.")
        if row.get("reference"):
            refs.append((a,b,v,row["id"]))
            continue
        queue=deque([(a,Fraction(0))]); visited={a}; delta=None
        while queue:
            node,total=queue.popleft()
            if node==b:
                delta=total;break
            for other,dist in graph[node]:
                if other not in visited:
                    visited.add(other);queue.append((other,total+dist))
        if delta is not None:
            detail="противоречивая" if delta!=v else "замкнутая"
            raise ValueError(f"{detail} рабочая цепь: {row['id']}.")
        graph[a].append((b,v));graph[b].append((a,-v))
    for root in ORIGINS:
        values[root]=Fraction(0)
        queue=deque([root])
        while queue:
            node=queue.popleft()
            for other,diff in graph[node]:
                if other not in values:
                    values[other]=values[node]+diff
                    queue.append(other)
    for a,b,v,id in refs:
        if a not in values or b not in values:
            raise ValueError(f"{id}: справочный размер не заменяет недостающий рабочий.")
        if values[b]-values[a]!=v:
            raise ValueError(f"{id}: справочный размер противоречит рабочим.")
    need={x for row in MAP.values() for x in row[:2]}
    if missing:=sorted(need-values.keys()):
        raise ValueError("Геометрия не определяется однозначно; недостающие координаты: "+", ".join(missing))
    return values

def vectors(pdf):
    with tempfile.TemporaryDirectory() as work:
        s=Path(work)/"sheet.svg";poppler("pdftocairo","-svg",str(pdf),str(s))
        tree=ET.parse(s)
    lines=[]
    rx=re.compile(r"([ML]) ([-0-9.e]+) ([-0-9.e]+)")
    for p in tree.findall(".//{*}path"):
        # Тонкие размерные линии соответствуют авторскому учебному листу.
        sw=float(p.get("stroke-width","0"))
        if not .48<sw<.78:
            continue
        transform=p.get("transform")
        a,b,c,d,e,f=map(float,re.split(r"[, ]+",transform[7:-1])) if transform else (1,0,0,1,0,0)
        prev=None
        for k,x,y in rx.findall(p.get("d","")):
            x,y=float(x),float(y)
            q=((a*x+c*y+e)/PT_PER_MM,(b*x+d*y+f)/PT_PER_MM)
            if k=="L" and prev is not None:lines.append((prev,q))
            prev=q
    return lines

def visible(gray,p,q):
    # Проверяем отрисованные пиксели: спрятанная белой маской векторная
    # линия остаётся в потоке PDF, но быть рабочим размером не может.
    along=abs(p[0]-q[0])+abs(p[1]-q[1])
    ax=(q[0]-p[0])/along
    ay=(q[1]-p[1])/along
    f=gray.ppmm
    samples=[]
    for i in range(1,40):
        dist=2+(along-4)*i/40
        px=round((p[0]+dist*ax)*f)
        py=round((p[1]+dist*ay)*f)
        offsets=[(px,py+k) if ax else (px+k,py) for k in range(-2,3)]
        samples.append(any(gray.raw[y*gray.nx+x]<180 for x,y in offsets))
    return sum(samples)>=.94*len(samples)

def verify(pdf):
    pages=pdf_words(pdf)
    if len(pages)!=1 or any(abs(float(pages[0].get(k))/PT_PER_MM-size)>.4
                            for k,size in (("width",420),("height",297))):
        raise ValueError("Ожидается однолистовой эталон А3.")
    words=to_words(pages[0])
    if local_words(words,(362,263,375,275))!="1:1":
        raise ValueError("В штампе не подтверждён масштаб 1:1.")
    lines=vectors(pdf)
    gray=Gray(pdf)
    def close(a,b):
        return abs(a[0]-b[0])<.25 and abs(a[1]-b[1])<.25
    constraints=[];missing=[]
    for id,(a,b,box,endpoints) in MAP.items():
        val=local_words(words,box)
        if not re.fullmatch(r"[1-9]\d{0,3}(?:,\d{1,2})?",val):
            missing.append(id)
            continue
        value=float(val.replace(",","."))
        p,q=endpoints
        expected_span=abs(p[0]-q[0])+abs(p[1]-q[1])
        if abs(value-expected_span)>.25 or not any(
            (close(p,u) and close(q,v)) or (close(p,v) and close(q,u)) for u,v in lines
        ) or not visible(gray,p,q):
            raise ValueError(f"{id}: число {val} не совпало со своей размерной линией.")
        constraints.append({"id":id,"a":a,"b":b,"mm":val.replace(",","."),
                            "physical_line_mm":expected_span})
    if missing:
        try: solve(constraints)
        except ValueError as exc:
            raise ValueError(f"Утрачены размеры: {', '.join(missing)}. {exc}") from exc
        raise ValueError("Утрачены размеры: "+", ".join(missing))
    v=solve(constraints)
    d={k:float(v[c]) for k,c in (
       ("length","xmax"),("width","ymax"),("base","base"),("upright_x0","front"),
       ("upright_x1","rear"),("height","zmax"),("rib_x0","toe"),("rib_z1","ribtop"),("rib_y0","rib0"))}
    d["rib_width"]=float(v["rib1"]-v["rib0"])
    if not (0<d["rib_x0"]<d["upright_x0"]<d["upright_x1"]<d["length"] and
            0<d["base"]<d["rib_z1"]<d["height"] and 0<d["rib_y0"]<d["rib_y0"]+d["rib_width"]<d["width"]):
        raise ValueError("Размеры не образуют допустимую топологию кронштейна.")
    return {"profile":"reference_rib_dimension_basis","pdf_sha256":sha(pdf),
            "dimensions_mm":d,"independent_nominals":len(constraints),"constraints":constraints,
            "release_allowed":False}

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("pdf",type=Path);cli.add_argument("--out",type=Path)
    p=cli.parse_args()
    try:
        r=verify(p.pdf)
        body=json.dumps(r,ensure_ascii=False,indent=2)+"\n"
        if p.out:
            with p.out.open("x",encoding="utf-8") as f:f.write(body)
        else:
            print(body,end="")
    except (ValueError,OSError) as exc:cli.exit(3,"Номиналы не подтверждены: "+str(exc)+"\n")
if __name__=="__main__":
    main()
