"""Читаем конечный PDF и отбрасываем ошибки, сохраняющие весь текст."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import fitz
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"scripts"))
from pocket_sheet import audit,draw,generate,U
from profile_preflight import route

src=root/"examples/pocket"
g=json.loads((src/"geometry.json").read_text())
ev=json.loads((src/"acceptance.json").read_text())
pdf=src/"drawing.pdf"

def tokens(p):
    with fitz.open(p) as doc:return Counter(w[4] for w in doc[0].get_text("words"))

def reject(p,zones,key):
    try:audit(p,g,zones)
    except ValueError as exc:assert key in str(exc),exc
    else:raise AssertionError(key)

with tempfile.TemporaryDirectory() as work:
    r=Path(work)
    generated=generate(src/"pocket.step",src/"requirements.json",r/"out",sys.argv[1],"/usr/bin/python3")
    assert generated==ev and (r/"out/drawing.pdf").read_bytes()==pdf.read_bytes()
    zones=draw(r/"standard.pdf",g)
    assert audit(pdf,g,zones)==ev
    for keys in (("plan_radius","floor_radius"),("wall_ra","floor_ra")):
        wrong=r/(keys[0]+".pdf")
        draw(wrong,g,keys)
        assert tokens(wrong)==tokens(pdf)
        reject(wrong,zones,keys[0])
    zoom=r/"bad-detail-scale.pdf"
    draw(zoom,g,detail_factor=4)
    assert tokens(zoom)==tokens(pdf)
    reject(zoom,zones,"PDF_SCALE: Б")
    for opts,key in (({"section_shift":28},"след не проходит"), ({"reverse_section":True},"стрелка смотрит не в сторону")):
        wrong=r/(next(iter(opts))+".pdf")
        draw(wrong,g,**opts)
        assert tokens(wrong)==tokens(pdf)
        reject(wrong,zones,key)
    hidden=r/"hidden.pdf"
    with fitz.open(pdf) as doc:
        page=doc[0]
        clip=fitz.Rect(*(v*U for v in zones["depth"][1]))
        match=page.search_for("±0,1",clip=clip)
        assert len(match)==1
        page.draw_rect(match[0],color=None,fill=(1,1,1),overlay=True)
        doc.save(hidden)
    assert tokens(hidden)==tokens(pdf)
    reject(hidden,zones,"depth")
    req={**g["requirements"],"step_sha256":"0"*64}
    (r/"bad.json").write_text(json.dumps(req))
    try:generate(src/"pocket.step",r/"bad.json",r/"not_created",sys.argv[1],"/usr/bin/python3")
    except ValueError as exc:assert "привязк" in str(exc)
    else:raise AssertionError("Принята неверная ревизия.")
    assert not (r/"not_created").exists()
assert route("plate",["solid","rectangular_outline","blind_rounded_pocket","pocket_floor_fillet"])["auto_draft_candidate"]
assert route("plate",["solid","blind_rounded_pocket","angled_hole"])["route"]=="manual"
print("PASS: совпадение STEP и PDF; подмена радиусов, поверхностей, скрытый допуск и неверная ревизия выявлены.")
