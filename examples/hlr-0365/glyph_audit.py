"""Re-run independent source-layer masks on all four exact educational documents."""
from pathlib import Path
import json,hashlib
from pdf_glyph_collision_screen import review
ROOT=Path(__file__).parent
if __name__=='__main__':
 for n,f in [('assembly','SPURV-0365.pdf'),('P1','P1.pdf'),('P2','P2.pdf'),('spec','specification.pdf')]:
  r=review(ROOT/f);assert not r['findings'],r
  r['pdf_sha256']=hashlib.sha256((ROOT/f).read_bytes()).hexdigest();(ROOT/f'{n}-glyph-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
  print(n,r['all_text_runs'],'PASS')
