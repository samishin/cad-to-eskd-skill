"""0340 isolated exact numerical display correction only, not full CAD rerun."""
from pathlib import Path
import math,json,hashlib
import fitz,numpy as np
from glyph_audit import review_layer_pair
U=72/25.4
ROOT=Path(__file__).parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def norm(v):
 if isinstance(v,(fitz.Point,fitz.Rect)):return tuple(v)
 if isinstance(v,(list,tuple)):return tuple(norm(x) for x in v)
 if isinstance(v,dict):return tuple((k,norm(w)) for k,w in sorted(v.items()))
 return v
def keys(p):
 return [norm({k:v for k,v in d.items() if k!='seqno'}) for d in p.get_drawings(extended=True)]
def textkey(t):return norm({k:v for k,v in t.items() if k not in ('seqno',)})
def get(p,lo,hi):return [t for t in p.get_texttrace() if lo<t['bbox'][0]/U<hi and 150<t['bbox'][1]/U<180]
def word(t):return ''.join(chr(c[0]) for c in t['chars'])
def groups(p,dpi,shift):
 ts=get(p,360+shift,377+shift);nom,up,lo=ts
 y0=min(up['bbox'][1],lo['bbox'][1])/U-.25;y1=min(nom['bbox'][1]/U-.1,max(up['bbox'][3],lo['bbox'][3])/U+.1)
 roi=fitz.Rect(*(v*U for v in (365+shift,y0,375+shift,y1)))
 pix=p.get_pixmap(dpi=dpi,clip=roi,colorspace=fitz.csGRAY,alpha=False);arr=np.frombuffer(pix.samples,np.uint8).reshape((pix.height,pix.stride))
 gs=[];a=None
 for i,col in enumerate(arr.T):
  ink=(col<128).any()
  if ink and a is None:a=i
  if not ink and a is not None:gs.append((a,i-1));a=None
 if a is not None:gs.append((a,arr.shape[1]-1))
 gaps=[b[0]-a[1]-1 for a,b in zip(gs,gs[1:])];assert len(gs)==3 and min(gaps)>=dpi/600*7
 return {'groups_px':gs,'white_gaps_px':gaps,'white_gaps_mm':[n*25.4/dpi for n in gaps]}
def diff(a,b,dpi,roi):
 # Tiled actual full-page raster; count every physical pixel outside exact changed P2 zone.
 factor=dpi/72;mat=fitz.Matrix(factor,factor);h=math.ceil(a.rect.height*factor);w=math.ceil(a.rect.width*factor)
 out=inc=total=0
 for y0 in range(0,h,768):
  y1=min(h,y0+768);clip=fitz.Rect(0,y0/factor,a.rect.width,y1/factor)
  x=a.get_pixmap(matrix=mat,clip=clip,colorspace=fitz.csGRAY,alpha=False);y=b.get_pixmap(matrix=mat,clip=clip,colorspace=fitz.csGRAY,alpha=False)
  assert (x.x,x.y,x.width,x.height)==(y.x,y.y,y.width,y.height)
  m=np.frombuffer(x.samples,np.uint8).reshape(x.height,x.stride)!=np.frombuffer(y.samples,np.uint8).reshape(y.height,y.stride)
  # Exclude duplicate rounding row if any; iterate by actual global raster coordinates.
  rr=np.arange(x.y,x.y+x.height);valid=(rr>=y0)&(rr<y1);m=m[valid];rr=rr[valid];cc=np.arange(x.x,x.x+x.width)
  yy=(rr+.5)/(factor*U);xx=(cc+.5)/(factor*U)
  allowed=((yy>=roi[1])&(yy<=roi[3]))[:,None]&((xx>=roi[0])&(xx<=roi[2]))[None,:]
  inc+=int((m&allowed).sum());out+=int((m&~allowed).sum());total+=m.size
 assert out==0 and inc>0 and total==w*h,(dpi,out,inc,total,w*h)
 return {'dpi':dpi,'pixels_total':total,'changed_inside':inc,'changed_outside':out}
def run():
 a=fitz.open(ROOT/'OLD.pdf');b=fitz.open(ROOT/'SPURV-0340.pdf');x=a[0];y=b[0]
 assert keys(x)==keys(y),'non-P2 vector changes'
 ax,bx=get(x,550,567),get(y,550,567);assert [word(t) for t in ax]==['⌀36','+0,060','+0,030'] and [word(t) for t in bx]==['⌀36','+0,06','+0,03']
 assert [textkey(t) for t in get(x,360,377)]==[textkey(t) for t in get(y,360,377)]
 xa=[textkey(t) for t in x.get_texttrace() if t not in ax];ya=[textkey(t) for t in y.get_texttrace() if t not in bx];assert xa==ya
 def obs(ts):return [{'text':word(t),'bbox_mm':[v/U for v in t['bbox']],'origin_mm':[v/U for v in t['chars'][0][2]],'direction':t['dir'],'fontsize_mm':t['size']/U} for t in ts]
 for old,new in zip(ax,bx):
  assert old['dir']==new['dir']==(0.,-1.) and old['size']==new['size'] and abs(old['chars'][0][2][0]-new['chars'][0][2][0])<.001
 assert abs(float(ax[1]['chars'][0][2][0]-ax[2]['chars'][0][2][0]))==abs(float(bx[1]['chars'][0][2][0]-bx[2]['chars'][0][2][0]))
 g=review_layer_pair(ROOT/'SPURV-0340.pdf',ROOT/'SPURV-0340.pdf');assert not g['overlap_cases']
 roi=(555,155,566,175)
 out={'old_pdf_sha256':sha(ROOT/'OLD.pdf'),'new_pdf_sha256':sha(ROOT/'SPURV-0340.pdf'),'step_sha256':sha(ROOT/'SPURV-0340.step'),'raw_sha256':sha(ROOT/'requirements.json'),'actual_all_vector_paths_identical':len(keys(x)),'actual_other_identical_text_runs':len(xa),'old_P2':obs(ax),'new_P2':obs(bx),'P1_1200dpi':groups(y,1200,0),'P2_old_1200dpi':groups(x,1200,190),'P2_new_1200dpi':groups(y,1200,190),'raster_locality':[diff(x,y,dpi,roi) for dpi in (300,600)],'glyph_all_runs':g['all_text_runs'],'glyph_overlap_count':len(g['overlap_cases']),'manufacturing_release_allowed':False}
 a.close();b.close();return out
if __name__=='__main__':
 r=run();(ROOT/'numeric-proof.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(r)
