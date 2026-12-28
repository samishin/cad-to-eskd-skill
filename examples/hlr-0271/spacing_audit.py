"""Actual straight-dimension lines vs real outline envelope, including nonparallel circular outlines."""
import fitz,math,json,hashlib
from geometry import ROOT
from check import expected
from pdf_dimension_spacing import strokes,evidence,inspect
from pdf_text_normcheck import inspect as textnorm
U=72/25.4
P=ROOT/'SPURV-0271.pdf'
with fitz.open(P) as doc:
 p=doc[0];actual=list(strokes(p));rows=[]
 def envelope(box):
  x1,y1,x2,y2=box;rr=[]
  for d in p.get_drawings(extended=True):
   if d.get('type') not in ('s','fs') or d.get('color')!=(0.,0.,0.) or abs((d.get('width') or 0)/U-.6)>.012:continue
   a,b,c,z=[v/U for v in d['rect']]
   if x1<=a<=c<=x2 and y1<=b<=z<=y2:rr.append((a,b,c,z))
  assert rr
  return min(a for a,b,c,z in rr),min(b for a,b,c,z in rr),max(c for a,b,c,z in rr),max(z for a,b,c,z in rr)
 # independent physical main envelope, actual outer lower crest at y211
 main=envelope((209.5,68,390.5,212))
 for id,dim,gap in (('main diameter',(188,80,188,200),main[0]-188),('main length',(210,235,390,235),235-main[3])):
  assert evidence(p,actual,dim,'dimension') and gap>=10;rows.append({'id':id,'gap_mm':round(gap,4),'witness':'actual thick outline envelope','both_visible':True})
 for idx,(g,cx) in enumerate(zip(expected(),(145,390,625))):
  xlo=cx+5*(g['start']-2-g['x']);xhi=cx+5*(g['end']+2-g['x'])
  env=envelope((xlo-.3,340-20,xhi+.3,410))
  assert abs(env[0]-xlo)<.04 and abs(env[2]-xhi)<.04,('detail contour envelope',idx,env,xlo,xhi)
  tx=[65,310,570][idx];dx=[220,465,685][idx];ya=370-5*g['s']*g['h'];y1,y2=sorted((ya,370))
  for id,dim,gap in ((f'{idx+1} thickness',(tx,365,tx,370+5*g['t']+18),env[0]-tx),(f'{idx+1} amplitude',(dx,y1 if y2-y1>=10 else y1-14,dx,y2 if y2-y1>=10 else y2+5),dx-env[2])):
   assert evidence(p,actual,dim,'dimension') and gap>=10;rows.append({'id':id,'gap_mm':round(gap,4),'witness':'actual thick curved outline envelope','both_visible':True})
 assert textnorm(P)==[]
(ROOT/'spacing-audit.json').write_text(json.dumps({'pdf_sha256':hashlib.sha256(P.read_bytes()).hexdigest(),'pairs':rows,'scope':'selected actual external dimensions to actual contour envelope, not generalized conformance','text_normcheck':[]},ensure_ascii=False,indent=2)+'\n');print(rows)
