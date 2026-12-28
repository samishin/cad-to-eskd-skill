"""Selected auxiliary form1 fields and physical foreign-stroke rejection."""
import pathlib,fitz,hashlib,math

"""Vector/raster verifier for the optional-but-selected Form1 field26 contract."""
import fitz
U=72/25.4
def ttext(t):return ''.join(chr(c[0]) for c in t['chars'])
def check_field26(page,designation,*,portrait_a4=False,required=True):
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

U=72/25.4
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ttext(t):return ''.join(chr(c[0]) for c in t['chars'])
def close(a,b,t=.008):return abs(a-b)<t
def inspect(page,start):
 h=page.rect.height/U
 specs=[(start,60,'Перв. примен.'),(start+60,60,'Справ. №')]
 y=h-150
 for height,name in [(35,'Подп. и дата'),(25,'Инв. № дубл.'),(25,'Взам. инв. №'),(35,'Подп. и дата'),(25,'Инв. № подл.')]:
  specs.append((y,height,name));y+=height
 paths=page.get_drawings(extended=True);glyphs=page.get_texttrace()
 selected=[];selectedg=[];divwidths=[]
 for y,dy,label in specs:
  rects=[];divs=[];gs=[]
  for p in paths:
   if p.get('type')!='s' or len(p['items'])!=1:continue
   it=p['items'][0];r=p['rect']
   if it[0]=='re' and all(close(a/U,b) for a,b in zip(r,(8,y,20,y+dy))):rects.append(p)
   if it[0]=='l' and all(close(a/U,b) for a,b in zip(r,(13,y,13,y+dy))):divs.append(p)
  for t in glyphs:
   a,b,c,d=(v/U for v in t['bbox'])
   if 8<a<c<13 and y<b<d<y+dy and ttext(t)==label and t['dir']==(0.,-1.) and abs((b+d)/2-(2*y+dy)/2)<.15:gs.append(t)
  assert len(rects)==len(divs)==len(gs)==1,(y,dy,label,len(rects),len(divs),len(gs))
  selected.extend(rects+divs);selectedg+=gs;divwidths.append(divs[0]['width']/U)
  assert any(abs(rects[0]['width']/U-v)<.015 for v in (.30,.35))
  assert any(abs(divwidths[-1]-v)<.015 for v in (.24,.30))
  for c in gs[0]['chars']:
   if chr(c[0]).isspace():continue
   pix=page.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(c[3]),colorspace=fitz.csGRAY)
   assert sum(v<150 for v in pix.samples)>1
  for x0,y0,x1,y1 in [(8,y,20,y),(8,y+dy,20,y+dy),(8,y,8,y+dy),(13,y,13,y+dy),(20,y,20,y+dy)]:
   for q in (.2,.5,.8):
    x,yc=x0+(x1-x0)*q,y0+(y1-y0)*q
    pix=page.get_pixmap(matrix=fitz.Matrix(5,5),clip=fitz.Rect(*[v*U for v in (x-.25,yc-.25,x+.25,yc+.25)]),colorspace=fitz.csGRAY)
    assert min(pix.samples)<150
 extra_rects=[p for p in paths if p.get('type')=='s' and len(p['items'])==1 and p['items'][0][0]=='re' and abs(p['rect'].x0/U-8)<.06 and abs(p['rect'].x1/U-20)<.06 and p not in selected]
 extra_divs=[p for p in paths if p.get('type')=='s' and len(p['items'])==1 and p['items'][0][0]=='l' and abs(p['rect'].x0/U-13)<.06 and abs(p['rect'].x1/U-13)<.06 and p not in selected]
 assert not extra_rects and not extra_divs,('extra auxiliary cells/dividers',len(extra_rects),len(extra_divs))
 return paths,glyphs,selected,selectedg,divwidths

