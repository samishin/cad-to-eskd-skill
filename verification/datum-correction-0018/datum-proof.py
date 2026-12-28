"""Specific fixed 0018 §6.6 PDF comparison, not general GD&T recognition."""
from pathlib import Path
import tempfile,hashlib,math,json,sys
import fitz,numpy as np
from PIL import Image,ImageDraw
ROOT=Path(__file__).parent;sys.path.insert(0,str(ROOT/'base/scripts'))
from bearing_cup_sheet import drawing,verify
U=72/25.4
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def need(x,m):assert x,m
def close(a,b):return math.dist(a,b)<.035
def pts(dr):
 vv=[]
 if dr['type']!='f' or len(dr['items'])!=3:return []
 for it in dr['items']:
  if it[0]!='l':return []
  for p in it[1:]:
   q=(p.x/U,p.y/U)
   if not any(close(q,r) for r in vv):vv.append(q)
 return vv if len(vv)==3 else []
def tri(dr,exp):
 v=pts(dr);return len(v)==3 and all(any(close(q,p) for p in v) for q in exp)
def line(dr,a,b,w=.24):
 if dr['type']!='s' or abs((dr.get('width') or 0)/U-w)>.005 or len(dr['items'])!=1:return False
 it=dr['items'][0]
 return it[0]=='l' and any(close((u.x/U,u.y/U),a) and close((v.x/U,v.y/U),b) for u,v in [(it[1],it[2]),(it[2],it[1])])
def strip(dr):
 return {k:v for k,v in dr.items() if k!='seqno'}
def ink(p,x,y):
 z=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(*[v*U for v in (x-.08,y-.08,x+.08,y+.08)]),colorspace=fitz.csGRAY)
 return sum(v<128 for v in z.samples)/len(z.samples)
