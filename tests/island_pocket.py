"""Reopen actual STEP and independently reject incorrect addresses in the final PDF."""
import json,sys,tempfile,subprocess
from hashlib import sha256
from pathlib import Path
import fitz
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
from island_pocket_sheet import draw,audit
src=root/'examples/island-pocket';r=json.loads((src/'requirements.json').read_text())
lib=sys.argv[1]
def read(step,req):
    return subprocess.run(['/usr/bin/python3',str(root/'scripts/island_pocket_geometry.py'),str(step),str(req),'--freecad-lib',lib],capture_output=True,text=True)
p=read(src/'plate.step',src/'requirements.json')
assert p.returncode==0,p.stderr
g=json.loads(p.stdout)
with tempfile.TemporaryDirectory() as work:
    work=Path(work);pdf=work/'page.pdf'
    draw(pdf,g,r);assert pdf.read_bytes()==(src/'drawing.pdf').read_bytes()
    audit(pdf,g,r)
    with fitz.open(pdf) as doc:baseline=doc[0].get_text()
    for mode,code in [('mirror','ISLAND_PLAN_ARCS'),('eccentric','ISLAND_PLAN_ARCS'),('cut_reverse','ISLAND_CUT_DIRECTION'),
                      ('bore_floor','ISLAND_SECTION'),('depth_origin','ISLAND_DIM_ORIGIN'),
                      ('ra_swap','ISLAND_RA'),('no_hatch','ISLAND_HATCH')]:
        draw(pdf,g,r,mode)
        with fitz.open(pdf) as doc:assert doc[0].get_text()==baseline
        try:audit(pdf,g,r)
        except ValueError as exc:assert str(exc).startswith(code),(mode,exc)
        else:raise AssertionError(mode)
    for mode,code in [('small_cut_label','ISLAND_CUT_LABEL_SIZE'),('small_section_caption','ISLAND_SECTION_CAPTION_SIZE'),('bad_tt_position','ISLAND_NOTES'),('legacy_field9','PDF_FORM1_FIELD9')]:
        draw(pdf,g,r,mode)
        try:audit(pdf,g,r)
        except ValueError as exc:assert str(exc).startswith(code),(mode,exc)
        else:raise AssertionError(mode)
    gen="""import sys,json
sys.path[:0]=[sys.argv[1],sys.argv[2]]
import FreeCAD as A,Part as P
from island_pocket_geometry import fixture
s=fixture(P,A.Vector,sys.argv[3])
s.exportStep(sys.argv[4])
print(json.dumps({'v':s.Volume}))
"""
    volumes={}
    for mode,code in [('',''),('mirror','ISLAND_CYLINDER_ADDRESS'),('y_shift','ISLAND_CYLINDER_ADDRESS'),
                      ('off_axis','ISLAND_CYLINDER_ADDRESS'),('radius','ISLAND_MOUTH'),
                      ('boss_height','ISLAND_CYLINDER_ADDRESS'),('wrong_depth','ISLAND_CYLINDER_ADDRESS'),
                      ('through','ISLAND_CYLINDER_ADDRESS')]:
        step=work/'mut.step';rq=work/'mut.json'
        volumes[mode]=json.loads(subprocess.check_output(['/usr/bin/python3','-c',gen,lib,str(root/'scripts'),mode,str(step)]))['v']
        rq.write_text(json.dumps({**r,'step_sha256':sha256(step.read_bytes()).hexdigest()}))
        p=read(step,rq)
        if code:assert p.returncode and code in p.stderr,(mode,p.stderr)
        else:assert p.returncode==0,p.stderr
    for mode in ('mirror','y_shift','off_axis'):
        assert abs(volumes['']-volumes[mode])<1e-6,(mode,volumes)
    for changes,code in [({'bore_depth_from_boss':8},'ISLAND_REQUIREMENTS'),({'step_sha256':'0'*64},'ISLAND_HASH')]:
        rq.write_text(json.dumps({**r,**changes}))
        p=read(src/'plate.step',rq);assert p.returncode and code in p.stderr
print('PASS: 2 positive, 20 negative cases; actual STEP equal-volume displacement, mirror and axis offset rejected.')
