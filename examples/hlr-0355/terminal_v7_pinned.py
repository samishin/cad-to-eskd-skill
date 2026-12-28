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
def segment_axis_intersection(a,b,origin,d):
 # Actual segment a+t(b-a) against an infinite unit-direction axis.
 # Return physical crossing and t on segment, not a dot-product projection.
 v=sub(b,a);den=cross2(v,d)
 if abs(den)<1e-10:return None
 t=cross2(sub(origin,a),d)/den
 if not 0<t<1:return None
 return add(a,v,t),t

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
 i,p,v,tip=candidates[0];keys.append(('head',i));out.update(tip_mm=tip,actual_tip_mm=tip,address_delta_mm=math.dist(tip,expected_tip));a,b=[x for x in v if x!=tip];ha,hb=-dot(sub(a,tip),d),-dot(sub(b,tip),d);wa,wb=dot(sub(a,tip),o),dot(sub(b,tip),o);mean_h=(ha+hb)/2
 # Match each observed line relative to the actual head tip, not address drift.
 for ii,pa in enumerate(paths):
  for jj,t in enumerate(pa['items']):
   if t[0]!='l':continue
   aa,bb=map(xy,t[1:]);w=(pa.get('width') or 0.)/U
   if pa.get('color') is None or math.dist(aa,bb)<EPS:continue
   if near(aa,tip) or near(bb,tip):
    e,c=(aa,bb) if near(aa,tip) else (bb,aa)
    if abs(dot(sub(c,tip),o))<EPS and abs(w-spec['shaft_width_mm'])<.01:stems.append((ii,jj,pa,e,c,w))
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
 if not (min(ha,hb)>0 and abs(ha-hb)<EPS and wa*wb<0 and abs(wa+wb)<EPS):err.append('HEAD_DIRECTION_OR_SYMMETRY');return out,keys
 # Length is the intersection of the arrow axis with the actual base segment,
 # not the mean of the axial wing projections. Opposite transverse widths
 # give the barycentric weights at the physical axis. Positive weights are
 # guaranteed by the opposite-side test above.
 h=(ha*abs(wb)+hb*abs(wa))/(abs(wa)+abs(wb))
 base_center=add(tip,d,-h)
 # Included angle is the actual angle between the two physical wing vectors;
 # averaging their axial projections can hide a tiny out-of-range angle when asymmetric.
 va,vb=sub(a,tip),sub(b,tip)
 ang=math.degrees(math.atan2(abs(cross2(va,vb)),dot(va,vb)));head=triangle_ink(page,v,tip,d,h);out.update(head_mm=h,head_midpoint_projection_mm=mean_h,head_wing_axial_mm=[ha,hb],head_wing_transverse_mm=[wa,wb],actual_axis_base_intersection_mm=base_center,angle_deg=ang,head_ink=head)
 if not head['visible']:err.append('HEAD_INK_OCCLUDED')
 if len(stems)!=1:err.append('MISSING_OR_AMBIGUOUS_SHAFT');return out,keys
 i,j,p,e,c,w=stems[0];keys.append(('line',i,j));L=math.dist(e,c);sd=tuple(x/L for x in sub(e,c));align=math.degrees(math.atan2(abs(cross2(sd,d)),dot(sd,d)));gap=math.dist(e,tip)
 # Declared axis is an independently authorized directional datum, not a
 # fitted axis. The actual segment must support it. Numerical geometry
 # support limits below are diagnostic, NOT normative angle tolerances.
 out.update(actual_shaft_tip_mm=e,actual_shaft_far_mm=c,actual_shaft_angle_deviation_deg=align,shaft_tip_gap_mm=gap,shaft_width_mm=w)
 if align>.01 or gap>.001:err.append('SHAFT_AXIS_ALIGNMENT_REVIEW')
 if not black_line(p):err.append('SHAFT_NOT_SOLID_OPAQUE_BLACK')
 crossing=segment_axis_intersection(a,b,c,sd)
 if crossing is None:err.append('SHAFT_BASE_INTERSECTION_REVIEW');return out,keys
 actual_base,_=crossing;along=dot(sub(actual_base,c),sd);actual_head=L-along
 out.update(actual_shaft_base_intersection_mm=actual_base,free_shaft_mm=along,head_on_shaft_segment_mm=actual_head,free_shaft_declared_axis_projection_mm=-dot(sub(c,tip),d)-h)
 if not 0<along<L:err.append('REVERSED_OR_ABSENT_FREE_SHAFT')
 else:
  si=segment_ink(page,c,actual_base,w);out['shaft_ink']=si
  if not si['visible']:err.append('SHAFT_INK_OCCLUDED')
 style_code='REVIEW_CUT_ARROW_STYLE' if spec['role']=='cut' else 'SIGHT_FIG14_GEOMETRY'
 mark_bounds(out,err,'head_mm',h,5,None,.015,style_code)
 # A near-tip endpoint offset or tiny axis skew must not turn a physical
 # short segment into PASS: require both declared and actual witnesses.
 mark_bounds(out,err,'head_on_shaft_segment_mm',actual_head,5,None,.015,style_code)
 mark_bounds(out,err,'free_shaft_mm',along,5,None,.015,style_code)
 mark_bounds(out,err,'angle_deg',ang,15,20,.05,style_code)
 if spec['role']=='cut':
  if len(ticks)!=1:err.append('MISSING_OR_AMBIGUOUS_CUT_TICK');return out,keys
  i,j,p,a,b,w=ticks[0];keys.append(('line',i,j));side=spec['near_tick_end_sign'];vab=sub(b,a);Lt=math.dist(a,b);tilt=math.degrees(math.asin(min(1.,abs(dot(vab,d))/Lt)));tilt_actual=math.degrees(math.asin(min(1.,abs(dot(vab,sd))/Lt)))
  if not black_line(p):err.append('TICK_NOT_SOLID_OPAQUE_BLACK')
  # Measure along the actual tick segment from its intersection with the
  # declared arrow axis through the observed vertex. The declared near side
  # selects an actual endpoint, not the closest rounded projection.
  cross_tick=segment_axis_intersection(a,b,tip,d)
  cross_physical=segment_axis_intersection(a,b,c,sd)
  if cross_tick is None or cross_physical is None:err.append('CUT_TICK_INTERSECTION_REVIEW');return out,keys
  q,t=cross_tick;z,t0=cross_physical
  near_end,far_end=(a,b) if dot(sub(a,q),o)*side>0 else (b,a)
  if not dot(sub(near_end,q),o)*side>0 or not dot(sub(far_end,q),o)*side<0:err.append('CUT_TICK_INTERSECTION_REVIEW');return out,keys
  offset=math.dist(near_end,q);other=math.dist(far_end,q);actual_offset=math.dist(near_end,z)
  out.update(tick_length_mm=Lt,tick_tip_offset_mm=offset,tick_actual_shaft_offset_mm=actual_offset,tick_projected_offset_mm=abs(dot(sub(near_end,tip),o)),tick_axis_intersection_mm=q,tick_actual_shaft_intersection_mm=z,tick_near_endpoint_mm=near_end,tick_far_endpoint_mm=far_end,tick_perpendicular_deviation_deg=tilt,tick_actual_shaft_perpendicular_deviation_deg=tilt_actual)
  # Internal support limit only, not a numeric requirement quoted from GOST.
  # Independently authorized direction and physically observed shaft may
  # differ slightly. Both relative angles must satisfy the support limit;
  # never combine their separate nominal approvals into a physical PASS.
  for parameter,deviation in [('tick_perpendicular_deviation_deg',tilt),('tick_actual_shaft_perpendicular_deviation_deg',tilt_actual)]:
   if deviation>.1:
    if 'CUT_TICK_ALIGNMENT_REVIEW' not in err:err.append('CUT_TICK_ALIGNMENT_REVIEW')
   mark_bounds(out,err,parameter,deviation,None,.1,0.,'CUT_TICK_ALIGNMENT_REVIEW')
  mark_bounds(out,err,'tick_tip_offset_mm',offset,2,3,.015,'CUT_TICK_OFFSET_2_TO_3_MM')
  mark_bounds(out,err,'tick_actual_shaft_offset_mm',actual_offset,2,3,.015,'CUT_TICK_OFFSET_2_TO_3_MM')
  side_delta=offset-other;physical_side_delta=actual_offset-math.dist(far_end,z)
  if (side_delta>1e-4 or physical_side_delta>1e-4) and 'CUT_TICK_OFFSET_2_TO_3_MM' not in err:err.append('CUT_TICK_OFFSET_2_TO_3_MM')
  elif abs(side_delta)<=1e-4 or abs(physical_side_delta)<=1e-4:err.append('CUT_TICK_NEAR_SIDE_REVIEW')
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
