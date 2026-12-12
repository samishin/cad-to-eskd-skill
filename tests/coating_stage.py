"""Реальный STEP и направленные подмены PDF для требований после покрытия."""

from hashlib import file_digest
from itertools import product
from pathlib import Path
import sys
import tempfile

import fitz

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from assembly_sheet import Sheet, U
from coating_stage import check_step_stage, interval

CASE = dict(designation="СПУРВ.ТЕСТ",revision="01",surface_id="A",
            diameter_stage="after",ra_stage="after",
            before_nominal_um=24980,after_nominal_um=25000)
NOTE = "*Размеры и шероховатость — после покрытия."
FIELDS = [
    ((38, 53, 65, 63), "⌀25 ±0,010*"),
    ((99, 56, 140, 66), "Ra 0,8*"),
    ((162, 51, 206, 61), "Ra 3,2"),
    ((45, 154, 195, 164), NOTE),
]
# Полки и выносные линии условного фрагмента фиксированы независимо от надписей.
EXPECTED_SEGMENTS = [
    ((54,70),(82,70)), ((54,120),(82,120)), ((54,70),(54,120)),
    ((54,63),(54,70)),
    ((110,70),(116,64)), ((116,64),(140,64)),
]


def make_pdf(path, mutation=""):
    s = Sheet(path, 297, 210)
    s.text(33, 35, "Учебная проба: состояние посадочного пояска", 4, center=False)
    s.poly([(82,70),(145,70),(145,65),(215,65),(215,125),(145,125),
            (145,120),(82,120)], .55)
    for start in range(71,227,16):
        s.line((start,95),(start+9,95),.2)
        s.line((start+11,95),(start+13,95),.2)
    s.line((50,70),(78 if mutation=="wrong-dim-target" else 82,70))
    s.line((50,120),(82,120))
    s.line((54,70),(54,120))
    s.line((54,63),(54,70))
    s.arrow(54,70,0,-1)
    s.arrow(54,120,0,1)
    s.text(52,61,"⌀25 ±0,010" if mutation=="missing-dim-star" else "⌀25 ±0,010*",2.9)
    tip=(169,65) if mutation=="wrong-ra-target" else (110,70)
    for a,b in ((tip,(116,64)),((116,64),(140,64)),((177,65),(183,59)),((183,59),(205,59))):
        s.line(a,b)
    s.text(126,62,"Ra 0,8" if mutation in ("missing-ra-star","moved-ra-star") else "Ra 0,8*",2.9)
    s.text(192,57,"Ra 3,2*" if mutation=="moved-ra-star" else "Ra 3,2",2.9)
    if mutation!="missing-note":
        s.text(46,162,NOTE,3.2,center=False)
    s.finish()


def audit_pdf(path):
    with fitz.open(path) as doc:
        page=doc[0]
        pix=page.get_pixmap(matrix=fitz.Matrix(3,3),colorspace=fitz.csGRAY,alpha=False)
        pixels=pix.samples_mv

        def visible(box):
            a,b,c,d=box
            return any(v<110 for row in range(round(3*b),round(3*d))
                       for v in pixels[row*pix.stride+round(3*a):row*pix.stride+round(3*c)])

        for box, expected in FIELDS:
            raw=page.get_text("rawdict",clip=fitz.Rect(*(v*U for v in box)))
            chars=[ch for block in raw["blocks"] if block["type"]==0
                   for line in block["lines"] for span in line["spans"] for ch in span["chars"]]
            if ("".join(ch["c"] for ch in chars)!=expected
                or not all(visible(ch["bbox"]) for ch in chars if not ch["c"].isspace())):
                raise ValueError("COATING_PDF: отсутствует или скрыто требование, знак или пояснение.")
        lines=[((a.x/U,a.y/U),(b.x/U,b.y/U)) for path in page.get_drawings()
               for kind,*p in path["items"] if kind=="l" for a,b in [p]]
        for a,b in EXPECTED_SEGMENTS:
            # Горизонтальные выносные начинаются левее пересечения размерной.
            start=(50,a[1]) if a[0]==54 and b[0]==82 else a
            if not any(all(abs(u-v)<.04 for s,t in ((start,l),(b,r)) for u,v in zip(s,t))
                       for l,r in lines):
                raise ValueError("COATING_TARGET: выносная не привязана к назначенному пояску.")
            for frac in (.2,.5,.8):
                x,y=(((1-frac)*l+frac*r)*U for l,r in zip(a,b))
                if not visible((x-.6,y-.6,x+.6,y+.6)):
                    raise ValueError("COATING_TARGET: выносная скрыта в PDF.")


