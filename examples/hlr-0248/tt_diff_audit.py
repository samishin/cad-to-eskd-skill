"""One exact localized text placement change: all other path/text identities and visible raster unchanged."""
from pathlib import Path
import math,json,hashlib,sys
import fitz,numpy as np
from tt_layout import EXPECTED,tt_trace,verify_tt_layout,U
ROOT=Path(__file__).parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def compare(old,new):
 with fitz.open(old) as a,fitz.open(new) as b:
  p,q=a[0],b[0];assert p.rect==q.rect and len(a)==len(b)==1
  # all non-text painting, including clip, line, arc, arrowheads, hatch and title block
  pa,pb=p.get_drawings(extended=True),q.get_drawings(extended=True)
  def path(d):return {k:v for k,v in d.items() if k!='seqno'}
  assert [path(d) for d in pa]==[path(d) for d in pb],'nontext paths changed'
  at,bt=p.get_texttrace(),q.get_texttrace();assert len(at)==len(bt)==101
  def text(t):return ''.join(chr(c[0]) for c in t['chars'])
  maxerr=0.0
  def close(a,b,t=.002):
   nonlocal maxerr
   maxerr=max(maxerr,abs(a-b));return abs(a-b)<t
  moved=[];unchanged=0
  for x,y in zip(at,bt):
   assert text(x)==text(y),'text order or content changed'
   s=text(x)
   if s not in EXPECTED:
    assert x==y,'other text changed'
    unchanged+=1;continue
   i=EXPECTED.index(s)
   dx=(718-321)*U;dy=((449+i*6.5)-(460+i*9))*U
   for k in x:
    if k not in ('bbox','chars'):assert x[k]==y[k],('text style or size changed',k)
   for k,(u,v) in enumerate(zip(x['bbox'],y['bbox'])):assert close(u+(dx if k%2==0 else dy),v)
   for a0,b0 in zip(x['chars'],y['chars']):
    assert a0[:2]==b0[:2]
    for k,(u,v) in enumerate(zip(a0[2],b0[2])):assert close(u+(dx if k%2==0 else dy),v)
    for k,(u,v) in enumerate(zip(a0[3],b0[3])):assert close(u+(dx if k%2==0 else dy),v)
   moved.append({'line':i+1,'dx_mm':dx/U,'dy_mm':dy/U,'text_style_size_unchanged':True})
  assert len(moved)==13 and unchanged==88
  verify_tt_layout(q)
  # Exact source-local raster change, test the entire page with only old/new authorized TT windows exempted.
  dpi=288;z0=p.get_pixmap(matrix=fitz.Matrix(dpi/72,dpi/72),colorspace=fitz.csGRAY,alpha=False);z1=q.get_pixmap(matrix=fitz.Matrix(dpi/72,dpi/72),colorspace=fitz.csGRAY,alpha=False)
  assert (z0.width,z0.height)==(z1.width,z1.height)
  v0=np.frombuffer(z0.samples,dtype=np.uint8).reshape(z0.height,z0.width);v1=np.frombuffer(z1.samples,dtype=np.uint8).reshape(z1.height,z1.width)
  different=v0!=v1;n=int(different.sum());assert n>0
  boxes=[(318,452,440,572),(717,442,835,531)];Px=dpi/25.4
  per=[]
  for x0,y0,x1,y1 in boxes:
   box=different[math.floor(y0*Px):math.ceil(y1*Px),math.floor(x0*Px):math.ceil(x1*Px)]
   per.append(int(box.sum()));box[:]=False
  assert not different.any(),'raster changed outside TT old/new windows'
  return {'old_pdf_sha256':sha(old),'new_pdf_sha256':sha(new),'exact_nontext_paint_paths':len(pa),'all_source_text_runs':101,'unchanged_other_runs':unchanged,'moved_tt_runs':moved,'max_translation_residual_mm':maxerr/U,'dpi':dpi,'changed_pixels':n,'changed_by_window':per,'changed_outside_windows':0,'authorized_windows_mm':boxes,'manufacturing_release_allowed':False}
if __name__=='__main__':
 result=compare(Path(sys.argv[1]),ROOT/'SPURV-0248.pdf');(ROOT/'tt-diff-audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(result)
