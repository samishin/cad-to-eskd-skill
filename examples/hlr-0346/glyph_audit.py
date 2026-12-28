"""Re-run independent source-layer masks on exact 0346 drawing and specification."""
from pathlib import Path
import json
from pdf_glyph_collision_screen import review
ROOT=Path(__file__).parent
if __name__=='__main__':
 for name,out in [('SPURV-0346.pdf','glyph-audit.json'),('specification.pdf','spec-glyph-audit.json')]:
  r=review(ROOT/name);assert not r['findings'],r
  (ROOT/out).write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
  print(name,r['all_text_runs'],'PASS')
