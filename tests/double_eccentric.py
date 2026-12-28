"""Actual STEP mutations and same-text sheet address mutations."""
import sys,json,tempfile,subprocess
from pathlib import Path
from hashlib import sha256
import fitz
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'scripts'))
from double_eccentric_sheet import draw,audit
src=root/'examples/double-eccentric';r=json.loads((src/'requirements.json').read_text())
lib=sys.argv[1]
def read(step,req):
    return subprocess.run(['/usr/bin/python3',str(root/'scripts/double_eccentric_geometry.py'),str(step),str(req),'--freecad-lib',lib],capture_output=True,text=True)
p=read(src/'shaft.step',src/'requirements.json');assert p.returncode==0,p.stderr
g=json.loads(p.stdout)
with tempfile.TemporaryDirectory() as w:
    w=Path(w);pdf=w/'drawing.pdf'
    draw(pdf,g,r);assert pdf.read_bytes()==(src/'drawing.pdf').read_bytes()
    audit(pdf,g,r)
    with fitz.open(pdf) as doc:baseline=sorted(doc[0].get_text().split())
    for mode,code in [('right_mirror','ECC_PDF_END_ADDRESS'),('left_down','ECC_PDF_END_ADDRESS'),
                      ('projection_bad','ECC_PDF_PROJECTION'),('extra_circle','ECC_PDF_CIRCLE_COUNT'),
                      ('diam_address','ECC_PDF_DIM_ADDRESS'),('station_address','ECC_PDF_DIM_ADDRESS'),
                      ('offset_wrong','ECC_PDF_OFFSET'),('phase_arc','ECC_PDF_PHASE_ARC'),
                      ('phase_labels','ECC_PDF_PHASE_LABELS'),('ra_address','ECC_PDF_RA_ADDRESS'),
                      ('masked_angle','ECC_PDF_INVISIBLE')]:
        draw(pdf,g,r,mode)
        with fitz.open(pdf) as doc:assert sorted(doc[0].get_text().split())==baseline,mode
        try:audit(pdf,g,r)
        except ValueError as exc:assert str(exc).startswith(code),(mode,exc)
        else:raise AssertionError(mode)
    gen="""import sys,json
sys.path[:0]=[sys.argv[1],sys.argv[2]]
import FreeCAD as F,Part
from double_eccentric_geometry import fixture
s=fixture(Part,F.Vector,sys.argv[3])
assert s.isValid() and len(s.Solids)==1
s.exportStep(sys.argv[4])
print(json.dumps({'v':s.Volume}))
"""
    vols={}
    modes=[('',''),('phase_reverse','ECC_CYLINDER_ADDRESS'),('parallel','ECC_CYLINDER_ADDRESS'),
           ('phase_45','ECC_CYLINDER_ADDRESS'),('offset','ECC_CYLINDER_ADDRESS'),('phase_swap','ECC_CYLINDER_ADDRESS'),
           ('station_shift','ECC_CYLINDER_ADDRESS'),('diameter','ECC_CYLINDER_ADDRESS'),('extra_hole','ECC_FACE_COUNT')]
    for mode,code in modes:
        step=w/'mut.step';rq=w/'mut.json'
        vols[mode]=json.loads(subprocess.check_output(['/usr/bin/python3','-c',gen,lib,str(root/'scripts'),mode,str(step)]))['v']
        rq.write_text(json.dumps({**r,'step_sha256':sha256(step.read_bytes()).hexdigest()}))
        p=read(step,rq)
        if code:assert p.returncode and code in p.stderr,(mode,p.stderr)
        else:assert p.returncode==0,p.stderr
    for mode in ('phase_reverse','parallel','phase_45','offset','phase_swap','station_shift'):
        assert abs(vols['']-vols[mode])<1e-6,(mode,vols)
    for change,code in [({'phase_clockwise_from_right':[270,.5]},'ECC_REQUIREMENTS'),({'step_sha256':'0'*64},'ECC_HASH')]:
        rq.write_text(json.dumps({**r,**change}))
        p=read(src/'shaft.step',rq);assert p.returncode and code in p.stderr
print('PASS: nominal plus regenerated positive; 11 PDF and 8 physical STEP negatives; 2 passport negatives; 6 equal-volume physical mutations.')
