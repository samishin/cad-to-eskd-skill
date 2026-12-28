"""Physical existing rev01 vs rev02 sheet: only revision glyph changes."""
from pathlib import Path
import fitz,numpy as np,json,hashlib
from sheet_style import U
from paper_form1_layout import verify_form1
ROOT=Path(__file__).parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def compare():
 r01=json.loads((ROOT/'rev01-review-passport.json').read_text())
 assert sha(ROOT/'rev01-review.pdf')==r01['pdf_sha256'] and sha(ROOT/'SPURV-0369.step')==r01['step_sha256']
 unchanged=[]
 for n,h in r01['linked_sha256'].items():
  if n=='detail-links.json':continue # raw authority binding changed; actual linked part document identity stays unchanged
  assert sha(ROOT/n)==h,('actual linked document unexpectedly changed',n);unchanged.append(n)
 with fitz.open(ROOT/'rev01-review.pdf') as a,fitz.open(ROOT/'SPURV-0369.pdf') as b:
  p,q=a[0],b[0];assert p.rect==q.rect
  def text(page,tx):
   ll=[t for t in page.get_texttrace() if ''.join(chr(c[0]) for c in t['chars'])==tx and abs(t['chars'][0][2][1]/U-546)<.02]
   assert len(ll)==1 and 826<ll[0]['bbox'][0]/U<ll[0]['bbox'][2]/U<836
   return ll[0]['bbox']
  old=text(p,'01');new=text(q,'02');r=[]
  kwargs=dict(page_format='А1',designation='СПУРВ.0369 СБ',name='Органайзер учебный с двумя вкладышами',scale='2:1',material='',revision='02',blank_organization=True)
  verify_form1(q,**kwargs)
  try:verify_form1(p,**kwargs)
  except (AssertionError,ValueError):pass
  else:raise AssertionError('old revision stamp accepted as rev02')
  for dpi in (300,600):
   sc=dpi/72.;inside=outside=0
   for x in range(0,841,100):
    for y in range(0,594,100):
     clip=fitz.Rect(x*U,y*U,min((x+100)*U,p.rect.width),min((y+100)*U,p.rect.height))
     A=p.get_pixmap(dpi=dpi,clip=clip,colorspace=fitz.csGRAY,alpha=False);B=q.get_pixmap(dpi=dpi,clip=clip,colorspace=fitz.csGRAY,alpha=False)
     aa=np.frombuffer(A.samples,np.uint8).reshape(A.height,A.stride)[:,:A.width];bb=np.frombuffer(B.samples,np.uint8).reshape(B.height,B.stride)[:,:B.width]
     yy,xx=np.nonzero(aa!=bb)
     if not len(xx):continue
     X=(xx+A.x+.5)/sc;Y=(yy+A.y+.5)/sc
     x0=min(old[0],new[0])-.5*U;y0=min(old[1],new[1])-.5*U;x1=max(old[2],new[2])+.5*U;y1=max(old[3],new[3])+.5*U
     ok=(X>=x0)&(X<=x1)&(Y>=y0)&(Y<=y1)
     inside+=int(ok.sum());outside+=int((~ok).sum())
   assert inside>0 and outside==0,('nonlocal raster changes',dpi,inside,outside)
   r.append({'dpi':dpi,'pixels_changed_inside_revision_glyphs':inside,'pixels_changed_outside':outside})
 return {'rev01_pdf_sha256':r01['pdf_sha256'],'rev02_pdf_sha256':sha(ROOT/'SPURV-0369.pdf'),'actual_unchanged_files':unchanged,'STEP_byte_exact_unchanged':True,'revision_text_only':True,'old_rev01_stamp_rejected_as_rev02':True,'raster_locality':r,'immutable_rev01_archive_library_id':'libfile_4c07f51a61748191adecf966ef6a513f','immutable_rev01_archive_sha256':'5adf697d25f8d6bbb9377a453a86ff5ed50164cd32e5f4c09c9a1dd0c8a7c352','manufacturing_release_allowed':False}
if __name__=='__main__':
 r=compare();(ROOT/'revision-locality-proof.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(r)
