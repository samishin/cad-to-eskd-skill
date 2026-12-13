"""Приёмка А2 двухвенцового вала, характеристик W и архива STEP."""

from collections import Counter
from decimal import Decimal
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

import fitz

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from two_gear_shaft_geometry import read
from two_gear_shaft_sheet import audit,draw,unpack,U,TABLE_X


def reject(prefix,fn,*args):
    try:
        fn(*args)
    except ValueError as exc:
        assert str(exc).startswith(prefix),exc
    else:
        raise AssertionError(prefix)


def run(lib, report=None):
    case=ROOT/"examples/two-gear-shaft"
    r=json.loads((case/"requirements.json").read_text())
    certified=case/"drawing.pdf"
    with tempfile.TemporaryDirectory() as directory:
        folder=Path(directory)
        step=unpack(case/"shaft.step.gz",folder/"shaft.step",r)
        g=read(step,lib) if report is None else report
        out=audit(certified,g,r)
        assert out["slope_lines"]==6 and out["axis_dimensions"]==7 and not out["release_allowed"]
        p=folder/"candidate.pdf"
        draw(p,g,r)
        assert p.read_bytes()==certified.read_bytes()

        for mode,code in (("solid_pitch","GEAR_PDF_PITCH"),("two_marks","GEAR_PDF_SLOPE"),
                          ("wrong_slope","GEAR_PDF_SLOPE"),("hatch_to_tip","GEAR_PDF_HATCH"),
                          ("swap_columns","GEAR_PDF_TABLE"),("wrong_leader","GEAR_PDF_LEADER"),
                          ("wm","GEAR_PDF_TABLE")):
            q=folder/(mode+".pdf")
            draw(q,g,r,mode)
            if mode!="wm":
                with fitz.open(certified) as ok,fitz.open(q) as bad:
                    assert Counter(ok[0].get_text().split())==Counter(bad[0].get_text().split())
            reject(code,audit,q,g,r)
        with fitz.open(certified) as doc:
            p0=doc[0]
            text=p0.get_text()
            l,u=TABLE_X[1:3]
            y=36+4*13
            p0.draw_rect(fitz.Rect(*(v*U for v in (l+2,y+2,u-2,y+11))),color=None,fill=(1,1,1))
            assert p0.get_text()==text
            q=folder/"white.pdf"
            doc.save(q)
        reject("GEAR_PDF_TABLE",audit,q,g,r)

        # Пересчитан хеш внешней упаковки, но STEP внутри изменён.
        q=folder/"tampered.step.gz"
        q.write_bytes(gzip.compress(step.read_bytes()+b"\n",mtime=0))
        target=folder/"wrong.step"
        reject("GEAR_ARCHIVE",unpack,q,target,r | {"step_sha256":sha256(q.read_bytes()).hexdigest()})
        assert not target.exists()

    D=Decimal
    w0=D(str(g["rims"]["А"]["span"]["nominal_w"]))
    indi=(w0-D(".200"),w0-D(".100"))
    mean=(w0-D(".181"),w0-D(".111"))
    sample=[D("21.565")]*30
    assert all(indi[0]<=v<=indi[1] for v in sample) and sum(sample)/30>mean[1]
    sample=[D("21.520")]*29+[D("21.570")]
    assert mean[0]<=sum(sample)/30<=mean[1] and any(v>indi[1] for v in sample)
    print("А2: подтверждены 7 осевых размеров, 6 штрихов и W; 8 подмен PDF и подмена STEP отклонены.")


if __name__=="__main__":
    run(Path(sys.argv[1]))
