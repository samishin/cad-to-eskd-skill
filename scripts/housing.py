"""Проверка прямоугольного корпуса с ортогональными цилиндрическими каналами."""
from collections import defaultdict
from itertools import pairwise
from math import pi
from pathlib import Path
import runpy
import re
from tempfile import TemporaryDirectory
import shutil
import subprocess
from xml.etree import ElementTree as ET

import FreeCAD as App
import Part

EPS = 2e-5
AREA_EPS = 3e-5
V = App.Vector

# U, V видны справа и вверх на выбранной грани, не являются конструкторскими базами.
SIDES = {
    "Y−": ((0,-1,0),(1,0,0), "Спереди", "+X", "+Z"),
    "Z+": ((0,0,1),(1,0,0), "Сверху", "+X", "+Y"),
    "X+": ((1,0,0),(0,1,0), "Справа", "+Y", "+Z"),
    "X−": ((-1,0,0),(0,-1,0), "Слева", "−Y", "+Z"),
    "Y+": ((0,1,0),(-1,0,0), "Сзади", "−X", "+Z"),
    "Z−": ((0,0,-1),(1,0,0), "Снизу", "+X", "−Y"),
}


class UnresolvedHousing(ValueError):
    """Нет доказанной геометрии и стороны входа."""


def r(n):
    return round(float(n),6)


def num(n):
    return f"{n:.6f}".rstrip("0").rstrip(".").replace(".", ",") or "0"


def axis_of(vector):
    a = max(range(3),key=lambda i: abs(vector[i]))
    if abs(abs(vector[a])-1) > EPS or any(abs(vector[i]) > EPS for i in range(3) if i!=a):
        raise UnresolvedHousing("Наклонная грань или отверстие вне осей STEP.")
    return a


def bbox_range(b):
    return (b.XMin,b.YMin,b.ZMin), (b.XMax,b.YMax,b.ZMax)


def cylinder(a, center, q0, q1, radius):
    pos = list(center)
    pos[a] = q0
    normal = [0,0,0]
    normal[a] = 1
    return Part.makeCylinder(radius,q1-q0,V(*pos),V(*normal))


def components(parts):
    # Только простые коаксиальные ступени; склейка одного цилиндра после разрезания
    # его стенки другим каналом допустима исключительно для перекрывающихся интервалов.
    bins = defaultdict(list)
    for lo,hi,rr in parts:
        bins[rr].append((lo,hi))
    normalized = []
    for rad, ranges in bins.items():
        merged = []
        for lo,hi in sorted(ranges):
            if merged and lo <= merged[-1][1] + EPS:
                merged[-1][1] = max(merged[-1][1],hi)
            else:
                merged.append([lo,hi])
        normalized.extend((lo,hi,rad) for lo,hi in merged)
    groups = []
    for item in sorted(normalized):
        if not groups or item[0] > groups[-1][-1][1] + EPS:
            groups.append([item])
        elif abs(item[0] - groups[-1][-1][1]) <= EPS:
            groups[-1].append(item)
        else:
            raise UnresolvedHousing("Две стенки разных диаметров перекрылись по оси: ступень неоднозначна.")
    return groups


def coords(side, p, boxmin, boxmax):
    normal, horizontal, *_ = SIDES[side]
    u,v = V(*horizontal), V(*normal).cross(V(*horizontal))
    def scalar(direction):
        ax = axis_of(direction)
        sense = direction[ax]
        anchor = boxmin[ax] if sense > 0 else boxmax[ax]
        return r((p[ax]-anchor)*sense), r(boxmax[ax]-boxmin[ax])
    return scalar(u), scalar(v)


