"""Actual address-specific old cut letters, equal-volume STEP substitution, exact distinct negative; no production."""
from pathlib import Path
import tempfile,json,math
from geometry import ROOT,sha,read,model
from drawing import render
from check_model import check_model
from glyph_audit import review_layer_pair

def run(step,pdf):
    with tempfile.TemporaryDirectory() as td:
        t=Path(td);mut=t/'old_cut_labels.pdf';render(step,mut,'old_cut_labels')
        assert sha(mut)!=sha(pdf)
        old=review_layer_pair(mut,mut);new=review_layer_pair(pdf,pdf)
        assert not new['overlap_cases']
        assert sorted((c['text'],c['old_overlap_pixels']) for c in old['overlap_cases'])==[('Б',55),('В',7)]
        q=t/'equal_volume.step';model(q,'swap_cone_sphere')
        oldshape=read(q);shape=read(step);assert abs(oldshape.Volume()-shape.Volume())<.001
        try:check_model(q)
        except AssertionError as e:reason=str(e)
        else:raise AssertionError('equal-volume substitution accepted')
        return {'step_sha256':sha(step),'pdf_sha256':sha(pdf),'negative_cut_letters_pdf_sha256':sha(mut),'old_cut_labels_overlaps':old['overlap_cases'],'new_overlap_count':len(new['overlap_cases']),'actual_text_runs':new['all_text_runs'],'equal_volume_nominal_mm3':shape.Volume(),'equal_volume_substitution_mm3':oldshape.Volume(),'equal_volume_absolute_difference_mm3':abs(oldshape.Volume()-shape.Volume()),'equal_volume_rejected':reason,'manufacturing_release_allowed':False}

if __name__=='__main__':
    r=run(ROOT/'SPURV-0345.step',ROOT/'SPURV-0345.pdf')
    (ROOT/'independent-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
    print('PASS',r)
