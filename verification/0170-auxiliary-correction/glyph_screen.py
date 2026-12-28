"""Screen one supported vector PDF: actual black glyph vs graphic ink.
ReportLab flat page operators only. No OCR, no inference of intentional overlap,
no universal ESKD verdict. Unsupported content is UNKNOWN, not clear.
"""
from pathlib import Path
import tempfile,hashlib,json,math
import fitz,numpy as np
from pypdf import PdfReader,PdfWriter
from pypdf.generic import ContentStream
U=72/25.4
ALLOWED={b'l',b'n',b'm',b'w',b'S',b'BT',b'Tm',b'Tf',b'TL',b'Tj',b'T*',b'ET',b'h',b'f*',b'q',b'Q',b'cm',b'd',b'c',b'W*',b're',b'rg'}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def fail(reason):raise ValueError(reason)
def coords(v):
    if isinstance(v,(fitz.Point,fitz.Rect)):return tuple(v)
    if isinstance(v,(tuple,list)):return tuple(coords(q) for q in v)
    return v
def key(obj,ignore=()):
    return tuple((k,coords(v)) for k,v in sorted(obj.items()) if k not in ignore)
def layers(src,text,stroke):
    for dst,kind in ((text,'text'),(stroke,'stroke')):
        r=PdfReader(str(src));w=PdfWriter(clone_from=r)
        p=w.pages[0];c=ContentStream(p.get_contents(),w)
        if any(op not in ALLOWED for _,op in c.operations):fail('unsupported content operator')
        if any(tuple(float(x) for x in args) not in ((0.,0.,0.),(1.,1.,1.)) for args,op in c.operations if op==b'rg'):fail('unexpected fill color')
        if kind=='text':
            c.operations=[([],b'n') if op in (b'S',b'f*') else (args,op) for args,op in c.operations]
        else:
            c.operations=[(args,op) for args,op in c.operations if op!=b'Tj']
        p.replace_contents(c);w.write(str(dst))
def fonts(doc,p):
    result={}
    for f in p.get_fonts(full=True):
        b=doc.extract_font(f[0])[-1];name=f[3].split('+')[-1]
        if b:
            h=hashlib.sha256(b).hexdigest()
            if name in result and result[name]!=h:fail('ambiguous embedded font')
            result[name]=h
    traces={tr['font'].split('+')[-1] for tr in p.get_texttrace()}
    if not traces<=result.keys():fail('unembedded used font')
    return result
def raster(p,box,dpi):
    if (box.width*dpi/72+2)*(box.height*dpi/72+2)>12_000_000:fail('glyph crop exceeds pixel budget')
    z=p.get_pixmap(matrix=fitz.Matrix(dpi/72,dpi/72),clip=box,colorspace=fitz.csGRAY,alpha=False)
    return (z.x,z.y,z.width,z.height),np.frombuffer(z.samples,dtype=np.uint8).reshape((z.height,z.width))
def review(src,dpi=600):
    if type(dpi)is not int or not 144<=dpi<=600:fail('unsupported raster density')
    with tempfile.TemporaryDirectory() as d:
        t=Path(d)/'t.pdf';s=Path(d)/'s.pdf'
        with fitz.open(src) as f:
            if len(f)!=1 or f.is_repaired or f.needs_pass:fail('one exact page required')
            p=f[0]
            if p.rotation or p.get_images(full=True) or p.get_xobjects() or list(p.annots() or []) or list(p.widgets() or []):fail('unsupported page objects')
            tr=p.get_texttrace()
            if not tr:fail('no vector text')
            if any(x.get('type')!=0 or x.get('opacity')!=1 or x.get('color') not in ((0.,0.,0.),(0.,),0.) for x in tr):fail('nonblack or nonfill text')
            layers(src,t,s)
            with fitz.open(t) as a,fitz.open(s) as b:
                q,z=a[0],b[0]
                if not p.rect==q.rect==z.rect:fail('page geometry changed')
                if [key(x,('seqno','linewidth')) for x in tr]!=[key(x,('seqno','linewidth')) for x in q.get_texttrace()] or z.get_texttrace():fail('text layer identity')
                if [key(x,('seqno',)) for x in p.get_drawings(extended=True)]!=[key(x,('seqno',)) for x in z.get_drawings(extended=True)]:fail('stroke layer identity')
                if any(x.get('type') in ('s','f','fs') for x in q.get_drawings(extended=True)):fail('unexpected paint in text layer')
                if fonts(f,p)!=fonts(a,q):fail('font program differs')
                findings=[];count=0
                for tr0 in tr:
                    text=''.join(chr(c[0]) for c in tr0['chars'])
                    if not text.strip():continue
                    box=fitz.Rect(tr0['bbox']);box=fitz.Rect(box.x0-1.5,box.y0-1.5,box.x1+1.5,box.y1+1.5)&p.rect
                    if not box.is_valid or box.is_empty:fail('bad glyph area')
                    keys=[raster(x,box,dpi) for x in (p,q,z)]
                    if len({x[0] for x in keys})!=1:fail('raster crop alignment')
                    F,T,S=(x[1] for x in keys)
                    if ((T<128)|(S<128)).any() and (((T<128)|(S<128))&~(F<128)).any():fail('isolated ink not visible')
                    if ((F<128)&(T>=250)&(S>=250)).any():fail('unexpected full-page ink')
                    overlap=int(((T<128)&(S<128)).sum());count+=1
                    if overlap:findings.append({'text':text,'bbox_mm':[round(v/U,3) for v in box],'overlap_pixels':overlap})
                if not count:fail('no nonempty text traces')
                return {'pdf_sha256':sha(src),'scope':'source-separated flat vector page; candidate intersections require contextual review','state':'REVIEW_SELECTED_INK_OVERLAP' if findings else 'NO_SELECTED_INK_OVERLAP','dpi':dpi,'all_text_runs':count,'findings':findings,'manufacturing_release_allowed':False}
def screen(path,dpi=600):
    try:return review(path,dpi)
    except (ValueError,TypeError,KeyError,AttributeError,RuntimeError,AssertionError,OverflowError,OSError) as exc:
        return {'pdf_sha256':sha(path),'state':'UNKNOWN_UNSUPPORTED','reason':str(exc),'manufacturing_release_allowed':False}
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('pdf',type=Path);p.add_argument('--dpi',type=int,default=600);a=p.parse_args()
    print(json.dumps(screen(a.pdf,a.dpi),ensure_ascii=False,indent=2))
