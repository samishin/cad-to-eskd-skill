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
def black_fill(d):return d.get('fill')==(0.,0.,0.) and d.get('fill_opacity',1)==1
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
def outline_ink(page,v,w):
 # Supported optional outline: .20-.30 mm, solid opaque black. Explicitly sample
 # the outer half beyond filled triangle; an inside black fill cannot prove that
 # an outline is printed. Exclude .025 mm inside edge and .035 mm at outer edge.
 orient=1 if cross2(sub(v[1],v[0]),sub(v[2],v[0]))>0 else -1;out=[]
 for a,b in zip(v,v[1:]+v[:1]):
  L=math.dist(a,b);d=tuple(x/L for x in sub(b,a));outward=(orient*d[1],-orient*d[0]);
  one=raster(page,[a,b],lambda q:.16<=dot(sub(q,a),d)<=L-.16 and .025<=dot(sub(q,a),outward)<=w/2-.035,lambda q:str(int(dot(sub(q,a),d)/.45)),margin=w/2+.06);out.append(one)
 return {'edges':out,'visible':all(q['visible'] for q in out)}
def cross2(a,b):return a[0]*b[1]-a[1]*b[0]
def boundary_status(v,lo,hi,legacy_band):
 # Precision allowance is NOT a permissive acceptance band. Near numeric
 # limits (+/-1e-4) and former tolerated outside limits are review, not pass.
 vals=[(v-lo,'lower')] if lo is not None else []
 if hi is not None:vals.append((hi-v,'upper'))
 for distance,side in vals:
  if abs(distance)<=1e-4 or -legacy_band<=distance<0:return 'review'
  if distance<-legacy_band:return 'outside'
 return 'inside'
def mark_bounds(out,err,label,v,lo,hi,band,outside_code):
 r=boundary_status(v,lo,hi,band)
 if r=='review':
  out.setdefault('numeric_border_parameters',[]).append({'parameter':label,'value':v,'limits':[lo,hi]})
  if 'BORDER_NUMERIC_REVIEW' not in err:err.append('BORDER_NUMERIC_REVIEW')
 elif r=='outside' and outside_code not in err:err.append(outside_code)
def segment_ink(page,a,b,w):
 d=unit([x/math.dist(a,b) for x in sub(b,a)]);o=(-d[1],d[0]);L=math.dist(a,b);r=w/2-.06;need(r>.015,'unsupported thin raster witness')
 return raster(page,[a,b],lambda q:.06<=dot(sub(q,a),d)<=L-.06 and abs(dot(sub(q,a),o))<=r,lambda q:str(int(dot(sub(q,a),d)/.35)),margin=w/2+.03)

def inspect(page,spec):
 expected_tip=tuple(spec['tip_mm']);d=unit(spec['direction']);o=(-d[1],d[0]);paths=page.get_drawings();candidates=[];stems=[];ticks=[]
 # Declared point is solely an address query. All lengths, angle, raster and
 # stem/tick positions below use the observed unique actual triangle vertex.
 for i,p in enumerate(paths):
  v=vertices(p)
  if p.get('fill') is not None and v:
   hits=[x for x in v if near(x,expected_tip)]
   if len(hits)==1:candidates.append((i,p,v,hits[0]))
 out={'id':spec['id'],'role':spec['role'],'expected_tip_mm':expected_tip,'issues':[]};err=out['issues'];keys=[]
 if len(candidates)!=1:err.append('MISSING_OR_AMBIGUOUS_FILLED_HEAD');return out,keys
 i,p,v,tip=candidates[0];keys.append(('head',i));out.update(tip_mm=tip,actual_tip_mm=tip,address_delta_mm=math.dist(tip,expected_tip));a,b=[x for x in v if x!=tip];ha,hb=-dot(sub(a,tip),d),-dot(sub(b,tip),d);wa,wb=dot(sub(a,tip),o),dot(sub(b,tip),o);h=(ha+hb)/2
 # Match each observed line relative to the actual head tip, not address drift.
 for ii,pa in enumerate(paths):
  for jj,t in enumerate(pa['items']):
   if t[0]!='l':continue
   aa,bb=map(xy,t[1:]);w=(pa.get('width') or 0.)/U
   if pa.get('color') is None or math.dist(aa,bb)<EPS:continue
   if near(aa,tip) or near(bb,tip):
    c=bb if near(aa,tip) else aa
    if abs(dot(sub(c,tip),o))<EPS and abs(w-spec['shaft_width_mm'])<.01:stems.append((ii,jj,pa,c,w))
   if spec['role']=='cut' and abs(w-spec['tick_width_mm'])<.01 and abs(dot(sub(aa,tip),d))<EPS and abs(dot(sub(bb,tip),d))<EPS and dot(sub(aa,tip),o)*dot(sub(bb,tip),o)<0:ticks.append((ii,jj,pa,aa,bb,w))
 if not black_fill(p):err.append('HEAD_NOT_SOLID_OPAQUE_BLACK')
 stroke=p.get('color');stroke_width=(p.get('width') or 0.)/U
 if stroke is None:
  if p.get('type') not in ('f',None):err.append('HEAD_UNSUPPORTED_STROKE_STATE')
 else:
  if not black_line(p) or not .20-1e-4<=stroke_width<=.30+1e-4:err.append('HEAD_STROKE_NOT_SOLID_OPAQUE_BLACK_OR_BOUNDED')
  else:
   ow=outline_ink(page,v,stroke_width);out['outline_ink']=ow;out['outline_width_mm']=stroke_width
   if not ow['visible']:err.append('HEAD_OUTLINE_INK_OCCLUDED')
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
 style_code='REVIEW_CUT_ARROW_STYLE' if spec['role']=='cut' else 'SIGHT_FIG14_GEOMETRY'
 mark_bounds(out,err,'head_mm',h,5,None,.015,style_code)
 mark_bounds(out,err,'free_shaft_mm',free,5,None,.015,style_code)
 mark_bounds(out,err,'angle_deg',ang,15,20,.05,style_code)
 if spec['role']=='cut':
  if len(ticks)!=1:err.append('MISSING_OR_AMBIGUOUS_CUT_TICK');return out,keys
  i,j,p,a,b,w=ticks[0];keys.append(('line',i,j));ends=sorted(dot(sub(x,tip),o) for x in (a,b));side=spec['near_tick_end_sign'];offset=abs(ends[-1] if side==1 else ends[0]);out.update(tick_length_mm=ends[-1]-ends[0],tick_tip_offset_mm=offset)
  if not black_line(p):err.append('TICK_NOT_SOLID_OPAQUE_BLACK')
  mark_bounds(out,err,'tick_tip_offset_mm',offset,2,3,.015,'CUT_TICK_OFFSET_2_TO_3_MM')
  if abs(offset-min(abs(x) for x in ends))>1e-4 and 'CUT_TICK_OFFSET_2_TO_3_MM' not in err:err.append('CUT_TICK_OFFSET_2_TO_3_MM')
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
