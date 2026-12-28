"""Приёмка текста и геометрических зон в фактическом PDF вала."""
import re
import math
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET


def _hits(a, b, rect):
    """Пересечение отрезка с внутренней частью прямоугольника текста."""
    lo, hi = 0.0, 1.0
    for v,w,minimum,maximum in zip(a,b,rect[:2],rect[2:4]):
        d = w-v
        if abs(d) < 1e-10:
            if not minimum < v < maximum:
                return False
            continue
        a1,b1 = sorted(((minimum-v)/d,(maximum-v)/d))
        lo,hi = max(lo,a1),min(hi,b1)
        if lo >= hi:
            return False
    return True


def _check_strokes(pdf, words):
    binary = shutil.which("pdftocairo")
    if not binary:
        raise RuntimeError("Для контроля линий итогового PDF нужна утилита pdftocairo.")
    with TemporaryDirectory(prefix="spurv-pdf-") as tmp:
        target = Path(tmp) / "sheet.svg"
        try:
            subprocess.run([binary, "-svg", str(pdf), str(target)], check=True, timeout=25, capture_output=True)
        except subprocess.CalledProcessError as exc:
            raise RuntimeError("Не удалось извлечь векторные линии PDF.") from exc
        root = ET.parse(target).getroot()
    mm = 25.4 / 72
    strokes=[]
    for path in root.findall(".//{*}path"):
        stroke = path.attrib.get("stroke")
        if not stroke or stroke == "none":
            continue
        cur = first = None
        transform = path.attrib.get("transform")
        if transform and not re.fullmatch(r"matrix\(.*\)",transform):
            raise RuntimeError("В PDF непроверенное преобразование штрихов.")
        m = [float(v) for v in re.split(r"[, ]+", transform[7:-1])] if transform else [1,0,0,1,0,0]
        a,b,c,d,e,f = m
        if len(m) != 6:
            raise RuntimeError("Векторный PDF вернул некорректное преобразование.")
        parts = re.findall(r"[A-Za-z]|[-+]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][-+]?[0-9]+)?", path.attrib["d"])
        while parts:
            op = parts.pop(0)
            if op in ("M","L"):
                x,y = map(float,(parts.pop(0),parts.pop(0)))
                point = ((a*x+c*y+e)*mm, (b*x+d*y+f)*mm)
            elif op == "Z":
                point = first
            else:
                raise RuntimeError("В листе вала появилась векторная кривая, которую проверка не умеет оценить.")
            if op == "M":
                first = point
            elif cur is not None and point is not None:
                # The actual stroke width and dash length live in SVG local
                # coordinates, not in untransformed page points. For a
                # horizontal strand the physical normal is the CTM y axis.
                w=float(path.attrib.get("stroke-width","0"))*math.hypot(c,d)*mm
                strokes.append((cur,point,w,path.attrib.get("stroke-dasharray")))
                for x0,y0,x1,y1,w in words:
                    margin = .20
                    if _hits(cur,point,(x0+margin,y0+margin,x1-margin,y1-margin)):
                        raise RuntimeError(f"В PDF размерное число пересечено линией: {w}.")
            cur = point
    return strokes

def _axis_and_form1(pdf,profile,strokes,words):
    axis=profile.get("axis_strokes")
    if not axis:return {} # legacy report does not promise this check
    cx,cy=axis["center_mm"];expect=[(cx+a,cx+b) for a,b in axis["segments_local_mm"]]
    actual=[]
    for a,b,w,dash in strokes:
        if abs(a[1]-cy)<.08 and abs(b[1]-cy)<.08 and math.dist(a,b)>.1:
            if dash:raise RuntimeError("Осевая: обнаружен непроверенный штриховой паттерн.")
            actual.append(tuple(sorted((a[0],b[0]))))
    actual.sort();expect.sort()
    if len(actual)!=len(expect) or any(max(abs(a-c),abs(b-d))>.08 for (a,b),(c,d) in zip(actual,expect)):
        raise RuntimeError("Осевая: адрес или число фактических штрихов не совпало.")
    lengths=[b-a for a,b in actual]
    if any(not (5-.04<=l<=30+.04 or .45<=l<=.65) for l in lengths) or min(lengths[0],lengths[-1])<4.96:
        raise RuntimeError("Осевая: укороченный длинный штрих или неверный конец.")
    # Проверить графы 7/8 и единое поле 9 по конечным линиям, без
    # попытки удостоверять настоящий штамп без разработчика.
    def has(a,b):
        return any((math.dist(a,c)<.15 and math.dist(b,d)<.15 or math.dist(a,d)<.15 and math.dist(b,c)<.15) for c,d,_,_ in strokes)
    for a,b in (((175,272),(175,277)),((85,277),(205,277)),((155,272),(205,272)),((155,252),(155,292))):
        if not has(a,b):raise RuntimeError("Форма 1: не найдена граница проверяемой графы.")
    region=(156,278,204,291)
    if any(_hits(a,b,region) for a,b,_,_ in strokes):raise RuntimeError("Форма 1: графа 9 разделена или заполнена вектором.")
    if any(region[0]<(w[0]+w[2])/2<region[2] and region[1]<(w[1]+w[3])/2<region[3] for w in words):
        raise RuntimeError("Форма 1: графа 9 содержит неподтверждённое название организации.")
    # Final raster (Poppler, no OCR or optional Python imaging dependency):
    # catch a white overlay masking real vectors, and require graph 9 blank.
    with TemporaryDirectory(prefix="spurv-shaft-gray-") as tmp:
        target=Path(tmp)/"page"
        subprocess.run(["pdftoppm","-r","144","-gray","-singlefile",str(pdf),str(target)],check=True,timeout=25,capture_output=True)
        raw=target.with_suffix(".pgm").read_bytes()
    m=re.match(rb"P5\s+(\d+)\s+(\d+)\s+255\s",raw)
    if not m:raise RuntimeError("Неподдерживаемый растр проверки PDF.")
    W,H=map(int,m.groups());gray=raw[m.end():];px=144/25.4
    if len(gray)!=W*H:raise RuntimeError("Некорректный растр проверки PDF.")
    def visible(x,y):
        c,r=round(x*px),round(y*px)
        return any(gray[(r+dy)*W+c+dx]<160 for dy in (-1,0,1) for dx in (-1,0,1))
    for a,b in actual:
        if not all(visible(a+(b-a)*t,cy) for t in (.25,.5,.75)):
            raise RuntimeError("Осевая: векторный штрих скрыт в конечном растре.")
    x0,y0,x1,y1=map(lambda v:round(v*px),region)
    if any(v<200 for j in range(y0,y1) for v in gray[j*W+x0:j*W+x1]):
        raise RuntimeError("Форма 1: графа 9 визуально не пуста.")
    return {"explicit_axis_strokes":len(actual),"axis_physical_stroke_lengths_mm":[round(v,3) for v in lengths],"axis_raster_checked":True,"organization_field_9":"blank_unconfirmed","release_blocker":"organization_not_confirmed"}


