"""Actual old marker crossing witness, direct-clip raster parity and masked contour."""
import json,tempfile,hashlib
from pathlib import Path
import fitz
import drawing as d
from geometry import ROOT,read_model,views
from pdf_checks import PDF as Tile
from pdf_checks_original import PDF as Clip
from sheet_style import U
from check import sd
p=ROOT/'SPURV-0400.pdf';g=views(read_model(ROOT/'SPURV-0400.step'))
a=Tile(p);b=Clip(p);count=0
for k in ('F','F2','T','D','A','B','V','E','G','C'):
 v=g[k] if k in ('F','F2','T','D') else {'sharp':g[k]['section'],'silhouette':[]} if k in ('G','C') else g[k]['full'];rows=list(d.segments(v,('sharp','silhouette')))
 for i in sorted(set([0,len(rows)//4,len(rows)//2,len(rows)*3//4,len(rows)-1])):
  u,w=map(d.MAP[k],rows[i]);a.dense(u,w);b.dense(u,w);count+=1
assert a.ink==b.ink and count>=30
samples=a.ink;a.close();b.close()
def role_distance(path,old=False):
 p=Tile(path,False);ss=[]
 for tip,v,o,lab,anchor in d.MARKS:
  if old and lab=='В':tip=(tip[0]-200,310-tip[1]);v=(v[0],-v[1]);o=(o[0],-o[1])
  a,b=d.add(tip,o,2.5),d.add(tip,o,-5.5);c,e=d.add(tip,v,-15),tip
  assert p.has(a,b,.8) and p.has(c,e,.3)
  ss.append(((a,b),(c,e)))
 p.close()
 return min(sd(a,b,c,e) for i,s in enumerate(ss) for t in ss[:i] for a,b in s for c,e in t)
with tempfile.TemporaryDirectory() as td:
 path=Path(td)/'covered.pdf'
 with fitz.open(p) as z:
  z[0].draw_rect(fitz.Rect(*(v*U for v in (83,309,85,315))),color=None,fill=(1,1,1),overlay=True);z.save(path)
 for cls in (Tile,Clip):
  w=cls(path)
  try:
   assert w.has((84,304),(84,320),.6)
   w.dense((84,304),(84,320))
  except AssertionError as e:assert 'actual contour masked' in str(e),e
  else:raise AssertionError('accepted covered contour')
  finally:w.close()
 old=Path(td)/'old.pdf';d.render(ROOT/'SPURV-0400.step',old,'old_crossed_marks')
 old_gap=role_distance(old,True);new_gap=role_distance(p)
 assert old_gap==0 and new_gap>.6
print(json.dumps({'actual_pdf_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'comparison_segments':count,'same_actual_sample_count':samples,'actual_masked_contour_rejected_by_both':True,'negative_count':1,'old_crossed_marks_actual_min_centerline_distance_mm':old_gap,'final_actual_min_centerline_distance_mm':new_gap,'old_crossed_marks_already_counted_in_main':True,'scope':'Same 600dpi sample grid, cached padded 1024px tiles; comparison selected segments from all ten views/sections, not exhaustive pixel equivalence. Actual all mark role lines independently visible in positive and previous-placement negative.'},ensure_ascii=False,indent=2))
