"""Два файла одного профиля проверяются независимо, даже с новым хешем."""
from copy import deepcopy
from collections import Counter
import json
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile

import fitz
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"scripts"))
from verify_corpus import checked
from slot_sheet import draw,generate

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
