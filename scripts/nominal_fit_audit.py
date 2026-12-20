"""Сверка линейной записи H7 в заданной зоне PDF для проверенного учебного профиля."""
from decimal import Decimal
import re

from academic_audit import PT_PER_MM, local_words, pdf_words, to_words

_EDITION = "ГОСТ 2.307-2011"
_SCALARS = r"[0-9]+(?:[.,][0-9]+)?"
_LABEL = re.compile(
    rf"[Ø⌀]\s*(?P<nominal>{_SCALARS})\s*(?P<fit>[A-Za-z][0-9]+)"
    rf"(?:\s*\(\s*(?:(?P<lower>[+−-]{_SCALARS})\s*/\s*)?"
    rf"(?P<upper>[+−-]{_SCALARS})\s*\))?"
)
# ГОСТ 25347-2013, табл. 6; отсутствие именно этих номиналов в рядах ГОСТ 6636-69 проверено.
_NOMINALS = {Decimal("4.7625"), Decimal("4.7600")}
_LOWER, _UPPER = Decimal("0"), Decimal("0.012")
# Только проверенная строка H7: свыше 3 до 6 мм включительно.
_ROW_START, _ROW_END = Decimal("3"), Decimal("6")


def _number(text):
    return Decimal(text.replace(",", ".").replace("−", "-"))


def _visibility(pdf, box, label, preview):
    """Ограниченная проверка видимости однострочного векторного текста."""
    import fitz

    clip = fitz.Rect(*(v * PT_PER_MM for v in box))
    with fitz.open(pdf) as doc:
        page = doc[0]
        if page.rotation or not page.rect.contains(clip):
            return "FIT_VISUAL_ZONE_UNSUPPORTED"
        matrix = fitz.Matrix(240 / 72, 240 / 72)
        display = page.get_displaylist()
        if preview is not None:
            with preview.open("xb") as file:
                file.write(display.get_pixmap(matrix=matrix, colorspace=fitz.csGRAY,
                                               clip=clip).tobytes("png"))
        letters = []
        for span in page.get_texttrace():
            for value, _, origin, bounds in span["chars"]:
                char, rect = chr(value), fitz.Rect(bounds)
                if char.isspace() or not clip.intersects(rect):
                    continue
                if (not clip.contains(rect) or span["dir"] != (1.0, 0.0)
                        or span["type"] not in (0, 1) or span["opacity"] <= 0):
                    return "FIT_VISUAL_GLYPHS_UNCONFIRMED"
                letters.append((origin[0], origin[1], char, rect, span["seqno"]))
        letters.sort(key=lambda g: g[0])
        if "".join(c for _, _, c, _, _ in letters) != "".join(label.split()):
            return "FIT_VISUAL_GLYPHS_UNCONFIRMED"
        if max(g[1] for g in letters) - min(g[1] for g in letters) > 0.5:
            return "FIT_VISUAL_GLYPHS_UNCONFIRMED"
        late_paint = [(k, fitz.Rect(bounds)) for k, (kind, bounds) in enumerate(page.get_bboxlog())
                      if kind in {"fill-path", "fill-image", "fill-shade"} and clip.intersects(bounds)]
        if any(seq < k and rect.intersects(paint)
               for _, _, _, rect, seq in letters for k, paint in late_paint):
            return "FIT_VISUAL_LATE_PAINT"
        for _, _, _, rect, _ in letters:
            pix = display.get_pixmap(matrix=matrix, colorspace=fitz.csGRAY, clip=rect)
            if not any(v < 128 for v in pix.samples):
                return "FIT_VISUAL_INK_MISSING"
    return None


def audit(pdf, box, *, nominal_mm, fit, edition, preview=None):
    """box в мм от верхнего левого угла; только один текстовый вызов в выбранной зоне."""
    if nominal_mm is None or fit is None:
        return {"result": "unconfirmed", "reason": "FIT_NOT_APPROVED"}
    if edition != _EDITION or fit != "H7" or not isinstance(nominal_mm, str):
        return {"result": "unconfirmed", "reason": "FIT_PROFILE_UNSUPPORTED"}
    if not re.fullmatch(_SCALARS, nominal_mm):
        return {"result": "unconfirmed", "reason": "FIT_PROFILE_UNSUPPORTED"}
    approved = _number(nominal_mm)
    if approved not in _NOMINALS:
        return {"result": "unconfirmed", "reason": "FIT_PROFILE_UNSUPPORTED"}
    pages = pdf_words(pdf)
    if len(pages) != 1:
        return {"result": "fail", "reason": "FIT_PDF_PAGE_COUNT"}
    label = local_words(to_words(pages[0]), box)
    m = _LABEL.fullmatch(label.strip())
    if not m:
        return {"result": "unconfirmed", "reason": "FIT_PDF_CALLOUT_UNREADABLE"}
    if m["fit"] != fit:
        return {"result": "fail", "reason": "FIT_FIELD_DIFFERS"}
    actual = _number(m["nominal"])
    expected = [approved + _LOWER, approved + _UPPER]
    result = {"approved_limits_mm": [format(x, "f") for x in expected]}
    if not _ROW_START < actual <= _ROW_END:
        return {"result": "fail", "reason": "FIT_LIMITS_SHIFTED", **result,
                "field_limits_mm": None, "printed_nominal_mm": format(actual, "f"),
                "field_limits_reason": "FIT_PRINTED_NOMINAL_OUTSIDE_VERIFIED_INTERVAL"}
    printed = [actual + _LOWER, actual + _UPPER]
    result["field_limits_mm"] = [format(x, "f") for x in printed]
    if printed != expected:
        return {"result": "fail", "reason": "FIT_LIMITS_SHIFTED", **result}
    if m["upper"] is None:
        return {"result": "fail", "reason": "FIT_NUMERIC_REQUIRED_6_4_A", **result}
    lower = _number(m["lower"]) if m["lower"] is not None else Decimal(0)
    if (lower, _number(m["upper"])) != (_LOWER, _UPPER):
        return {"result": "fail", "reason": "FIT_NUMERIC_CONTRADICTS_FIELD", **result}
    reason = _visibility(pdf, box, label, preview)
    if reason:
        return {"result": "unconfirmed", "reason": reason, **result}
    return {"result": "pass", **result}


if __name__ == "__main__":
    import argparse
    import json
    from math import isfinite
    from pathlib import Path

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("pdf", type=Path)
    cli.add_argument("--box", metavar=("X0", "Y0", "X1", "Y1"), nargs=4, type=float, required=True)
    cli.add_argument("--nominal", help="Утверждённый номинал в мм")
    cli.add_argument("--fit", help="Утверждённое поле допуска")
    cli.add_argument("--edition", required=True, help="Согласованная редакция стандарта")
    cli.add_argument("--preview", type=Path, help="Сохранить PNG зоны в новый файл")
    args = cli.parse_args()
    if args.preview and (args.preview.suffix.lower() != ".png" or args.preview.exists()):
        cli.error("Для вырезки нужен новый файл с расширением .png.")
    x0, y0, x1, y1 = args.box
    if not all(map(isfinite, args.box)) or not (0 <= x0 < x1 and 0 <= y0 < y1):
        cli.error("Зона должна быть конечным прямоугольником внутри координат листа.")
    result = audit(args.pdf, args.box, nominal_mm=args.nominal, fit=args.fit, edition=args.edition, preview=args.preview)
    print(json.dumps(result, ensure_ascii=False))
    raise SystemExit({"pass": 0, "fail": 3, "unconfirmed": 4}[result["result"]])
