"""Приёмка заданных текстовых зон на векторном листе."""
import argparse
import json
from pathlib import Path

import fitz

from shaft_pdf import _hits


PT=72/25.4
CORE_MARGIN=.20*PT
EDGE_MARGIN=.15*PT


def expanded(r, amount):
    return fitz.Rect(r.x0-amount,r.y0-amount,r.x1+amount,r.y1+amount)


def segments(page):
    # Отрезки верхнего уровня. Отсечённую штриховку и кривые нельзя считать
    # видимыми прямыми: границы их фигур могут заходить далеко за рисунок.
    for d in page.get_drawings(extended=True):
        if d["type"] not in ("s","fs") or d["level"]!=0 or not d.get("stroke_opacity"):
            continue
        width=d.get("width") or 0
        for item in d["items"]:
            if item[0]=="l":
                yield item[1],item[2],width
            elif item[0]=="re":
                r=item[1]
                for a,b in zip((r.tl,r.tr,r.br,r.bl),(r.tr,r.br,r.bl,r.tl)):
                    yield a,b,width


def in_mm(rect):
    return [round(x/PT,3) for x in rect]


def inspect(page, targets):
    """Результат только по выбранным читаемым подписям, координаты в мм."""
    if page.rotation or not targets:
        raise ValueError("PDF_LAYOUT_UNSUPPORTED_PAGE_OR_EMPTY_TARGETS")
    strokes=list(segments(page))
    # Разделение на слова используется только для подсказки, не как
    # доказательство пересечения реальных контуров непрозрачных глифов.
    words=[(fitz.Rect(w[:4]),w[4]) for w in page.get_text("words")]
    results=[]
    for label,rect_mm in targets.items():
        area=fitz.Rect([v*PT for v in rect_mm])
        if not label or not area.is_valid or area.is_empty or not page.rect.contains(area):
            raise ValueError("PDF_LAYOUT_BAD_ZONE")
        hits=page.search_for(label,clip=area)
        result={"label":label,"zone_mm":in_mm(area)}
        if len(hits)!=1:
            results.append(dict(result,state="missing_or_ambiguous",matches=len(hits)))
            continue
        box=hits[0]
        core=expanded(box,-CORE_MARGIN)
        if core.is_empty:
            results.append(dict(result,state="text_box_too_small",bbox_mm=in_mm(box)))
            continue
        crossing=[]; nearby=[]
        for a,b,w in strokes:
            if _hits(tuple(a),tuple(b),tuple(core)):
                crossing.append((a,b))
            elif _hits(tuple(a),tuple(b),tuple(expanded(box,EDGE_MARGIN+w/2))):
                nearby.append((a,b))
        # Слова целевой строки уже внутри её рамки. Не считать их дублями.
        overlaps=[]
        for other,word in words:
            common=other & box
            if (not box.contains(other) and common.width>CORE_MARGIN
                    and common.height>CORE_MARGIN):
                overlaps.append(word)
        state=("line_crosses_text" if crossing else "text_boxes_overlap" if overlaps else
               "near_text_edge" if nearby else "clear_for_checked_strokes")
        first=(crossing or nearby)
        if first:
            result["stroke_mm"]=[in_mm(x) for x in first[0]]
        results.append(dict(result,state=state,bbox_mm=in_mm(box),other_text=overlaps[:5]))
    return {"scope":"unclipped_straight_strokes_and_extracted_text",
            "results":results,"manufacturing_release_allowed":False}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf",type=Path)
    parser.add_argument("targets",type=Path)
    parser.add_argument("--page",type=int,default=1)
    parser.add_argument("--crops",type=Path)
    args=parser.parse_args()
    targets=json.loads(args.targets.read_text(encoding="utf-8"))
    with fitz.open(args.pdf) as doc:
        if not 1<=args.page<=len(doc) or doc.is_repaired or doc.needs_pass:
            parser.error("PDF не подтверждён для чтения.")
        page=doc[args.page-1]
        result=inspect(page,targets)
        if args.crops:
            args.crops.mkdir(parents=True,exist_ok=True)
            for i,r in enumerate(result["results"], start=1):
                if r["state"]!="clear_for_checked_strokes":
                    clip=fitz.Rect([v*PT for v in r.get("bbox_mm",r["zone_mm"])])
                    pix=page.get_pixmap(dpi=240,clip=expanded(clip,4*PT)&page.rect)
                    pix.save(args.crops/f"zone-{i:02d}.png")
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return any(r["state"]!="clear_for_checked_strokes" for r in result["results"])


if __name__=="__main__":
    raise SystemExit(main())
