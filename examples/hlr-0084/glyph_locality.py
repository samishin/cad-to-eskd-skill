"""Specific three local readability findings; physical before/after, no certification."""
from pathlib import Path
import math,hashlib,json,tempfile
import fitz,numpy as np
from drawing import render,U
from pdf_glyph_collision_screen import screen
BOXES={'mount_pitch':(267,242,275,277),'left_fit_axis':(427,62.2,433,63.8),'mount_label':(354,281,414,289)}
RA={'left_ra':(341,62,405,81),'right_ra':(462,52,545,63),'counterbore_ra':(483,85,545,117),'general_ra':(518,7,589,25)}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def raster(p,box,dpi=600):
 z=p.get_pixmap(dpi=dpi,clip=fitz.Rect(*[v*U for v in box]),colorspace=fitz.csGRAY,alpha=False)
 return np.frombuffer(z.samples,dtype=np.uint8).reshape((z.height,z.stride)).copy()
def trace(d):
 return [{k:repr(v) for k,v in x.items() if k!='seqno'} for x in d.get_texttrace()]
def path(d):
 return [{k:repr(v) for k,v in x.items() if k!='seqno'} for x in d.get_drawings(extended=True)]
def local_address(page):
 def mm(a):return tuple(v/U for v in a)
 def line(a,b):
  for d in page.get_drawings():
   if not .17<=(d.get('width') or 0)/U<=.32:continue
   for it in d['items']:
    if it[0]=='l' and (math.dist(mm(it[1]),a)<.08 and math.dist(mm(it[2]),b)<.08 or math.dist(mm(it[2]),a)<.08 and math.dist(mm(it[1]),b)<.08):return True
  return False
 def text(t,box,exact_count=1):
  hits=[]
  for r in page.get_texttrace():
   if ''.join(chr(c[0]) for c in r['chars'])==t and fitz.Rect(*[v*U for v in box]).contains(fitz.Rect(r['bbox'])):hits.append(r)
  assert len(hits)==exact_count,(t,box,'wrong annotation location')
  return hits
 text('40±0,1',(267,243,275,257))
 text('4 отв. ⌀9±0,1',(383,280,411,288))
 assert line((377,287),(412,287)),'mount label unbound to dimension extension'
 # The local interruption must preserve actual vector axis strokes on both sides.
 assert line((419.073,63),(426.891,63)) and line((432.4,63),(438.909,63)),'axis pause missing, displaced or excessive'
 for d in page.get_drawings():
  if not .17<=(d.get('width') or 0)/U<=.23:continue
  for it in d['items']:
   if it[0]!='l':continue
   a,b=mm(it[1]),mm(it[2])
   if abs(a[1]-63)<.035 and abs(b[1]-63)<.035:
    lo,hi=sorted([a[0],b[0]]);assert hi<=427 or lo>=432.35,'centerline ink crosses fit label'
 return {'addresses':{'mount_pitch_mm':[[274,229],[274,309]],'mount_pitch_label_center_mm':250,'left_fit_axis_clear_mm':[426.9,432.4],'mount_bore_mm':[[359,287],[377,287]],'external_text_extension_mm':[[377,287],[412,287]]}}
def verify_visual(pdf):
 result=screen(pdf)
 assert result['state']=='NO_SELECTED_INK_OVERLAP' and result['all_text_runs']==80 and not result['findings'],('physical glyph overlap or unsupported/hidden content',result.get('state'),result.get('findings'))
 return result
def compare(step,pdf,old,out):
 with tempfile.TemporaryDirectory() as td:
  reproduction=Path(td)/'old.pdf';render(step,reproduction,'legacy_datum:glyph_old_all')
  assert sha(reproduction)==sha(old),'original accepted leaf must reproduce byte exact'
 with fitz.open(str(pdf)) as nd,fitz.open(str(old)) as od:
  n,o=nd[0],od[0];assert n.rect==o.rect
  a,b=trace(n),trace(o);assert len(a)==len(b)==80
  changed=[i for i,(p,q) in enumerate(zip(a,b)) if p!=q]
  assert len(changed)==2,changed
  # The left-fit correction takes no text, contour, dimension line, or roughness stroke with it.
  from collections import Counter
  pa,pb=Counter(map(str,path(n))),Counter(map(str,path(o)))
  add=list((pa-pb).elements());drop=list((pb-pa).elements())
  assert len(add)==2 and len(drop)==2,(len(add),len(drop)) # one truncation, one added extension; one dot removed
  dpi=180;aa=n.get_pixmap(dpi=dpi,colorspace=fitz.csGRAY,alpha=False);bb=o.get_pixmap(dpi=dpi,colorspace=fitz.csGRAY,alpha=False)
  x=np.frombuffer(aa.samples,dtype=np.uint8).reshape((aa.height,aa.stride));y=np.frombuffer(bb.samples,dtype=np.uint8).reshape((bb.height,bb.stride));diff=x!=y;total=int(diff.sum())
  for box in BOXES.values():
   x0,y0=[math.floor(v*dpi/25.4) for v in box[:2]];x1,y1=[math.ceil(v*dpi/25.4) for v in box[2:]];diff[y0:y1+1,x0:x1+1]=False
  assert not diff.any(),'nonapproved pixel differences'
  clear={}
  for k,box in RA.items():
   r,s=raster(n,box),raster(o,box);assert np.array_equal(r,s),('Ra zone changed',k);clear[k]={'pixels':int(r.size),'sha256_gray':hashlib.sha256(r.tobytes()).hexdigest()}
  for k,box in BOXES.items():
   for name,page in [('before',o),('after',n)]:
    z=page.get_pixmap(dpi=300,clip=fitz.Rect(*[v*U for v in box]));z.save(str(Path(out)/(k+'-'+name+'.png')))
  return {'old_pdf_sha256':sha(old),'new_pdf_sha256':sha(pdf),'old_replay_exact':True,'changed_text_spans':changed,'vector_paths_added':len(add),'vector_paths_removed':len(drop),'changed_pixels_180dpi':total,'nonlocal_pixel_differences':0,'unchanged_roughness_regions_600dpi':clear,'addresses':local_address(n),'glyph_before':screen(old),'glyph_after':verify_visual(pdf)}
if __name__=='__main__':
 from geometry import ROOT
 print(json.dumps(compare(ROOT/'SPURV-0084.step',ROOT.parents[1]/'original/SPURV-0084.pdf',ROOT.parents[1]/'verification/0084-roughness-accepted.pdf',ROOT.parents[1]/'verification/locality-crops'),indent=2,ensure_ascii=False))
