"""Actual full source-separated glyph screen and independent CAD/PDF replay."""
from pathlib import Path
import tempfile,re,hashlib,json
from geometry import ROOT,model
from drawing import render
from pdf_glyph_collision_screen import review
def main():
 p=ROOT/'SPURV-0327.pdf';step=ROOT/'SPURV-0327.step'
 sha=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
 with tempfile.TemporaryDirectory() as d:
  t=Path(d);rp=t/'repeat.step';rf=t/'repeat.pdf'
  model(rp);render(rp,rf)
  norm=lambda x:re.sub(rb"(?<=FILE_NAME\('Open CASCADE Shape Model',)'[^']+'",b"'TIMESTAMP'",x.read_bytes(),count=1)
  assert norm(step)==norm(rp),'STEP normalized repeat failed'
  assert sha(p)==sha(rf),'Fresh PDF byte replay failed'
  v=review(p);assert not v['findings'],v
  v.update(fresh_independent_step_pdf_exact=True,normalized_step_exact=True)
  (ROOT/'glyph-audit.json').write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n');print(v)
if __name__=='__main__':main()
