import json, tempfile, shutil, sys
from pathlib import Path
import fitz
from audit import audit,digest,U
root=Path(sys.argv[1]);base=audit(root);assert base['spec_pages']==36 and base['detail_rows_extracted']==159 and not base['errors']
assert base['classifications']=={'blank_screen':159}
record=next(r for r in base['specifications'] if r['id']=='СПУРВ.0304'); spec=Path(record['spec_path']);row=record['detail_rows'][0]; x0,y0,x1,y1=row['zone_mm'];ym=(y0+y1)/2
src_report=json.loads((root/'verification/spec-form2-current.json').read_text());src=next(r for r in src_report['sheets'] if r['spec_path']==str(spec));tests=['actual full 36 pages']
with tempfile.TemporaryDirectory() as td:
 p=Path(td);(p/'verification').mkdir();(p/spec.parent).mkdir(parents=True,exist_ok=True);shutil.copy(root/'examples/corpus-v1.json',p/'examples/corpus-v1.json');shutil.copy(root/spec.with_suffix('.csv'),p/spec.with_suffix('.csv'))
 def altered(name,fn,expect,rehash=True):
  out=p/spec
  with fitz.open(root/spec) as d:
   fn(d[0]);d.save(out)
  s={**src,'spec_sha256':digest(out) if rehash else src['spec_sha256']};(p/'verification/spec-form2-current.json').write_text(json.dumps({'sheets':[s]}))
  try:o=audit(p)
  except ValueError:
   assert expect=='hash';tests.append(name);return
  assert expect!='hash';assert o['specifications'][0]['detail_rows'][0]['status']==expect,(name,o);tests.append(name)
 def addfmt(page):page.insert_text((21*U,(ym+0.9)*U),'A2',fontsize=2.2*U,fontname='helv',color=(0,0,0))
 altered('unbound changed spec rejected',addfmt,'hash',False)
 altered('format text classified, not assumed approved',addfmt,'format_text')
 altered('unread graphics in supposedly blank cell',lambda p:p.draw_rect(fitz.Rect(22*U,(ym-.5)*U,24*U,(ym+.5)*U),color=(0,0,0),fill=(0,0,0)),'unread_ink')
 altered('black vector outside tested format cell is not a format',lambda p:p.draw_rect(fitz.Rect(29*U,(ym-.5)*U,31*U,(ym+.5)*U),color=(0,0,0),fill=(0,0,0)),'blank_screen')
print(json.dumps({'tests':tests,'passed':len(tests),'scope':'actual PDF screen and physical mutation diagnostics only'},ensure_ascii=False,indent=2))
