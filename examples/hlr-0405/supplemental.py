"""Actual unhatched rear-window witness and direct-clip raster parity."""
import json,tempfile,hashlib
from pathlib import Path
import fitz,numpy as np
import drawing as d
from geometry import ROOT,read_model,views
from pdf_checks import PDF as Tile
from pdf_checks_original import PDF as Clip
from sheet_style import U
p=ROOT/'SPURV-0405.pdf';g=views(read_model(ROOT/'SPURV-0405.step'))
a=Tile(p);b=Clip(p);count=0
for k in ('F','L','R','T','D','A','B','V','C','G','E'):
 v=g[k] if k in ('F','L','R','T','D') else g[k]['full'];rows=list(d.segments(v,('sharp','silhouette')))
 for i in sorted(set([0,len(rows)//4,len(rows)//2,len(rows)*3//4,len(rows)-1])):
  u,w=map(d.MAP[k],rows[i]);a.dense(u,w);b.dense(u,w);count+=1
assert a.ink==b.ink and count>=30
samples=a.ink;a.close();b.close()
with tempfile.TemporaryDirectory() as td:
 path=Path(td)/'covered.pdf'
 with fitz.open(p) as z:
  z[0].draw_rect(fitz.Rect(*(v*U for v in (59,79,61,83))),color=None,fill=(1,1,1),overlay=True);z.save(path)
 for cls in (Tile,Clip):
  w=cls(path)
  try:
   assert w.has((60,75),(60,111),.6)
   w.dense((60,75),(60,111))
  except AssertionError as e:assert 'actual contour masked' in str(e),e
  else:raise AssertionError('accepted covered contour')
  finally:w.close()
 bad=Path(td)/'wrong.pdf';d.render(ROOT/'SPURV-0405.step',bad,'false_gap_hatch')
 # actual rear-flange region in open angular window, entirely outside web.
 x0,y0=d.G((1.2,4.8));x1,y1=d.G((4.8,1.2))
 def ink(path):
  with fitz.open(path) as z:
   pix=z[0].get_pixmap(dpi=600,clip=fitz.Rect(*(v*U for v in (x0,y0,x1,y1))),colorspace=fitz.csGRAY,alpha=False)
   return int((np.frombuffer(pix.samples,np.uint8)<128).sum())
 good_count,bad_count=ink(p),ink(bad)
 assert good_count==0 and bad_count>0
print(json.dumps({'actual_pdf_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'comparison_segments':count,'same_actual_sample_count':samples,'actual_masked_contour_rejected_by_both':True,'negative_count':1,'actual_rear_gap_clip_paper_mm':[x0,y0,x1,y1],'final_actual_gap_dark_pixels':good_count,'false_hatched_gap_dark_pixels':bad_count,'false_gap_hatch_already_counted_in_main':True,'scope':'Same 600dpi sample grid, cached padded 1024px tiles; comparison selected segments from all eleven views/sections, not exhaustive pixel equivalence. Actual rear gap pixel witness independent of path clip checks.'},ensure_ascii=False,indent=2))
