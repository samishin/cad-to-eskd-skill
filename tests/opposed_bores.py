"""Controlled mutations of the addressed geometry, printed requirements, and hash."""
from copy import deepcopy
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import fitz

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
from opposed_bores_geometry import validate
from opposed_bores_sheet import draw,audit
src=root/'examples/opposed-blind-bores'
lib=sys.argv[1]
req=json.loads((src/'requirements.json').read_text())
cmd=['/usr/bin/python3',str(root/'scripts/opposed_bores_geometry.py')]
g=json.loads(subprocess.check_output([*cmd,str(src/'holder.step'),str(src/'requirements.json'),'--freecad-lib',lib]))
assert g['floors']==[17,23] and g['web_nominal']==6 and g['web_worst_case']==5.7
assert not audit(src/'drawing.pdf',g,req)['manufacturing_release_allowed']
def reject(fn,code):
    try:fn()
    except ValueError as ex:assert str(ex)==code or str(ex).startswith(code+':'),ex
    else:raise AssertionError(code)
with tempfile.TemporaryDirectory() as w:
    dir=Path(w)
    subprocess.run(['/usr/bin/python3',str(src/'build.py'),w],check=True,
                   env={**__import__('os').environ,'PYTHONPATH':lib})
    check="""import sys,json
from pathlib import Path
lib,script,step,req=sys.argv[1:]
sys.path[:0]=[lib,script]
from opposed_bores_geometry import audit_shape
audit_shape(Path(step),json.loads(Path(req).read_text()),False)
"""
    for mode,code in [('swapped_depths','BORE_CYLINDER_ADDRESS'),('pierced_web','BORE_WEB_PIERCED'),
                      ('wrong_mouth','BORE_CYLINDER_ADDRESS')]:
        p=subprocess.run(['/usr/bin/python3','-c',check,lib,str(root/'scripts'),
                          str(dir/(mode+'.step')),str(src/'requirements.json')],capture_output=True,text=True)
        assert p.returncode and code in p.stderr,p.stderr
    p=subprocess.run([*cmd,str(dir/'pierced_web.step'),str(src/'requirements.json'),'--freecad-lib',lib],
                     capture_output=True,text=True)
    assert p.returncode and 'BORE_HASH' in p.stderr,p.stderr
    for mode,code in [('swapped_depth','BORE_PDF_DEPTH_ADDRESS'),('mouth_swapped','BORE_PDF_TABLE'),
                      ('ra_wrong_floor','BORE_PDF_RA_ADDRESS'),('no_hatch','BORE_PDF_HATCH'),('old_aux_overlap','PDF_FORM1_AUX_GRID'),('old_od_text','BORE_PDF_OUTER_TEXT_ADDRESS')]:
        pdf=dir/(mode+'.pdf')
        draw(pdf,g,req,mode)
        if mode in {'ra_wrong_floor','no_hatch','old_aux_overlap','old_od_text'}:
            with fitz.open(pdf) as altered,fitz.open(src/'drawing.pdf') as nominal:
                assert altered[0].get_text()==nominal[0].get_text()
        reject(lambda:audit(pdf,g,req),code)
wrong=deepcopy(req);wrong['sides'][1]['ra']=1.6
reject(lambda:validate(wrong),'BORE_UNSUPPORTED_REQUIREMENTS')
print('PASS: valid addressed fixture and 11 negative cases.')
