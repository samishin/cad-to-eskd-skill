"""Independent direct-clip equivalents for local cached 600dpi sample grid."""
import json, tempfile, hashlib
from pathlib import Path
import fitz
import drawing as d
from geometry import ROOT,read_model,views
from pdf_checks import PDF as Tile
from pdf_checks_original import PDF as Clip
from sheet_style import U
p=ROOT/'SPURV-0395.pdf';g=views(read_model(ROOT/'SPURV-0395.step'))
a=Tile(p);b=Clip(p);count=0
for k in 'FTDNAB':
 v=g[k] if k in 'FTDN' else g[k]['full'];rows=list(d.segments(v,('sharp','silhouette')))
 for i in sorted(set([0,len(rows)//4,len(rows)//2,len(rows)*3//4,len(rows)-1])):
  u,w=map(d.MAP[k],rows[i]);a.dense(u,w);b.dense(u,w);count+=1
assert a.ink==b.ink and count>=20
samples=a.ink;a.close();b.close()
with tempfile.TemporaryDirectory() as td:
 path=Path(td)/'covered.pdf'
 with fitz.open(p) as z:
  z[0].draw_rect(fitz.Rect(*(v*U for v in (64,150,66,154))),color=None,fill=(1,1,1),overlay=True);z.save(path)
 for cls in (Tile,Clip):
  w=cls(path)
  try:
   assert w.has((65,144),(65,160),.6)
   w.dense((65,144),(65,160))
  except AssertionError as e:assert 'actual contour masked' in str(e),e
  else:raise AssertionError('accepted covered contour')
  finally:w.close()
print(json.dumps({'actual_pdf_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'comparison_segments':count,'same_actual_sample_count':samples,'actual_masked_contour_rejected_by_both':True,'negative_count':1,'scope':'Same 600dpi sample grid, cached padded 1024px tiles; comparison selected segments from all six views/sections, not an exhaustive pixel equivalence claim.'},ensure_ascii=False,indent=2))