def analyze(solid):
    b = solid.BoundBox
    boxmin,boxmax = [tuple(r(v) for v in ns) for ns in bbox_range(b)]
    if not 6 <= len(solid.Faces) <= 300:
        raise UnresolvedHousing("Вне проверенного диапазона граней.")
    by_axis = defaultdict(list)
    planar = defaultdict(list)
    for face in solid.Faces:
        surf = face.Surface
        if not isinstance(surf,(Part.Plane,Part.Cylinder)):
            raise UnresolvedHousing("Фаска, конусное дно, галтель или другая неподдерживаемая поверхность.")
        a = axis_of(surf.Axis)
        if isinstance(surf,Part.Plane):
            planar[a].append((face.CenterOfMass[a],face))
        else:
            ctr = tuple(r(surf.Center[i]) if i != a else 0.0 for i in range(3))
            mn,mx = bbox_range(face.BoundBox)
            if mx[a]-mn[a] < EPS:
                raise UnresolvedHousing("Вырожденная цилиндрическая стенка.")
            by_axis[(a,ctr)].append((r(mn[a]),r(mx[a]),r(surf.Radius)))
    if not by_axis:
        raise UnresolvedHousing("Не найдено ни одного круглого канала.")
    entries = []
    for (a,ctr), parts in sorted(by_axis.items()):
        for group in components(parts):
            lo,hi = group[0][0],group[-1][1]
            neg,pos = abs(lo-boxmin[a]) <= EPS, abs(hi-boxmax[a]) <= EPS
            if not (neg or pos):
                raise UnresolvedHousing("Часть канала не выходит на наружную грань.")
            sign = 1 if pos and (not neg or group[-1][2]>=group[0][2]) else -1
            by_entry = list(reversed(group)) if sign == 1 else group
            if any(a0[2] <= b0[2] for a0,b0 in pairwise(by_entry)):
                raise UnresolvedHousing("Диаметр растёт от входа: поднутрение либо двусторонняя расточка.")
            side = "XYZ"[a] + ("+" if sign==1 else "−")
            outer = boxmax[a] if sign==1 else boxmin[a]
            (u,w),(v,h) = coords(side,ctr,boxmin,boxmax)
            if min(u,w-u,v,h-v) <= by_entry[0][2] + EPS:
                raise UnresolvedHousing("Устье выходит на ребро или пересекает внешний край.")
            stages = []
            shapes = []
            for aa,bb,rad in by_entry:
                dn,dk = (outer-bb,outer-aa) if sign==1 else (aa-outer,bb-outer)
                stages.append({"diameter":r(2*rad),"start":r(max(0,dn)),"end":r(dk),"termination":"shoulder"})
                shapes.append(cylinder(a,ctr,aa,bb,rad))
            last = stages[-1]
            end = lo if sign==1 else hi
            end_radius = by_entry[-1][2]
            if neg and pos:
                last["termination"] = "through"
            else:
                center = list(ctr)
                center[a] = end
                normal = [0,0,0]
                normal[a] = 1
                disk = Part.Face(Part.Wire(Part.makeCircle(end_radius,V(*center),V(*normal))))
                cover = sum(disk.common(f).Area for q,f in planar[a] if abs(q-end) <= EPS)
                last["termination"] = "blind" if abs(cover - pi*end_radius**2) <= AREA_EPS else "intersection_unresolved"
            entries.append({"a":a,"ctr":ctr,"endq":end,"sign":sign,"side":side,"u":u,"v":v,"uv_extents":[w,h],
                            "stages":stages,"shapes":shapes,"through":neg and pos})
    entries.sort(key=lambda e: (list(SIDES).index(e["side"]),e["u"],e["v"]))
    if len(entries) > 24 or sum(len(e["stages"]) for e in entries) > 48:
        raise UnresolvedHousing("Компоновка не поддерживает столько отверстий и ступеней.")
    for i,e in enumerate(entries,1):
        e["id"] = i
    for e in entries:
        last = e["stages"][-1]
        if last["termination"] != "intersection_unresolved":
            continue
        a,end,sign = e["a"],e["endq"],e["sign"]
        reach = .05
        q0,q1 = sorted((end,end-sign*reach))
        test = cylinder(a,e["ctr"],q0,q1,last["diameter"]/2)
        candidates = [p for p in entries if p["a"] != a
                      and p["stages"][-1]["termination"] in ("through","blind")
                      and abs(test.Volume - sum(test.common(body).Volume for body in p["shapes"])) < 1e-5]
        if len(candidates) != 1:
            raise UnresolvedHousing("Не доказано плоское дно или выход в единственный перпендикулярный канал.")
        last["termination"] = "intersection"
        last["target"] = candidates[0]["id"]
        # Граница обрезанной стенки нужна только для восстановления геометрии.
        # За пределом открытого пересечения длина инструмента из STEP неизвестна.
        last["geometric_extent"] = last.pop("end")
        target = candidates[0]
        safe_reach = reach
        for extra in (.15,.5,1.0,2.0,4.0):
            q0,q1 = sorted((end,end-sign*extra))
            extension=cylinder(a,e["ctr"],q0,q1,last["diameter"]/2)
            inside=sum(extension.common(f).Volume for f in target["shapes"])
            if abs(extension.Volume - inside) > 1e-5:
                break
            safe_reach=extra
        old=e["shapes"][-1]
        mn,mx=bbox_range(old.BoundBox)
        lo,hi = ((min(mn[a],end-safe_reach),mx[a]) if sign==1
                 else (mn[a],max(mx[a],end+safe_reach)))
        e["shapes"][-1]=cylinder(a,e["ctr"],lo,hi,last["diameter"]/2)
    all_cuts=[f for e in entries for f in e["shapes"]]
    lengths = [r(boxmax[i]-boxmin[i]) for i in range(3)]
    if min(lengths) <= EPS:
        raise UnresolvedHousing("Нулевой габарит.")
    rebuilt = Part.makeBox(*lengths,V(*boxmin)).cut(all_cuts)
    residual = abs(rebuilt.cut(solid).Volume) + abs(solid.cut(rebuilt).Volume)
    tolerance = max(1e-4,solid.Volume*1e-8)
    if not rebuilt.isValid() or residual>tolerance:
        raise UnresolvedHousing(f"Круглые каналы не восстановили корпус: разность {residual:.6g} мм³.")
    holes = [{k:e[k] for k in ("id","side","u","v","uv_extents","stages")} for e in entries]
    joint = None
    for one in entries:
        last=one["stages"][-1]
        if last["termination"]=="intersection":
            two=entries[last["target"]-1]
            if {one["a"],two["a"]}=={0,1} and abs(one["ctr"][2]-two["ctr"][2])<=EPS:
                joint={"channels":[one["id"],two["id"]],"z_step":one["ctr"][2],"condition":"intersecting"}
                break
    if joint is None:
        for xx in entries:
            if xx["a"] != 0 or not xx["through"]:
                continue
            yy = next((e for e in entries if e["a"]==1 and e["stages"][-1]["termination"]=="blind"
                       and abs(e["ctr"][2]-xx["ctr"][2])<=EPS),None)
            if yy:
                joint={"channels":[yy["id"],xx["id"]],"z_step":xx["ctr"][2],"condition":"separate"}
                break
    return {"status":"verified_geometry","gabarit_mm":lengths,"origin_step_mm":boxmin,"holes":holes,
            "symmetric_difference_mm3":residual,"verification_tolerance_mm3":tolerance,
            "intersection_depth_unavailable":[e["id"] for e in entries if e["stages"][-1]["termination"]=="intersection"],
            "section_candidate":joint}


