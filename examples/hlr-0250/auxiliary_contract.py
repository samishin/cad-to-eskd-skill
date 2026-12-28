"""Selected auxiliary form1 fields and physical foreign-stroke rejection."""
import fitz,hashlib,pathlib
from field26_contract import check as check_field26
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
 paths,tr,selected,selectedg,widths=inspect(page,h-292)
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
 return {'checked_cells':7,'upper_mm':[h-292,h-172],'lower_mm':[h-150,h-5],'gap_mm':22,'field26':field,'graphics_collision':False}
