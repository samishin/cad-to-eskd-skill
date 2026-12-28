"""Addressed screen of external orthogonal dimension lines in vector PDFs.

ГОСТ 2.307-2011, 5.10–5.11. All coordinates in actual paper mm from top-left.
Not automatic annotation recognition, not full normal-control.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import fitz

U=72/25.4
EPS=.015  # PDF vector numerical uncertainty, not a normative allowance
MIN={'contour':10.,'dimension':7.}

def segment(raw):
    if not isinstance(raw,(list,tuple)) or len(raw)!=4 or any(
        type(q) not in (int,float) or not math.isfinite(q) for q in raw):
        raise ValueError('invalid paper-mm segment')
    x,y,a,b=raw
    if abs(y-b)<1e-8 and abs(x-a)>EPS:
        return 'h',y,*sorted((x,a))
    if abs(x-a)<1e-8 and abs(y-b)>EPS:
        return 'v',x,*sorted((y,b))
    raise ValueError('only nonzero orthogonal segment supported')

def strokes(page):
    # Exclude clipped hatching, dashed/colored and translucent paths. Unsupported
    # drawings remain unknown; do not infer contour identity from pen width.
    for d in page.get_drawings(extended=True):
        if (d['type'] not in ('s','fs') or d.get('level')!=0
            or not d.get('color') or max(d['color'])>.12
            or d.get('stroke_opacity',0)<.99 or d.get('dashes')!='[] 0'):
            continue
        w=(d.get('width') or 0)/U
        for item in d['items']:
            if item[0]!='l': continue
            try: s=segment([v/U for p in item[1:] for v in p])
            except ValueError: continue
            yield s,w

def evidence(page, all_strokes, raw, role):
    ax,k,lo,hi=segment(raw)
    if not page.rect.contains(fitz.Rect(min(raw[0],raw[2])*U,min(raw[1],raw[3])*U,
                                         max(raw[0],raw[2])*U,max(raw[1],raw[3])*U)):
        raise ValueError('witness outside paper')
    ranges=[]
    for (a,j,l,h),width in all_strokes:
        if a!=ax or abs(j-k)>EPS: continue
        if not (.10<=width<=.35 if role=='dimension' else .40<=width<=1.4):continue
        if h>=lo-EPS and l<=hi+EPS:ranges.append((l,h,j))
    runs=[]
    for l,h,j in sorted(ranges):
        if runs and l<=runs[-1][1]+EPS:runs[-1]=(runs[-1][0],max(h,runs[-1][1]))
        else:runs.append((l,h))
    if not any(l<=lo+EPS and h>=hi-EPS for l,h in runs):
        return False
    # Actual visible raster at internal stations; a white mask over an entire
    # vector cannot be accepted. This is a conservative selected-line screen.
    length=hi-lo
    n=max(1,math.ceil(length/.5))
    for i in range(n):
        pos=lo+(i+.5)*length/n
        x,y=(pos,k) if ax=='h' else (k,pos)
        clip=fitz.Rect((x-.10)*U,(y-.10)*U,(x+.10)*U,(y+.10)*U)
        pix=page.get_pixmap(matrix=fitz.Matrix(5,5),clip=clip,colorspace=fitz.csGRAY,alpha=False)
        if not pix.samples or min(pix.samples)>145:return False
    return True

def inspect(page, pairs):
    if page.rotation or not isinstance(pairs,list) or not pairs:
        raise ValueError('nonempty addressed pairs on unrotated page required')
    if len({q['id'] for q in pairs})!=len(pairs):raise ValueError('duplicate addresses')
    actual=list(strokes(page));out=[]
    for p in pairs:
        if not isinstance(p['id'],str) or not p['id'].strip() or p['against'] not in MIN:
            raise ValueError('invalid address or pair kind')
        a,k,l,h=segment(p['dimension']);b,j,m,n=segment(p['reference'])
        # Ordinary external dimensions only. Independently authored manifest
        # must locate the actual closest contour/adjacent dimension pair.
        if a!=b or min(h,n)-max(l,m)<=EPS or abs(k-j)<=EPS:
            raise ValueError('parallel overlapping segments required')
        w1=evidence(page,actual,p['dimension'],'dimension')
        w2=evidence(page,actual,p['reference'],p['against'])
        gap=abs(k-j);limit=MIN[p['against']]
        state=('unverified_witness' if not (w1 and w2) else
                   'below_minimum' if gap<limit-EPS else
                   'boundary_review' if abs(gap-limit)<=EPS else 'selected_pair_ok')
        out.append({'id':p['id'],'against':p['against'],'centerline_gap_mm':round(gap,4),
                    'minimum_mm':limit,'both_visible':w1 and w2,'state':state})
    return out

def verify(pdf,manifest):
    if manifest.get('schema')!=1 or manifest.get('scope')!='addressed-external-dimension-spacing':
        raise ValueError('wrong manifest scope')
    if hashlib.sha256(Path(pdf).read_bytes()).hexdigest()!=manifest.get('pdf_sha256'):
        raise ValueError('PDF revision mismatch')
    with fitz.open(pdf) as doc:
        page=manifest.get('page')
        if type(page)!=int or not 1<=page<=len(doc) or doc.is_repaired or doc.needs_pass:
            raise ValueError('invalid document/page')
        rows=inspect(doc[page-1],manifest['pairs'])
    return {'scope':'selected declared external pairs only; not full conformity',
            'accepted':all(r['state']=='selected_pair_ok' for r in rows),
            'pairs':rows,'manufacturing_release_allowed':False}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('pdf');p.add_argument('manifest');a=p.parse_args()
    try: result=verify(a.pdf,json.loads(Path(a.manifest).read_text()))
    except (ValueError,TypeError,KeyError,AttributeError,RuntimeError,OSError) as exc:
        print(json.dumps({'accepted':False,'error':str(exc)},ensure_ascii=False))
        raise SystemExit(2)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    raise SystemExit(0 if result['accepted'] else 1)
