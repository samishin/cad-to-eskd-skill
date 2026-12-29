"""Physical source-only regression: intentionally drawn stroke crossing actual glyph."""
import tempfile,json,hashlib
from pathlib import Path
import fitz
from pdf_glyph_collision_screen import review
from sheet_style import U
from geometry import ROOT
pdf=ROOT/'SPURV-0394.pdf'
p=review(pdf);assert p['state']=='NO_SELECTED_INK_OVERLAP' and not p['findings']
with tempfile.TemporaryDirectory() as td:
 path=Path(td)/'wrong.pdf'
 import drawing
 drawing.render(ROOT/'SPURV-0394.step',path,'glyph_collision')
 bad=review(path);assert bad['findings'],bad
 print(json.dumps({'actual_pdf_sha256':hashlib.sha256(pdf.read_bytes()).hexdigest(),'positive':p['state'],'actual_mutant_state':bad['state'],'negative_count':1,'findings':bad['findings']},ensure_ascii=False,indent=2))
