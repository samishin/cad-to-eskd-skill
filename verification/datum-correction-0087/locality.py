"""One filled triangle only, exact text/stem/contour, local physical raster diff at 300 and 600 dpi."""
from pathlib import Path
import math,json,hashlib,sys,collections
import fitz,numpy as np
ROOT=Path(__file__).resolve().parent
BASE=ROOT.parents[1]/'recovery/preview29-integration-check'
U=72/25.4
CASES={'0083':(375,115,1.7,3.1,8,'В'),'0087':(231,140,1.7,3.1,8,'В'),'0090':(361,110,1.6,3,9,'Е'),'0092':(388,130,1.7,3.1,8,'А')}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def conv(x):
 if isinstance(x,(fitz.Point,fitz.Rect,fitz.Quad)):return tuple(x)
 if isinstance(x,dict):return tuple((k,conv(v)) for k,v in sorted(x.items()) if k not in ('seqno',))
 if isinstance(x,(tuple,list)):return tuple(conv(v) for v in x)
 return x
def local(id):
 old=BASE/'examples'/f'hlr-{id}';new=ROOT/'examples'/f'hlr-{id}'
 sys.path.insert(0,str(new));from planar_datum_witness import check_planar_datum
 x,y,w,h,stem,label=CASES[id];a=old/f'SPURV-{id}.pdf';b=new/f'SPURV-{id}.pdf'
 assert all(sha(old/f)==sha(new/f) for f in (f'SPURV-{id}.step','requirements.json'))
 try:check_planar_datum(a,*CASES[id])
 except AssertionError as e:old_rejection=str(e)
 else:raise AssertionError('old actual inverted triangle accepted')
 witness=check_planar_datum(b,*CASES[id]);box=(x-w-.25,y-.25,x+w+.25,y+h+.25)
 with fitz.open(a) as aa,fitz.open(b) as bb:
  oldp,newp=aa[0],bb[0];assert oldp.rect==newp.rect and oldp.rotation==newp.rotation==0
  assert [conv(v) for v in oldp.get_texttrace()]==[conv(v) for v in newp.get_texttrace()],'text changed'
  X=oldp.get_drawings(extended=True);Y=newp.get_drawings(extended=True);assert len(X)==len(Y)
  diff=[(i,r,t) for i,(r,t) in enumerate(zip(X,Y)) if conv(r)!=conv(t)];assert len(diff)==1,'not a single vector change'
  i,r,t=diff[0];assert r.get('fill')==t.get('fill')==(0.,0.,0.) and r['type']==t['type']=='f'
  assert all(box[0]<=d['rect'].x0/U and d['rect'].x1/U<=box[2] and box[1]<=d['rect'].y0/U and d['rect'].y1/U<=box[3] for d in (r,t))
  results=[]
  for dpi in (300,600):
   changed=outside=tiles=0;sc=dpi/25.4
   width,height=oldp.rect.width/U,oldp.rect.height/U
   for yy in range(0,math.ceil(height),60):
    for xx in range(0,math.ceil(width),60):
     bb0=fitz.Rect(xx*U,yy*U,min(xx+60,width)*U,min(yy+60,height)*U)
     p=oldp.get_pixmap(dpi=dpi,clip=bb0,colorspace=fitz.csGRAY,alpha=False);q=newp.get_pixmap(dpi=dpi,clip=bb0,colorspace=fitz.csGRAY,alpha=False)
     assert (p.x,p.y,p.width,p.height)==(q.x,q.y,q.width,q.height);tiles+=1
     if p.width*p.height==0:continue
     Yp,Xp=np.where(np.frombuffer(p.samples_mv,dtype=np.uint8).reshape((p.height,p.width))!=np.frombuffer(q.samples_mv,dtype=np.uint8).reshape((q.height,q.width)));changed+=len(Xp)
     if len(Xp):
      xm=(Xp+p.x)/sc;ym=(Yp+p.y)/sc;valid=(box[0]<=xm)&(xm<=box[2])&(box[1]<=ym)&(ym<=box[3]);outside+=int((~valid).sum())
   assert changed>0 and outside==0,('nonlocal raster changes',dpi,changed,outside)
   results.append({'dpi':dpi,'tiles':tiles,'changed_pixels':changed,'outside':outside})
 out={'id':'СПУРВ.'+id,'scope':'selected planar full-element datum triangle orientation only; ГОСТ Р 2.308-2023 §6.4 рис.24а','old_pdf_sha256':sha(a),'new_pdf_sha256':sha(b),'step_and_raw_exact':True,'all_text_and_other_vector_records_exact':True,'replaced_vector_count':1,'old_actual_inversion_rejected':old_rejection,'actual_witness':witness,'raster_locality':results,'allowed_box_mm':box,'manufacturing_release_allowed':False,'global_normative_conformity_claim':False}
 d=ROOT/f'locality-{id}.json';d.write_text(json.dumps(out,ensure_ascii=False,indent=2));print(id,results,out['new_pdf_sha256'])
if __name__=='__main__':local(sys.argv[1])
