"""Independent actual PDF locality, old replay, 4 source negatives and actual mask, no broad norm claim."""
from pathlib import Path
import hashlib,sys,math,json,tempfile,fitz,numpy as np
from drawing import render as native_render
def render(st,pdf,mode=None):return native_render(st,st.parent/'alternate-B.step',pdf,mode)
from terminal_tick import audit_pdf,U,ADDRESSES
from pdf_glyph_collision_screen import screen,key
from pdf_text_normcheck import inspect
from pdf_label_font_ratio import audit
from pdf_paper_line_width_screen import screen as width_screen
ROOT=Path.cwd();sid=ROOT.name[-4:];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def diff(x,y,dpi,rois):
 f=dpi/72;mat=fitz.Matrix(f,f);height=math.ceil(x.rect.height*f);width=math.ceil(x.rect.width*f);ins=out=total=0
 for y0 in range(0,height,768):
  y1=min(height,y0+768);clip=fitz.Rect(0,y0/f,x.rect.width,y1/f);a=x.get_pixmap(matrix=mat,clip=clip,colorspace=fitz.csGRAY,alpha=False);b=y.get_pixmap(matrix=mat,clip=clip,colorspace=fitz.csGRAY,alpha=False);assert (a.x,a.y,a.width,a.height)==(b.x,b.y,b.width,b.height)
  pix=np.frombuffer(a.samples,np.uint8).reshape((a.height,a.stride))!=np.frombuffer(b.samples,np.uint8).reshape((b.height,b.stride));rr=np.arange(a.y,a.y+a.height);sel=(rr>=y0)&(rr<y1);pix=pix[sel];rr=rr[sel];xx=(a.x+np.arange(a.width)+.5)/(f*U);yy=(rr+.5)/(f*U);allow=np.zeros(pix.shape,bool)
  for v in rois:allow|=((xx>=v[0])&(xx<=v[2]))[None,:]&((yy>=v[1])&(yy<=v[3]))[:,None]
  ins+=int((pix&allow).sum());out+=int((pix&~allow).sum());total+=pix.size
 assert total==width*height and ins>0 and out==0,(dpi,total,ins,out)
 return {'dpi':dpi,'pixels_total':total,'changed_inside':ins,'changed_outside':out}
def run():
 p=ROOT/f'SPURV-{sid}.pdf';old=ROOT/'old.pdf';st=ROOT/f'SPURV-{sid}.step';assert sha(old)==sha(ROOT/'legacy-replay.pdf');rows=audit_pdf(p,sid)
 with fitz.open(old)as a,fitz.open(p)as b:
  x,y=a[0],b[0];oldv=x.get_drawings();newv=y.get_drawings();assert len(oldv)==len(newv);changed=[i for i,(l,r)in enumerate(zip(oldv,newv))if key(l)!=key(r)];assert set(changed)=={r['path_indexes']['tick']for r in rows}
  ext1=x.get_drawings(extended=True);ext2=y.get_drawings(extended=True);assert len(ext1)==len(ext2);changed_ext=[i for i,(l,r)in enumerate(zip(ext1,ext2))if key(l)!=key(r)];assert len(changed_ext)==len(rows);assert all(ext1[i]['type']==ext2[i]['type']=='s'for i in changed_ext)
  assert [key(t)for t in x.get_texttrace()]==[key(t)for t in y.get_texttrace()];rois=[]
  for r in rows:
   i=r['path_indexes']['tick'];p0,p1=oldv[i]['rect'],newv[i]['rect'];rois.append((min(p0.x0,p1.x0)/U-.6,min(p0.y0,p1.y0)/U-.6,max(p0.x1,p1.x1)/U+.6,max(p0.y1,p1.y1)/U+.6))
  raster=[diff(x,y,dpi,rois)for dpi in (300,600)]
 # Full source-layer glyph screen old and new; never hide pre-existing findings.
 g0=screen(old);g1=screen(p);assert g0['state']==g1['state'] and g0['state']!='UNKNOWN_UNSUPPORTED',(g0,g1);assert g0['all_text_runs']==g1['all_text_runs'] and g0['findings']==g1['findings'],(g0,g1)
 n0,n1=inspect(old),inspect(p);assert n0==n1;l0,l1=audit(old),audit(p);assert l0==l1;w0,w1=width_screen(old),width_screen(p);assert w0['pages']==w1['pages']
 negatives={}
 with tempfile.TemporaryDirectory()as td:
  T=Path(td)
  for mode in ('terminal_old','terminal_old_one','terminal_short','terminal_wrong_side','terminal_long'):
   q=T/(mode+'.pdf');render(st,q,mode)
   if mode=='terminal_old':assert sha(q)==sha(old)
   try:audit_pdf(q,sid)
   except AssertionError as e:negatives[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  for j,r in enumerate(rows):
   x,y=r['tip_mm'];ox,oy=r['outward_vector'];cx,cy=x+1.4*ox,y+1.4*oy;box=fitz.Rect((cx-.35)*U,(cy-.35)*U,(cx+.35)*U,(cy+.35)*U);q=T/f'mask{j}.pdf'
   with fitz.open(p)as d:
    oldv0=d[0].get_drawings();before=d[0].get_pixmap(dpi=1200,clip=box,colorspace=fitz.csGRAY,alpha=False);d[0].draw_rect(box,color=None,fill=(1,1,1),overlay=True);after=d[0].get_pixmap(dpi=1200,clip=box,colorspace=fitz.csGRAY,alpha=False);assert sum(v<128 for v in before.samples)>sum(v<128 for v in after.samples);assert [key(k) for k in oldv0]==[key(k)for k in d[0].get_drawings()[:len(oldv0)]];d.save(q)
   try:audit_pdf(q,sid)
   except AssertionError as e:assert 'actual terminal ink masked'in str(e);negatives[f'actual_partial_mask_{j}']={'rejection':str(e),'retained_vectors':len(oldv0),'dark_before':sum(v<128 for v in before.samples),'dark_after':sum(v<128 for v in after.samples)}
   else:raise AssertionError('false pass mask')
 return {'id':sid,'old_pdf_sha256':sha(old),'new_pdf_sha256':sha(p),'step_sha256':sha(st),'raw_sha256':sha(ROOT/'requirements.json'),'legacy_source_replay_exact':True,'actual_selected_ticks':rows,'only_actual_changed_path_indices':changed,'extended_changed_paths':changed_ext,'identical_other_vectors':len(oldv)-len(changed),'all_text_runs_identical':g1['all_text_runs'],'whole_page_locality':raster,'glyph_old':g0,'glyph_new':g1,'old_new_norm_text_findings':n1,'old_new_font_ratio':l1,'old_new_paper_width':w1,'negatives':negatives,'negative_count':len(negatives),'manufacturing_release_allowed':False,'complete_normative_review':False}
if __name__=='__main__':
 r=run();(ROOT/'terminal-proof.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print('PASS terminal',sid,r['negative_count'],r['glyph_new']['state'],r['all_text_runs_identical'],r['new_pdf_sha256'])
