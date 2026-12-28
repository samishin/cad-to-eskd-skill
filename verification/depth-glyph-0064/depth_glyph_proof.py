"""Independent actual glyph correction locality and historical/physical terminal recheck."""
from pathlib import Path
import math,json,hashlib,tempfile,fitz,numpy as np
from drawing import render
from depth_text_gate import audit_depth_text
from terminal_tick import audit_pdf,U
from pdf_glyph_collision_screen import screen,key,layers,raster
ROOT=Path.cwd();sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def diff(x,y,dpi,roi):
 f=dpi/72;mat=fitz.Matrix(f,f);height=math.ceil(x.rect.height*f);width=math.ceil(x.rect.width*f);ins=out=total=0
 for y0 in range(0,height,768):
  y1=min(height,y0+768);clip=fitz.Rect(0,y0/f,x.rect.width,y1/f);a=x.get_pixmap(matrix=mat,clip=clip,colorspace=fitz.csGRAY,alpha=False);b=y.get_pixmap(matrix=mat,clip=clip,colorspace=fitz.csGRAY,alpha=False);assert (a.x,a.y,a.width,a.height)==(b.x,b.y,b.width,b.height)
  pix=np.frombuffer(a.samples,np.uint8).reshape((a.height,a.stride))!=np.frombuffer(b.samples,np.uint8).reshape((b.height,b.stride));rr=np.arange(a.y,a.y+a.height);sel=(rr>=y0)&(rr<y1);pix=pix[sel];rr=rr[sel];xx=(a.x+np.arange(a.width)+.5)/(f*U);yy=(rr+.5)/(f*U);allow=((xx>=roi[0])&(xx<=roi[2]))[None,:]&((yy>=roi[1])&(yy<=roi[3]))[:,None];ins+=int((pix&allow).sum());out+=int((pix&~allow).sum());total+=pix.size
 assert total==width*height and ins>0 and out==0,(dpi,total,ins,out)
 return {'dpi':dpi,'pixels_total':total,'changed_inside':ins,'changed_outside':out}
def word(t):return ''.join(chr(c[0])for c in t['chars'])
def verify_mask(pdf,td,rois,checker,rejections,prefix):
 for name,box in rois:
  q=td/(name+'.pdf');box=fitz.Rect(*(v*U for v in box))
  with fitz.open(pdf)as d:
   old=d[0].get_drawings();before=d[0].get_pixmap(dpi=1200,clip=box,colorspace=fitz.csGRAY,alpha=False);d[0].draw_rect(box,color=None,fill=(1,1,1),overlay=True);after=d[0].get_pixmap(dpi=1200,clip=box,colorspace=fitz.csGRAY,alpha=False);b,a=[sum(v<128 for v in p.samples)for p in (before,after)];assert b>a;assert [key(k)for k in old]==[key(k)for k in d[0].get_drawings()[:len(old)]];d.save(q)
  try:checker(q)
  except AssertionError as e:assert prefix in str(e);rejections[name]={'actual_rejection':str(e),'retained_vectors':len(old),'dark_before':b,'dark_after':a}
  else:raise AssertionError('FALSE PASS '+name)
