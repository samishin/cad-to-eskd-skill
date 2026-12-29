"""Actual unhatched rear-window witness and direct-clip raster parity."""
import json,tempfile,hashlib
from pathlib import Path
import fitz,numpy as np
import drawing as d
from geometry import ROOT,read_model,views
from pdf_checks import PDF as Tile
from pdf_checks_original import PDF as Clip
from sheet_style import U
from check import sd
p=ROOT/'SPURV-0410.pdf';g=views(read_model(ROOT/'SPURV-0410.step'))
a=Tile(p);b=Clip(p);count=0
for k in ('F','T','D','A','B','C','G','E'):
 v=g[k] if k in ('F','T','D') else g[k]['full'];rows=list(d.segments(v,('sharp','silhouette')))
 for i in sorted(set([0,len(rows)//4,len(rows)//2,len(rows)*3//4,len(rows)-1])):
  u,w=map(d.MAP[k],rows[i]);a.dense(u,w);b.dense(u,w);count+=1
assert a.ink==b.ink and count>=30
samples=a.ink;a.close();b.close()
with tempfile.TemporaryDirectory() as td:
 path=Path(td)/'covered.pdf'
 with fitz.open(p) as z:
  z[0].draw_rect(fitz.Rect(*(v*U for v in (80,151,82,154))),color=None,fill=(1,1,1),overlay=True);z.save(path)
 for cls in (Tile,Clip):
  w=cls(path)
  try:
   assert w.has((81,117),(81,165),.6)
   w.dense((81,117),(81,165))
  except AssertionError as e:assert 'actual contour masked' in str(e),e
  else:raise AssertionError('accepted covered contour')
  finally:w.close()
 bad=Path(td)/'wrong.pdf';d.render(ROOT/'SPURV-0410.step',bad,'false_gap_hatch')
 # actual septum visible behind section plane C, unhatched; crop away from center axes and chord edges.
 x0,y0=d.C((-2.2,2.8));x1,y1=d.C((-1.1,1.2))
 def ink(path):
  with fitz.open(path) as z:
   pix=z[0].get_pixmap(dpi=600,clip=fitz.Rect(*(v*U for v in (x0,y0,x1,y1))),colorspace=fitz.csGRAY,alpha=False)
   return int((np.frombuffer(pix.samples,np.uint8)<128).sum())
 good_count,bad_count=ink(p),ink(bad)
 assert good_count==0 and bad_count>0
# Physical G–G must have two blank inner branches and actual positive bridge hatch.
def crop_ink(path,fn,x0,y0,x1,y1):
 u,v=fn((x0,y1));w,t=fn((x1,y0))
 with fitz.open(path) as z:
  pix=z[0].get_pixmap(dpi=600,clip=fitz.Rect(*(q*U for q in (u,v,w,t))),colorspace=fitz.csGRAY,alpha=False)
  return int((np.frombuffer(pix.samples,np.uint8)<128).sum())
branch=[crop_ink(p,d.G,-8,3,-5,6),crop_ink(p,d.G,5,3,8,6)]
assert branch==[0,0]
bridge=crop_ink(p,d.G,-2.5,2,-1,6);assert bridge>0
with tempfile.TemporaryDirectory() as td:
 bad=Path(td)/'wrongG.pdf';d.render(ROOT/'SPURV-0410.step',bad,'wrong_G_hatch')
 missing=crop_ink(bad,d.G,-2.5,2,-1,6);assert missing==0
roles=[((d.add(tip,o,2.5),d.add(tip,o,-5.5)),(d.add(tip,dd,-15),tip)) for tip,dd,o,lab,anchor in d.MARKS]
leads=[(p,q) for a,b,c,t in d.LEADS for p,q in ((a,b),(b,c))]
gap=min(sd(a,b,c,e) for ss in roles for a,b in ss for c,e in leads);assert gap>.6
print(json.dumps({'actual_pdf_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'comparison_segments':count,'same_actual_sample_count':samples,'actual_masked_contour_rejected_by_both':True,'negative_count':1,'actual_G_branch_blank_pixels':branch,'actual_G_positive_bridge_ink_pixels':bridge,'wrong_G_missing_bridge_ink_pixels':missing,'wrong_G_hatch_already_counted_in_main':True,'actual_min_leader_cut_role_clearance_mm':gap,'actual_rear_gap_clip_paper_mm':[x0,y0,x1,y1],'final_actual_gap_dark_pixels':good_count,'false_hatched_gap_dark_pixels':bad_count,'false_gap_hatch_already_counted_in_main':True,'scope':'Same 600dpi sample grid, cached padded 1024px tiles; comparison selected segments from all eight views/sections, not exhaustive pixel equivalence. Actual rear gap pixel witness independent of path clip checks.'},ensure_ascii=False,indent=2))
