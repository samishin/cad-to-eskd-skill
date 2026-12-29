"""Actual old/new narrow 0408 physical chain removal, not global normcheck."""
import fitz,hashlib,json,sys
from pathlib import Path
from collections import Counter
import numpy as np
U=72/25.4
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
ROOT=Path(__file__).parent
def need(ok,msg):
 if not ok:raise AssertionError(msg)
def norm(r):return repr({k:v for k,v in r.items()if k not in('seqno','layer')})
def remove_ordered(old,new,normalizer):
 i=0;gone=[]
 for r in old:
  if i<len(new)and normalizer(r)==normalizer(new[i]):i+=1
  else:gone.append(r)
 need(i==len(new),'actual vector/text additions or changed order')
 return gone
def compare(old,new):
 with fitz.open(old)as a,fitz.open(new)as b:
  p,q=a[0],b[0];need(len(a)==len(b)==1 and p.rect==q.rect,'page unchanged')
  removed=remove_ordered(p.get_drawings(),q.get_drawings(),norm)
  need(Counter(r['type']for r in removed)=={'s':3,'f':2},'exactly three old dimension strokes and two arrow fills')
  expected={((194,166),(211,166)),((194,186),(211,186)),((209,166),(209,186))}
  actual=set()
  for r in removed:
   if r['type']=='s':
    need(abs(r['width']/U-.30)<.004 and len(r['items'])==1 and r['items'][0][0]=='l','actual old dimension stroke role')
    actual.add(tuple(tuple(round(v/U)for v in x)for x in r['items'][0][1:]))
  need(expected==actual,'exact old dimension and two extension addresses')
  gone=remove_ordered(p.get_texttrace(),q.get_texttrace(),norm);need(len(gone)==1,'only one text run removed')
  r=gone[0];need(''.join(chr(c[0])for c in r['chars'])=='10' and r['dir'][1]<-.99 and abs(r['chars'][0][2][0]/U-207.2)<1.5,'actual old unstarred redundant dimension text at address')
  roi=fitz.Rect(*(v*U for v in(193.5,165.5,211.5,186.5)));need(all(roi.contains(z['rect'])for z in removed)and roi.contains(fitz.Rect(r['bbox'])),'only removed paths in physical ROI')
  raster=[]
  for dpi in(300,600):
   changed=0;added=0;inside_removed=0
   # Tile whole page; exclude only ROI with extra 0.1mm boundary margin for raster quantization.
   for y in range(0,594,50):
    for x in range(0,841,50):
     clip=fitz.Rect(x*U,y*U,min(x+50,841)*U,min(y+50,594)*U)
     pa=p.get_pixmap(dpi=dpi,clip=clip,colorspace=fitz.csGRAY,alpha=False);pb=q.get_pixmap(dpi=dpi,clip=clip,colorspace=fitz.csGRAY,alpha=False)
     need((pa.x,pa.y,pa.width,pa.height)==(pb.x,pb.y,pb.width,pb.height),'raster aligned')
     aa=np.frombuffer(pa.samples,dtype=np.uint8).reshape(pa.height,pa.stride);bb=np.frombuffer(pb.samples,dtype=np.uint8).reshape(pb.height,pb.stride)
     yy,xx=np.where(aa!=bb)
     if len(xx):
      mx=(xx+pa.x)*25.4/dpi;my=(yy+pa.y)*25.4/dpi;inside=(mx>=193.4)&(mx<=211.6)&(my>=165.4)&(my<=186.6)
      changed+=int(np.sum(~inside));added+=int(np.sum(bb[yy,xx]<aa[yy,xx]));inside_removed+=int(np.sum(inside))
   need(changed==0 and added==0 and inside_removed>0,'only old physical dimension ink removed; no other raster changes')
   raster.append({'dpi':dpi,'pixels_changed_outside_ROI':changed,'new_darker_pixels':added,'removed_inside_ROI_pixels':inside_removed})
  return {'old_pdf_sha256':sha(old),'new_pdf_sha256':sha(new),'removed_strokes':3,'removed_filled_arrows':2,'removed_text':'10','removed_text_bbox_mm':[v/U for v in r['bbox']],'no_other_vector_or_text_changes':True,'raster':raster,'ROI_mm':[193.5,165.5,211.5,186.5],'manufacturing_release_allowed':False}
if __name__=='__main__':
 report=compare(Path(sys.argv[1]),ROOT/'SPURV-0408.pdf');(ROOT/'closed-chain-transition-proof.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print(report)
