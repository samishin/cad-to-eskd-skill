"""Дополнительный продольный разрез глухого ступенчатого верхнего канала."""
from pathlib import Path
import runpy
BASE=Path(__file__).resolve().parents[1]

def add_section(doc,part,g,page,front,id):
    import FreeCAD as App
    V=App.Vector
    if type(id) is not int:
        raise ValueError("Разрез В–В: нужен номер подтверждённого канала.")
    row=next((h for h in g["holes"] if h["id"]==id),None)
    if (row is None or row["side"]!="Z+" or len(row["stages"])!=2 or
        [s["termination"] for s in row["stages"]]!=["shoulder","blind"] or
        not g.get("one_sheet") or g["one_sheet"]["format"]!="A2"):
        raise ValueError("Разрез В–В профиль поддерживает только для ступенчатого глухого канала сверху на А2.")
    box=part.Shape.BoundBox
    x,y=box.XMin+row["u"],box.YMin+row["v"]
    ztop=box.ZMax
    shoulder,blind=[s["end"] for s in row["stages"]]
    if not (shoulder>3 and blind-shoulder>4 and blind<box.ZLength-3):
        raise ValueError("Не подтверждён запас для проверки уступа и дна.")
    # Две точки на оси и одна ниже дна проверяются непосредственно на STEP.
    if any(part.Shape.isInside(V(x,y,ztop-z),1e-6,False) for z in (shoulder/2,(shoulder+blind)/2)):
        raise ValueError("В зоне ожидаемого канала В–В обнаружен материал.")
    if not part.Shape.isInside(V(x,y,ztop-blind-1.5),1e-6,False):
        raise ValueError("В плоскости В–В не подтверждено глухое дно.")
    sec=doc.addObject("TechDraw::DrawViewSection","HousingSectionVV")
    sec.BaseView=front
    sec.Source=[part]
    page.addView(sec)
    sec.SectionDirection="Aligned"
    sec.SectionOrigin=V(x,(box.YMin+box.YMax)/2,(box.ZMin+box.ZMax)/2)
    sec.Direction=sec.SectionNormal=V(1,0,0)
    sec.XDirection=V(0,1,0)
    sec.SectionSymbol="В"
    sec.Caption=" "
    sec.ScaleType="Custom"
    sec.Scale=1
    sx,sy=86,204
    sec.X,sec.Y=sx,sy
    sec.CutSurfaceDisplay="PatHatch"
    sec.FileGeomPattern=str(BASE/"assets/section-hatch.pat")
    sec.NameGeomPattern="SPURV45"
    for key,value in {"GeomHatchColor":(0,0,0),"HatchCutSurface":True,"CutSurfaceColor":(1.,1.,1.),
                      "FaceColor":(1.,1.,1.),"CutSurfaceTransparency":100,"HatchColor":(0,0,0),
                      "LineWidth":.4}.items():
        setattr(sec.ViewObject,key,value)
    add=runpy.run_path(str(BASE/"scripts/annotations.py"))["add_text"]
    heading=f"В–В (канал {id})"
    y_heading=sy+box.ZLength/2+(29 if g["one_sheet"].get("detail_has_dimensions") else 10)
    add(doc,page,"DetailSectionHeading",heading,sx,y_heading,4.0)
    H=g["one_sheet"]["height"]
    g["one_sheet"]["labels"].append({"text":heading,"box":[sx-25,H-y_heading-5,sx+25,H-y_heading+5]})
    cx=sx+row["v"]-box.YLength/2
    top=H-sy-box.ZLength/2
    g["detail_section"]={"view":sec.Name,"hole":id,"x_plane_mm":row["u"],
                         "shoulder_depth_mm":shoulder,"bottom_depth_mm":blind,
                         "ink_probes":{
                            "upper_void":[cx-2,top+1.5,cx+2,top+4.5],
                            "lower_void":[cx+1.1,top+shoulder+3,cx+3.9,top+blind-2],
                            "bottom_material":[cx-5,top+blind+2,cx+5,top+blind+6],
                         }}
    return sec

def audit_pdf(pdf,spec,raster):
    vals={k:raster.ratio(v) for k,v in spec["ink_probes"].items()}
    if vals["upper_void"]>.018 or vals["lower_void"]>.018 or vals["bottom_material"]<.03:
        raise RuntimeError(f"В–В: в PDF не подтверждены полость и металл под глухим дном: {vals}.")
    return vals


