"""Narrow, addressed vector-PDF check, ГОСТ 2.307-2011 §§5.17–5.22.
Horizontal straight dimension lines and filled triangular arrows only.
All coordinates are paper mm from upper left. Manifest must be independently
derived and revision bound by caller; this is not dimension recognition.
"""
import math
import re
import fitz

U=72/25.4
EPS=.12  # engineering test tolerance in paper mm, not a normative value

def nominal(text):
    # Plain numeric or explicitly printed symmetric deviation. Fit stacks
    # and other formatting remain outside this particular checker.
    m=re.fullmatch(r"[Ø⌀]?([0-9]+(?:[.,][0-9]+)?)(?:±[0-9]+(?:[.,][0-9]+)?)?",text)
    if not m:raise ValueError("unsupported label syntax")
    return float(m.group(1).replace(',','.'))
def near(a,b): return abs(a-b)<=EPS
def xy(p): return (p.x/U,p.y/U)
def black(c): return c is not None and max(c)<.1
def check(page, spec):
    kind=spec['kind']; y=spec['y']; left,right=spec['window']
    if kind not in ('broken_diameter','external_step','broken_object_length'):
        return ['unsupported kind']
    if not spec.get('target_id') or not (left<right) or len(spec.get('contour_witnesses',[]))<2:
        return ['missing target/address window']
    # Coordinates are from independent declaration; no automatic pairing by text.
    if kind=='broken_diameter':
        cx,r,scale,side=(spec[k] for k in ('center','radius','scale','side'))
        if r<=0 or scale<=0 or side not in (-1,1):
            return ['invalid diameter target']
        tips=[(cx+side*r,side)]
        if spec['text'][0] not in 'Ø⌀' or not near(nominal(spec['text']),2*r/scale):
            return ['wrong diameter value']
        minx,maxx=sorted((cx,cx+side*r))
    else:
        a,b=spec['ends']
        if not a<b:return ['bad end locations']
        tips=[(a,1),(b,-1)] if kind=='external_step' else [(a,-1),(b,1)]
        minx,maxx=a,b
        if kind=='external_step' and not near(nominal(spec['text']), (b-a)/spec['scale']):
            return ['wrong step value']
        if kind=='broken_object_length' and not near(nominal(spec['text']),spec['true_length']):
            return ['wrong unshortened length']
    errors=[]; arrows=[]; intervals=[]; vertical=[]
    for d in page.get_drawings():
        items=d['items']
        if black(d.get('fill')) and len(items) in (2,3) and all(t[0]=='l' for t in items):
            pts=[]
            for t in items:
                for p in t[1:]:
                    p=xy(p)
                    if not any(math.dist(p,q)<EPS for q in pts):pts.append(p)
            if len(pts)==3 and all(left-EPS<=p[0]<=right+EPS and abs(p[1]-y)<2 for p in pts):
                on=[p for p in pts if near(p[1],y)]
                if len(on)==1:
                    tip=on[0];base=[p for p in pts if p!=tip]
                    if near(base[0][0],base[1][0]) and min(p[1] for p in base)<y<max(p[1] for p in base):
                        arrows.append((tip[0],1 if tip[0]>base[0][0] else -1,tuple(pts)))
        if black(d.get('color')) and d.get('width') and .11<d['width']/U<.35 and d.get('dashes') in (None,'[] 0'):
            for t in items:
                if t[0]!='l':continue
                p,q=map(xy,t[1:])
                if near(p[0],q[0]):vertical.append((p[0],*sorted([p[1],q[1]])))
                if near(p[1],y) and near(q[1],y):
                    a,b=sorted([p[0],q[0]])
                    if b>left and a<right:intervals.append((max(a,left),min(b,right)))
    if len(arrows)!=len(tips):errors.append('arrow count')
    # Link only genuinely continuous thin segments. An isolated mark beyond
    # centre cannot prove the one-arrow line passes the centre.
    merged=[]
    for a,b in sorted(intervals):
        if merged and a<=merged[-1][1]+EPS:
            merged[-1]=(merged[-1][0],max(b,merged[-1][1]))
        else:merged.append((a,b))
    candidates=[(a,b) for a,b in merged if a<=minx+EPS and b>=maxx-EPS]
    if len(candidates)!=1:errors.append('no continuous dimension line')
    else:
        a,b=candidates[0]
        if kind=='broken_diameter' and not (a<cx-EPS if side==1 else b>cx+EPS):
            errors.append('line does not pass centre')
        if kind=='external_step':
            if not (a<minx-EPS and b>maxx+EPS):errors.append('missing outside extensions')
            for tx,sign,pts in arrows:
                if any(p[0]<a-EPS or p[0]>b+EPS for p in pts):
                    errors.append('line does not cover external arrow base')
    # For these perpendicular extension-line fixtures, require one
    # connected thin line from the declared actual feature point through
    # the tip, with overrun beyond. General chained/oblique sizes not covered.
    if kind!='broken_diameter':
        for ex,ey in spec['contour_witnesses']:
            if not any(near(ex,x) and b>=max(ey,y)-EPS and a<=min(ey,y)+EPS
                       and (a<y-EPS if ey>y else b>y+EPS) for x,a,b in vertical):
                errors.append('missing connected witness extension')
    # Read actual vector text in the declared label area.
    box=fitz.Rect(*(v*U for v in spec['label_bbox']))
    printed=''.join(page.get_textbox(box).split())
    if printed!=spec['text']:errors.append('dimension text')
    # Confirm the target contour by independent visible path witnesses at
    # declared edge points. The manifest identifies one specific contour.
    for ex,ey in spec['contour_witnesses']:
        found=False
        for d in page.get_drawings():
            if not black(d.get('color')) or not d.get('width') or d['width']/U<.4:continue
            for t in d['items']:
                if t[0]=='l':
                    p,q=map(xy,t[1:]); vx,vy=q[0]-p[0],q[1]-p[1]
                    n=vx*vx+vy*vy
                    if n:
                        k=max(0,min(1,((ex-p[0])*vx+(ey-p[1])*vy)/n))
                        if math.dist((ex,ey),(p[0]+k*vx,p[1]+k*vy))<EPS:found=True
                elif t[0]=='c':
                    if any(math.dist((ex,ey),xy(p))<EPS for p in [t[1],t[-1]]):found=True
        if not found:errors.append('target contour witness missing')
    # Raster check against white masks: sample interior of actual arrow
    # triangles, not the thin dimension line underneath.
    for x,sign in tips:
        match=[a for a in arrows if near(a[0],x) and a[1]==sign]
        if len(match)!=1: errors.append('wrong tip or direction');continue
        pts=match[0][2]
        tip=next(p for p in pts if near(p[1],y));base=[p for p in pts if p!=tip]
        bx=base[0][0]; sy=abs(base[0][1]-base[1][1])
        area=fitz.Rect((bx*.75+tip[0]*.25-.10)*U,(y+sy*.20-.10)*U,
                       (bx*.75+tip[0]*.25+.10)*U,(y+sy*.20+.10)*U)
        pix=page.get_pixmap(matrix=fitz.Matrix(5,5),clip=area,colorspace=fitz.csGRAY,alpha=False)
        if not pix.samples or sum(pix.samples)/len(pix.samples)>100:
            errors.append('arrow not visible')
    # Raster witnesses along continuous dimension-line region. Sample
    # every 0.5 mm to catch overpainting; threshold is a fixture criterion.
    if len(candidates)==1:
        a,b=candidates[0]
        scale_px=4
        pix=page.get_pixmap(matrix=fitz.Matrix(scale_px,scale_px),clip=fitz.Rect(a*U,(y-.18)*U,b*U,(y+.18)*U),colorspace=fitz.csGRAY,alpha=False)
        buf=pix.samples_mv
        for x in [a+.25+k*.5 for k in range(max(0,int((b-a-.5)/.5)+1))]:
            if x>b-.1:continue
            ix=round(x*U*scale_px-pix.x)
            if not any(buf[j*pix.stride+i]<140 for j in range(pix.height)
                       for i in range(max(0,ix-1),min(pix.width,ix+2))):
                errors.append('dimension line not visible');break
    return sorted(set(errors))

