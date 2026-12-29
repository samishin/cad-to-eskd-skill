"""Actual old leader/axis crossing and local 600dpi direct clip parity."""
import json,tempfile,hashlib,math
from pathlib import Path
import fitz
import drawing as d
from geometry import ROOT,read_model,views
from pdf_checks import PDF as Tile
from pdf_checks_original import PDF as Clip
from sheet_style import U
from check import sd
p=ROOT/'SPURV-0401.pdf';g=views(read_model(ROOT/'SPURV-0401.step'))
a=Tile(p);b=Clip(p);count=0
for k in ('F','F2','T','D','A','B','G','C'):
 v=g[k] if k in ('F','F2','T','D') else {'sharp':g[k]['section'],'silhouette':[]} if k in ('G','C') else g[k]['full'];rows=list(d.segments(v,('sharp','silhouette')))
 for i in sorted(set([0,len(rows)//4,len(rows)//2,len(rows)*3//4,len(rows)-1])):
  u,w=map(d.MAP[k],rows[i]);a.dense(u,w);b.dense(u,w);count+=1
assert a.ink==b.ink and count>=30
samples=a.ink;a.close();b.close()
def role_distance(path,old=False):
 p=Tile(path,False);ss=[];ll=[]
 for tip,v,o,lab,anchor in d.MARKS:
  a,b=d.add(tip,o,2.5),d.add(tip,o,-5.5);c,e=d.add(tip,v,-15),tip
  assert p.has(a,b,.8) and p.has(c,e,.3);ss.extend(((a,b),(c,e)))
 for i,(a,b,c,t) in enumerate(d.LEADS):
  if old and i==1:a,b,c=d.T((d.uc[0]+2/math.sqrt(2),d.uc[1]-2/math.sqrt(2))),(209,370),(227,370)
  assert p.has(a,b,.3) and p.has(b,c,.3);ll.extend(((a,b),(b,c)))
 p.close();return min(sd(a,b,c,e) for a,b in ss for c,e in ll)
def axis_cross(path):
 p=Tile(path,False);z=[v for v in p.tr if ''.join(chr(c[0]) for c in v['chars'])=='⌀24'];assert len(z)==1
 y0,y1=z[0]['bbox'][1]/U,z[0]['bbox'][3]/U
 rr=[(a,b,w) for a,b,w in p.lines if abs(a[0]-145)<.02 and abs(b[0]-145)<.02 and max(min(a[1],b[1]),y0)<min(max(a[1],b[1]),y1)]
 p.close();return rr
with tempfile.TemporaryDirectory() as td:
 path=Path(td)/'covered.pdf'
 with fitz.open(p) as z:
  z[0].draw_rect(fitz.Rect(*(v*U for v in (120,153,122,158))),color=None,fill=(1,1,1),overlay=True);z.save(path)
 for cls in (Tile,Clip):
  w=cls(path)
  try:
   assert w.has((121,131),(121,167),.6)
   w.dense((121,131),(121,167))
  except AssertionError as e:assert 'actual contour masked' in str(e),e
  else:raise AssertionError('accepted covered contour')
  finally:w.close()
 old=Path(td)/'old.pdf';d.render(ROOT/'SPURV-0401.step',old,'old_leader')
 old_gap=role_distance(old,True);new_gap=role_distance(p)
 assert old_gap==0 and new_gap>.6
 oldax=Path(td)/'oldaxis.pdf';d.render(ROOT/'SPURV-0401.step',oldax,'old_axis')
 old_axis=axis_cross(oldax);new_axis=axis_cross(p);assert old_axis and not new_axis
print(json.dumps({'actual_pdf_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'comparison_segments':count,'same_actual_sample_count':samples,'actual_masked_contour_rejected_by_both':True,'negative_count':1,'old_leader_actual_min_centerline_distance_mm':old_gap,'final_actual_min_centerline_distance_mm':new_gap,'old_dimension_axis_crossing_strokes':old_axis,'final_dimension_axis_crossing_strokes':new_axis,'old_crossings_already_counted_in_main':True,'scope':'Same 600dpi sample grid, cached padded 1024px tiles; comparison selected segments from all eight views/sections, not exhaustive pixel equivalence. Actual all mark and leader role lines independently visible in positive and previous-placement negative.'},ensure_ascii=False,indent=2))