def grid_template(path, top, dy, n, edges):
    base = Path(__file__).resolve().parents[1] / "assets/a4-table.svg"
    x0,x1 = edges[0],edges[-1]
    paths = [f"M{x0} {297 - top + j*dy}H{x1}" for j in range(n+1)]
    paths += [f"M{x} {297 - top}V{297 - top + n*dy}" for x in edges]
    vector = f'<path d="{" ".join(paths)}" fill="none" stroke="#181818" stroke-width=".28"/>'
    path.write_text(base.read_text(encoding="utf-8").replace("</svg>",vector+"</svg>"),encoding="utf-8")
    return str(path)


def add_pages(doc, part, geometry, fields, path):
    h = runpy.run_path(str(Path(__file__).with_name("annotations.py")))
    add,size = h["add_text"],h["field_size"]
    pages = []
    for side in SIDES:
        openings = [row for row in geometry["holes"] if row["side"]==side]
        if not openings:
            continue
        groups = []
        for item in openings:
            if not groups or sum(len(row["stages"]) for row in groups[-1]) + len(item["stages"]) > 8:
                groups.append([])
            groups[-1].append(item)
        for group in groups:
            pages.append((side,group))
    out = []
    reports = []
    total = len(pages)+1+(1 if geometry["section_candidate"] else 0)
    for ix,(side,group) in enumerate(pages,2):
        direction,horizontal,title,U,W = SIDES[side]
        page = doc.addObject("TechDraw::DrawPage",f"HousingPage{ix}")
        page.Label = title
        template = doc.addObject("TechDraw::DrawSVGTemplate",f"HousingTemplate{ix}")
        rows = [("Поз.", "Ступ.", "U", "V", "Диаметр", "Нач.", "Кон.", "Конец участка")]
        for row in group:
            for j,s in enumerate(row["stages"],1):
                terminal = {"shoulder":"Уступ", "blind":"Дно", "through":"Сквозное",
                            "intersection":f"В канал {s.get('target','')}" }[s["termination"]]
                rows.append((str(row["id"]),str(j),num(row["u"]),num(row["v"]),f"⌀{num(s['diameter'])}",
                             num(s["start"]),num(s["end"]) if "end" in s else "—",terminal))
        cols = [23,38,53,75,97,126,146,166,202]
        template.Template = grid_template(Path(path)/f"housing-{ix}.svg",122,8,len(rows),cols)
        page.Template = template
        add(doc,page,"FaceHeading",f"КАНАЛЫ · ВИД {title.upper()} ({side})",112,272,4.3)
        if fields["designation"]:
            add(doc,page,"FaceDesignation",fields["designation"],112,262,3.2)
        wheel = doc.addObject("TechDraw::DrawViewPart",f"HousingView{ix}")
        wheel.Source=[part]
        page.addView(wheel)
        wheel.ScaleType="Custom"
        w,hgt=group[0]["uv_extents"]
        div=next((d for d in (1,2,2.5,5,10,20,25,50,100) if w/d<=125 and hgt/d<=81),None)
        if div is None:
            raise ValueError("Грань корпуса не помещается на А4.")
        wheel.Scale=1/div
        wheel.Direction=V(*direction)
        wheel.XDirection=V(*horizontal)
        wheel.X,wheel.Y=112.5,202
        wheel.HardHidden=False
        wheel.ViewObject.LineWidth=.35
        add(doc,page,"FaceFrame",f"U: {U}; V: {W}. Отсчёт от угла 0. Масштаб 1:{num(div)}.",112,147,2.8)
        add(doc,page,"FaceDepth","Начало и конец ступени от входной грани. Все размеры в мм.",112,136,2.85)
        if any(s["termination"]=="intersection" for row in group for s in row["stages"]):
            add(doc,page,"IntersectionRule","«—»: выход в канал; глубина сверления не задана моделью.",112,130,2.75)
        cells=[]
        for i,row in enumerate(rows):
            for j,(value,x0,x1) in enumerate(zip(row,cols,cols[1:])):
                x=(x0+x1)/2
                y=122-8*(i+.5)
                add(doc,page,f"FaceCell{i}C{j}",value,x,y,size(value,x1-x0-1.6,3))
                cells.append({"text":value,"bounds_mm":[x0,297-122+i*8,x1,297-122+(i+1)*8]})
        add(doc,page,"FaceFooter","СПУРВ · ЧЕРНОВИК. НЕ ДЛЯ ПРОИЗВОДСТВА",83,13,2.8)
        add(doc,page,"FacePageNumber",f"Лист {ix} / {total}",179,13,3)
        out.append(page)
        reports.append({"page":ix,"side":side,"heading":f"ВИД {title.upper()} ({side})","view":wheel.Name,
                        "numbers":[row["id"] for row in group],"cells":cells})
    geometry["faces"]=reports
    return out


