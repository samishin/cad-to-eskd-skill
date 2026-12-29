"""Finite physical locality for exact source-only omission, not full norm review."""
from pathlib import Path
import fitz,numpy as np,hashlib,json
from collections import Counter
ROOT=Path(__file__).parent;U=72/25.4
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
old=ROOT/'old/SPURV-0409.pdf';new=ROOT/'new/SPURV-0409.pdf'
assert sha(old)=='4e83484ad1d4302f43f6d042534c49a6e4a2568b8d4b2f2ddde808ae7d1ef98b'
assert sha(new)=='edea9b6691744c6b1b1158d64ea90582a7deacb2d2d0754d7e891abdc46f16ef'
with fitz.open(old) as a,fitz.open(new)as b:
 p,q=a[0],b[0];assert p.rect==q.rect and p.rotation==q.rotation==0
 key=lambda v:repr({k:z for k,z in v.items()if k!='seqno'})
 x,y=p.get_drawings(extended=True),q.get_drawings(extended=True);removed=[11676,11677,11678,11679,11680]
 assert [key(v)for i,v in enumerate(x) if i not in removed]==list(map(key,y))
 removed_paths=[{'old_path_index':i,'type':x[i]['type'],'bbox_mm':[v/U for v in x[i]['rect']],'width_mm':(x[i].get('width')or 0)/U}for i in removed]
 xx,yy=p.get_texttrace(),q.get_texttrace();assert ''.join(chr(c[0])for c in xx[8]['chars'])=='8';assert [key(v)for i,v in enumerate(xx)if i!=8]==list(map(key,yy))
 # True affected principal view paper rectangle contains deleted extensions and arrows.
 # Include .4mm margin around path extent and rotated glyph; no other graphics changed.
 allowed=fitz.Rect(191.6*U,169.6*U,212.4*U,186.4*U)
 def raster(page,roi,dpi):
  pix=page.get_pixmap(dpi=dpi,clip=roi,colorspace=fitz.csGRAY,alpha=False)
  ar=np.frombuffer(pix.samples,dtype=np.uint8).reshape((pix.height,pix.width))
  return pix,ar
 proofs=[]
 for dpi in (300,600):
  # tile in integer page-pixel coordinates; clip at exact boundaries, avoid giant full sheet allocations
  factor=dpi/72;P=(p.rect*fitz.Matrix(factor,factor)).irect;A=(allowed*fitz.Matrix(factor,factor)).irect
  changed=outside=added=0
  for y0 in range(P.y0,P.y1,2000):
   for x0 in range(P.x0,P.x1,2000):
    box=fitz.Rect(x0/factor,y0/factor,min(x0+2000,P.x1)/factor,min(y0+2000,P.y1)/factor)
    pa,aa=raster(p,box,dpi);pb,bb=raster(q,box,dpi);assert pa.irect==pb.irect
    diff=aa!=bb;changed+=int(diff.sum());added+=int((bb<aa).sum())
    rr,cc=np.where(diff);outside+=int(((cc+pa.x<A.x0)|(cc+pa.x>=A.x1)|(rr+pa.y<A.y0)|(rr+pa.y>=A.y1)).sum())
  assert changed>0 and outside==0,(dpi,changed,outside)
  proofs.append({'dpi':dpi,'changed_pixels':changed,'outside_selected_region':outside,'new_darker_pixels':added})
 pa,aa=raster(p,allowed,1200);pb,bb=raster(q,allowed,1200);assert pa.irect==pb.irect and (aa!=bb).any()
 pa.save(ROOT/'old-1200-local.png');pb.save(ROOT/'new-1200-local.png')
 report={'status':'pass','old_pdf_sha256':sha(old),'new_pdf_sha256':sha(new),'old_path_count':len(x),'new_path_count':len(y),'removed_paths':removed_paths,'other_paths_order_exact':True,'old_text_trace_count':len(xx),'new_text_trace_count':len(yy),'removed_text':'8','removed_text_index':8,'other_text_order_exact':True,'allowed_bbox_mm':[v/U for v in allowed],'raster_full_tiled':proofs,'local_1200dpi_changed_pixels':int((aa!=bb).sum()),'local_1200dpi_new_dark_pixels':int((bb<128).sum()),'local_1200dpi_old_dark_pixels':int((aa<128).sum()),'manufacturing_release_allowed':False}
(ROOT/'physical-report.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
