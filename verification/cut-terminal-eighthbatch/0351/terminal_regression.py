"""Independent actual PDF locality, old replay, 4 source negatives and actual mask, no broad norm claim."""
from pathlib import Path
import hashlib,sys,math,json,tempfile,fitz,numpy as np
from drawing import render
from terminal_tick import audit_pdf,U,ADDRESSES,SHIFTS,xy,line,vertices,sub,dot,add
from pdf_glyph_collision_screen import screen,key
from pdf_text_normcheck import inspect
from pdf_label_font_ratio import audit
from pdf_paper_line_width_screen import screen as width_screen
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def distance_ptseg(p,a,b):
 u=sub(b,a);L=dot(u,u)
 if L<1e-18:return math.dist(p,a)
 t=max(0.,min(1.,dot(sub(p,a),u)/L));return math.dist(p,add(a,u,t))
def segdistance(a,b,c,d):
 v=sub(b,a);w=sub(d,c);den=cross(v,w)
 if abs(den)>1e-12:
  x=cross(sub(c,a),w)/den;y=cross(sub(c,a),v)/den
  if 0<=x<=1 and 0<=y<=1:return 0.
 return min(distance_ptseg(a,c,d),distance_ptseg(b,c,d),distance_ptseg(c,a,b),distance_ptseg(d,a,b))
def segments(dr):
 for it in dr['items']:
  if it[0]=='l':yield tuple(map(xy,it[1:]))
  elif it[0]=='c':
   a,b,c,d=map(xy,it[1:]);pts=[]
   for i in range(25):
    z=i/24;pts.append(tuple((1-z)**3*a[k]+3*(1-z)**2*z*b[k]+3*(1-z)*z*z*c[k]+z**3*d[k]for k in(0,1)))
   yield from zip(pts,pts[1:])
  elif it[0]=='re':
   x=it[1];pts=[xy(x.tl),xy(x.tr),xy(x.br),xy(x.bl),xy(x.tl)];yield from zip(pts,pts[1:])
  elif it[0]=='qu':
   x=it[1];pts=[xy(x.ul),xy(x.ur),xy(x.lr),xy(x.ll),xy(x.ul)];yield from zip(pts,pts[1:])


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
  x,y=a[0],b[0];oldv=x.get_drawings();newv=y.get_drawings();assert len(oldv)==len(newv);changed=[i for i,(l,r)in enumerate(zip(oldv,newv))if key(l)!=key(r)];expected={r['path_indexes']['tick'] for r in rows}|{r['path_indexes'][k] for r,z in zip(rows,SHIFTS[sid]) if z for k in ('head','shaft')};assert set(changed)==expected
  ext1=x.get_drawings(extended=True);ext2=y.get_drawings(extended=True);assert len(ext1)==len(ext2);changed_ext=[i for i,(l,r)in enumerate(zip(ext1,ext2))if key(l)!=key(r)];assert len(changed_ext)==len(expected);assert all(ext1[i]['type']==ext2[i]['type'] and ext1[i]['type']in('s','f')for i in changed_ext)
  assert [key(t)for t in x.get_texttrace()]==[key(t)for t in y.get_texttrace()];rois=[]
  relocation=[]
  for i in sorted(expected):
   p0,p1=oldv[i]['rect'],newv[i]['rect'];rois.append((min(p0.x0,p1.x0)/U-.6,min(p0.y0,p1.y0)/U-.6,max(p0.x1,p1.x1)/U+.6,max(p0.y1,p1.y1)/U+.6))
  for r,z in zip(rows,SHIFTS[sid]):
   ids=r['path_indexes'];u=r['outward_vector'];q=r['tip_mm'];oldq=add(q,u,-z)
   oldh=vertices(oldv[ids['head']]);newh=vertices(newv[ids['head']]);assert len(oldh)==len(newh)==3 and all(math.dist(add(a,u,z),b)<.004 for a,b in zip(oldh,newh))
   olds=line(oldv[ids['shaft']]);news=line(newv[ids['shaft']]);assert all(math.dist(add(a,u,z),b)<.004 for a,b in zip(olds,news))
   oldt=line(oldv[ids['tick']]);newt=line(newv[ids['tick']]);assert all(abs((a[0]-oldq[0])*u[1]-(a[1]-oldq[1])*u[0])<.004 for a in oldt)
   nr=min(abs(dot(sub(a,oldq),u))for a in oldt);assert abs(nr-5)<.004
   # Direct actual finite thick contour clearance against all 0.6mm CAD paths (not full-page thin hatch).
   minsep=1000.;oldsep=1000.;found=None
   for i,dr in enumerate(newv):
    if i in ids.values() or not .49<=(dr.get('width')or 0)/U<=.7:continue
    for a,b in segments(dr):
     v=segdistance(*newt,a,b)
     if v<minsep:minsep=v;found=i
     oldsep=min(oldsep,segdistance(*oldt,a,b))
   assert minsep>=.75,(sid,r['section'],q,minsep,found)
   relocation.append({'section':r['section'],'old_tip_mm':oldq,'new_tip_mm':q,'along_plane_shift_mm':z,'old_tick_contour_centerline_clearance_mm':oldsep,'new_tick_contour_centerline_clearance_mm':minsep,'closest_actual_contour_index':found,'head_and_shaft_translation_exact':True})

  raster=[diff(x,y,dpi,rois)for dpi in (300,600)]
 # Full source-layer glyph screen old and new; never hide pre-existing findings.
 g0=screen(old);g1=screen(p);assert g0['state']==g1['state'] and g0['state']!='UNKNOWN_UNSUPPORTED',(g0,g1);assert g0['all_text_runs']==g1['all_text_runs'] and g0['findings']==g1['findings'],(g0,g1)
 n0,n1=inspect(old),inspect(p);assert n0==n1;l0,l1=audit(old),audit(p);assert l0==l1;w0,w1=width_screen(old),width_screen(p);assert w0['pages']==w1['pages']
 negatives={}
 with tempfile.TemporaryDirectory()as td:
  T=Path(td)
  for mode in ('terminal_old','terminal_old_one','terminal_short','terminal_wrong_side','terminal_long','relocation_missing_shift','relocation_wrong_station'):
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
 return {'id':sid,'old_pdf_sha256':sha(old),'new_pdf_sha256':sha(p),'step_sha256':sha(st),'raw_sha256':sha(ROOT/'requirements.json'),'legacy_source_replay_exact':True,'actual_selected_ticks':rows,'relocation_and_contour_clearance':relocation,'only_actual_changed_path_indices':changed,'extended_changed_paths':changed_ext,'identical_other_vectors':len(oldv)-len(changed),'all_text_runs_identical':g1['all_text_runs'],'whole_page_locality':raster,'glyph_old':g0,'glyph_new':g1,'old_new_norm_text_findings':n1,'old_new_font_ratio':l1,'old_new_paper_width':w1,'negatives':negatives,'negative_count':len(negatives),'manufacturing_release_allowed':False,'complete_normative_review':False}
if __name__=='__main__':
 r=run();(ROOT/'terminal-proof.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print('PASS terminal',sid,r['negative_count'],r['glyph_new']['state'],r['all_text_runs_identical'],r['new_pdf_sha256'])
