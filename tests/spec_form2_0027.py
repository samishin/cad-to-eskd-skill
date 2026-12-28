"""Fixed fixture: verify explicit blank field 9 and linked specification revision."""
from pathlib import Path
import hashlib,json,sys,tempfile
import fitz
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'scripts'))
from reworked_assembly_sheet import U,audit,draw,spec
from verify_corpus import _measure_archived
folder=root/'examples/reworked-assembly';req=json.loads((folder/'requirements.json').read_text());pdf=folder/'drawing.pdf';bom=folder/'specification.pdf';old=Path(sys.argv[1]);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(bom)==req['specification_sha256']
with tempfile.TemporaryDirectory() as td:
 tmp=Path(td);d,b=tmp/'regen-drawing.pdf',tmp/'regen-spec.pdf';draw(d,req);spec(b,req);assert d.read_bytes()==pdf.read_bytes() and b.read_bytes()==bom.read_bytes();audit(pdf,bom,req)
 with fitz.open(old) as a,fitz.open(bom) as b:
  # Prove table and form outside field 9 remain byte-identical as raster.
  for box in ((20,5,205,251.5),):
   m=fitz.Matrix(3,3);clip=fitz.Rect(*[v*U for v in box]);assert a[0].get_pixmap(matrix=m,clip=clip).samples==b[0].get_pixmap(matrix=m,clip=clip).samples
 def reject(name,p,token):
  try:audit(pdf,p,req)
  except ValueError as e:assert token in str(e),str(e);print(name,str(e))
  else:raise AssertionError('accepted '+name)
 reject('legacy obsolete form2',old,'FORM2_GRID')
 for name in ('forged_org','extra_line','mask_form_border'):
  p=tmp/(name+'.pdf')
  with fitz.open(bom) as d:
   page=d[0]
   if name=='forged_org':page.insert_text((175*U,286*U),'FALSE ORG',fontsize=8)
   elif name=='extra_line':page.draw_line((180*U,279*U),(180*U,290*U),width=.3*U)
   else:page.draw_rect(fitz.Rect(*(x*U for x in (166,291.5,170,292.5))),color=None,fill=(1,1,1),overlay=True)
   d.save(p)
  reject(name,p,{'forged_org':'FORM2_FIELD','extra_line':'FORM2_FIELD9','mask_form_border':'FORM2_GRID'}[name])
 # Linked hash guard: even a valid regenerated drawing cannot accompany an old spec hash.
 bad=tmp/'wrong-req.json';bad.write_text(json.dumps({**req,'specification_sha256':sha(old)}))
 row={'profile':'reworked_assembly','requirements':bad,'pdf':pdf,'step':folder/'finished.step'}
 try:_measure_archived(row,root,Path('/usr/lib/freecad/lib'),'/usr/bin/python3',tmp)
 except ValueError as e:assert 'Связанные спецификация' in str(e),str(e);print('wrong_spec_hash',e)
 else:raise AssertionError('old linked spec hash accepted')
print('PASS: spec table unchanged; 5 negatives rejected; SB byte-identical')