def _vector_paths(pdf, index):
    with TemporaryDirectory(prefix="spurv-vector-") as tmp:
        target=Path(tmp)/"page.svg"
        try:
            subprocess.run(["pdftocairo","-svg","-f",str(index),"-l",str(index),str(pdf),str(target)],
                           check=True,capture_output=True,timeout=25)
        except (OSError,subprocess.CalledProcessError) as exc:
            raise RuntimeError("Нужен pdftocairo для проверки выносок и позиций.") from exc
        return ET.parse(target).getroot().findall(".//{*}path")


def _xy(path, x, y):
    p=path.attrib.get("transform")
    if p:
        a,b,c,d,e,f=map(float,re.split(r"[, ]+",p[7:-1]))
        x,y=a*x+c*y+e,b*x+d*y+f
    return x*25.4/72,y*25.4/72


def _near(a,b,epsilon=.65):
    return abs(a[0]-b[0])<epsilon and abs(a[1]-b[1])<epsilon


def _rgb(value):
    m=re.findall(r"([0-9.]+)%",value)
    return tuple(map(float,m))


# Собственные тонколинейные цифры для привязанных масштабируемых меток.
_DIGIT_STROKES = [
    "abcedf", "bc", "abged", "abgcd", "fgbc", "afgcd", "afgecd", "abc", "abcdefg", "abfgcd",
]
_STROKES = dict(zip("abcdefg",[
    ((-.70,-1.34),(.70,-1.34)),((.70,-1.32),(.70,-.06)),((.70,.06),(.70,1.32)),
    ((-.70,1.34),(.70,1.34)),((-.70,.06),(-.70,1.32)),((-.70,-1.32),(-.70,-.06)),
    ((-.70,0),(.70,0)),
]))

def badge_segments(ident,x,y):
    text=str(ident)
    if text=="1":
        return [((x-.10,y-1.34),(x-.10,y+1.34)),
                ((x-.72,y-.75),(x-.10,y-1.34)),
                ((x-.65,y+1.34),(x+.54,y+1.34))]
    out=[]
    for i,d in enumerate(text):
        ox=x+(i-(len(text)-1)/2)*1.95
        for stroke in _DIGIT_STROKES[int(d)]:
            (ax,ay),(bx,by)=_STROKES[stroke]
            out.append(((ox+ax,y+ay),(ox+bx,y+by)))
    return out


