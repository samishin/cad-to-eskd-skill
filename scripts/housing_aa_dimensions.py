"""Размеры горловин А–А: геометрия из вида, допуски из задания."""
from pathlib import Path
import runpy

BASE=Path(__file__).resolve().parents[1]

def place(doc,page,g):
    cfg=g["one_sheet"]
    spec=g["section"]
    sec=doc.getObject(spec["view"])
    width,depth,_=g["gabarit_mm"]
    fmt=runpy.run_path(str(BASE/"scripts/housing.py"))["num"]
    vs=[(i,sec.getVertexByIndex(i).Point) for i in range(len(sec.getVisibleVertexes()))]
    def pick(x,y):
        ids=[i for i,p in vs if abs(p.x-x)<1e-4 and abs(p.y-y)<1e-4]
        if len(ids)!=1:
            raise RuntimeError(f"А–А: не подтверждена кромка горловины ({x:g}, {y:g}).")
        return f"Vertex{ids[0]}"
    spec["diameters_pdf"]=[]
    for h in g["holes"]:
        hid=str(h["id"])
        if hid not in cfg["section_diameter_pm"]:
            continue
        if len(h["stages"])!=1 or h["side"] not in ("X+","Y−"):
            raise ValueError("А–А: для этой ориентации или ступенчатого канала профиль не проверен.")
        d=h["stages"][0]["diameter"]
        rad=d/2
        if h["side"]=="Y−":
            u=h["u"]-width/2
            # Ниже входа; знак Ra остаётся правее линии размера.
            refs=[(u-rad,-depth/2),(u+rad,-depth/2)]
            px,py=u-17,-depth/2-12
            typ="DistanceX"
        else:
            u=h["u"]-depth/2
            # Размер слева: выноска Rz не пересекается с размером.
            refs=[(-width/2,u-rad),(-width/2,u+rad)]
            px,py=-width/2-16,u
            typ="DistanceY"
        tol=f" ±{fmt(cfg['section_diameter_pm'][hid])}"
        dim=doc.addObject("TechDraw::DrawViewDimension",f"CrossDiameter{hid}")
        dim.Type=typ
        dim.References2D=[(sec,tuple(pick(*pt) for pt in refs))]
        page.addView(dim)
        dim.X,dim.Y=px,py
        dim.FormatSpec="⌀%.6w"+tol
        dim.ViewObject.Font="DejaVu Sans"
        dim.ViewObject.Fontsize=3.0
        dim.ViewObject.Arrowsize=1.65
        dim.ViewObject.LineWidth=.25
        doc.recompute()
        if abs(dim.getRawValue()-d)>1e-4:
            raise RuntimeError(f"А–А: неверный диаметр канала {hid}.")
        vert=typ=="DistanceY"
        x=sec.X.Value+px-(2.5 if vert else 0)
        y=cfg["height"]-sec.Y.Value-py-(0 if vert else 2)
        hx,hy=(5.5,15) if vert else (12.5,3.7)
        spec["diameters_pdf"].append({"hole":h["id"],"text":"⌀"+fmt(d)+tol,"vertical":vert,
                                      "box":[x-hx,y-hy,x+hx,y+hy],"vertex_refs":[list(p) for p in refs]})

def verify(pdf,spec,raster):
    audit=runpy.run_path(str(BASE/"scripts/academic_audit.py"))
    words=audit["to_words"](audit["pdf_words"](pdf)[0])
    for item in spec["diameters_pdf"]:
        x0,y0,x1,y1=item["box"]
        local=[(box,w) for box,w in words if x0<(box[0]+box[2])/2<x1 and y0<(box[1]+box[3])/2<y1]
        local.sort(key=lambda i:-i[0][1] if item["vertical"] else i[0][0])
        value=" ".join(w for _,w in local)
        if value!=item["text"] or any(raster.ratio((a+.1,b+.1,c-.1,d-.1))<.025 for (a,b,c,d),_ in local):
            raise RuntimeError(f"А–А, канал {item['hole']}: ожидалось видимое «{item['text']}», найдено «{value}».")
    spec["pdf_diameter_bindings"]=len(spec["diameters_pdf"])
