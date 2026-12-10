"""Приёмка текста и геометрических зон в фактическом PDF вала."""
import re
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
                for x0,y0,x1,y1,w in words:
                    margin = .20
                    if _hits(cur,point,(x0+margin,y0+margin,x1-margin,y1-margin)):
                        raise RuntimeError(f"В PDF размерное число пересечено линией: {w}.")
            cur = point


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
    for w in words:
        x0,y0,x1,y1 = (float(w.attrib[k]) * 25.4 / 72 for k in ("xMin","yMin","xMax","yMax"))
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
        matched.append(available.pop(min(points)[1]))
    def n(v):
        return f"{v:.6f}".rstrip("0").rstrip(".")
    for d in profile["native_dimensions"]:
        name, v = d["name"], n(d["nominal"])
        x,y = d["label_mm"]
        if name.startswith("D"):
            take("⌀" + v, x, y, 2.2, 8)
            if " " in d["format"]:
                take(d["format"].rsplit(" ",1)[1], x, y, 2.2, 10)
        elif name.startswith("Chamfer"):
            take(v, x, y, 12, 3.6)
            take("×", x, y, 12, 3.6)
            take("45°", x, y, 12, 3.6)
        else:
            take(v, x, y, 2.2, 3.6)
    _check_strokes(pdf, matched)
    rasters = subprocess.check_output([info, "-list", str(pdf)], text=True, timeout=25).splitlines()
    if len(rasters) != 2:
        raise RuntimeError("PDF вместо вектора содержит растровые элементы.")
    return {"vector": True, "page_count": 1, "checked_dimension_count": len(profile["native_dimensions"]),
            "text_labels_checked_by_position": True, "text_overlap": False, "text_outside_frame": False, "dimension_text_crossed_by_stroke": False}