def verify_pdf(pdf, geometry):
    if not shutil.which("pdftotext") or not shutil.which("pdfimages"):
        raise RuntimeError("Нужны pdftotext и pdfimages для подтверждения страниц корпуса.")
    raw=subprocess.check_output(["pdftotext","-bbox-layout",str(pdf),"-"], timeout=25)
    pages=ET.fromstring(raw).findall(".//{*}page")
    layout=geometry.get("one_sheet")
    count=1 if layout else len(geometry["faces"])+1+(1 if geometry.get("section") else 0)
    if len(pages)!=count:
        raise RuntimeError("Число страниц не соответствует корпусу.")
    if layout:
        w,h=(float(pages[0].attrib[k])*25.4/72 for k in ("width","height"))
        if any(abs(a-b)>.4 for a,b in zip((w,h),(layout["width"],layout["height"]))):
            raise RuntimeError("Размер листа в PDF не совпал с выбранным форматом.")
    if layout:
        page_words=pages[0].findall(".//{*}word")
        physical=[([float(w.attrib[k])*25.4/72 for k in ("xMin","yMin","xMax","yMax")],w.text or "")
                  for w in page_words]
        for label in layout["labels"]:
            a,b,c,d=label["box"]
            local=[(x0,text) for (x0,y0,x1,y1),text in physical
                   if a<x0<x1<c and b<y0<y1<d]
            found=" ".join(t for _,t in sorted(local))
            if found!=label["text"]:
                raise RuntimeError(f"В назначенной зоне листа отсутствует надпись «{label['text']}»: найдено «{found}».")
        if geometry.get("section"):
            cells=[item["bounds_mm"] for f in geometry["faces"] for item in f["cells"]
                   if item["text"] in ("См. А–А","См. В–В")]
            def in_reference_cell(box):
                a,b,c,d=box
                return any(x0<a<c<x1 and y0<b<d<y1 for x0,y0,x1,y1 in cells)
            if sum(t=="А–А" and not in_reference_cell(box) for box,t in physical)!=1:
                raise RuntimeError("Разрез должен иметь одно обозначение А–А вне ссылок в таблице.")
        if layout.get("rear_arrow_tip"):
            x,y=layout["rear_arrow_tip"]
            paths=_vector_paths(pdf,1)
            p0=re.compile(r"M ([-0-9.e]+) ([-0-9.e]+) L ([-0-9.e]+) ([-0-9.e]+)")
            if not any((m:=p0.search(p.attrib.get("d",""))) and
                       _near(_xy(p,*map(float,m.groups()[:2])),(x,y),.25) and
                       _xy(p,*map(float,m.groups()[2:]))[0]>x+3
                       for p in paths if len(cs:=_rgb(p.attrib.get("fill","")))==3 and all(abs(v-13.333)<.03 for v in cs)):
                raise RuntimeError("Не подтверждена стрелка Б заднего вида.")
    raster=None
    if layout:
        if not shutil.which("pdftoppm"):
            raise RuntimeError("Нужен pdftoppm для проверки видимости текста таблицы.")
        raster=runpy.run_path(str(Path(__file__).with_name("academic_audit.py")))["Gray"](pdf)
        if "detail_section" in geometry:
            detail=runpy.run_path(str(Path(__file__).with_name("housing_detail_section.py")))
            geometry["detail_section"]["pdf_ink"]=detail["audit_pdf"](pdf,geometry["detail_section"],raster)
            if geometry["detail_section"].get("dimensions_pdf"):
                detail["audit_annotations"](pdf,geometry["detail_section"],_vector_paths(pdf,1),_xy,_rgb)
    if layout and layout.get("section_diameter_pm"):
        aa=runpy.run_path(str(Path(__file__).with_name("housing_aa_dimensions.py")))
        aa["verify"](pdf,geometry["section"],raster)
    badges_by_page={}
    for spec in geometry["faces"]:
        current=pages[spec["page"]-1]
        words=[]
        for w in current.findall(".//{*}word"):
            x0,y0,x1,y1=[float(w.attrib[key])*25.4/72 for key in ("xMin","yMin","xMax","yMax")]
            words.append((x0,y0,x1,y1,w.text or ""))
        for item in spec["cells"]:
            x0,y0,x1,y1=item["bounds_mm"]
            chosen = [w for w in words if x0<(w[0]+w[2])/2<x1 and y0<(w[1]+w[3])/2<y1]
            text=" ".join(w[-1] for w in sorted(chosen))
            if text!=item["text"] or any(w[0]<x0 or w[1]<y0 or w[2]>x1 or w[3]>y1 for w in chosen):
                raise RuntimeError(f"Лист {spec['page']}, грань {spec['side']}: ячейка «{text}» вместо «{item['text']}».")
            if raster:
                # Текстовый слой не доказывает, что в напечатанной ячейке виден текст.
                for a,b,c,d,token in chosen:
                    if raster.ratio((a+.12,b+.12,c-.12,d-.12))<.025:
                        raise RuntimeError(f"В таблице не виден текст «{token}», хотя он извлекается из PDF.")
        if not layout and not any(w[-1]==f"({spec['side']})" for w in words):
            raise RuntimeError(f"Потерян заголовок грани {spec['side']}.")
        badges_by_page.setdefault(spec["page"],[]).extend(spec["badge_positions_mm"])
    for index,badges in badges_by_page.items():
        actual=[]
        pattern=r"M ([-0-9.e]+) ([-0-9.e]+) L ([-0-9.e]+) ([-0-9.e]+)"
        for p in _vector_paths(pdf,index):
            if all(abs(c-14.9)<.02 for c in _rgb(p.attrib.get("stroke",""))) and len(_rgb(p.attrib.get("stroke","")))==3:
                for q in re.findall(pattern,p.attrib.get("d","")):
                    a,b,c,d=map(float,q)
                    actual.append((_xy(p,a,b),_xy(p,c,d)))
        for ident,x,y in badges:
            expected=badge_segments(ident,x,y)
            for a,b in expected:
                hit=next((i for i,(c,d) in enumerate(actual) if (_near(a,c) and _near(b,d)) or
                          (_near(a,d) and _near(b,c))),None)
                if hit is None:
                    raise RuntimeError(f"Поз. {ident} не подтверждена в итоговом PDF на листе {index}.")
                actual.pop(hit)
        if actual:
            raise RuntimeError(f"На листе {index} обнаружены неожиданные метки каналов.")
    if geometry.get("section"):
        sec=geometry["section"]
        ws=pages[sec["page"]-1].findall(".//{*}word")
        words=" ".join(w.text or "" for w in ws)
        if "А–А" not in words:
            raise RuntimeError("Экспорт потерял обозначение разреза.")
        paths=_vector_paths(pdf,sec["page"])
        arrow_tips=[]
        leaders=[]
        pair=r"([-0-9.e]+) ([-0-9.e]+)"
        leader_pattern=rf"M {pair} L {pair} L {pair} L {pair}"
        for path in paths:
            cs=_rgb(path.attrib.get("stroke",""))
            if len(cs)==3 and all(abs(v-9.4116)<.02 for v in cs):
                route=re.match(leader_pattern,path.attrib.get("d",""))
                if route:
                    a,b,_,_,e,f,_,_=map(float,route.groups())
                    leaders.append((_xy(path,a,b),_xy(path,e,f)))
            color=_rgb(path.attrib.get("fill",""))
            if len(color)==3 and all(abs(v-9.4116)<.02 for v in color):
                line=re.match(r"M ([-0-9.e]+) ([-0-9.e]+) L",path.attrib.get("d",""))
                if line:
                    arrow_tips.append(_xy(path,*map(float,line.groups())))
        for mark in sec["surface_marks"]:
            if not any(_near(p,mark["tip_page_mm"],.20) for p in arrow_tips):
                raise RuntimeError(f"Наконечник шероховатости канала {mark['hole']} сместился в PDF.")
            if not any(_near(a,mark["tip_page_mm"],.20) and _near(b,mark["shelf_page_mm"],.20) for a,b in leaders):
                raise RuntimeError(f"Наконечник канала {mark['hole']} связан с чужой выноской.")
            x,y=mark["label_page_mm"]
            local=[]
            for w in ws:
                a,b,c,d=[float(w.attrib[k])*25.4/72 for k in ("xMin","yMin","xMax","yMax")]
                if abs((a+c)/2-x)<10 and abs((b+d)/2-y)<5.2 and a>=20 and c<=(layout["width"]-5 if layout else 205):
                    local.append((a,w.text))
            if " ".join(w for _,w in sorted(local))!=f"{mark['parameter']} {num(mark['value_um'])}":
                raise RuntimeError("PDF потерял Ra/Rz или значение шероховатости около соответствующей выноски.")
        sec["checked_arrow_tips_in_pdf"]=True
    if len(subprocess.check_output(["pdfimages","-list",str(pdf)],text=True,timeout=25).splitlines())!=2:
        raise RuntimeError("Ожидался полностью векторный PDF корпуса.")
    geometry["pdf_checks"]={"page_count":count,"cells_bound_to_faces":True,"badges_bound_to_centers":True,"vector":True}
    if layout:
        geometry["pdf_checks"].update(format_checked=True, layout_labels_checked=True,
                                      cell_words_have_visible_ink=True,
                                      rear_view_reference_checked=bool(layout.get("rear_arrow_tip")))


