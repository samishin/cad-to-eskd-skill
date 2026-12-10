"""Доказательство номинальной полноты одного учебного листа через реконструкцию."""
import argparse
import json
from pathlib import Path
import re
import sys

from academic_audit import local_words, pdf_words, to_words

# Локализация надписей в PDF не хранит эталонных чисел.
ZONES = {
    "body": (60, 10, 540, 18), "flange": (60, 18, 540, 26),
    "feet": (60, 26, 540, 34), "ribs": (60, 34, 540, 42),
    "bosses": (60, 42, 540, 50), "cavity": (30, 271, 316, 279),
    "seat_a": (27, 309, 320, 316), "seat_b": (27, 316, 320, 323),
    "blind": (30, 353, 316, 361), "through": (30, 361, 316, 369),
}
PATTERNS = {
    "body": r"Стенки корпуса: X = (\d+)…(\d+); Y = (\d+)…(\d+); Z = (\d+)…(\d+); 4 угла R(\d+)",
    "flange": r"Фланец: X = (\d+)…(\d+); Y = (\d+)…(\d+); Z = (\d+)…(\d+); 4 угла R(\d+)",
    "feet": r"Лапы: X = (\d+)…(\d+) и (\d+)…(\d+); Y = (\d+)…(\d+); Z = (\d+)…(\d+); по 4 угла R(\d+)",
    "ribs": r"4 ребра: X начала = (\d+) и (\d+); толщина по X (\d+); Z основания / вершины = (\d+) / (\d+); Y вершины = (\d+) и (\d+); вылет наружу по Y (\d+)",
    "bosses": r"Бобышки соосны посадкам: наружные ⌀(\d+) \(поз\. 1\) и ⌀(\d+) \(поз\. 2\); Y = (\d+)…(\d+) и (\d+)…(\d+)",
    "cavity": r"Полость: X = (\d+)…(\d+); Y = (\d+)…(\d+); Z дна = (\d+); 4 угла R(\d+)",
    "seat_a": r"1 ⌀(\d+) H7 \(\+0,030\) ⌀(\d+) (\d+) (\d+) (\d+) 2",
    "seat_b": r"2 ⌀(\d+) H7 ⌀(\d+) (\d+) (\d+) (\d+) 2",
    "blind": r"(\d+) отв\. ⌀(\d+), глухие, глубина (\d+): X = (\d+(?:; \d+)*); Y = (\d+(?:; \d+)*)",
    "through": r"(\d+) отв\. ⌀(\d+), сквозные в лапах: X = (\d+(?:; \d+)*); Y = (\d+(?:; \d+)*)",
}

def read_sheet(pdf):
    pages=pdf_words(pdf)
    if len(pages)!=1:
        raise ValueError("Для реконструкции нужен один лист.")
    words=to_words(pages[0])
    rows={}
    for name,zone in ZONES.items():
        line=local_words(words,zone)
        m=re.fullmatch(PATTERNS[name],line)
        if not m:
            raise ValueError(f"{name}: неполная или неоднозначная запись в PDF: «{line}».")
        rows[name]=tuple(tuple(map(int,v.split("; "))) if ";" in v else int(v) for v in m.groups())
    return rows

