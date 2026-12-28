"""Role-addressed A1 print-oriented PoC. No plotter, no general compliance claim."""
from pathlib import Path
import math,hashlib,json,collections,tempfile
import fitz,numpy as np
from pypdf import PdfReader,PdfWriter
from pypdf.generic import ContentStream,NameObject,DecodedStreamObject,FloatObject
ROOT=Path(__file__).parent
U=72/25.4
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def num(w):return round(w/U,3)
def coords(v):
 if isinstance(v,(fitz.Point,fitz.Rect)):return tuple(v)
 if isinstance(v,(list,tuple)):return tuple(coords(q) for q in v)
 return v
def path_key(d):
 # positions, clipping geometry, fill/linecap/dash role exactly; ignore only width.
 return tuple((k,coords(v)) for k,v in sorted(d.items()) if k not in ('width',))
def text_key(t):
 return tuple((k,coords(v)) for k,v in sorted(t.items()) if k not in ('seqno','linewidth'))
def layers(src,text,stroke):
 for path,what in ((text,'text'),(stroke,'stroke')):
  r=PdfReader(str(src));w=PdfWriter(clone_from=r)
  p=w.pages[0];c=ContentStream(p.get_contents(),w)
  allowed={b'l',b'n',b'm',b'w',b'S',b'BT',b'Tm',b'Tf',b'TL',b'Tj',b'T*',b'ET',b'h',b'f*',b'q',b'Q',b'cm',b'd',b'c',b'W*'}
  assert all(op in allowed for _,op in c.operations),'unhandled source operator'
  if what=='text':c.operations=[([],b'n') if op in (b'S',b'f*') else (args,op) for args,op in c.operations]
  else:c.operations=[(args,op) for args,op in c.operations if op!=b'Tj']
  p.replace_contents(c)
  w.write(str(path))
def pix(page,rect,dpi=600):
 z=page.get_pixmap(matrix=fitz.Matrix(dpi/72,dpi/72),clip=rect,colorspace=fitz.csGRAY,alpha=False)
 return (z.x,z.y,z.width,z.height),np.frombuffer(z.samples,dtype=np.uint8).reshape((z.height,z.width))
def review_layer_pair(old,new):
 with tempfile.TemporaryDirectory() as d:
  p=Path(d); ot=p/'ot.pdf';os=p/'os.pdf';nt=p/'nt.pdf';ns=p/'ns.pdf';layers(old,ot,os);layers(new,nt,ns)
  files=[old,new,ot,os,nt,ns]
  ds=[fitz.open(str(x)) for x in files]
  try:
   a,b,at,ast,bt,bst=[d[0] for d in ds]
   assert [text_key(x) for x in a.get_texttrace()]==[text_key(x) for x in at.get_texttrace()]==[text_key(x) for x in bt.get_texttrace()]==[text_key(x) for x in b.get_texttrace()]
   assert not ast.get_texttrace() and not bst.get_texttrace()
   # Extracted painting geometry including clips, paths, fill arrows all unchanged.
   def only_paths(p):return [tuple((k,coords(v)) for k,v in sorted(d.items()) if k!='seqno') for d in p.get_drawings(extended=True)]
   assert only_paths(a)==only_paths(ast) and only_paths(b)==only_paths(bst)
   def fonts(doc,page):
    return {f[3].split('+')[-1]:hashlib.sha256(doc.extract_font(f[0])[-1]).hexdigest() for f in page.get_fonts(full=True) if doc.extract_font(f[0])[-1]}
   assert fonts(ds[0],a)==fonts(ds[1],b)==fonts(ds[2],at)==fonts(ds[4],bt)
   # Bounded physical crop per *every* text trace; not bbox intersection. Both masks actual raster.
   findings=[]
   for tr in b.get_texttrace():
    text=''.join(chr(c[0]) for c in tr['chars']);box=fitz.Rect(tr['bbox'])
    box=fitz.Rect(box.x0-1.5,box.y0-1.5,box.x1+1.5,box.y1+1.5)&b.rect
    if not text.strip():continue
    values=[pix(pg,box) for pg in (a,b,at,ast,bt,bst)];assert len({x[0] for x in values})==1
    A,B,T0,S0,T1,S1=[x[1] for x in values]
    assert np.array_equal(T0,T1),'glyph raster changed'
    # Actual visible full page must agree with separated black sources.
    for F,T,S in ((A,T0,S0),(B,T1,S1)):
     assert not (((T<128)|(S<128))&~(F<128)).any(),'layer union not visible'
     assert not ((F<128)&(T>=250)&(S>=250)).any(),'unexpected ink'
    o=(T0<128)&(S0<128);n=(T1<128)&(S1<128)
    new_only=int((n&~o).sum());old_only=int((o&~n).sum())
    findings.append({'text':text,'bbox_mm':[round(x/U,3) for x in box],'old_overlap_pixels':int(o.sum()),'new_overlap_pixels':int(n.sum()),'added_pixels':new_only,'removed_pixels':old_only})
   return {'dpi':600,'glyph_source_identity':True,'exact_painting_paths_and_clips_identity':True,'all_text_runs':len(findings),'overlap_cases':[q for q in findings if q['old_overlap_pixels'] or q['new_overlap_pixels']],'new_only_cases':[q for q in findings if q['added_pixels']],'total_added_pixels':sum(q['added_pixels'] for q in findings),'manufacturing_release_allowed':False}
  finally:
   for d in ds:d.close()

if __name__=="__main__":
 p=ROOT/"SPURV-0248.pdf";r=review_layer_pair(p,p);r['pdf_sha256']=sha(p);assert not r["overlap_cases"],r["overlap_cases"];(ROOT/"glyph-audit.json").write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n");print(r)