def attach_badges(doc, geometry):
    for sheet in geometry["faces"]:
        view = doc.getObject(sheet["view"])
        page = doc.getObject(sheet.get("page_obj",f"HousingPage{sheet['page']}"))
        height=geometry.get("one_sheet",{}).get("height",297)
        marks = []
        sheet["badge_positions_mm"] = []
        # TechDraw возвращает рёбра в координатах вида до масштабирования листа.
        circles = [e.Curve for e in view.getVisibleEdges() if isinstance(e.Curve,Part.Circle)]
        for row in geometry["holes"]:
            if row["id"] not in sheet["numbers"]:
                continue
            w,h=row["uv_extents"]
            u,v=row["u"]-w/2,row["v"]-h/2
            rad=row["stages"][0]["diameter"]/2
            matched = [c for c in circles if abs(c.Center.x-u*view.Scale) <= EPS and abs(c.Center.y+v*view.Scale) <= EPS and abs(c.Radius-rad*view.Scale)<=EPS]
            if not matched:
                raise RuntimeError(f"Вход канала {row['id']} не подтверждён на виде {sheet['side']}.")
            sx,sy=u*view.Scale,v*view.Scale
            if (rad * view.Scale < 2.45
                or len(str(row["id"]))>1 and rad*view.Scale<3.1):
                raise RuntimeError(f"Поз. {row['id']}: устье слишком мало для метки. Нужен выносной элемент.")
            sheet["badge_positions_mm"].append([row["id"],r(view.X.Value+sx),r(height-view.Y.Value-sy)])
            segments=badge_segments(row["id"],sx,-sy)
            d=" ".join(f"M{a:.6f} {b:.6f} L{c:.6f} {d:.6f}" for (a,b),(c,d) in segments)
            marks.append(f'<path d="{d}" fill="none" stroke="#262626" stroke-width=".23" stroke-linecap="round"/>')
        w,h=next(r0["uv_extents"] for r0 in geometry["holes"] if r0["id"] in sheet["numbers"])
        origin=(round(-w/2*view.Scale,6),round(-h/2*view.Scale,6))
        x,y=origin
        marks.append(f'<text x="{x-3:.6f}" y="{-y+4:.6f}" font-family="DejaVu Sans" font-size="2.85">0</text>')
        marks.append(f'<text x="{x+6:.6f}" y="{-y+5:.6f}" font-family="DejaVu Sans" font-size="2.85">U →</text>')
        vx=x-(6 if geometry.get("one_sheet") else 11)
        marks.append(f'<text x="{vx:.6f}" y="{-y-5:.6f}" font-family="DejaVu Sans" font-size="2.85">V ↑</text>')
        symbol=doc.addObject("TechDraw::DrawViewSymbol",f"HousingMarkers{view.Name}")
        viewport = ('width="192mm" height="164mm" viewBox="-96 -82 192 164"'
                    if geometry.get("one_sheet") else 'width="160mm" height="128mm" viewBox="-80 -64 160 128"')
        symbol.Symbol = (f'<svg xmlns="http://www.w3.org/2000/svg" {viewport}>'
                         +"".join(marks)+"</svg>")
        page.addView(symbol)
        symbol.ScaleType,symbol.Scale="Custom",1.069
        symbol.X,symbol.Y=view.X,view.Y
        symbol.setExpression("X",f"{view.Name}.X")
        symbol.setExpression("Y",f"{view.Name}.Y")
        sheet["projected_circles_checked"] = True