def mask(pdf, out, *, star):
    with fitz.open(pdf) as doc:
        page=doc[0]
        before=page.get_text()
        if star:
            raw=page.get_text("rawdict",clip=fitz.Rect(*(v*U for v in FIELDS[1][0])))
            bounds=next(ch["bbox"] for b in raw["blocks"] for l in b["lines"]
                        for s in l["spans"] for ch in s["chars"] if ch["c"]=="*")
            box=fitz.Rect(bounds)
            # Маскируем только верхний знак, не полку выноски.
            box.y1=62*U
        else:
            box=fitz.Rect(*(v*U for v in FIELDS[-1][0]))
        page.draw_rect(box,color=None,fill=(1,1,1),overlay=True)
        assert page.get_text()==before
        doc.save(out)


def reject(call, code):
    try:
        call()
    except ValueError as exc:
        assert str(exc).startswith(code+":"), exc
    else:
        raise AssertionError("Не отклонено: "+code)


def run(folder, fc_lib):
    sys.path.insert(0,fc_lib)
    import FreeCAD as App
    import Part

    def step(stage, diameter):
        shape=Part.makeCylinder(diameter/2,31.5).fuse(
            Part.makeCylinder(15,35,App.Vector(0,0,31.5))).removeSplitter()
        out=folder/f"{stage}.step"
        shape.exportStep(str(out))
        restored=Part.read(str(out))
        assert restored.isValid() and len(restored.Solids)==1
        face=Part.Face(Part.makePolygon([App.Vector(x,y,15) for x,y in
                   [(-30,-30),(30,-30),(30,30),(-30,30),(-30,-30)]]))
        edges=restored.section(face).Edges
        assert len(edges)==1 and isinstance(edges[0].Curve,Part.Circle)
        with out.open("rb") as f:
            sha=file_digest(f,"sha256").hexdigest()
        model=dict(CASE,stage=stage,stage_ref="Условная КД той же версии",sha256=sha)
        return out,model,edges[0].Curve.Radius*2000

    for stage, diameter in (("after",25),("before",24.98)):
        path,model,actual=step(stage,diameter)
        check=lambda m,r=CASE: check_step_stage(path,m,r,measured_um=actual)
        assert check(model)["direct_nominal_comparison"] == (stage=="after")
        assert not check(model)["release_allowed"]
        if stage=="after":
            reject(lambda:check(dict(model,stage=None)), "COATING_STAGE")
            reject(lambda:check(dict(model,stage="before")), "COATING_NOMINAL")
            reject(lambda:check(dict(model,stage_ref=" ")), "COATING_STAGE")
            reject(lambda:check(dict(model,sha256="0"*64)), "COATING_BINDING")
            reject(lambda:check(dict(model,surface_id="B")), "COATING_BINDING")
            reject(lambda:check(model,dict(CASE,ra_stage="before")), "COATING_STAGE")
            reject(lambda:check_step_stage(path,model,CASE,measured_um=float("nan")),
                   "COATING_NOMINAL")

    layer=(8,12)
    cases=[("external",(24973,24981),(24989,25005),1),
           ("external",(24974,24986),(24990,25010),0),
           ("internal",(25014,25026),(24990,25010),0),
           ("internal",(25013,25026),(24989,25010),1)]
    for surface,before,result,bad in cases:
        points=list(product(range(before[0],before[1]+1),range(8,13),range(8,13)))
        observed=[d+a+b if surface=="external" else d-a-b for d,a,b in points]
        assert interval(before,layer,layer,surface=surface)==result==(min(observed),max(observed))
        assert sum(not 24990<=d<=25010 for d in observed)==bad
    assert interval((24980,24980),(10,10),(10,10),surface="external")== (25000,25000)

    good=folder/"reference.pdf"
    make_pdf(good)
    audit_pdf(good)
    for mutation in ("missing-dim-star","missing-ra-star","moved-ra-star","missing-note",
                     "wrong-dim-target","wrong-ra-target","hidden-note","hidden-ra-star"):
        p=folder/f"{mutation}.pdf"
        if mutation.startswith("hidden-"):
            mask(good,p,star=mutation=="hidden-ra-star")
        else:
            make_pdf(p,mutation)
        if "target" in mutation:
            with fitz.open(p) as a,fitz.open(good) as b:
                assert a[0].get_text()==b[0].get_text()
        reject(lambda:audit_pdf(p), "COATING_TARGET" if "target" in mutation else "COATING_PDF")
    print("PASS: 2 стадии STEP, 4 предельные цепи, 7 подмен контракта, 8 подмен PDF.")


if __name__=="__main__":
    if len(sys.argv)>2:
        out=Path(sys.argv[2])
        out.mkdir(parents=True,exist_ok=True)
        run(out,sys.argv[1])
    else:
        with tempfile.TemporaryDirectory() as tmp:
            run(Path(tmp),sys.argv[1])
