"""Actual PDF selected physical whiteness on 5:1 enlarged fields; not functional fit."""
from pathlib import Path
import math,hashlib,json,tempfile
import fitz
ROOT=Path(__file__).parent;U=72/25.4;DPI=1200
p=ROOT/'SPURV-0359.pdf';sha=lambda x:hashlib.sha256(Path(x).read_bytes()).hexdigest()
theta=math.radians(220)
def proof(path):
 out=[]
 with fitz.open(str(path)) as d:
  pg=d[0]
  for cx,cy in ((438,402),(615,402)):
   x0,y0=cx+50.5*math.cos(theta),cy-50.5*math.sin(theta)
   pix=pg.get_pixmap(dpi=DPI,clip=fitz.Rect(*[v*U for v in (x0-1.6,y0-1.6,x0+1.6,y0+1.6)]),colorspace=fitz.csGRAY,alpha=False)
   def pixval(r):
    x,y=cx+r*math.cos(theta),cy-r*math.sin(theta)
    ix=math.floor(x*DPI/25.4)-pix.x;iy=math.floor(y*DPI/25.4)-pix.y
    assert 0<=ix<pix.width and 0<=iy<pix.height
    return pix.samples[iy*pix.stride+ix]
   rs=[49.3+i*.01 for i in range(241)];vals=[pixval(r) for r in rs]
   assert min(vals[i] for i,r in enumerate(rs) if 49.9<=r<=50.1)<128 and min(vals[i] for i,r in enumerate(rs) if 50.9<=r<=51.1)<128,'two actual dark contour strokes'
   runs=[];start=None
   for i,(r,v) in enumerate(zip(rs,vals)):
    if 50.05<r<50.95 and v>225:
     if start is None:start=i
    elif start is not None:runs.append((rs[start],rs[i-1]));start=None
   if start is not None:runs.append((rs[start],rs[-1]))
   span=max((b-a for a,b in runs),default=0)
   assert span>=.20,('selected white gap threshold internal, not standard',span)
   out.append({'actual_center_mm':[cx,cy],'actual_white_interval_mm':max(runs,key=lambda v:v[1]-v[0]),'actual_white_span_mm':span,'sample_angle_deg':220,'DPI':DPI,'nominal_centerline_separation_mm':1,'internal_min_white_span_mm':.2})
 return out
if __name__=='__main__':
 result=proof(p)
 with tempfile.TemporaryDirectory() as td:
  x=Path(td)/'black.pdf'
  with fitz.open(p) as doc:
   x0,y0=438+50.5*math.cos(theta),402-50.5*math.sin(theta)
   doc[0].draw_rect(fitz.Rect(*[v*U for v in (x0-.45,y0-.45,x0+.45,y0+.45)]),color=None,fill=(0,0,0),overlay=True);doc.save(x)
  try:proof(x)
  except AssertionError as e:neg={'mutation':'black_mask_selected_enlarged_gap','reason':str(e)}
  else:raise AssertionError('masked actual gap accepted')
 r={'scope':'selected actual 1200dpi raster white spacing; no manufacturing or functional clearance','pdf_sha256':sha(p),'positives':result,'negative':neg,'manufacturing_release_allowed':False}
 (ROOT/'layout-proof.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(r)