def run():
 p=ROOT/'SPURV-0064.pdf';old=ROOT/'old-terminal-corrected.pdf';st=ROOT/'SPURV-0064.step';assert sha(old)==sha(ROOT/'legacy-glyph-replay.pdf');gate=audit_depth_text(p);term=audit_pdf(p,'0064')
 with fitz.open(old)as a,fitz.open(p)as b:
  x,y=a[0],b[0];A=x.get_drawings(extended=True);B=y.get_drawings(extended=True);assert len(B)==len(A)+1;normal=y.get_drawings();q=normal[gate['path_index']];idx=[i for i,t in enumerate(B)if key(t,('seqno','level'))==key(q,('seqno','level'))];assert len(idx)==1;ix=idx[0];assert [key(t,('seqno',))for t in A]==[key(t,('seqno',))for i,t in enumerate(B)if i!=ix]
  tx=x.get_texttrace();ty=y.get_texttrace();a0=[u for u in tx if word(u)=='4±0,1'];a1=[u for u in ty if word(u)=='4±0,1'];assert len(a0)==len(a1)==1 and len(tx)==len(ty)==111
  assert [key(t,('seqno',))for t in tx if word(t)!='4±0,1']==[key(t,('seqno',))for t in ty if word(t)!='4±0,1'];assert a0[0]['dir']==a1[0]['dir']==(0.,-1.) and a0[0]['size']==a1[0]['size']
  assert all(abs(c0[2][0]-c1[2][0])<.001 and abs((c0[2][1]-c1[2][1])/U-12.5)<.004 for c0,c1 in zip(a0[0]['chars'],a1[0]['chars']));rasterlocal=[diff(x,y,d,(314,60,322,87))for d in (300,600)]
 g0=screen(old);g1=screen(p);assert g0['findings']==[{'text':'4±0,1','bbox_mm':[315.396,76.034,321.201,85.962],'overlap_pixels':195}] and g1['all_text_runs']==111 and g1['findings']==[]
 neg={};terminal={}
 with tempfile.TemporaryDirectory()as td:
  T=Path(td)
  # Actual old line/glyph mask attribution and new crop == isolated text, not hiding pixels.
  for name,pdf in [('old',old),('new',p)]:
   t=T/(name+'text.pdf');s=T/(name+'stroke.pdf');layers(pdf,t,s)
   with fitz.open(pdf)as d,fitz.open(t)as t0,fitz.open(s)as s0:
    q=[x for x in d[0].get_texttrace()if word(x)=='4±0,1'][0];bb=fitz.Rect(q['bbox']);bb=fitz.Rect(bb.x0-1.5,bb.y0-1.5,bb.x1+1.5,bb.y1+1.5);orig,T0=raster(t0[0],bb,600);_,S0=raster(s0[0],bb,600);Y,X=np.where((T0<128)&(S0<128));
    if name=='old':
     assert len(X)==195;xx=(orig[0]+X+.5)/(600/25.4);yy=(orig[1]+Y+.5)/(600/25.4);assert yy.min()>76.88 and yy.max()<77.13;oldhit=[float(xx.min()),float(yy.min()),float(xx.max()),float(yy.max())]
    else:
     assert len(X)==0;box=fitz.Rect(*(v*U for v in(315.6,63.8,320.75,73.2)));a=d[0].get_pixmap(dpi=1200,clip=box,colorspace=fitz.csGRAY,alpha=False);b=t0[0].get_pixmap(dpi=1200,clip=box,colorspace=fitz.csGRAY,alpha=False);assert a.samples==b.samples and hashlib.sha256(a.samples).hexdigest()==gate['glyph_raster_sha256']
  for mode in ('old_depth_text','depth_text_detached'):
   q=T/(mode+'.pdf');render(st,q,mode)
   if mode=='old_depth_text':assert sha(q)==sha(old)
   try:audit_depth_text(q)
   except AssertionError as e:neg[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  verify_mask(p,T,[('glyph_mask',(316.2,64.4,319.2,65.1))],audit_depth_text,neg,'physical addressed 4±0,1 glyph ink differs')
  verify_mask(p,T,[('line_mask',(320.8,65,321.2,66))],audit_depth_text,neg,'actual continuation ink masked')
  for mode in ('terminal_old','terminal_old_one','terminal_short','terminal_wrong_side','terminal_long'):
   q=T/(mode+'.pdf');render(st,q,mode);assert audit_depth_text(q)==gate
   try:audit_pdf(q,'0064')
   except AssertionError as e:terminal[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  masks=[]
  for j,r in enumerate(term):
   x,y=r['tip_mm'];ox,oy=r['outward_vector'];cx,cy=x+1.4*ox,y+1.4*oy;masks.append((f'terminal_mask{j}',(cx-.35,cy-.35,cx+.35,cy+.35)))
  verify_mask(p,T,masks,lambda q:audit_pdf(q,'0064'),terminal,'actual terminal ink masked')
 return {'old_pdf_sha256':sha(old),'new_pdf_sha256':sha(p),'step_sha256':sha(st),'raw_sha256':sha(ROOT/'requirements.json'),'legacy_source_replay_exact':True,'actual_one_added_dimension_continuation':gate,'old_collision_600dpi_pixels':195,'old_collision_bbox_mm':oldhit,'old_collision_path_index':4291,'old_existing_line_mm':[[332,77],[308,77]],'other_vector_paths_and_clips_identical':len(A),'other_text_runs_exact':110,'glyph_before':g0,'glyph_after':g1,'raster_locality':rasterlocal,'physical_terminal_witness_current':term,'glyph_new_negatives':neg,'terminal_negative_replay':terminal,'manufacturing_release_allowed':False,'complete_normative_review':False}
if __name__=='__main__':
 r=run();(ROOT/'depth-glyph-proof.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print('PASS glyph',len(r['glyph_new_negatives']),'terminal recheck',len(r['terminal_negative_replay']))