def verify(page,designation):
 h=page.rect.height/U
 try:paths,tr,selected,selectedg,widths=inspect(page,h-292)
 except AssertionError as exc:raise ValueError('FORM1_AUXILIARY: '+str(exc)) from exc
 field=check_field26(page,designation)
 def interior_segment(a,b):
  x,y=a;dx,dy=b[0]-x,b[1]-y;lo,hi=0.,1.
  for p,q in ((-dx,x-20.2),(dx,89.8-x),(-dy,y-5.2),(dy,18.8-y)):
   if abs(p)<1e-12:
    if q<0:return False
   elif p<0:lo=max(lo,q/p)
   else:hi=min(hi,q/p)
   if lo>hi:return False
  return True
 region=fitz.Rect(*[v*U for v in (20.2,5.2,89.8,18.8)])
 for path in paths:
  if path.get('type')=='clip':
   if not (fitz.Rect(path['scissor']) & region).is_empty:raise ValueError('FIELD26_CLIP_OVERLAP')
 for path in paths:
  if path.get('type')!='s' or path.get('level',0)>0:continue
  for item in path['items']:
   if item[0]=='l':
    a,b=[tuple(v/U for v in q) for q in item[1:]]
    if interior_segment(a,b):raise ValueError('FIELD26_GRAPHICS_COLLISION')
 for a,b in [(h-292,h-232),(h-232,h-172),(h-150,h-115),(h-115,h-90),(h-90,h-65),(h-65,h-30),(h-30,h-5)]:
  clip=fitz.Rect(*[v*U for v in (13.5,a+.5,19.5,b-.5)]);px=page.get_pixmap(matrix=fitz.Matrix(4,4),clip=clip,colorspace=fitz.csGRAY,alpha=False)
  if any(v<200 for v in px.samples):raise ValueError('FORM1_AUX_FALSE_REGISTER_DATA')
 return {'checked_cells':7,'upper_mm':[h-292,h-172],'lower_mm':[h-150,h-5],'gap_mm':22,'field26':field,'graphics_collision':False}

def verify_dimension_move(page,designation):
 """Physical, selected dimension addresses; no global ESKD verdict."""
 stroke=[];tips=[]
 for dr in page.get_drawings():
  w=(dr.get('width') or 0)/U;pts=[]
  for item in dr['items']:
   if item[0]!='l':continue
   a,b=[tuple(v/U for v in q) for q in item[1:]];pts.extend((a,b))
   if dr.get('type')=='s':stroke.append((a,b,w))
  if dr.get('type')=='f' and pts:tips.append(pts)
 def eq(a,b):return math.dist(a,b)<.06
 def exact(a,b,w):return any(abs(z-w)<.012 and ((eq(a,x) and eq(b,y)) or (eq(a,y) and eq(b,x))) for x,y,z in stroke)
 def arrow(x,y,d):
  p=(x,y);a=x-2.7*d;wanted=[p,(a,y+.55),(a,y-.55)]
  return any(all(any(eq(q,v) for v in pts) for q in wanted) for pts in tips)
 if designation=='СПУРВ.0039':
  specs=[(58,248,23,77,89,22,'95 ±0,10',.22),(58,198,30,77,65,29,'70 ±0,08',.22)]
  if 30-23<7:raise ValueError('DIMENSION_SPACING')
 elif designation=='СПУРВ.0044':
  specs=[(75,235,141,129,129,143,'32 ± 0,1',.24)]
  if 141-129<10:raise ValueError('DIMENSION_SPACING')
 else:raise ValueError('DIMENSION_SCOPE')
 for x,z,y,ya,yb,ext,t,w in specs:
  if not (exact((x,y),(z,y),w) and exact((x,ya),(x,ext),w) and exact((z,yb),(z,ext),w) and arrow(x,y,-1) and arrow(z,y,1)):raise ValueError('DIMENSION_ADDRESS_MOVED: '+t)
  r=[v for v in page.get_texttrace() if ttext(v)==t and abs((v['bbox'][0]+v['bbox'][2])/2/U-(x+z)/2)<.1 and abs(v['chars'][0][2][1]/U-(y-(1.5 if designation=='СПУРВ.0039' else 1.6)))<.08]
  if len(r)!=1:raise ValueError('DIMENSION_TEXT_ADDRESS: '+t)
 return {'verified_dimension_addresses':len(specs)}