def compare(pdf,source):
    import FreeCAD as A
    import Part
    v=A.Vector
    rows=read_sheet(pdf)

    def rounded(x0,x1,y0,y1,z0,z1,r):
        width,depth,h=x1-x0,y1-y0,z1-z0
        if not (0 < 2*r < min(width,depth) and h > 0):
            raise ValueError("Несовместимые габариты, радиус или высота.")
        # Независимый конструктив: скругление 4 вертикальных рёбер параллелепипеда,
        # а не сложение цилиндров и блоков исходного тестового генератора.
        block=Part.makeBox(width,depth,h,v(x0,y0,z0))
        edges=[e for e in block.Edges if e.BoundBox.ZLength>h-1e-6]
        return block.makeFillet(r,edges)

    outer=rounded(*rows["body"])
    flange=rounded(*rows["flange"])
    xl0,xl1,xr0,xr1,y0,y1,z0,z1,r=rows["feet"]
    feet=[rounded(x0,x1,y0,y1,z0,z1,r) for x0,x1 in ((xl0,xl1),(xr0,xr1))]
    a,b,w,base,peak,ya,yb,over=rows["ribs"]
    ribs=[]
    for x in (a,b):
        for y,dy in ((ya,-over),(yb,over)):
            pts=[v(x,y,base),v(x,y+dy,base),v(x,y,peak),v(x,y,base)]
            ribs.append(Part.Face(Part.makePolygon(pts)).extrude(v(w,0,0)))
    cx0,cx1,cy0,cy1,floor,rc=rows["cavity"]
    top=rows["flange"][5]
    tools=[rounded(cx0,cx1,cy0,cy1,floor,top+1,rc)]
    bosses=[]
    d1,d2,ya,yb,yc,yd=rows["bosses"]
    axis=v(0,1,0)
    for i,outer_d in zip(("seat_a","seat_b"),(d1,d2)):
        d,clear,x,z,depth=rows[i]
        for lo,hi in ((ya,yb),(yc,yd)):
            bosses.append(Part.makeCylinder(outer_d/2,hi-lo,v(x,lo,z),axis))
        tools.extend((Part.makeCylinder(clear/2,yd-ya+2,v(x,ya-1,z),axis),
                      Part.makeCylinder(d/2,depth+1,v(x,ya-1,z),axis),
                      Part.makeCylinder(d/2,depth+1,v(x,yd-depth,z),axis)))
    count,diam,dep,xs,ys=rows["blind"]
    if count!=len(xs)*len(ys):
        raise ValueError("Не совпало число глухих отверстий.")
    tools.extend(Part.makeCylinder(diam/2,dep+1,v(x,y,top-dep)) for x in xs for y in ys)
    count,diam,xs,ys=rows["through"]
    if count!=len(xs)*len(ys):
        raise ValueError("Не совпало число сквозных отверстий.")
    tools.extend(Part.makeCylinder(diam/2,z1-z0+2,v(x,y,z0-1)) for x in xs for y in ys)
    rebuilt=outer.fuse([flange,*feet,*ribs,*bosses]).cut(tools).removeSplitter()
    ref=Part.read(str(source))
    if not all(q.isValid() and len(q.Solids)==1 for q in (ref,rebuilt)):
        raise ValueError("Сравнение требует два корректных одиночных тела.")
    # Независимые локальные пробы. При известном различии не печатаем
    # ненадёжное число булевой разности близких тел.
    probes=((42.5,5,25),(238.5,5,25),(42.5,164,25),(238.5,164,25),
            (120,85,22),(120,85,24),(36,24,111),(36,24,113))
    mismatch=[xyz for xyz in probes if
              ref.isInside(v(*xyz),1e-6,False)!=rebuilt.isInside(v(*xyz),1e-6,False)]
    if mismatch:
        return {"pdf_geometry_matches_step":False,"mismatched_probe_points_mm":mismatch,
                "parsed_zones":len(rows),"scope":"Найдено локальное различие; объём разности не оценивается."}
    delta=[a.cut(b,1e-6) for a,b in ((ref,rebuilt),(rebuilt,ref))]
    if not all(q.isValid() for q in delta):
        raise ValueError("Не удалось проверить разность тел.")
    diff=[abs(q.Volume) for q in delta]
    return {"pdf_geometry_matches_step":max(diff)<=1e-4 and abs(ref.Volume-rebuilt.Volume)<=1e-4,
            "step_minus_pdf_mm3":round(diff[0],8),"pdf_minus_step_mm3":round(diff[1],8),
            "parsed_zones":len(rows),"scope":"Номинальная геометрия конкретного учебного корпуса; не допуски и не выпуск."}

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("pdf",type=Path); cli.add_argument("step",type=Path)
    cli.add_argument("--freecad-lib",type=Path,required=True)
    arg=cli.parse_args()
    sys.path.insert(0,str(arg.freecad_lib))
    out=compare(arg.pdf,arg.step)
    print(json.dumps(out,ensure_ascii=False,indent=2))
    raise SystemExit(0 if out["pdf_geometry_matches_step"] else 3)