def compare(old,new):
 a,b=fitz.open(old),fitz.open(new);p,q=a[0],b[0]
 oldv=[(254,203),(252.4,206),(255.6,206)];newv=[(254,206),(252.4,203),(255.6,203)]
 da=p.get_drawings(extended=True);db=q.get_drawings(extended=True)
 ra=[strip(z) for z in da if not tri(z,oldv)]
 rb=[strip(z) for z in db if not tri(z,newv) and not line(z,(254,201),(254,203))]
 need(len(da)==len(ra)+1 and len(db)==len(rb)+2,'single triangle replaced, single continuation added')
 need(ra==rb,'every other path and clipping object identical (paint seqno shifted by insertion only)')
 need([strip(z) for z in p.get_texttrace()]==[strip(z) for z in q.get_texttrace()],'all text traces and glyph coordinates exact except shifted paint seqno')
 # Confirm actual old arrow ending at 201 and old detached base, new true collinear continuation and unchanged stem.
 for z in (p,q):
  ds=z.get_drawings()
  need(sum(line(t,(254,81),(254,201)) for t in ds)==1,'original diameter dimension line')
  need(sum(line(t,(270,201),(252,201)) for t in ds)==1,'original diameter extension')
  need(sum(line(t,(254,206),(254,214)) for t in ds)==1,'unchanged frame stem')
  need(sum(tri(t,[(254,201),(253.45,198.3),(254.55,198.3)]) for t in ds)==1,'unchanged diameter arrow')
 old_gap=[ink(p,254,y) for y in (201.25,201.5,202,202.5)]
 new_gap=[ink(q,254,y) for y in (201.25,201.5,202,202.5)]
 need(max(old_gap)<.05 and min(new_gap)>.8,'actual old white gap now connected')
 need(min(ink(q,x,203.6) for x in (253.1,254.9))>.8 and max(ink(q,x,205.4) for x in (253.1,254.9))<.2,'actual black lower base and narrow apex toward frame')
 crops={};roi=fitz.Rect(252*U,200.7*U,256*U,206.3*U)
 for dpi in (300,600):
  z=dpi/72;mat=fitz.Matrix(z,z);outside=inside=0
  pw,ph=p.rect.width,p.rect.height
  for yy in range(0,math.ceil(ph),90):
   clip=fitz.Rect(0,yy,pw,min(yy+90,ph))
   r0=p.get_pixmap(matrix=mat,clip=clip,colorspace=fitz.csGRAY,alpha=False);r1=q.get_pixmap(matrix=mat,clip=clip,colorspace=fitz.csGRAY,alpha=False)
   need((r0.x,r0.y,r0.width,r0.height)==(r1.x,r1.y,r1.width,r1.height),'raster tiles identical geometry')
   diff=np.frombuffer(r0.samples,dtype=np.uint8).reshape(r0.height,r0.width)!=np.frombuffer(r1.samples,dtype=np.uint8).reshape(r1.height,r1.width)
   tot=int(diff.sum());a0=max(0,math.floor(roi.x0*z)-r0.x);a1=min(r0.width,math.ceil(roi.x1*z)-r0.x);b0=max(0,math.floor(roi.y0*z)-r0.y);b1=min(r0.height,math.ceil(roi.y1*z)-r0.y)
   inn=int(diff[b0:b1,a0:a1].sum()) if a0<a1 and b0<b1 else 0;outside+=tot-inn;inside+=inn
  need(outside==0 and inside>0,('actual raster only local triangle',dpi,inside,outside));crops[dpi]={'inside_pixels':inside,'outside_pixels':outside}
 canvas=Image.new('RGB',(800,530),'white');draw=ImageDraw.Draw(canvas)
 for k,pg in enumerate((p,q)):
  z=pg.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(*[v*U for v in (246,195,265,223)]),colorspace=fitz.csGRAY);im=Image.frombytes('L',(z.width,z.height),z.samples);im.thumbnail((340,490));canvas.paste(im,(k*400+(400-im.width)//2,32));draw.text((k*400+30,8),'BEFORE' if k==0 else 'AFTER',fill='black')
 canvas.save(ROOT/'datum-comparison.png')
 return {'only_triangle_replaced_and_collinear_2mm_extension_added':True,'all_other_paths_clips_text_positions_identical':True,'old_gap_dark_fractions':old_gap,'new_gap_dark_fractions':new_gap,'raster':crops,'roi_mm':[252,200.7,256,206.3]}
def main():
 g=json.loads((ROOT/'geometry.json').read_text());pdf=ROOT/'base/examples/bearing-cup/drawing.pdf';old=ROOT/'old.pdf';r=compare(old,pdf);rejected={}
 with tempfile.TemporaryDirectory() as td:
  t=Path(td);fresh=t/'repeat.pdf';meta=drawing(fresh,g);need(sha(fresh)==sha(pdf),'exact fresh replay');result=verify(fresh,g,meta)
  for mode in ('legacy_detached','detached','inverted'):
   f=t/(mode+'.pdf');drawing(f,g,datum_mutation=mode)
   if mode=='legacy_detached':need(sha(f)==sha(old),'old exact byte replay')
   try:verify(f,g,meta)
   except ValueError as e:need(str(e).startswith('PDF_DATUM_TARGET:'),str(e));rejected[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
  for mode,bb in [('masked_bridge',(253.7,201.3,254.3,202.7)),('masked_triangle',(252.2,203.2,255.8,205.7)),('masked_stem',(253.7,207.5,254.3,213.5))]:
   f=t/(mode+'.pdf')
   with fitz.open(pdf) as doc:
    doc[0].draw_rect(fitz.Rect(*[v*U for v in bb]),fill=(1,1,1),color=None,overlay=True);doc.save(f)
   try:verify(f,g,meta)
   except ValueError as e:need(str(e).startswith('PDF_DATUM_TARGET:'),str(e));rejected[mode]=str(e)
   else:raise AssertionError('FALSE PASS '+mode)
 r.update({'status':'passed','old_pdf_sha256':sha(old),'new_pdf_sha256':sha(pdf),'rejected':rejected,'fresh_exact_pdf_replay':True,'verified':result,'manufacturing_release_allowed':False})
 (ROOT/'datum-proof.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print({k:v for k,v in r.items() if k!='verified'})
if __name__=='__main__':main()
