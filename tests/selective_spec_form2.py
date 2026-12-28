"""Independent graph9 regression on the fixed 0037 specification."""
from pathlib import Path
import json,sys,tempfile,subprocess,hashlib
import fitz
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'scripts'))
from selective_support_sheet import audit,draw,spec,U
from verify_corpus import _measure_archived
r=root/'examples/selective-support';q=json.loads((r/'requirements.json').read_text());old=Path(sys.argv[1]);sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
g=json.loads(subprocess.check_output(['/usr/bin/python3',str(root/'scripts/selective_support_geometry.py'),str(r/'support.step'),str(r/'requirements.json'),'--freecad-lib','/usr/lib/freecad/lib'],text=True))
assert sha(r/'specification.pdf')==q['specification_sha256']
with tempfile.TemporaryDirectory() as td:
 tmp=Path(td);d,b=tmp/'drawing.pdf',tmp/'specification.pdf';draw(d,g,q);spec(b,q);assert d.read_bytes()==(r/'drawing.pdf').read_bytes() and b.read_bytes()==(r/'specification.pdf').read_bytes();audit(d,b,g,q)
 with fitz.open(old) as a,fitz.open(b) as z:
  for box in ((20,5,205,251.5),):
   m=fitz.Matrix(3,3);clip=fitz.Rect(*[v*U for v in box]);assert a[0].get_pixmap(matrix=m,clip=clip).samples==z[0].get_pixmap(matrix=m,clip=clip).samples
 def reject(name,p):
  try:audit(d,p,g,q)
  except ValueError as e:assert str(e)=='SELECTIVE_PDF_SPEC_STAMP',str(e);print(name,str(e))
  else:raise AssertionError('accepted '+name)
 reject('legacy organization text',old)
 for name in ('forged_org','extra_line','mask_form_border'):
  p=tmp/(name+'.pdf')
  with fitz.open(b) as document:
   page=document[0]
   if name=='forged_org':page.insert_text((175*U,286*U),'FALSE ORG',fontsize=8)
   elif name=='extra_line':page.draw_line((180*U,279*U),(180*U,290*U),width=.3*U)
   else:page.draw_rect(fitz.Rect(*(x*U for x in (166,291.5,170,292.5))),color=None,fill=(1,1,1),overlay=True)
   document.save(p)
  reject(name,p)
 bad=tmp/'wrong-req.json';bad.write_text(json.dumps({**q,'specification_sha256':sha(old)}))
 row={'profile':'selective_support','requirements':bad,'pdf':r/'drawing.pdf','step':r/'support.step'}
 try:_measure_archived(row,root,Path('/usr/lib/freecad/lib'),'/usr/bin/python3',tmp)
 except ValueError as e:assert 'Изменилась связанная спецификация' in str(e),str(e);print('wrong_spec_hash',e)
 else:raise AssertionError('old linked spec hash accepted')
print('PASS: spec table unchanged; 5 negatives rejected; SB byte-identical')