def add_section(doc, part, geometry, fields, overview, front):
    spec = geometry["section_candidate"]
    if spec is None:
        return None
    b=part.Shape.BoundBox
    layout=geometry.get("one_sheet")
    ix=1 if layout else len(geometry["faces"])+2
    page=overview if layout else doc.addObject("TechDraw::DrawPage",f"HousingSectionPage{ix}")
    if not layout:
        page.Label="Разрез каналов"
        template=doc.addObject("TechDraw::DrawSVGTemplate","HousingSectionTemplate")
        template.Template=str(Path(__file__).resolve().parents[1]/"assets/a4-table.svg")
        page.Template=template
    h=runpy.run_path(str(Path(__file__).with_name("annotations.py")))
    add=h["add_text"]
    section=doc.addObject("TechDraw::DrawViewSection","HousingSectionAA")
    section.BaseView=front
    section.Source=[part]
    page.addView(section)
    section.SectionDirection="Aligned"
    section.SectionOrigin=V((b.XMin+b.XMax)/2,(b.YMin+b.YMax)/2,spec["z_step"])
    section.Direction=section.SectionNormal=V(0,0,1)
    section.XDirection=V(1,0,0)
    section.SectionSymbol="А"
    section.Caption=" " if layout else "А–А"
    section.ScaleType="Custom"
    divisor=next((d for d in (1,2,2.5,5,10,20,25,50,100) if b.XLength/d<=123 and b.YLength/d<=94),None)
    if divisor is None and not layout:
        raise ValueError("Разрез корпуса не помещается на А4.")
    section.Scale=1 if layout else 1/divisor
    section.X,section.Y=layout["section_xy"] if layout else (112.5,186)
    pat=Path(__file__).resolve().parents[1]/"assets/section-hatch.pat"
    section.CutSurfaceDisplay="PatHatch"
    section.FileGeomPattern=str(pat)
    section.NameGeomPattern="SPURV45"
    for key,value in {"GeomHatchColor":(0,0,0),"HatchCutSurface":True,"CutSurfaceColor":(1.0,1.0,1.0),
                      "FaceColor":(1.0,1.0,1.0),"CutSurfaceTransparency":100,"HatchColor":(0,0,0),
                      "LineWidth":.4}.items():
        setattr(section.ViewObject,key,value)
    front.ViewObject.ShowSectionLine=True
    if layout:
        front.ViewObject.IncludeCutLine=False
    if layout:
        sx,sy=layout["section_xy"]
        top_y=sy+b.YLength/2+12
        if abs(sx-layout["width"]/2)<8:
            raise ValueError("Неоднозначная позиция заголовка разреза; нужен другой центр.")
        add(doc,page,"SectionHeading","А–А",sx,top_y,4.2)
        layout["labels"].append({"text":"А–А","box":[sx-14,layout["height"]-top_y-5,sx+14,layout["height"]-top_y+5]})
    else:
        add(doc,overview,"CrossSectionSheet",f"Разрез А–А: см. лист {ix}.",105,76,2.8)
        add(doc,page,"SectionHeading","РАЗРЕЗ КАНАЛОВ А–А",112,272,4.4)
        if fields["designation"]:
            add(doc,page,"SectionDesignation",fields["designation"],112,262,3.2)
        a,c=spec["channels"]
        add(doc,page,"SectionLegend",f"Через оси каналов {a} и {c}. Масштаб 1:{num(divisor)}.",112,111,3.0)
        add(doc,page,"SectionWarning","СПУРВ · ЧЕРНОВИК. НЕ ДЛЯ ПРОИЗВОДСТВА",83,13,2.8)
        add(doc,page,"SectionPageNumber",f"Лист {ix} / {ix}",179,13,3)
    geometry["section"]={**spec,"page":ix,"page_obj":page.Name,"view":section.Name,"surface_marks":[]}
    return page


