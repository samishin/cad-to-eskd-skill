"""Run against installed candidate root. No changes to candidate files."""
from pathlib import Path
import tempfile,sys,json
import fitz
root=Path(sys.argv[1]).resolve(); sys.path.insert(0,str(root/'scripts'))
from flange_sheet import check,drawing
from assembly_sheet import U
g=json.loads((root/'examples/flange/geometry.json').read_text())
source=root/'examples/flange/drawing.pdf'
old=Path(sys.argv[2]).resolve()
with tempfile.TemporaryDirectory() as td:
 t=Path(td);regen=t/'regen.pdf';m=drawing(regen,g)
 assert regen.read_bytes()==source.read_bytes()
 assert check(source,g,m)['form1']['form1_mm']==[185,55]
 def reject(p,code):
  try:check(p,g,m)
  except ValueError as e:
   assert code in str(e),str(e);return str(e)
  raise AssertionError('unexpected acceptance '+str(p))
 # Original abbreviated stamp and left-field TT no longer accepted.
 print('legacy:',reject(old,'equal'))
 for name in ('forged_org','extra_separator','masked_designation'):
  p=t/(name+'.pdf')
  with fitz.open(source) as d:
   pg=d[0]
   if name=='forged_org':pg.insert_text((385*U,284*U),'FALSE ORG',fontsize=8)
   elif name=='extra_separator':pg.draw_line((385*U,277*U),(385*U,292*U),width=.3*U)
   else:
    hit=pg.search_for('СПУРВ.0012')
    assert len(hit)==1;pg.draw_rect(hit[0],fill=(1,1,1),color=(1,1,1),overlay=True)
   d.save(p)
  print(name,reject(p,{'forged_org':'графа 9','extra_separator':'FIELD9','masked_designation':'графа 2'}[name]))
