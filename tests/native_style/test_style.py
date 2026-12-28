"""Actual native archived PDF, width mutations and section color failure."""
import argparse,sys,json,tempfile,hashlib
from pathlib import Path
import fitz
from pypdf import PdfReader,PdfWriter
from pypdf.generic import ContentStream,FloatObject,NameObject
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'scripts'))
from native_housing_pdf_style import audit,U
from native_techdraw_style import chromatic_areas
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def compare(a,b):
 with fitz.open(str(a)) as da,fitz.open(str(b)) as db:
  x,y=da[0],db[0]
  return x.rect==y.rect and x.get_text('words')==y.get_text('words')
def width_mutate(src,out,which,new):
 r=PdfReader(src);w=PdfWriter(clone_from=r);page=w.pages[0];cs=ContentStream(page.get_contents(),w);n=0
 for a,o in cs.operations:
  # For this exact Qt-exported fixture the role paths use numerical width
  # operands 6 and 2.5 under the known transform. Independent audit measures physical width.
  if o==b'w' and abs(float(a[0])-which)<1e-5:a[0]=FloatObject(new);n+=1
 assert n
 page[NameObject('/Contents')]=w._add_object(cs)
 with out.open('wb') as f:w.write(f)
 return n
p=argparse.ArgumentParser();p.add_argument('--historical-dir',type=Path);args=p.parse_args()
src=ROOT/'examples/demo-pair/housing/drawing.pdf';r=audit(src)
assert not r['findings'],r
assert not chromatic_areas(src)
out={'positive':r,'negative':[],'actual_reexports':[],'manufacturing_release_allowed':False,'native_kompas_tested':False}
with tempfile.TemporaryDirectory() as d:
 d=Path(d)
 for label,which,w in (('main_045',6,4.5),('thin_010',2.5,1.0),('thin_035',2.5,3.5)):
  f=d/(label+'.pdf');count=width_mutate(src,f,which,w);assert compare(src,f)
  r=audit(f);assert r['findings'],r;out['negative'].append({'case':label,'changed_operators':count,'same_page_words':True,'audit':r})
 f=d/'blue.pdf'
 with fitz.open(str(src)) as q:
  q[0].draw_rect(fitz.Rect(*(v*U for v in (80,195,95,205))),color=None,fill=(0,.06,1),overlay=True,fill_opacity=.4);q.save(str(f))
 r=audit(f);assert any(x['role']=='section_color' for x in r['findings']);assert chromatic_areas(f);assert compare(src,f)
 out['negative'].append({'case':'blue_overlay','same_page_words':True,'audit':r,'svg_guard':chromatic_areas(f)})
 if args.historical_dir:
  for name in ('archive-before-drawing.pdf','original-reexport.pdf','corrected.pdf','corrected2.pdf','try4.pdf'):
   f=args.historical_dir/name;a=audit(f);assert compare(src,f)
   color=chromatic_areas(f)
   assert bool(color)==bool(a['roles']['chromatic_vector_fills'])
   if name=='try4.pdf':assert not a['findings']
   else:assert a['findings']
   out['actual_reexports'].append({'file':name,'same_page_words':True,'audit':a,'svg_guard':color})
print(json.dumps(out,ensure_ascii=False,indent=2))
