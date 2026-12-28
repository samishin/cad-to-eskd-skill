"""Conservative proof that a simple Cyrillic cut label is a table reference,
not the actual heading of an image. Only the literal column header, enclosing
physical rule geometry, rendered rules and an independent larger matching
heading outside the column qualify. Unknown is never suppressed.
"""
import re,math
import fitz
U=72/25.4
SIMPLE=re.compile(r'([А-Я])[-–]\1')
HEADER={'Разрез','Сечение','Глубины','Разрез/сечение'}
def plain(t):return t.strip().replace('–','-')
def _spans(p):
 return [s for b in p.get_text('dict')['blocks'] if b['type']==0 for l in b['lines'] for s in l['spans']]
def _lines(p):
 h=[];v=[]
 for d in p.get_drawings():
  if d.get('color') is None or max(d['color'])>.12 or not .1<d.get('width',0)/U<.55:continue
  for z in d['items']:
   if z[0]!='l':continue
   a,b=[tuple(q/U for q in t) for t in z[1:]]
   if abs(a[1]-b[1])<.025 and abs(a[0]-b[0])>5:h.append((a[1],min(a[0],b[0]),max(a[0],b[0])))
   if abs(a[0]-b[0])<.025 and abs(a[1]-b[1])>5:v.append((a[0],min(a[1],b[1]),max(a[1],b[1])))
 return h,v

def reference_witness(p,label,bbox,size=None):
 if not SIMPLE.fullmatch(label.strip()):return None
 box=[q/U for q in bbox];x,y,X,Y=box;ss=_spans(p)
 candidates=[s for s in ss if s['text'].strip() in HEADER and s['bbox'][3]/U<y and y-s['bbox'][3]/U<65 and abs((s['bbox'][0]+s['bbox'][2])/2/U-(x+X)/2)<12]
 if not candidates:return None
 H,V=_lines(p)
 for head in candidates:
  hx,hy,hX,hY=[q/U for q in head['bbox']];lo=min(x,hx);hi=max(X,hX)
  left=[q for q in V if q[0]<lo-.1 and lo-q[0]<65 and q[1]<hy and q[2]>Y];right=[q for q in V if q[0]>hi+.1 and q[0]-hi<65 and q[1]<hy and q[2]>Y]
  if not left or not right:continue
  L=max(left,key=lambda z:z[0]);R=min(right,key=lambda z:z[0]);l,r=L[0],R[0]
  if not 10<r-l<120:continue
  rules=[u for u in H if u[1]<=l+.05 and u[2]>=r-.05 and u[0]>=max(L[1],R[1])-.05 and u[0]<=min(L[2],R[2])+.05]
  def bracket(a,b):
   top=[q[0] for q in rules if q[0]<a-.05];bottom=[q[0] for q in rules if q[0]>b+.05]
   if not top or not bottom:return None
   t=max(top);B=min(bottom)
   return (t,B) if 5<B-t<30 else None
  hr=bracket(hy,hY);rr=bracket(y,Y)
  if hr is None or rr is None or hr[1]>rr[0]+.05:continue
  # Actual heading outside the physical column, same Cyrillic label at a larger font.
  ref=plain(label);dim_size=size if size is not None else head['size']
  headings=[]
  for s in ss:
   t=plain(s['text']);a,b,c,d=[v/U for v in s['bbox']]
   if (t==ref or t.startswith(ref+' (')) and (c<l or a>r or d<hr[0] or b>rr[1]) and s['size']>1.5*dim_size:
    px=p.get_pixmap(matrix=fitz.Matrix(4,4),clip=fitz.Rect(*s['bbox']),colorspace=fitz.csGRAY,alpha=False)
    if sum(v<120 for v in px.samples)>15:headings.append([a,b,c,d])
  if not headings:continue
  clip=fitz.Rect((l-.5)*U,(hr[0]-.5)*U,(r+.5)*U,(rr[1]+.5)*U);sc=4
  pix=p.get_pixmap(matrix=fitz.Matrix(sc,sc),clip=clip,colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
  def dark(a,b):
   xx,yy=round(a*U*sc)-pix.x,round(b*U*sc)-pix.y
   return any(0<=xx+dx<pix.width and 0<=yy+dy<pix.height and buf[(yy+dy)*pix.stride+xx+dx]<160 for dx in (-2,-1,0,1,2) for dy in (-2,-1,0,1,2))
  pts=[(l+(r-l)*k/12,t) for t in set((*hr,*rr)) for k in range(1,12)]
  pts +=[(v,hr[0]+(rr[1]-hr[0])*k/16) for v in (l,r) for k in range(1,16)]
  if not all(dark(a,b) for a,b in pts):continue
  # Require glyph-region ink independently of borders. Margins around the
  # glyph boxes cannot overlap grid strokes according to bracket above.
  def ink_inside(B):
   a,b,c,d=B;xs=range(math.ceil(a*U*sc)-pix.x,math.floor(c*U*sc)-pix.x);ys=range(math.ceil(b*U*sc)-pix.y,math.floor(d*U*sc)-pix.y)
   return sum(buf[yy*pix.stride+xx]<120 for yy in ys for xx in xs if 0<=xx<pix.width and 0<=yy<pix.height)>15
  if not ink_inside(box) or not ink_inside((hx,hy,hX,hY)):continue
  return {'classification':'confirmed_table_reference_not_image_label','column_header':head['text'].strip(),'column_x_mm':[round(l,3),round(r,3)],'header_row_y_mm':[round(q,3) for q in hr],'reference_row_y_mm':[round(q,3) for q in rr],'matching_heading_bbox_mm':[[round(t,3) for t in q] for q in headings],'rendered_rule_samples':len(pts),'scope':'not full normative or glyph visibility review'}
 return None