def verify(pdf, profile):
    binary = shutil.which("pdftotext")
    info = shutil.which("pdfimages")
    if not binary or not info:
        raise RuntimeError("Для проверки листа вала установи Poppler: pdftotext и pdfimages.")
    raw = subprocess.check_output([binary, "-bbox-layout", str(pdf), "-"], timeout=25)
    xml = ET.fromstring(raw)
    pages = xml.findall(".//{*}page")
    if len(pages) != 1:
        raise RuntimeError("Ожидался один лист вала.")
    words = pages[0].findall(".//{*}word")
    major = []
    allwords = []
    for w in words:
        x0,y0,x1,y1 = (float(w.attrib[k]) * 25.4 / 72 for k in ("xMin","yMin","xMax","yMax"))
        allwords.append((x0,y0,x1,y1,w.text or ""))
        if y1 < 215:
            if x0 < 20.25 or y0 < 5.25 or x1 > 204.75:
                raise RuntimeError(f"За рамку вышла подпись чертежа: {w.text}")
            major.append((x0,y0,x1,y1,w.text or ""))
    for i, a in enumerate(major):
        for b in major[:i]:
            width = min(a[2],b[2])-max(a[0],b[0])
            height = min(a[3],b[3])-max(a[1],b[1])
            if width > .45 and height > .45:
                raise RuntimeError(f"Текст размеров наложился: {a[-1]} / {b[-1]}.")
    available = list(major)
    matched = []
    def take(token, x, y, dx, dy):
        points = []
        for i, w in enumerate(available):
            value = re.sub(r"\s+", "", w[-1]).replace(",", ".")
            cx,cy = (w[0]+w[2])/2,(w[1]+w[3])/2
            if (token == value and abs(cx-x) <= dx and abs(cy-y) <= dy
                and (not re.search(r"\d\.\d", token) or "," in w[-1])):
                points.append(((cx-x)**2 + (cy-y)**2, i))
        if not points:
            raise RuntimeError(f"PDF не сохранил размер или символ в его позиции: {token}.")
        selected=available.pop(min(points)[1]);matched.append(selected);return selected
    def n(v):
        return f"{v:.6f}".rstrip("0").rstrip(".")
    for d in profile["native_dimensions"]:
        name, v = d["name"], n(d["nominal"])
        x,y = d["label_mm"]
        if name.startswith("D"):
            nominal=take("⌀" + v, x, y, 2.2, 8)
            if " " in d["format"]:
                fit=take(d["format"].rsplit(" ",1)[1], x, y, 2.2, 10)
                # The diameter number + fit form one uninterrupted dimension
                # inscription. The intervening whitespace is not an allowed
                # path for an axis or extension line.
                matched.append((min(nominal[0],fit[0]),min(nominal[1],fit[1]),
                                max(nominal[2],fit[2]),max(nominal[3],fit[3]),nominal[-1]+" "+fit[-1]))
        elif name.startswith("Chamfer"):
            take(v, x, y, 12, 3.6)
            take("×", x, y, 12, 3.6)
            take("45°", x, y, 12, 3.6)
        else:
            take(v, x, y, 2.2, 3.6)
    strokes=_check_strokes(pdf, matched)
    extra=_axis_and_form1(pdf,profile,strokes,allwords)
    rasters = subprocess.check_output([info, "-list", str(pdf)], text=True, timeout=25).splitlines()
    if len(rasters) != 2:
        raise RuntimeError("PDF вместо вектора содержит растровые элементы.")
    return {"vector": True, "page_count": 1, "checked_dimension_count": len(profile["native_dimensions"]),
            "text_labels_checked_by_position": True, "text_overlap": False, "text_outside_frame": False, "dimension_text_crossed_by_stroke": False, **extra}
