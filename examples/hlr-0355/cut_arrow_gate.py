"""Addressed filled sight/cut arrows, paper mm, strict selected physical scope.
ГОСТ 2.305-2008 §5.8 Fig14 is direct for sight; for cut style its application
is an explicitly adopted engineering convention, not a quoted numeric cut rule.
Cut tick positioning §6.5 is direct for cuts. No dimension arrow validation.
Caller supplies independently authorized target manifest SHA; not CAD recognition.
"""
from pathlib import Path
import math,hashlib,json
import fitz
U=72/25.4
EPS=.035
SCOPE='selected-filled-sight-and-cut-arrows-v1'
CONVENTION='cut-adopts-fig14-geometry'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def need(x,msg):
 if not x:raise ValueError(msg)
def vec(p):return isinstance(p,list) and len(p)==2 and all(type(x) in (float,int) and math.isfinite(x) for x in p)
def near(a,b):return math.dist(a,b)<EPS
def unit(v):
 n=math.hypot(*v);need(.999<=n<=1.001,'direction must be unit');return tuple(x/n for x in v)
def xy(p):return p.x/U,p.y/U
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def add(a,b,k=1):return tuple(x+k*y for x,y in zip(a,b))
def black_fill(d):return d.get('fill')==(0.,0.,0.) and d.get('fill_opacity',1)==1 and d.get('dashes') in (None,'[] 0')
def black_line(d):return d.get('color')==(0.,0.,0.) and d.get('stroke_opacity',1)==1 and d.get('dashes') in (None,'[] 0')
def vertices(d):
 if len(d['items']) not in (2,3) or any(t[0]!='l' for t in d['items']):return []
 v=[]
 for t in d['items']:
  for p in t[1:]:
   x=xy(p)
   if not any(math.dist(x,y)<.005 for y in v):v.append(x)
 return v if len(v)==3 else []

def raster(page,points,inside,band,margin=.1):
 # Render targeted ROI at 720 dpi. Exclude eroded edges at .06mm so anti-alias
 # and sub-pixel geometry are not confused with visible ink. Tiny masks within
 # excluded boundaries are unknown; this is not complete vector paint analysis.
 factor=10; x0=min(x for x,y in points)-margin;y0=min(y for x,y in points)-margin;x1=max(x for x,y in points)+margin;y1=max(y for x,y in points)+margin
 pix=page.get_pixmap(matrix=fitz.Matrix(factor,factor),clip=fitz.Rect(x0*U,y0*U,x1*U,y1*U),colorspace=fitz.csGRAY,alpha=False);bins={};b=pix.samples_mv
 for j in range(pix.height):
  y=(pix.y+j+.5)/(factor*U)
  for i in range(pix.width):
   x=(pix.x+i+.5)/(factor*U);q=(x,y)
   if inside(q):
    z=bins.setdefault(band(q),[0,0]);z[0]+=int(b[j*pix.stride+i]<140);z[1]+=1
 total=sum(x[1] for x in bins.values());dark=sum(x[0] for x in bins.values());fraction=dark/total if total else 0
 visible=total>=10 and fraction>=.985 and all(n>=1 and (d/n>=.94 if n>=10 else d==n) for d,n in bins.values())
 return {'total':total,'dark':dark,'fraction':fraction,'bands':bins,'visible':visible}
def triangle_ink(page,v,tip,d,h):
 e=[];s=1 if (v[1][0]-v[0][0])*(v[2][1]-v[0][1])-(v[1][1]-v[0][1])*(v[2][0]-v[0][0])>0 else -1
 for a,b in zip(v,v[1:]+v[:1]):
  x,y=sub(b,a);L=math.hypot(x,y);need(L>.003,'degenerate triangle');e.append((a,x,y,L))
 o=(-d[1],d[0]);return raster(page,v,lambda q:all(s*(x*(q[1]-a[1])-y*(q[0]-a[0]))/L>=.06 for a,x,y,L in e),lambda q:f'{int(max(0,-dot(sub(q,tip),d))/max(.35,h/6))}:{dot(sub(q,tip),o)>0}')
def segment_ink(page,a,b,w):
 d=unit([x/math.dist(a,b) for x in sub(b,a)]);o=(-d[1],d[0]);L=math.dist(a,b);r=w/2-.06;need(r>.015,'unsupported thin raster witness')
 return raster(page,[a,b],lambda q:.06<=dot(sub(q,a),d)<=L-.06 and abs(dot(sub(q,a),o))<=r,lambda q:str(int(dot(sub(q,a),d)/.35)),margin=w/2+.03)

