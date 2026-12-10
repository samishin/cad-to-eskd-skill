"""Два файла одного профиля проверяются независимо, даже с новым хешем."""
from copy import deepcopy
from collections import Counter
import json
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile
from unittest.mock import patch

import fitz
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"scripts"))
from verify_corpus import checked
from slot_sheet import Sheet, draw, generate, U, X, Y, SY

m=json.loads((root/"examples/corpus-v1.json").read_text())
m["sheets"]=[r for r in m["sheets"] if r["id"] in {"СПУРВ.0016","СПУРВ.0017"}]
lib=Path(sys.argv[1])
def check(reg,base):
    return checked(reg,base,lib,"/usr/bin/python3")
assert check(m,root)["verified_training_sheets"]==2
with tempfile.TemporaryDirectory() as work:
    base=Path(work)
    (base/"scripts").symlink_to(root/"scripts",target_is_directory=True)
    for row in m["sheets"]:
        for key in ("step","pdf","requirements"):
            f=base/row[key];f.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(root/row[key],f)
    def hash(p):return sha256(p.read_bytes()).hexdigest()
    a,b=m["sheets"]
    altered=base/b["pdf"]
    # Сохранённый PDF неправильный, но его новый хеш согласуется с манифестом.
    g=json.loads((root/"examples/slots/locators/geometry.json").read_text())
    def words(p):
        with fitz.open(p) as doc:return Counter(r[4] for r in doc[0].get_text("words"))
    correct=words(altered)
    # Первые два окончания меняются местами без изменения геометрии и набора слов.
    draw(altered,g,swap=True)
    assert words(altered)==correct
    b["pdf_sha256"]=hash(altered)
    report=check(m,base)
    assert report["verified_training_sheets"]==1
    assert [(r["id"],r["status"]) for r in report["sheets"]]==[("СПУРВ.0016","passed"),("СПУРВ.0017","blocked")]
    assert "cell_1_4" in report["sheets"][-1]["reason"]

    # Отводим стрелку от стенки, не меняя ни текст, ни остальной контур.
    original_arrow=Sheet.arrow
    feature=next(f for f in g["features"] if f["kind"]=="slot")
    wall=X+feature["x"]-feature["length"]/2
    z=SY+min(5,feature["depth"]/2)
    def shifted_arrow(sheet,x,y,dx,dy):
        if (x,y)==(wall,z):x+=2
        original_arrow(sheet,x,y,dx,dy)

    # Сдвиг выносной линии габарита при том же числовом размере и стрелках.
    original_line=Sheet.line
    def shifted_line(sheet,a,b,*args,**kwargs):
        if (a,b)==((X,Y),(X,37)):a,b=(X+2,Y),(X+2,37)
        original_line(sheet,a,b,*args,**kwargs)

    for method,mutation,expected_feature,expected_missing in (
        ("arrow",shifted_arrow,"Ra_"+feature["id"],"стрелка выноски"),
        ("line",shifted_line,"length_x","выносная линия"),
    ):
        with patch.object(Sheet,method,mutation):
            draw(altered,g)
        assert words(altered)==correct
        b["pdf_sha256"]=hash(altered)
        report=check(m,base)
        assert report["verified_training_sheets"]==1
        failure=report["sheets"][-1]
        assert failure["status"]=="blocked" and failure["id"]=="СПУРВ.0017"
        issue,=failure["findings"]
        assert (issue["rule"],issue["feature"],issue["missing"])==(
            "PDF_FEATURE_BINDING",expected_feature,expected_missing)
        assert len(issue["zone_mm"])==4

    # Эллипс того же габарита вместо первого паза, прочие команды PDF не меняются.
    from reportlab.pdfgen.canvas import Canvas
    original_round_rect=Canvas.roundRect
    x0=X+feature["x"]-feature["length"]/2
    def elliptical_slot(canvas,x,y,w,h,r,*args,**kwargs):
        if abs(x/U-x0)<1e-6:
            return canvas.ellipse(x,y,x+w,y+h,*args,**kwargs)
        return original_round_rect(canvas,x,y,w,h,r,*args,**kwargs)
    with patch.object(Canvas,"roundRect",elliptical_slot):
        draw(altered,g)
    assert words(altered)==correct
    b["pdf_sha256"]=hash(altered)
    report=check(m,base)
    assert report["verified_training_sheets"]==1, "Эллипс того же габарита принят."
    issue,=report["sheets"][-1]["findings"]
    assert issue["rule"]=="PDF_FEATURE_CONTOUR" and issue["feature"]==feature["id"]
    assert issue["deviation_mm"]>1

    # Иной байтовый STEP с допустимым комментарием после HEADER — та же номинальная геометрия.
    dup=base/"examples/duplicate"
    dup.mkdir()
    original=root/a["step"]
    step=dup/"plate.step"
    step.write_bytes(original.read_bytes().replace(b"HEADER;",b"HEADER;\n/* Export note */",1))
    assert hash(step)!=hash(original)
    req=json.loads((root/a["requirements"]).read_text())
    req.update(designation="СПУРВ.9999",step_sha256=hash(step))
    packet=dup/"requirements.json";packet.write_text(json.dumps(req,ensure_ascii=False))
    out=dup/"check";generate(step,packet,out,lib)
    pdf=out/"drawing.pdf"
    dupe={"id":"СПУРВ.9999","profile":"slotted_plate","status":"training",
          **dict(zip(("step","pdf","requirements"),(str(p.relative_to(base)) for p in (step,pdf,packet)))),
          **dict(zip(("cad_sha256","pdf_sha256","requirements_sha256"),map(hash,(step,pdf,packet))))}
    report=check({"schema":1,"target":500,"sheets":[a,dupe]},base)
    assert report["verified_training_sheets"]==1
    assert "Номинальная геометрия уже зарегистрирована" in report["sheets"][1]["reason"]
print("PASS: второй лист без жёстко заданного пути принят; после подмены блокируется только испорченная строка.")
print("PASS: повторный экспорт того же номинала под другим обозначением исключён.")
print("PASS: сдвиг выносной линии и стрелки Ra обнаружен без изменений текста PDF.")
print("PASS: эллиптическая подмена продольного паза отклонена по контуру.")
