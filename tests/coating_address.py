"""One physical page, one STEP; mutations fail even when the PDF text is identical."""
import fitz, json, os, sys, tempfile, subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
from coating_address_sheet import draw,audit
src=root/'examples/coating-address'
req=json.loads((src/'requirements.json').read_text())
g=json.loads(subprocess.check_output(['/usr/bin/python3',str(root/'scripts/coating_address_geometry.py'),
    str(src/'plate.step'),str(src/'requirements.json'),'--freecad-lib',sys.argv[1]]))
draft={c:e for c,e in (
    ('swap','COATING_WALL_ADDRESS'),('both','COATING_WALL_COUNT'),('none','COATING_WALL_COUNT'),
    ('shift','COATING_FLOOR_ADDRESS'),('scaled','COATING_PAPER_OFFSET'),
    ('long_wall','COATING_INTERVAL'),('clip_wall','COATING_WALL_NOT_VISIBLE'),
    ('mask_floor','COATING_BAND_NOT_VISIBLE'),('ra_swap','COATING_RA_ADDRESS'),
    ('no_hatch','COATING_HATCH'))}
with tempfile.TemporaryDirectory() as work:
    path=Path(work)/'actual.pdf'
    baseline=(src/'drawing.pdf').read_bytes()
    draw(path,g,req)
    assert baseline==path.read_bytes()
    assert audit(path,g,req)['manufacturing_release_allowed'] is False
    with fitz.open(path) as d:text=d[0].get_text()
    for mode in ('min','max'):
        draw(path,g,req,mode);audit(path,g,req)
    for mode,code in draft.items():
        draw(path,g,req,mode)
        with fitz.open(path) as d:assert d[0].get_text()==text,mode
        try:audit(path,g,req)
        except ValueError as exc:assert str(exc)==code,(mode,exc)
        else:raise AssertionError(mode)
    for altered,code in [
        ({**req,'floor_ra_before_coating':1.6},'COATING_UNSUPPORTED_REQUIREMENTS'),
        ({**req,'step_sha256':'0'*64},'COATING_STEP_HASH')]:
        bad=Path(work)/'bad.json';bad.write_text(json.dumps(altered))
        cmd=['/usr/bin/python3',str(root/'scripts/coating_address_geometry.py'),str(src/'plate.step'),
             str(bad),'--freecad-lib',sys.argv[1]]
        p=subprocess.run(cmd,capture_output=True,text=True)
        assert p.returncode and code in p.stderr,p.stderr
print('PASS: 3 positive and 12 negative cases.')
