"""Авторские проверки публичного эталона. Внешние файлы не входят в пакет."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import tempfile

import fitz
import openpyxl

SCALE=72/25.4
RED=(1.,0.,0.)
BLUE=(0.,0.,1.)
BLACK=(0.,0.,0.)

def extract(cap,geom):
    with fitz.open(cap) as doc:
        if len(doc)!=1: raise ValueError("Нужен один лист.")
        p=doc[0]
        if max(abs(p.rect.width/SCALE-210),abs(p.rect.height/SCALE-297)) > .2:
            raise ValueError("Лист не A4.")
        lines={color:[] for color in (RED,BLUE,BLACK)}
        for path in p.get_drawings():
            if path["color"] in lines:
                lines[path["color"]].extend((a,b) for kind,*pair in path["items"] if kind=="l" for a,b in [pair])
        x={round(a.x,3) for a,b in lines[RED] if a.x==b.x and 90<a.distance_to(b)<110 and 120<min(a.y,b.y)<260}
        y={round(a.y,3) for a,b in lines[RED] if a.y==b.y and 90<a.distance_to(b)<110 and 208<min(a.x,b.x)<340}
        if len(x)!=1 or len(y)!=1: raise ValueError("Не найден центр проекции.")
        cx,cy=next(iter(x)),next(iter(y))
        centers=[fitz.Point(cx+x*SCALE,cy-y*SCALE) for x,y in geom["cap"]["axes_xy_mm"]]
        ink={(round(q.x,4),round(q.y,4)) for seg in lines[BLACK] for q in seg}
        for c in centers:
            sectors=set()
            for u,v in ink:
                dx,dy=u-c.x,v-c.y
                if abs(math.hypot(dx,dy)/SCALE-1.7)<.045:
                    sectors.add(int((math.atan2(dy,dx)+math.pi)*8/(2*math.pi))%8)
            if len(sectors)!=8:
                raise ValueError("Отсутствует полный векторный контур отверстия на оси STEP.")
        box=fitz.Rect(445,116,513,128.8)
        words=[w[4] for w in sorted(p.get_text("words",clip=box))]
        if words!=["9","x","3.4","THRU"]:
            raise ValueError("Нет надписи 9 × 3.4 THRU на полке.")
        shelves=[(a,b) for a,b in lines[BLUE] if a.y==b.y and 125<a.y<129 and 438<a.x<444 and 505<b.x<510]
        if len(shelves)!=1: raise ValueError("Нет полки надписи сверления.")
        elbow=shelves[0][0]
        tips=[a for a,b in lines[BLUE] if b.distance_to(elbow)<.05 and b.distance_to(a)>20]
        if len(tips)!=1 or not any(abs(tips[0].distance_to(c)/SCALE-1.7)<.09 for c in centers):
            raise ValueError("Выноска Ø3,4 не выходит на подтверждённое устье.")
        if not {"73","±0.1"} <= set(p.get_text(clip=fitz.Rect(450,154,488,172)).split()):
            raise ValueError("Не подтверждена надпись диаметра окружности 73 ±0,1.")
        return {"format":"A4","word_callout":"9 x 3.4 THRU","checked_visible_bore_circles":len(centers),
                "leader_joins_bore_circle":True,"pitch_pdf_text":"73 ±0.1",
                "drawing_standard":"GB/T (графическая сверка поднабора, не ЕСКД)",
                "formal_release_revision_verified":False}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs",type=Path);parser.add_argument("geometry",type=Path)
    p=parser.parse_args()
    base=p.inputs
    geom=json.loads(p.geometry.read_text())
    original=base/"cap.pdf"
    cap=extract(original,geom)
    with tempfile.TemporaryDirectory() as work:
        changed=Path(work)/"changed.pdf"
        with fitz.open(original) as doc:
            page=doc[0]
            box=page.search_for("THRU",clip=fitz.Rect(445,116,513,129))[0]
            page.add_redact_annot(box,fill=(1,1,1))
            page.apply_redactions(graphics=0,text=0)
            doc.save(changed)
        try:extract(changed,geom)
        except ValueError as exc:
            assert "полке" in str(exc), exc
        else:raise AssertionError("Потеря THRU не замечена.")
    with fitz.open(base/"leg.pdf") as doc:
        text=" ".join(" ".join(page.get_text().split()) for page in doc)
    assert "2 original + 2 mirrored parts" in text
    sheet=openpyxl.load_workbook(base/"orders.xlsx",read_only=True).active
    r=list(sheet.iter_rows(min_row=18,max_row=20,values_only=True))
    assert [(a,b,c) for a,b,c,_ in r]==[
        ("D2W-02-07 Bearing End Cap",4,"6061-T6"),
        ("D2W-02-05 Lower Leg",2,"7075-T6"),
        ("Mirrored D2W-02-05 Lower Leg",2,"7075-T6")]
    result={"cap_pdf":cap,"geometry":geom,"spreadsheet":[list(q) for q in r],
            "omitted_thru_caught":True,"mirrored_quantity_separate":True,
            "source_sha256":{f:sha256((base/f).read_bytes()).hexdigest() for f in
                ("cap.step","cap.pdf","leg.step","leg-mirror.step","leg.pdf","orders.xlsx")}}
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
