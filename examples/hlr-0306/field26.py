"""Vector/raster verifier for the optional-but-selected Form1 field26 contract."""
import fitz,sys,pathlib,hashlib,json,numpy as np
U=72/25.4
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ttext(t):return ''.join(chr(c[0]) for c in t['chars'])
def check(page,designation,*,portrait_a4=False,required=True):
 w,h=page.rect.width/U,page.rect.height/U
 landscape=w>h; a4=abs(w-210)<.15 and abs(h-297)<.15
 if not landscape and not a4:box=(w-19,5,w-5,75);dr=(0.,-1.)
 else:box=(20,5,90,19);dr=(-1.,0.)
 grid=[]
 for p in page.get_drawings():
  if p.get('type')=='s' and len(p['items'])==1 and p['items'][0][0]=='re' and all(abs(v/U-a)<.06 for v,a in zip(p['rect'],box)):grid.append(p)
 if not grid:
  if required:raise ValueError('FIELD26_GRID')
  return {'status':'NOT_OBSERVED'}
 if len(grid)!=1:raise ValueError('FIELD26_GRID')
 trs=page.get_texttrace()
 def contained(t,b):
  a,c,d,e=(v/U for v in t['bbox']);return b[0]+.3<a<d<b[2]-.3 and b[1]+.3<c<e<b[3]-.3
 graph2=(w-125,h-60,w-15,h-45)
 lower=[t for t in trs if contained(t,graph2) and ttext(t)==designation and t['dir']==(1.,0.)]
 if len(lower)!=1:raise ValueError('FIELD2_IDENTITY')
 upper=[t for t in trs if contained(t,box)]
 # Include partial overlaps, not just fully contained text.
 region=fitz.Rect(*(v*U for v in box));touch=[t for t in trs if not (fitz.Rect(t['bbox'])&region).is_empty]
 if any(t not in upper for t in touch):raise ValueError('FIELD26_COLLISION')
 if not upper:raise ValueError('FIELD26_EMPTY')
 if len(upper)!=1 or ttext(upper[0])!=designation:raise ValueError('FIELD26_IDENTITY')
 t=upper[0]
 if t['dir']!=dr:raise ValueError('FIELD26_ANGLE')
 for c in t['chars']:
  if chr(c[0]).isspace():continue
  p=page.get_pixmap(matrix=fitz.Matrix(6,6),clip=fitz.Rect(c[3]),colorspace=fitz.csGRAY)
  if sum(v<150 for v in p.samples)<3:raise ValueError('FIELD26_MASK')
 return {'status':'CHECKED','paper_mm':[w,h],'bbox_mm':[v/U for v in t['bbox']],'dir':dr,'text':designation,'glyphs':len(t['chars'])}