def verify(pdf,manifest):
    """Check declared targets only, with exact byte binding. Unknown remains unknown."""
    import hashlib
    from pathlib import Path
    if manifest.get('schema')!=1 or manifest.get('scope')!='addressed-horizontal-dimensions':
        raise ValueError('unsupported manifest')
    if hashlib.sha256(Path(pdf).read_bytes()).hexdigest()!=manifest.get('pdf_sha256'):
        raise ValueError('PDF revision mismatch')
    specs=manifest.get('specifications')
    if not isinstance(specs,list) or not specs or len({s['target_id'] for s in specs})!=len(specs):
        raise ValueError('empty or duplicate target addresses')
    with fitz.open(pdf) as doc:
        if len(doc)!=1 or doc[0].rotation!=0:raise ValueError('one unrotated page required')
        result=[]
        for s in specs:
            result.append({'target_id':s['target_id'],'errors':check(doc[0],s)})
    return {'scope':'declared targets only; not full drawing approval',
            'accepted':not any(r['errors'] for r in result),'targets':result}

if __name__=='__main__':
    import argparse,json
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('pdf');p.add_argument('manifest')
    args=p.parse_args()
    try:
        r=verify(args.pdf,json.loads(Path(args.manifest).read_text()))
    except (ValueError,TypeError,KeyError,AttributeError,ZeroDivisionError,RuntimeError,OSError) as exc:
        print(json.dumps({'accepted':False,'error':str(exc)},ensure_ascii=False));raise SystemExit(2)
    print(json.dumps(r,ensure_ascii=False,indent=2));raise SystemExit(0 if r['accepted'] else 1)
