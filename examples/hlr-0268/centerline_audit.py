"""Actual addressed mounting/pin centerline checks with small-circle continuity."""
from pathlib import Path
import fitz,json,hashlib
from centerlines import check_raster_cross
ROOT=Path(__file__).parent;U=72/25.4
def inspect(p):
 out=[]
 for x,y,small in [(66,379,False),(334,379,False),(66,211,False),(334,211,False),(312,367,True),(312,315,True)]:
  spans=[]
  for dx,dy in ((1,0),(0,1)):
   intervals=[]
   for d in p.get_drawings():
    if abs((d.get('width') or 0)/U-.30)>.004 or d.get('dashes') not in ('[] 0',None):continue
    for it in d['items']:
     if it[0]!='l':continue
     a,b=[(v.x/U,v.y/U) for v in it[1:]]
     al=lambda q:(q[0]-x)*dx+(q[1]-y)*dy
     no=lambda q:abs((q[0]-x)*dy-(q[1]-y)*dx)
     if max(no(a),no(b))>.035:continue
     lo,hi=sorted((al(a),al(b)))
     if lo<-.01 and hi>.01:intervals.append((lo,hi))
   r=7.8 if small else 1
   assert any(lo<=-r+.03 and hi>=r-.03 for lo,hi in intervals),(x,y,dx,dy)
   spans.append(max(intervals,key=lambda t:t[1]-t[0]))
  check_raster_cross(p,(x,y),half=7.8 if small else 1)
  out.append({'center_mm':[x,y],'solid_small_circle':small,'paper_diameter_mm':8 if small else 16,'stroke_spans_mm':spans})
 return out
def run():
 p=ROOT/'SPURV-0268.pdf';d=fitz.open(p);r=inspect(d[0]);d.close();n={}
 for name,x,y in [('masked_pin_center',312,367),('masked_mount_center',66,379)]:
  d=fitz.open(p);d[0].draw_rect(fitz.Rect((x-.4)*U,(y-.4)*U,(x+.4)*U,(y+.4)*U),color=None,fill=(1,1,1),overlay=True)
  try:inspect(d[0])
  except AssertionError as e:n[name]=str(e)
  else:raise AssertionError('accepted '+name)
  d.close()
 return {'pdf_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'actual_crosses':r,'negative_cases':n,'scope':'selected actual PDF centerline addresses, not OCR'}
if __name__=='__main__':
 r=run();(ROOT/'centerline-independent.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(r)
