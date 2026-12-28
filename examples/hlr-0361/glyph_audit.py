"""Re-run independent source-layer masks on exact 0361 drawing."""
from pathlib import Path
import json,hashlib
from pdf_glyph_collision_screen import review
ROOT=Path(__file__).parent
if __name__=='__main__':
 p=ROOT/'SPURV-0361.pdf';r=review(p);assert not r['findings'],r
 r['pdf_sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
 (ROOT/'glyph-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
 print(r['all_text_runs'],'PASS')