def inspect(page,spec):
 tip=tuple(spec['tip_mm']);d=unit(spec['direction']);o=(-d[1],d[0]);paths=page.get_drawings();candidates=[];stems=[];ticks=[]
 for i,p in enumerate(paths):
  v=vertices(p)
  if p.get('fill') is not None and v and sum(near(x,tip) for x in v)==1:candidates.append((i,p,v))
  for j,t in enumerate(p['items']):
   if t[0]!='l':continue
   a,b=map(xy,t[1:]);w=(p.get('width') or 0.)/U
   if p.get('color') is None or math.dist(a,b)<EPS:continue
   if near(a,tip) or near(b,tip):
    c=b if near(a,tip) else a
    if abs(dot(sub(c,tip),o))<EPS and abs(w-spec['shaft_width_mm'])<.01:stems.append((i,j,p,c,w))
   if spec['role']=='cut' and abs(w-spec['tick_width_mm'])<.01 and abs(dot(sub(a,tip),d))<EPS and abs(dot(sub(b,tip),d))<EPS and dot(sub(a,tip),o)*dot(sub(b,tip),o)<0:ticks.append((i,j,p,a,b,w))
 out={'id':spec['id'],'role':spec['role'],'tip_mm':tip,'issues':[]};err=out['issues'];keys=[]
 if len(candidates)!=1:err.append('MISSING_OR_AMBIGUOUS_FILLED_HEAD');return out,keys
 i,p,v=candidates[0];keys.append(('head',i));a,b=[x for x in v if not near(x,tip)];ha,hb=-dot(sub(a,tip),d),-dot(sub(b,tip),d);wa,wb=dot(sub(a,tip),o),dot(sub(b,tip),o);h=(ha+hb)/2
 if not black_fill(p):err.append('HEAD_NOT_SOLID_OPAQUE_BLACK')
 if not (h>0 and abs(ha-hb)<EPS and wa*wb<0 and abs(wa+wb)<EPS):err.append('HEAD_DIRECTION_OR_SYMMETRY');return out,keys
 ang=math.degrees(math.atan2(abs(wa),h)+math.atan2(abs(wb),h));head=triangle_ink(page,v,tip,d,h);out.update(head_mm=h,angle_deg=ang,head_ink=head)
 if not head['visible']:err.append('HEAD_INK_OCCLUDED')
 if len(stems)!=1:err.append('MISSING_OR_AMBIGUOUS_SHAFT');return out,keys
 i,j,p,c,w=stems[0];keys.append(('line',i,j));total=-dot(sub(c,tip),d);free=total-h;out.update(free_shaft_mm=free,shaft_width_mm=w)
 if not black_line(p):err.append('SHAFT_NOT_SOLID_OPAQUE_BLACK')
 if free<=0:err.append('REVERSED_OR_ABSENT_FREE_SHAFT')
 else:
  si=segment_ink(page,c,add(tip,d,-h),w);out['shaft_ink']=si
  if not si['visible']:err.append('SHAFT_INK_OCCLUDED')
 style=h<5-.015 or free<5-.015 or not 15-.05<=ang<=20+.05
 if style:err.append('REVIEW_CUT_ARROW_STYLE' if spec['role']=='cut' else 'SIGHT_FIG14_GEOMETRY')
 if spec['role']=='cut':
  if len(ticks)!=1:err.append('MISSING_OR_AMBIGUOUS_CUT_TICK');return out,keys
  i,j,p,a,b,w=ticks[0];keys.append(('line',i,j));ends=sorted(dot(sub(x,tip),o) for x in (a,b));side=spec['near_tick_end_sign'];offset=abs(ends[-1] if side==1 else ends[0]);out.update(tick_length_mm=ends[-1]-ends[0],tick_tip_offset_mm=offset)
  if not black_line(p):err.append('TICK_NOT_SOLID_OPAQUE_BLACK')
  if not 2-.015<=offset<=3+.015 or offset!=min(abs(x) for x in ends):err.append('CUT_TICK_OFFSET_2_TO_3_MM')
  ti=segment_ink(page,a,b,w);out['tick_ink']=ti
  if not ti['visible']:err.append('TICK_INK_OCCLUDED')
 return out,keys

def verify(pdf,manifest,expected_manifest_sha256):
 need(sha(manifest)==expected_manifest_sha256,'manifest not independently pinned');j=json.loads(Path(manifest).read_text());need(j.get('scope')==SCOPE and j.get('cut_style_convention')==CONVENTION and j.get('pdf_sha256')==sha(pdf),'wrong role convention or PDF identity')
 specs=j.get('arrows');need(isinstance(specs,list) and specs,'empty address inventory');ids=set();tips=[]
 for s in specs:
  need(type(s)==dict and isinstance(s.get('id'),str) and s['id'].strip() and s['id'] not in ids,'invalid or duplicate address id');ids.add(s['id']);need(s.get('role') in ('sight','cut') and vec(s.get('tip_mm')) and vec(s.get('direction')),'unsupported role/address');need(not any(near(s['tip_mm'],t) for t in tips),'ambiguous shared tip');tips.append(s['tip_mm']);unit(s['direction']);need(type(s.get('shaft_width_mm')) in (int,float) and .17<=s['shaft_width_mm']<=.5,'unsupported shaft width')
  if s['role']=='cut':need(type(s.get('tick_width_mm')) in (float,int) and .5<=s['tick_width_mm']<=1.5 and type(s.get('near_tick_end_sign'))==int and s['near_tick_end_sign'] in (-1,1),'unsupported cut tick declaration')
  else:need('tick_width_mm' not in s and 'near_tick_end_sign' not in s,'sight/cut cross-label')
 seen=set();rows=[]
 with fitz.open(pdf) as x:
  need(len(x)==1 and x[0].rotation==0 and max(abs(a-b) for a,b in zip(x[0].mediabox,x[0].cropbox))<.035*U,'unsupported page')
  for s in specs:
   r,keys=inspect(x[0],s)
   if set(keys)&seen:r['issues'].append('PHYSICAL_OBJECT_REUSED')
   seen.update(keys);rows.append(r)
 return {'scope':'source-pinned selected addressed filled sight/cut arrow style; role authority external; cut style explicit Fig14 convention only','pdf_sha256':sha(pdf),'manifest_sha256':expected_manifest_sha256,'selected':len(rows),'rows':rows,'selected_clear':all(not r['issues'] for r in rows),'manufacturing_release_allowed':False,'complete_normative_review':False}
