import sys,tempfile
from pathlib import Path
from reportlab.pdfgen import canvas
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'));from pdf_paper_line_width_screen import screen,U
with tempfile.TemporaryDirectory() as t:
 def mk(w,h,width):
  p=Path(t)/f'{w}-{width}.pdf';c=canvas.Canvas(str(p),pagesize=(w*U,h*U),invariant=True);c.setLineWidth(width*U);c.line(10*U,10*U,25*U,10*U);c.showPage();c.save();return screen(p)['pages'][0]
 assert mk(841,594,.22)['candidate_paths_below']==1
 assert mk(841,594,.3)['candidate_paths_below']==0
 assert mk(594,420,.22)['candidate_paths_below']==0
 assert mk(594,420,.18)['candidate_paths_below']==1
 print('PASS 4 actual PDF cases: A1 0.22 candidate, 0.3 no candidate; A2 0.22 no candidate, 0.18 candidate. Triage only')
