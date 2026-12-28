"""Selected horizontal filled dimension arrows, physical PDF paper mm.
The declaration of dimension role and tip address must be independently bound.
Figure 25 of GOST 2.307-2011: 2.5 mm minimum, approximate 20°; uniformity
thresholds below are explicit project diagnostics, not GOST numerical limits.
"""
from __future__ import annotations
import math, hashlib
from pathlib import Path
import fitz
U=72/25.4
EPS=.035

def xy(p):return (p.x/U,p.y/U)
def triangles(page):
 for idx,d in enumerate(page.get_drawings()):
  if d.get('fill') is None or max(d['fill'])>.10 or d.get('fill_opacity',1)!=1 or len(d['items']) not in (2,3) or any(t[0]!='l' for t in d['items']):continue
  pts=[]
  for t in d['items']:
   for q in t[1:]:
    p=xy(q)
    if not any(math.dist(q0,p)<.005 for q0 in pts):pts.append(p)
  if len(pts)==3:yield idx,pts

def raster_coverage(page,pts,tip,sign,length):
 # Filled triangle only; erode by .06 mm to avoid antialias and numerical edge effects.
 # This project's single-page flat PDF raster witness is not a universal PDF verifier.
 x0,y0=min(x for x,y in pts),min(y for x,y in pts);x1,y1=max(x for x,y in pts),max(y for x,y in pts)
 factor=10;pix=page.get_pixmap(matrix=fitz.Matrix(factor,factor),clip=fitz.Rect(x0*U,y0*U,x1*U,y1*U),colorspace=fitz.csGRAY,alpha=False)
 signed=(pts[1][0]-pts[0][0])*(pts[2][1]-pts[0][1])-(pts[1][1]-pts[0][1])*(pts[2][0]-pts[0][0]);sg=1 if signed>0 else -1
 edges=[]
 for a,b in zip(pts,pts[1:]+pts[:1]):
  dx,dy=b[0]-a[0],b[1]-a[1];L=math.hypot(dx,dy)
  if L<=.001:return 0,0,0,{}
  edges.append((a,dx,dy,L))
 total=dark=0; bins={f'{side}_{band}':[0,0] for side in ('upper','lower') for band in ('mid','base')}
 for j in range(pix.height):
  y=(pix.y+j+.5)/(factor*U)
  for i in range(pix.width):
   x=(pix.x+i+.5)/(factor*U)
   if all(sg*(dx*(y-a[1])-dy*(x-a[0]))/L>=.06 for a,dx,dy,L in edges):
    ink=pix.samples_mv[j*pix.stride+i]<140;total+=1;dark+=ink
    depth=(tip[0]-x)*sign/length
    if abs(y-tip[1])>.16 and .4<=depth<.91:
     side='upper' if y<tip[1] else 'lower';band='mid' if depth<.65 else 'base';q=bins[f'{side}_{band}'];q[0]+=int(ink);q[1]+=1
 return dark,total,dark/total if total else 0,{k:{'dark':d,'total':n,'fraction':d/n if n else 0} for k,(d,n) in bins.items()}

def observe(page,tip,sign,pts_all):
 matches=[]
 for idx,pts in pts_all:
  hit=[p for p in pts if math.dist(p,tip)<=EPS]
  if len(hit)!=1:continue
  b=[p for p in pts if p!=hit[0]];a=hit[0]
  if abs(b[0][0]-b[1][0])>EPS or not min(b[0][1],b[1][1])<a[1]<max(b[0][1],b[1][1]):continue
  l=sign*(a[0]-(b[0][0]+b[1][0])/2);w=abs(b[0][1]-b[1][1]);offset=abs((b[0][1]+b[1][1])/2-a[1])
  if l<=0 or w<=0:continue
  ang=math.degrees(math.atan2(abs(b[0][1]-a[1]),l)+math.atan2(abs(b[1][1]-a[1]),l))
  dark,total,coverage,bins=raster_coverage(page,pts,a,sign,l)
  matches.append({'path_index':idx,'length_mm':l,'width_mm':w,'included_angle_deg':ang,'base_offset_mm':offset,'raster_dark':dark,'raster_interior':total,'raster_coverage':coverage,'wing_bins':bins,'visible':total>=20 and coverage>=.98 and all(q['total']>=5 and q['fraction']>=.95 for q in bins.values())})
 return matches

