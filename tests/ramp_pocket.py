"""Reopen real STEP variants and verify exact PDF addresses, including equal-volume reversal."""
import json,sys,tempfile,subprocess
from hashlib import sha256
from pathlib import Path
import fitz
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
from ramp_pocket_sheet import draw,audit
src=root/'examples/ramp-pocket';r=json.loads((src/'requirements.json').read_text())
lib=sys.argv[1]
def read(step,req):
    return subprocess.run(['/usr/bin/python3',str(root/'scripts/ramp_pocket_geometry.py'),str(step),str(req),'--freecad-lib',lib],capture_output=True,text=True)
g=json.loads(read(src/'plate.step',src/'requirements.json').stdout)
with tempfile.TemporaryDirectory() as work:
    work=Path(work);pdf=work/'page.pdf'
    draw(pdf,g,r);assert pdf.read_bytes()==(src/'drawing.pdf').read_bytes()
    audit(pdf,g,r)
    with fitz.open(pdf) as doc:baseline=doc[0].get_text()
    for mode,code in [('reverse','RAMP_SECTION_CONTOUR'),('transverse','RAMP_SECTION_CONTOUR'),
                      ('radius','RAMP_PDF_RADIUS'),('cut_reverse','RAMP_CUT_DIRECTION'),('ra_swap','RAMP_RA_ADDRESS'),
                      ('swap_text','RAMP_DIMENSION_VALUE'),('no_hatch','RAMP_HATCH')]:
        draw(pdf,g,r,mode)
        if mode not in ('swap_text','cut_reverse'):
            with fitz.open(pdf) as doc:assert doc[0].get_text()==baseline
        try:audit(pdf,g,r)
        except ValueError as exc:assert str(exc).startswith(code),(mode,exc)
        else:raise AssertionError(mode)
    gen="""import sys,json
sys.path[:0]=[sys.argv[1],sys.argv[2]]
import FreeCAD as A,Part as P
from ramp_pocket_geometry import fixture
s=fixture(P,A.Vector,sys.argv[3])
s.exportStep(sys.argv[4])
print(json.dumps({'v':s.Volume}))
"""
    volumes={}
    for mode,code in [('',''),('reverse','RAMP_FLOOR_ADDRESS'),('transverse','RAMP_FLOOR_ADDRESS'),
                      ('radius','RAMP_RADIUS'),('deep','RAMP_FLOOR_ADDRESS')]:
        step=work/'mut.step';rq=work/'mut.json'
        volumes[mode]=json.loads(subprocess.check_output(['/usr/bin/python3','-c',gen,lib,str(root/'scripts'),mode,str(step)]))['v']
        rq.write_text(json.dumps({**r,'step_sha256':sha256(step.read_bytes()).hexdigest()}))
        p=read(step,rq)
        if code:assert p.returncode and code in p.stderr,(mode,p.stderr)
        else:assert p.returncode==0,p.stderr
    assert abs(volumes['']-volumes['reverse'])<1e-6
    assert abs(volumes['']-volumes['transverse'])<1e-6
    for changes,code in [({'depth_left':20},'RAMP_REQUIREMENTS'),({'step_sha256':'0'*64},'RAMP_STEP_HASH')]:
        rq.write_text(json.dumps({**r,**changes}))
        p=read(src/'plate.step',rq);assert p.returncode and code in p.stderr
print('PASS: 2 positive, 13 negative cases; actual STEP equal-volume direction reversal and transverse slope rejected.')
