"""Actual glyph collision and exact independent regenerated STEP/PDF checks."""
from pathlib import Path
import tempfile,re,hashlib,json
from geometry import ROOT,model
from drawing import render
from pdf_glyph_collision_screen import review
def main():
 p=ROOT/'SPURV-0317.pdf';step=ROOT/'SPURV-0317.step'
 sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
 with tempfile.TemporaryDirectory() as d:
  t=Path(d);rp=t/'repeat.step';rf=t/'repeat.pdf';bad=t/'old.pdf'
  model(rp);render(rp,rf)
  norm=lambda p:re.sub(rb"(?<=FILE_NAME\('Open CASCADE Shape Model',)'[^']+'",b"'TIMESTAMP'",p.read_bytes(),count=1)
  assert norm(step)==norm(rp),'STEP normalized repeat failed'
  assert sha(p)==sha(rf),'Fresh independently imported STEP PDF exact repeat failed'
  render(step,bad,'old_caption_overlap');old=review(bad);assert any(q['text']=='В–В' for q in old['findings']),old
  v=review(p);assert v['all_text_runs']==63 and not v['findings'];v['old_title_collision']=old['findings'];v['fresh_independent_step_pdf_exact']=True;v['normalized_step_exact']=True
  (ROOT/'glyph-audit.json').write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n');print(v)
if __name__=='__main__':main()