def verify(path,decl):
 if not isinstance(decl,dict) or decl.get('scope')!='addressed-horizontal-filled-dimension-arrows':raise ValueError('unsupported arrow roles')
 if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=decl.get('pdf_sha256'):raise ValueError('stale PDF declaration')
 specs=decl.get('arrows')
 if not isinstance(specs,list) or not specs:raise ValueError('missing arrow declaration')
 for i in specs:
  if not isinstance(i,dict) or not isinstance(i.get('id'),str) or not i['id'].strip() or type(i.get('sign')) is not int or i['sign'] not in (-1,1) or not isinstance(i.get('tip_mm'),list) or len(i['tip_mm'])!=2 or any(type(v) not in (int,float) or not math.isfinite(v) for v in i['tip_mm']):raise ValueError('invalid arrow address')
 ids=[i['id'] for i in specs]
 if len(set(ids))!=len(ids):raise ValueError('duplicate arrow role')
 if len({(tuple(i['tip_mm']),i['sign']) for i in specs})!=len(specs):raise ValueError('duplicate arrow address')
 rows=[]; seen=set()
 with fitz.open(path) as d:
  if len(d)!=1 or d[0].rotation!=0:raise ValueError('unsupported page')
  p=d[0];ts=list(triangles(p))
  for i in specs:
   m=observe(p,tuple(i['tip_mm']),i['sign'],ts)
   issues=[]
   if len(m)!=1:issues.append('MISSING_OR_AMBIGUOUS_FILLED_TRIANGLE');rows.append({'id':i['id'],'issues':issues});continue
   a=m[0]
   if a['path_index'] in seen:issues.append('PHYSICAL_TRIANGLE_REUSED')
   seen.add(a['path_index'])
   if not a['visible']:issues.append('ARROW_FILL_NOT_VISIBLE')
   if a['length_mm']<2.499:issues.append('BELOW_FIG25_MIN_LENGTH')
   elif a['length_mm']<2.5-.0001:issues.append('FIG25_BORDER_NUMERIC_REVIEW')
   if a['base_offset_mm']>EPS:issues.append('ASYMMETRIC_TRIANGLE_REVIEW')
   rows.append({'id':i['id'],**{k:round(v,5) if type(v) is float else v for k,v in a.items()},'issues':issues})
 measured=[a for a in rows if 'length_mm' in a]
 review=[]
 if measured:
  length_range=max(a['length_mm'] for a in measured)-min(a['length_mm'] for a in measured)
  angle_range=max(a['included_angle_deg'] for a in measured)-min(a['included_angle_deg'] for a in measured)
  # Explicit house-screen criteria; not a claimed normative pass threshold.
  if length_range>.30:review.append('PROJECT_LENGTH_UNIFORMITY_REVIEW')
  if angle_range>4:review.append('PROJECT_ANGLE_UNIFORMITY_REVIEW')
  if any(abs(a['included_angle_deg']-20)>6 for a in measured):review.append('PROJECT_APPROX_ANGLE_REVIEW')
 else:length_range=angle_range=None
 return {'scope':'selected addressed arrows, not all PDF arrows or full conformity','selected':len(rows),'rows':rows,'length_spread_mm':length_range,'angle_spread_deg':angle_range,'style_review':review,'selected_screen_clear':not review and all(not a['issues'] for a in rows),'manufacturing_release_allowed':False}

def from_terminators(path,manifest):
 if manifest.get('pdf_sha256')!=hashlib.sha256(Path(path).read_bytes()).hexdigest():raise ValueError('stale terminator manifest')
 arrows=[]
 for s in manifest['specifications']:
  k=s['kind'];y=s['y']
  if k=='broken_diameter': ls=[(s['center']+s['side']*s['radius'],s['side'])]
  elif k=='external_step':ls=list(zip(s['ends'],(1,-1)))
  elif k=='broken_object_length':ls=list(zip(s['ends'],(-1,1)))
  else:raise ValueError('unsupported kind')
  arrows.extend({'id':s['target_id']+f'/{i+1}','tip_mm':[x,y],'sign':t} for i,(x,t) in enumerate(ls))
 return {'scope':'addressed-horizontal-filled-dimension-arrows','pdf_sha256':manifest['pdf_sha256'],'arrows':arrows}
