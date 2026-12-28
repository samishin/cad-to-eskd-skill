"""Actual mask negative on curved bond, actual blank-gap ink and spec glyph check."""
from pathlib import Path
import math,tempfile,json
import fitz,numpy as np
from check import ROOT,STEP,PDF,SPEC,U,check_model,verify_pdf
from geometry import sha
from glyph_audit import review_layer_pair
from drawing import BONDS
def audit():
 a,d,g=check_model(STEP);rows=[]
 with tempfile.TemporaryDirectory() as td:
  q=Path(td)/'masked.pdf';_,c,r,a0,b0,*_=BONDS[0];t=math.radians((a0+b0)/2)
  p0=(c[0]+r*math.cos(t),c[1]-r*math.sin(t));box=[p0[0]-2,p0[1]-2,p0[0]+2,p0[1]+2]
  with fitz.open(str(PDF)) as f:
   f[0].draw_rect(fitz.Rect(*[v*U for v in box]),color=(1,1,1),fill=(1,1,1),overlay=True);f.save(q)
  assert sha(q)!=sha(PDF)
  try:verify_pdf(q,a,d,g,heavy=True,contours=False)
  except AssertionError as e:
   assert 'actual glued ink' in str(e) or 'physical glued 2s ink' in str(e),str(e)
   rows.append({'physical_mask_roi_mm':box,'actual_masked_pdf_sha256':sha(q),'rejected':str(e)})
  else:raise AssertionError('invisible bond accepted')
 with fitz.open(str(PDF)) as f:
  p=f[0].get_pixmap(matrix=fitz.Matrix(5,5),colorspace=fitz.csGRAY,alpha=False);im=np.frombuffer(p.samples,np.uint8).reshape((p.height,p.width))
 gaps=[]
 for x,y in [(512,132),(514,132),(516,132),(518,132),(524,310),(526,310),(528,310),(530,310)]:
  i,j=round(x*U*5),round(y*U*5);v=int(im[j-2:j+3,i-2:i+3].min());assert v>220,('actual white gap',x,y,v)
  gaps.append({'paper_mm':[x,y],'minimum_gray':v})
 spec=review_layer_pair(SPEC,SPEC);assert not spec['overlap_cases'];spec['pdf_sha256']=sha(SPEC)
 return {'pdf_sha256':sha(PDF),'negative_count':len(rows),'actual_mask_negative':rows,'actual_white_gap_witnesses':gaps,'spec_glyph_audit':spec,'manufacturing_release_allowed':False}
if __name__=='__main__':
 r=audit();(ROOT/'physical-ink-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(r)
