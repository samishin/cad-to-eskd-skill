"""Source-separated check of actual exported glyph/line ink for a narrow PDF fragment.

Full, text-only and stroke-only exports must come from the same renderer,
page and revision. Reject unsupported content instead of treating absent
evidence as clear. Not an OCR tool or a general PDF normal-control checker.
"""
from collections import Counter
import hashlib,json,math
from pathlib import Path
import fitz
import numpy as np
U=72/25.4

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def fail(reason):raise ValueError(reason)
def key_text(t):
    if t['type']!=0 or t.get('opacity')!=1 or t.get('color') not in ((0.,0.,0.),(0.,),0.):fail('unsupported text color or opacity')
    return (t['font'],t['size'],tuple(t['dir']),t.get('wmode'),
            tuple((a,b,tuple(c),tuple(d)) for a,b,c,d in t['chars']))
def key_path(d):
    if d['type']!='s' or d.get('level',0)!=0 or d.get('stroke_opacity')!=1 or d.get('color')!=(0.,0.,0.) or (d.get('width') or 0)<=0 or d.get('dashes') not in ('[] 0',None) or d.get('closePath'):
        fail('unsupported stroke, fill, dash, clip or opacity')
    if not d['items'] or any(i[0]!='l' for i in d['items']):fail('non-straight or unsupported path')
    return (d['width'],tuple(d.get('lineCap',(0,0,0))),d.get('lineJoin',0),
            tuple((tuple(i[1]),tuple(i[2])) for i in d['items']))
def inventory(p):
    # All page content must be these two kinds. Hidden or covered content is
    # not accepted as a matching isolated export.
    if p.rotation or p.get_images(full=True) or p.get_xobjects() or list(p.annots() or []) or list(p.widgets() or []):
        fail('unsupported rotated, image, XObject, annotation or form page')
    if any(t not in ('fill-text','stroke-path') for t,*_ in p.get_bboxlog()):fail('unsupported page drawing operator')
    t=Counter(key_text(x) for x in p.get_texttrace())
    d=Counter(key_path(x) for x in p.get_drawings(extended=True))
    if any(n>1 for n in list(t.values())+list(d.values())):fail('ambiguous duplicate layer elements')
    return t,d
def embedded_font_identity(doc,page,text_runs):
    names={x[0] for x in text_runs}
    out={}
    for f in page.get_fonts(full=True):
        base,ext,kind,buf=doc.extract_font(f[0])
        plain=base.split('+',1)[-1]
        if plain in names:
            if not buf or plain in out:fail('unembedded or ambiguous font program')
            out[plain]=(ext,kind,hashlib.sha256(buf).hexdigest())
    if set(out)!=names:fail('missing used embedded font program')
    return out

def pixels(page,box,dpi):
    pix=page.get_pixmap(matrix=fitz.Matrix(dpi/72,dpi/72),clip=box,colorspace=fitz.csGRAY,alpha=False)
    return (pix.x,pix.y,pix.width,pix.height),np.frombuffer(pix.samples,dtype=np.uint8).reshape((pix.height,pix.width))
def review(full,text,stroke,*,zone_mm,dpi=600):
    if type(dpi)is not int or not 144<=dpi<=600:fail('unsupported raster density')
    if len(zone_mm)!=4 or not all(isinstance(v,(int,float)) and math.isfinite(v) for v in zone_mm) or not (zone_mm[0]<zone_mm[2] and zone_mm[1]<zone_mm[3]):fail('bad paper crop')
    box=fitz.Rect([v*U for v in zone_mm])
    if (box.width*dpi/72+2)*(box.height*dpi/72+2)>12_000_000:fail('crop exceeds bounded raster budget')
    with fitz.open(full) as f,fitz.open(text) as t,fitz.open(stroke) as s:
        if any(len(x)!=1 or x.is_repaired or x.needs_pass for x in (f,t,s)):fail('need exact single PDF pages')
        p,q,r=f[0],t[0],s[0]
        if not p.rect==q.rect==r.rect or not p.rect.contains(box):fail('page or crop mismatch')
        ft,fs=inventory(p);tt,ts=inventory(q);st,ss=inventory(r)
        if not ft or not fs or ts or st or ft!=tt or fs!=ss:fail('isolated layer identities do not match exact full export')
        if embedded_font_identity(f,p,ft)!=embedded_font_identity(t,q,tt):fail('isolated embedded font bytes differ')
        a,A=pixels(p,box,dpi);b,B=pixels(q,box,dpi);c,C=pixels(r,box,dpi)
        if a!=b or a!=c:fail('raster sample grid mismatch')
        ink_a=A<128;ink_b=B<128;ink_c=C<128
        if not ink_b.any() or not ink_c.any():fail('no actual glyph or stroke ink in selected crop')
        if ((ink_b|ink_c)&~ink_a).any() or (ink_a&(B>=250)&(C>=250)).any():fail('visible full page inconsistent with isolated layers')
        overlap=int((ink_b&ink_c).sum())
        return {'state':'selected_ink_overlap' if overlap else 'no_selected_ink_overlap',
                'overlap_pixels':overlap,'dpi':dpi,'zone_mm':list(zone_mm),
                'text_ink_pixels':int(ink_b.sum()),'stroke_ink_pixels':int(ink_c.sum()),
                'exact_text_runs':len(ft),'exact_paths':len(fs),
                'sha256':{k:sha(v) for k,v in [('full',full),('text',text),('stroke',stroke)]},
                'scope':'same-renderer exact simple black text and line layer fragment; pixel threshold diagnostic only',
                'manufacturing_release_allowed':False}

if __name__=='__main__':
    import argparse
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('full',type=Path);a.add_argument('text',type=Path);a.add_argument('stroke',type=Path);a.add_argument('--zone-mm',nargs=4,type=float,required=True);a.add_argument('--dpi',type=int,default=600)
    x=a.parse_args();print(json.dumps(review(x.full,x.text,x.stroke,zone_mm=x.zone_mm,dpi=x.dpi),ensure_ascii=False,indent=2))