def dimension_section(doc,page,part,g,declaration):
    import FreeCAD as App
    import Part
    from decimal import Decimal
    V=App.Vector
    spec=g["detail_section"]
    row=next(h for h in g["holes"] if h["id"]==spec["hole"])
    if not isinstance(declaration,dict) or set(declaration)!={"diameter_pm_mm","depth_pm_mm","lower_wall_ra_um"}:
        raise ValueError("Разрез В–В: нужны явные допуски обеих ступеней и шероховатость нижней стенки.")
    def fmt(x):
        return format(Decimal(str(x)).normalize(),"f").replace(".",",")
    def limits(key):
        pair=declaration[key]
        if not isinstance(pair,list) or len(pair)!=2 or not all(type(v) in (float,int) and 0<v<=1 for v in pair):
            raise ValueError(f"{key}: ожидаются два положительных допуска до 1 мм.")
        return [f" ±{fmt(v)}" for v in pair]
    dw,dy=limits("diameter_pm_mm"),limits("depth_pm_mm")
    ra=declaration["lower_wall_ra_um"]
    if type(ra) not in (int,float) or not 0<ra<=25:
        raise ValueError("Неподтверждённое значение Ra нижней стенки.")
    sec=doc.getObject(spec["view"])
    xx=sec.X.Value
    yy=sec.Y.Value
    height=g["one_sheet"]["height"]
    box=part.Shape.BoundBox
    u=row["v"]-box.YLength/2
    top=box.ZLength/2
    a,b=row["stages"]
    d1,d2=a["diameter"],b["diameter"]
    z1,z2=top-a["end"],top-b["end"]
    vertices=[(i,sec.getVertexByIndex(i).Point) for i in range(len(sec.getVisibleVertexes()))]
    def pick(x,z):
        hits=[i for i,p in vertices if abs(x-p.x)<1e-4 and abs(z-p.y)<1e-4]
        if len(hits)!=1:
            raise RuntimeError(f"В–В: нет однозначной точки на разрезе ({x:g}, {z:g}).")
        return f"Vertex{hits[0]}"
    vals=[
        ("DetailDiamOuter","DistanceX",(u-d1/2,top),(u+d1/2,top),u,top+10,d1,"⌀%.6w"+dw[0],14,4),
        ("DetailDiamInner","DistanceX",(u-d2/2,z1),(u+d2/2,z1),u,top+19,d2,"⌀%.6w"+dw[1],14,4),
        ("DetailDepthStep","DistanceY",(u+d1/2,top),(u+d1/2,z1),54,(top+z1)/2,a["end"],"%.6w"+dy[0],6,9),
        ("DetailDepthBlind","DistanceY",(u+d1/2,top),(u+d2/2,z2),63,(top+z2)/2,b["end"],"%.6w"+dy[1],6,9),
    ]
    made=[]
    for name,typ,p1,p2,px,py,n,fmtstr,hx,hy in vals:
        obj=doc.addObject("TechDraw::DrawViewDimension",name)
        obj.Type=typ
        obj.References2D=[(sec,(pick(*p1),pick(*p2)))]
        page.addView(obj)
        obj.X,obj.Y=px,py
        obj.FormatSpec=fmtstr
        obj.ViewObject.Font="DejaVu Sans"
        obj.ViewObject.Fontsize=3.0
        obj.ViewObject.Arrowsize=1.65
        obj.ViewObject.LineWidth=.25
        made.append((obj,n))
        # У FreeCAD для вертикального числа надпись слева от линии,
        # для горизонтального — непосредственно над линией.
        x0=xx+px-(2.5 if typ=="DistanceY" else 0)
        y0=height-yy-py-(2 if typ=="DistanceX" else 0)
        spec.setdefault("dimensions_pdf",[]).append({"text":fmtstr.replace("%.6w",fmt(n)),"vertical":typ=="DistanceY",
                                                    "box":[x0-hx,y0-hy,x0+hx,y0+hy]})
    doc.recompute()
    for obj,n in made:
        if abs(obj.getRawValue()-n)>1e-4:raise RuntimeError(f"В–В: неверный номинал {obj.Name}.")
    x,z=u-d2/2,(z1+z2)/2
    point=Part.Vertex(V(x,-z,0))
    if not any(isinstance(e.Curve,Part.Line) and e.distToShape(point)[0]<.025 for e in sec.getVisibleEdges()):
        raise RuntimeError("В–В: наконечник Ra не совпадает с нижней цилиндрической стенкой.")
    ex,ez=x-27,top+17
    label=f"Ra {fmt(ra)}"
    px,py=xx+ex+7,yy+ez+4.0
    add=runpy.run_path(str(BASE/"scripts/annotations.py"))["add_text"]
    add(doc,page,"DetailLowerWallRaLabel",label,px,py,2.8)
    spec["roughness"]={"text":label,"box":[px-11,height-py-4,px+11,height-py+4],
                       "tip_mm":[xx+x,height-yy-top-15],"target":"lower_cylindrical_wall_extension"}
    doc.recompute()


def audit_annotations(pdf,spec,paths,xy,rgb):
    import re
    audit=runpy.run_path(str(BASE/"scripts/academic_audit.py"))
    pages=audit["pdf_words"](pdf)
    if len(pages)!=1:
        raise RuntimeError("В–В требует одного листа PDF.")
    words=audit["to_words"](pages[0])
    for wanted in [*spec["dimensions_pdf"],spec["roughness"]]:
        x0,y0,x1,y1=wanted["box"]
        items=[(a,b,w) for (a,b,c,d),w in words if x0<(a+c)/2<x1 and y0<(b+d)/2<y1]
        key=(lambda p:-p[1]) if wanted.get("vertical") else (lambda p:p[0])
        value=" ".join(w for _,_,w in sorted(items,key=key))
        if value!=wanted["text"]:
            raise RuntimeError(f"В–В: в зоне «{wanted['text']}» найдено «{value}».")
    tx,ty=spec["roughness"]["tip_mm"]
    tips=[]
    for path in paths:
        color=rgb(path.attrib.get("fill",""))
        if len(color)!=3 or not all(abs(v-9.4116)<.02 for v in color):
            continue
        first=re.match(r"M ([-0-9.e]+) ([-0-9.e]+) L",path.attrib.get("d",""))
        if first:
            x,y=xy(path,*map(float,first.groups()))
            tips.append((round(x,3),round(y,3)))
            if abs(x-tx)<.18 and abs(y-ty)<.30:
                spec["pdf_dimension_bindings"]=4
                spec["pdf_roughness_tip_checked"]=True
                return
    raise RuntimeError(f"В–В: знак Ra не связан с заданной стенкой в конечном PDF: {tips}, ожидалось {(tx,ty)}.")
