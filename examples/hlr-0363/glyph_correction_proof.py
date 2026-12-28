"""Reproduce earlier B-label collision, using same immutable STEP and current drawing except the old label address."""
from pathlib import Path
import tempfile,json,hashlib
import drawing
from pdf_glyph_collision_screen import review
ROOT=Path(__file__).parent
if __name__=='__main__':
 p=ROOT/'SPURV-0363.step';f=ROOT/'SPURV-0363.pdf';old=list(drawing.MARKS)
 with tempfile.TemporaryDirectory() as td:
  x=Path(td)/'old.pdf'
  drawing.MARKS=[(t,d,o,lab,(270,160) if t==(255,166) else anchor) for t,d,o,lab,anchor in old]
  drawing.render(p,x)
  r=review(x);c=[q for q in r['findings'] if q['text']=='Б' and q['overlap_pixels']>0];assert len(c)==1,'old actual glyph collision not reproduced'
  drawing.MARKS=old
  q=review(f);assert not q['findings'],'current actual glyph collisions'
  out={'scope':'isolated actual old B placement negative; only label address changed; no production claim','negative':{'mutation':'old_top_B_label_glyph_overlap','findings':c},'current_pdf_sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'current_full_glyph_findings':q['findings'],'old_pdf_sha256':hashlib.sha256(x.read_bytes()).hexdigest()}
  (ROOT/'glyph-correction-proof.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(out)
