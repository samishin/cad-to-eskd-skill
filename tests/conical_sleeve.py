"""Приёмка одного А3 и намеренных подмен STEP/PDF."""
from pathlib import Path
import copy
import json
import sys
import tempfile

import fitz

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from conical_sleeve_geometry import build,read
from conical_sleeve_sheet import BOX,U,audit,design,draw


def reject(prefix,fn,*args):
    try:
        fn(*args)
    except ValueError as exc:
        assert str(exc).startswith(prefix+':'),exc
    else:
        raise AssertionError('Не отклонено: '+prefix)


def run(lib,folder):
    case=ROOT/'examples/conical-sleeve'
    step=case/'sleeve.step'
    r=json.loads((case/'requirements.json').read_text())
    g=read(step,lib)
    result=audit(case/'drawing.pdf',g,r)
    assert result['basic_dimensions_checked']==1 and result['section_edges']==16
    assert result['minimum_cone_wall_limit_mm']==9.8949 and not result['release_allowed']
    good=folder/'roundtrip.pdf'
    draw(good,g,r)
    assert good.read_bytes()==(case/'drawing.pdf').read_bytes()

    for mode,code in (('lost-limit','CONE_TEXT'),('wrong-box','CONE_FRAME'),('wrong-origin','CONE_DIM'),
                      ('no-control-line','CONE_FRAME'),('reverse-sign','CONE_SIGN'),('wrong-ra','CONE_RA')):
        name=folder/f'{mode}.pdf'
        draw(name,g,r,mode)
        if mode!='lost-limit':
            with fitz.open(good) as a,fitz.open(name) as b:
                assert a[0].get_text()==b[0].get_text()
        reject(code,audit,name,g,r)
    masked=folder/'masked.pdf'
    with fitz.open(good) as doc:
        page=doc[0]
        text=page.get_text()
        a,b,c,d=BOX
        page.draw_rect(fitz.Rect(*(v*U for v in (a+1,b-.5,c-1,b+.5))),color=None,fill=(1,1,1))
        assert page.get_text()==text
        doc.save(masked)
    reject('CONE_FRAME',audit,masked,g,r)

    import FreeCAD,Part
    shifted=folder/'shifted.step'
    build(Part,FreeCAD.Vector,6,8,48,29,8,12,20.05,18.05).exportStep(str(shifted))
    changed=read(shifted,lib)
    assert changed['slice18_diameter']==39.1
    reject('CONE_PAIR',design,changed,r)
    reject('CONE_CONTROL',design,changed,r|{'step_sha256':changed['step_sha256']})
    missing=copy.deepcopy(r)
    del missing['deviations']['bore']
    reject('CONE_LIMIT',design,g,missing)
    print('PASS: STEP и А3, 7 подмен PDF, изменённый STEP, утрата допуска.')


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:
        run(Path(sys.argv[1]),Path(d))
