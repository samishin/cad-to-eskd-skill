"""Actual old/current PDF comparison: current centers only, no broad arbitrary masks."""
import json,hashlib
from pathlib import Path
import fitz,numpy as np
from drawing import CROSSES
from centerlines import check_cross,check_raster_cross
from sheet_style import U
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def compare(old,new):
 before=fitz.open(old);after=fitz.open(new);a=before[0];b=after[0]
 oldfail=[]
 for center,radius,small in CROSSES:
  try:check_cross(a,center,solid=small,radius=1.5)
  except AssertionError:oldfail.append(center)
 assert len(oldfail)>=5,'old page must miss five actual centers'
 for center,radius,small in CROSSES:
  check_cross(b,center,solid=small,radius=1.5);check_raster_cross(b,center)
 results=[]
 for dpi in (300,600):
  sc=dpi/72.;inside=outside=0
  for x in range(0,841,100):
   for y in range(0,594,100):
    clip=fitz.Rect(x*U,y*U,min(x+100,841)*U,min(y+100,594)*U)
    p=a.get_pixmap(dpi=dpi,clip=clip,colorspace=fitz.csGRAY,alpha=False);q=b.get_pixmap(dpi=dpi,clip=clip,colorspace=fitz.csGRAY,alpha=False)
    A=np.frombuffer(p.samples,np.uint8).reshape(p.height,p.stride)[:,:p.width];B=np.frombuffer(q.samples,np.uint8).reshape(q.height,q.stride)[:,:q.width];yy,xx=np.nonzero(A!=B)
    if not len(xx):continue
    X=(xx+p.x+.5)/sc/U;Y=(yy+p.y+.5)/sc/U;ok=np.zeros(len(xx),dtype=bool)
    for (cx,cy),r,small in CROSSES:
     ok |= ((abs(Y-cy)<=.45)&(abs(X-cx)<=r+.45))|((abs(X-cx)<=.45)&(abs(Y-cy)<=r+.45))
    inside+=int(ok.sum());outside+=int((~ok).sum())
  assert inside>0 and outside==0,('nonlocal raster changes',dpi,inside,outside)
  results.append({'dpi':dpi,'pixels_changed_inside_selected_cross_strokes':inside,'pixels_changed_outside':outside})
 return {'old_pdf_sha256':sha(old),'current_pdf_sha256':sha(new),'old_actual_missing_centers':oldfail,'current_actual_centers':len(CROSSES),'raster_locality':results}
if __name__=='__main__':
 r=compare('pre-center.pdf','SPURV-0367.pdf');Path('center-correction-proof.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(r)
