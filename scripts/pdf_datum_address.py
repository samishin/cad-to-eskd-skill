"""Narrow address-bound PDF datum witness, no automatic feature classification.
Paper coordinates mm, top-left origin. Requires confirmed type and exact PDF SHA.
Not a general ГОСТ validator or release gate.
"""
import math,hashlib
from pathlib import Path
import fitz
U=72/25.4
def near(a,b,t=.06):return math.dist(a,b)<t
def minus(a,b):return tuple(x-y for x,y in zip(a,b))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def unit(v):
 n=math.hypot(*v)
 if n<1e-8:raise ValueError('zero direction')
 return tuple(x/n for x in v)
def mid(a,b):return tuple((x+y)/2 for x,y in zip(a,b))
def same(a,b,c,d):return near(a,c) and near(b,d) or near(a,d) and near(b,c)
def on_segment(p,a,b):
 v=minus(b,a);m=dot(v,v)
 if m<1e-8:return False
 k=dot(minus(p,a),v)/m
 return -.003<=k<=1.003 and near(p,tuple(x+k*y for x,y in zip(a,v)))
def audit(path,record):
 path=Path(path);h=hashlib.sha256(path.read_bytes()).hexdigest()
 if h!=record['pdf_sha256']:raise ValueError('PDF revision mismatch')
 d=fitz.open(path);p=d[record.get('page',0)]
 if p.rotation:raise ValueError('unverified page rotation')
 lines=[];tri=[];rects=[]
 for dr in p.get_drawings():
    w=(dr.get('width') or 0)/U
    points=[]
    for it in dr['items']:
        if it[0]=='l':
            a,b=[tuple(v/U for v in q) for q in it[1:]]
            points.extend((a,b))
            if dr['type']=='s' and dr.get('color')==(0.,0.,0.):lines.append((a,b,w,dr.get('dashes','')))
        elif it[0]=='re' and dr['type']=='s':rects.append((tuple(v/U for v in it[1]),w))
    if dr['type']=='f' and dr.get('fill')==(0.,0.,0.):
        pts=[]
        for q in points:
            if not any(near(q,x,.01) for x in pts):pts.append(q)
        if len(pts)==3:tri.append(pts)
 bc=tuple(record['base_center']);frame=tuple(record['frame'])
 if not any(max(abs(x-y) for x,y in zip(a,frame))<.06 and abs(w-record['thin_width'])<.015 for a,w in rects):raise ValueError('addressed frame absent')
 target=[]
 for tr in p.get_texttrace():
    text=''.join(chr(c[0]) for c in tr['chars'])
    q=tuple(v/U for v in tr['bbox']);cx,cy=(q[0]+q[2])/2,(q[1]+q[3])/2
    if frame[0]<cx<frame[2] and frame[1]<cy<frame[3]:target.append(text)
 if target!=[record['label']]:raise ValueError('datum label/address mismatch: '+repr(target))
 frame_center=((frame[0]+frame[2])/2,(frame[1]+frame[3])/2)
 direction=unit(minus(frame_center,bc))
 # Find exactly one suitably sized triangle; dimension arrows are too narrow.
 candidates=[]
 for pts in tri:
    if min(math.dist(q,bc) for q in pts)>4:continue
    for i,apex in enumerate(pts):
        a,b=[q for j,q in enumerate(pts) if i!=j]
        bm=mid(a,b);width=math.dist(a,b);height=math.dist(apex,bm)
        if not (2.5<=width<=5.2 and 2.5<=height<=4.2):continue
        if abs(math.dist(apex,a)-math.dist(apex,b))>.08:continue
        if abs(dot(unit(minus(b,a)),unit(minus(apex,bm))))>.04:continue
        # Equilateral triangles have three geometrically equivalent apex choices.
        # The independently addressed attachment fixes the intended base or detects an inverted tip.
        if not near(bm,bc) and not near(apex,bc):continue
        candidates.append((a,b,bm,apex))
 if len(candidates)!=1:raise ValueError('ambiguous/missing physical datum triangle')
 a,b,bm,apex=candidates[0]
 if not near(bm,bc):
    if near(apex,bc):raise ValueError('triangle tip touches addressed line; base midpoint is not there')
    raise ValueError('triangle base midpoint displaced')
 if dot(unit(minus(apex,bm)),direction)<.97:raise ValueError('triangle apex does not point toward frame')
 # Check stem from apex to explicit edge midpoint (straight in this narrow exercise).
 stem_end=tuple(record['stem_end'])
 corners=[(frame[0],frame[1]),(frame[2],frame[1]),(frame[2],frame[3]),(frame[0],frame[3])]
 if not any(on_segment(stem_end,a,b) for a,b in zip(corners,corners[1:]+corners[:1])):raise ValueError('stem endpoint is not on addressed frame')
 if not any(same(l,r,apex,stem_end) and abs(w-record.get('stem_width',record['thin_width']))<.015 for l,r,w,_ in lines):raise ValueError('stem not connected to apex or addressed frame')
 kind=record['kind']
 if kind in ('full_plane','limited_plane'):
    sa,sb=record['support']
    if not on_segment(a,sa,sb) or not on_segment(b,sa,sb):raise ValueError('triangle base not collinear on addressed surface/dash')
    if not any(on_segment(a,l,r) and on_segment(b,l,r) and abs(w-record['support_width'])<.015 for l,r,w,_ in lines):raise ValueError('actual PDF supporting stroke absent')
    if kind=='limited_plane':
        # Caller supplies explicit physical window bounds and expected long/dot segments;
        # this cannot infer a restricted surface from a mere dash-dot stroke.
        for aa,bb in record['restricted_pattern_segments']:
            if not any(same(l,r,aa,bb) and abs(w-record['support_width'])<.015 for l,r,w,_ in lines):raise ValueError('restricted base pattern missing')
 elif kind=='axis_extension':
    sa,sb=record['dimension']
    if not any(same(l,r,sa,sb) and abs(w-record['thin_width'])<.015 for l,r,w,_ in lines):raise ValueError('addressed diameter dimension missing')
    if not any(same(l,r,sb,bc) and abs(w-record['thin_width'])<.015 for l,r,w,_ in lines):raise ValueError('explicit diameter-line extension missing')
    dim_dir=unit(minus(sb,sa))
    if dot(unit(minus(bc,sb)),dim_dir)<.997:raise ValueError('extension is not collinear with addressed dimension')
    if abs(dot(unit(minus(b,a)),dim_dir))>.03 or dot(unit(minus(apex,bm)),dim_dir)<.97:raise ValueError('triangle base not perpendicular/transverse to addressed dimension continuation')
 else:raise ValueError('unsupported datum authority type')
 # Optional physical sizes must be explicitly supplied from applicable edition
 # and verified annotation font height, not inferred from screenshot or raw text bbox.
 height=math.dist(apex,bm);width=math.dist(a,b);angle=math.degrees(2*math.atan2(width/2,height));frame_h=frame[3]-frame[1]
 for field,actual,tol in [('triangle_height_mm',height,.06),('triangle_apex_angle_deg',angle,.8),('frame_height_mm',frame_h,.06)]:
    if field in record and abs(actual-record[field])>tol:raise ValueError(field+' mismatch')
 return {'status':'addressed_triangle_witness_passed','kind':kind,'label':record['label'],'base':[a,b],'apex':apex,'height_mm':height,'width_mm':width,'apex_angle_deg':angle,'frame_height_mm':frame_h,'size_gate':'selected supplied values only' if any(q in record for q in ('triangle_height_mm','triangle_apex_angle_deg','frame_height_mm')) else 'not checked against source height','manufacturing_release_allowed':False}
if __name__=='__main__':
    import argparse,json
    pp=argparse.ArgumentParser(description=__doc__);pp.add_argument('pdf',type=Path);pp.add_argument('record',type=Path);a=pp.parse_args()
    try:print(json.dumps(audit(a.pdf,json.loads(a.record.read_text())),ensure_ascii=False,indent=2))
    except (ValueError,TypeError,KeyError,IndexError,RuntimeError,OSError) as exc:
        print(json.dumps({'status':'rejected_or_unknown','reason':str(exc)},ensure_ascii=False));raise SystemExit(2)
