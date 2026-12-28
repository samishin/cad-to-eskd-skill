"""Actual full source-separated glyph screen and independent repeat."""
from pathlib import Path
import tempfile,re,hashlib,json
from geometry import ROOT,make_model
from drawing import render,specification,spec_csv,occurrences_csv
from pdf_glyph_collision_screen import review
from assembly_intake import read_inventory
def main():
 p=ROOT/'SPURV-0323.pdf';s=ROOT/'specification.pdf';step=ROOT/'SPURV-0323.step'
 sha=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
 with tempfile.TemporaryDirectory() as d:
  t=Path(d);rp=t/'repeat.step';rf=t/'repeat.pdf';rs=t/'specification.pdf';rc=t/'specification.csv';ro=t/'occurrences.csv'
  make_model(rp);render(rp,rf);specification(rs);spec_csv(rc);occurrences_csv(ro)
  norm=lambda x:re.sub(rb"(FILE_NAME\('[^']*',)'[^']+'",rb"\1'TIMESTAMP'",x.read_bytes(),count=1)
  exact=norm(step)==norm(rp)
  actual=read_inventory(step);rep=read_inventory(rp)
  def contract(r):return [(x['occurrence_name_observed'],x['address_xcaf'],x['definition_label'],x['world_matrix_mm']) for x in r['occurrences'] if x['kind']=='leaf']
  assert contract(actual)==contract(rep),'fresh exact XCAF contract failed'
  assert all(sha(ROOT/f.name)==sha(f) for f in (rs,rc,ro)) and sha(p)==sha(rf),'Fresh PDF/spec/CSV byte replay failed'
  v=review(p);sp=review(s);assert not v['findings'] and not sp['findings'],(v,sp)
  v.update(fresh_independent_step_pdf_exact=True,normalized_step_exact=exact,exact_actual_XCAF_contract=True,repeat_spec_pdf_csv_byte_exact=True)
  (ROOT/'glyph-audit.json').write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n');(ROOT/'spec-glyph-audit.json').write_text(json.dumps(sp,ensure_ascii=False,indent=2)+'\n');print(v,sp)
if __name__=='__main__':main()
