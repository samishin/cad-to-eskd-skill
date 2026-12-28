"""Reopen geometry and reject same-text wrong arrow, filled view and reversed face."""
import json,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import subprocess
base=Path(sys.argv[2])
req=json.loads((base/'requirements.json').read_text())
cmd=['/usr/bin/python3',str(ROOT/'scripts/opposite_cones_geometry.py')]
args=[str(base/'requirements.json'),'--freecad-lib',sys.argv[1]]
g=json.loads(subprocess.check_output([*cmd,str(base/'original.step'),*args]))
probe="import sys; sys.path[:0]=[sys.argv[1],sys.argv[2]]; from opposite_cones_geometry import audit_shape; from pathlib import Path; import json; b=Path(sys.argv[3]); audit_shape(b/(sys.argv[4]+'.step'),json.loads((b/'requirements.json').read_text()),False)"
for mode in ('reverse','edge'):
    p=subprocess.run(['/usr/bin/python3','-c',probe,sys.argv[1],str(ROOT/'scripts'),str(base),mode],capture_output=True,text=True)
    assert p.returncode and 'CONE_ADDRESS_' in p.stderr,p.stderr
from opposite_cones_sheet import draw,audit
for mode,code in [('wrong_edge','CONE_PDF_TARGET'),('swap_face','CONE_PDF_TABLE'),('filled_view','CONE_PDF_VIEW'),('old_aux_overlap','PDF_FORM1_AUX_GRID')]:
    p=base/(mode+'.pdf');draw(p,g,req,mode)
    from fitz import open as pdf
    if mode in ('wrong_edge','old_aux_overlap'):
        assert pdf(p)[0].get_text()==pdf(base/'drawing.pdf')[0].get_text()
    try:audit(p,g,req)
    except ValueError as e:assert str(e)==code or str(e).startswith(code+':'),e
    else:raise AssertionError(mode)
print('6 controlled negatives rejected')
