"""Reproduce the observed pre-correction section-letter/size-line collision."""
import json,tempfile
from pathlib import Path
import drawing
from geometry import ROOT,sha
from glyph_audit import review_layer_pair
from check import verify_pdf
def audit():
 step=ROOT/'SPURV-0316.step';pdf=ROOT/'SPURV-0316.pdf'
 current=review_layer_pair(pdf,pdf);assert not current['overlap_cases']
 with tempfile.TemporaryDirectory() as td:
  old=Path(td)/'old.pdf'
  saved=drawing.MARKS
  try:
   drawing.MARKS=[(tip,d,o,lab,(pos[0],211) if lab in ('Б','В') and pos[1]==225 else pos) for tip,d,o,lab,pos in saved]
   drawing.render(step,old)
  finally:drawing.MARKS=saved
  assert sha(old)!=sha(pdf)
  w=review_layer_pair(old,old);assert len(w['overlap_cases'])==2 and {r['text'] for r in w['overlap_cases']}=={'Б','В'}
  try:verify_pdf(old,drawing.actual(str(step.resolve()),sha(step)),heavy=False,contours=False)
  except AssertionError as e:why=str(e)
  else:raise AssertionError('old wrong letters accepted')
  return {'old_pdf_sha256':sha(old),'new_pdf_sha256':sha(pdf),'negative_count':1,'observed_old_glyph_collisions':w['overlap_cases'],'current_collisions':current['overlap_cases'],'physical_check_rejected':why,'manufacturing_release_allowed':False}
if __name__=='__main__':
 r=audit();(ROOT/'section-letter-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(r)