def attach_section_requirements(doc, geometry, declared):
    rough = declared.get("housing_roughness",[])
    tt = declared.get("housing_notes",[])
    if not rough and not tt:
        return
    spec = geometry.get("section")
    if not spec:
        raise ValueError("Этот профиль наносит требования только на проверенном листе разреза.")
    section=doc.getObject(spec["view"])
    page=doc.getObject(spec.get("page_obj",f"HousingSectionPage{spec['page']}"))
    layout=geometry.get("one_sheet")
    height=layout["height"] if layout else 297
    add=runpy.run_path(str(Path(__file__).with_name("annotations.py")))["add_text"]
    size=runpy.run_path(str(Path(__file__).with_name("annotations.py")))["field_size"]
    edges=section.getVisibleEdges()
    rows={h["id"]:h for h in geometry["holes"]}
    W,H,_=geometry["gabarit_mm"]
    for i,rec in enumerate(rough,1):
        hid,parameter,val=rec["hole"],rec["parameter"],rec["value_um"]
        h=rows.get(hid)
        if hid not in spec["channels"] or h is None or h["side"] not in ("X+","Y−"):
            raise ValueError(f"Поз. {hid}: стенка не подтверждена в выбранном разрезе.")
        if len(h["stages"]) != 1:
            raise ValueError("Знак для многоступенчатого канала требует явной грани и другой проверки.")
        rad=h["stages"][0]["diameter"]/2
        scale=section.Scale
        if h["side"]=="X+":
            y=(h["u"]-H/2+rad)*scale
            x=(W/2-min(12,h["stages"][0]["end"]*.3))*scale
            elbow=(W/2*scale+4,y-min(2,rad*scale/2))
            shelf=(W/2*scale+6,elbow[1]-12)
        else:
            x=(h["u"]-W/2+rad)*scale
            y=(-H/2+min(12,h["stages"][0].get("end",h["stages"][0].get("geometric_extent",0))*.4))*scale
            # Не пересекаем выносную линию диаметра после выхода из корпуса.
            bend=3.0 if layout and str(hid) in layout.get("section_diameter_pm",{}) else -min(1.7,rad*scale/2)
            elbow=(x+bend,-H/2*scale-3)
            shelf=(elbow[0]+5,elbow[1]-10)
        tip=Part.Vertex(V(x,-y,0))
        if not any(isinstance(e.Curve,Part.Line) and e.distToShape(tip)[0] <= .025 for e in edges):
            raise RuntimeError(f"Наконечник поз. {hid} не попал на цилиндрическую стенку разреза.")
        if section.X.Value+shelf[0]+21 > (layout["width"]-10 if layout else 204.7) or section.Y.Value+shelf[1] < (110 if layout else 117):
            raise ValueError("Недостаточно места для знака шероховатости возле разреза; нужен другой масштаб или формат.")
        ex,ey=elbow; sx,sy=shelf
        # Наконечник привязан к линии проверенной цилиндрической стенки, не к её торцу.
        dx,dy=ex-x,ey-y
        length=(dx**2+dy**2)**.5
        hx,hy=x+2.35*dx/length,y+2.35*dy/length
        perpendicular=(-dy/length*.45,dx/length*.45)
        u0,v0=perpendicular
        svg=(f'<svg xmlns="http://www.w3.org/2000/svg" width="220mm" height="164mm" viewBox="-110 -82 220 164">'
             f'<path d="M{x} {-y} L{ex} {-ey} L{sx} {-sy} h21 M{sx+1.5} {-sy-2.6} l1.6 2.6 l4.1 -7.1" '
             f'fill="none" stroke="#181818" stroke-width=".27"/>'
             f'<path d="M{x} {-y} L{hx+u0} {-hy-v0} L{hx-u0} {-hy+v0} Z" fill="#181818"/>'
             '</svg>')
        mark=doc.addObject("TechDraw::DrawViewSymbol",f"HousingRoughness{i}")
        mark.Symbol=svg
        page.addView(mark)
        mark.ScaleType,mark.Scale="Custom",1.069
        mark.X,mark.Y=section.X,section.Y
        mark.setExpression("X",f"{section.Name}.X")
        mark.setExpression("Y",f"{section.Name}.Y")
        label=f"{parameter} {num(val)}"
        xtext,ytext=section.X.Value+sx+13.5,section.Y.Value+sy+5.2
        add(doc,page,f"HousingRoughnessText{i}",label,xtext,ytext,2.8)
        spec["surface_marks"].append({"hole":hid,"parameter":parameter,"value_um":val,
                                      "tip_view_mm":[r(x),r(y)],"tip_page_mm":[r(section.X.Value+x),r(height-section.Y.Value-y)],
                                      "shelf_page_mm":[r(section.X.Value+sx),r(height-section.Y.Value-sy)],
                                      "label_page_mm":[r(xtext),r(height-ytext)],"wall_checked":True})
    if tt:
        center = layout["width"]-100 if layout else 112
        tt_top = 119 if layout else 99
        if not layout:
            add(doc,page,"RequirementsHeading","ТЕХНИЧЕСКИЕ ТРЕБОВАНИЯ",center,tt_top,3.15)
        for i,line in enumerate(tt,1):
            t=f"{i}. {line}"
            y=tt_top-8*i
            add(doc,page,"RequirementLine",t,center,y,size(t,174,3.4 if layout else 3))
            if layout:
                layout["labels"].append({"text":t,"box":[center-93,height-y-3.8,center+93,height-y+3.8]})
        spec["technical_requirements"]=list(tt)
