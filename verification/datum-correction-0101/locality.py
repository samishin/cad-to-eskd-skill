"""Actual address v1 -> label v2. Strictly local glyph changes and one added line."""
from pathlib import Path
import math,json,hashlib,sys,collections,tempfile,re
import fitz,numpy as np
ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent/'datum-axis-0101/examples/hlr-0101'
NEW=ROOT/'examples/hlr-0101'
sys.path.insert(0,str(NEW));sys.path.insert(0,str(ROOT/'scripts'))
from pdf_glyph_collision_screen import review
from pdf_text_normcheck import inspect
from axis_datum_witness import check_axis_datum
from dimension_glyph_witness import check_dimension_glyphs
from drawing import render
from geometry import make_model
import cadquery as cq
U=72/25.4
ALLOWED=((175.5,225.4,182.5,264.5),(261.8,231.0,268.5,260.5),(384.9,100.8,391.4,129.0))
AXIS=(177.5,176.5,186.5,198.5)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def conv(x):
 if isinstance(x,(fitz.Point,fitz.Rect,fitz.Quad)):return tuple(x)
 if isinstance(x,dict):return tuple((k,conv(v)) for k,v in sorted(x.items()) if k not in ('seqno',))
 if isinstance(x,(tuple,list)):return tuple(conv(v) for v in x)
 return x
def local():
 a=BASE/'SPURV-0101.pdf';b=NEW/'SPURV-0101.pdf';step=NEW/'SPURV-0101.step';s=cq.importers.importStep(str(step)).val()
 assert all(sha(BASE/f)==sha(NEW/f) for f in ('SPURV-0101.step','requirements.json'))
 old_screen=review(a);new_screen=review(b)
 assert len(old_screen['findings'])==3 and new_screen['all_text_runs']==73 and new_screen['findings']==[]
 witness=check_axis_datum(b,s);labels=check_dimension_glyphs(b)
 def within(r):
  box=[v/U for v in r];return any(q[0]-.01<=box[0] and q[1]-.01<=box[1] and box[2]<=q[2]+.01 and box[3]<=q[3]+.01 for q in ALLOWED)
 def txt(v):return ''.join(chr(c[0]) for c in v['chars'])
 with fitz.open(a) as aa,fitz.open(b) as bb:
  old,new=aa[0],bb[0];assert old.rect==new.rect and old.rotation==new.rotation==0
  checks={}
  for mode,n in (('get_drawings',(0,1)),('get_texttrace',(4,4))):
   X=getattr(old,mode)();Y=getattr(new,mode)();x=collections.Counter(map(conv,X));y=collections.Counter(map(conv,Y));rm=x-y;ad=y-x
   assert (sum(rm.values()),sum(ad.values()))==n,('unexpected graphic/text changes',mode,sum(rm.values()),sum(ad.values()))
   removed=[v for v in X if conv(v) in rm];added=[v for v in Y if conv(v) in ad]
   assert all(within(v['rect'] if 'rect' in v else v['bbox']) for v in removed+added),'nonlocal graphic/text change'
   if mode=='get_texttrace':
    assert sorted(map(txt,removed))==sorted(map(txt,added))==sorted(('⌀40h6','(-0,016)','6±0,05','⌀20±0,05'))
   else:
    g=added[0];assert abs(g['width']/U-.22)<.015 and len(g['items'])==1 and g['items'][0][0]=='l'
    assert all(math.dist((p.x/U,p.y/U),t)<.02 for p,t in zip(g['items'][0][1:],((268,244),(268,260))))
   checks[mode]={'old':len(X),'new':len(Y),'unchanged':sum((x&y).values()),'removed':n[0],'added':n[1]}
  results=[]
  for dpi in (300,600):
   changed=outside=tiles=0;sc=dpi/25.4;width,height=old.rect.width/U,old.rect.height/U
   for yy in range(0,math.ceil(height),60):
    for xx in range(0,math.ceil(width),60):
     bb0=fitz.Rect(xx*U,yy*U,min(xx+60,width)*U,min(yy+60,height)*U)
     p=old.get_pixmap(dpi=dpi,clip=bb0,colorspace=fitz.csGRAY,alpha=False);q=new.get_pixmap(dpi=dpi,clip=bb0,colorspace=fitz.csGRAY,alpha=False)
     assert (p.x,p.y,p.width,p.height)==(q.x,q.y,q.width,q.height);tiles+=1
     Yp,Xp=np.where(np.frombuffer(p.samples_mv,dtype=np.uint8).reshape((p.height,p.width))!=np.frombuffer(q.samples_mv,dtype=np.uint8).reshape((q.height,q.width)));changed+=len(Xp)
     if len(Xp):
      xm=(Xp+p.x)/sc;ym=(Yp+p.y)/sc;valid=np.zeros(len(Xp),dtype=bool)
      for box in ALLOWED:valid|=(box[0]<=xm)&(xm<=box[2])&(box[1]<=ym)&(ym<=box[3])
      outside+=int((~valid).sum())
   assert changed>0 and outside==0,('nonlocal raster changes',dpi,changed,outside)
   axisclip=fitz.Rect(*[v*U for v in AXIS]);p=old.get_pixmap(dpi=dpi,clip=axisclip,colorspace=fitz.csGRAY,alpha=False);q=new.get_pixmap(dpi=dpi,clip=axisclip,colorspace=fitz.csGRAY,alpha=False)
   assert p.samples==q.samples,'new A axis physical ROI changed'
   results.append({'dpi':dpi,'tiles':tiles,'changed_pixels':changed,'outside':outside,'axis_roi_pixel_exact':p.width*p.height})
 assert inspect(b)==[],'current text normative screen'
 with tempfile.TemporaryDirectory() as td:
  t=Path(td);oldrep=t/'old.pdf';newrep=t/'new.pdf';reps=t/'repeat.step'
  render(step,oldrep,'old_all_text_collisions');render(step,newrep);make_model(reps)
  assert sha(oldrep)==sha(a) and sha(newrep)==sha(b)
  norm=lambda p:re.sub(rb"(?<=FILE_NAME\('Open CASCADE Shape Model',)'[^']+'",b"'TIMESTAMP'",p.read_bytes(),count=1)
  assert norm(step)==norm(reps),'normalized geometry source repeat'
 out={'id':'СПУРВ.0101','scope':'three selected dimension label intersections only; ГОСТ 2.307-2011 §§5.24/5.30/5.31, Fig.36','primary_source':{'url':'https://docs.guap.ru/regdocs/stands/gost_2-307-2011_ver-2020.pdf#page=18','edition':'Стандартинформ 2020','printed_page':14,'actual_fig36_visual_checked':True},'old_pdf_sha256':sha(a),'new_pdf_sha256':sha(b),'step_and_raw_exact':True,'old_source_exact_replay':True,'new_pdf_exact_replay':True,'independent_rebuilt_STEP_normalized_exact':True,'vector_text_locality':checks,'glyph_screen_old':old_screen,'glyph_screen_new':new_screen,'actual_axis_witness':witness,'actual_label_witness':labels,'raster_locality':results,'allowed_boxes_mm':ALLOWED,'axis_preserved_box_mm':AXIS,'text_normcheck':[],'manufacturing_release_allowed':False,'global_normative_conformity_claim':False}
 (ROOT/'locality-report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2));print(results,checks,out['new_pdf_sha256'])
if __name__=='__main__':local()
