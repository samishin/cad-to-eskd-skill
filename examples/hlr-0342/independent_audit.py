"""Actual same-volume taper/window alternatives, physical base hatch partial mask."""
from pathlib import Path
import tempfile,json,math
import fitz
from geometry import ROOT,read,model
from check_model import check_model,sha
from drawing import actual
from check import verify_pdf
U=72/25.4
def run(step,pdf):
 with tempfile.TemporaryDirectory() as td:
  t=Path(td);s=read(step);ev=s.Volume();same=[]
  for key in ('W2_round','R1_reverse','R2_reverse','R1_constant','R2_constant','R1_shift_y','R2_shift_y'):
   q=t/(key+'.step');model(q,key);m=read(q);assert abs(m.Volume()-ev)<.001
   try:check_model(q)
   except AssertionError as e:reason=str(e)
   else:raise AssertionError('same-volume variant accepted')
   same.append({'mutation':key,'actual_volume_mm3':m.Volume(),'absolute_delta_mm3':abs(m.Volume()-ev),'rejected':reason})
  # Retain exact original hatch source lines and overlay white in actual base material of longitudinal C.
  masked=t/'base_hatch_white.pdf'
  with fitz.open(pdf) as doc:
   p=doc[0];p.draw_rect(fitz.Rect(180*U,387*U,200*U,397*U),color=None,fill=(1,1,1),overlay=True);doc.save(masked,no_new_id=True)
  gs=actual(str(step.resolve()),sha(step))
  try:verify_pdf(masked,gs,heavy=True,contours=True)
  except AssertionError as e:why=str(e)
  else:raise AssertionError('white-masked longitudinal base material accepted')
  return {'step_sha256':sha(step),'pdf_sha256':sha(pdf),'same_volume_actual_witnesses':same,'actual_base_hatch_mask':{'paper_bbox_mm':[180,387,200,397],'mutated_pdf_sha256':sha(masked),'rejected':why or 'base material raster hatch missing','retained_source_hatch_vectors':True},'manufacturing_release_allowed':False}
if __name__=='__main__':
 r=run(ROOT/'SPURV-0342.step',ROOT/'SPURV-0342.pdf');(ROOT/'independent-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print('PASS',r)
