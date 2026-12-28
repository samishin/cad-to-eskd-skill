"""Actual asymmetric deviation glyph source visibility, same-volume candidates, old offset collision."""
from pathlib import Path
import tempfile,json,math
import fitz,numpy as np
from geometry import ROOT,read,model
from check_model import check_model,sha
from glyph_audit import layers,pix,U,review_layer_pair

def run(step,pdf):
 with tempfile.TemporaryDirectory() as td:
  t=Path(td);s=read(step);ev=s.Volume();same=[]
  for key in ('cylinder_instead_cone','flat_opposite','hole_mirror','hole_centered'):
   q=t/(key+'.step');model(q,key);m=read(q);assert abs(m.Volume()-ev)<.001
   try:check_model(q)
   except AssertionError as e:reason=str(e)
   else:raise AssertionError('same-volume variant accepted')
   same.append({'mutation':key,'actual_volume_mm3':m.Volume(),'absolute_delta_mm3':abs(m.Volume()-ev),'rejected':reason})
  tp,sp=t/'text.pdf',t/'stroke.pdf';layers(pdf,tp,sp)
  with fitz.open(pdf) as orig,fitz.open(tp) as glyph:
   p=orig[0];g=glyph[0];rr=[];labels=[]
   for text in ('+0,10','-0,05','Ra 1,6','Ra 3,2'):
    tr=[z for z in p.get_texttrace() if ''.join(chr(c[0]) for c in z['chars'])==text];assert len(tr)==1
    rect=fitz.Rect(tr[0]['bbox']);ref,ink=pix(g,rect);ref2,actual=pix(p,rect);assert ref==ref2
    mask=ink<128;n=int(mask.sum());a=int((mask&(actual<128)).sum());assert n>100 and a==n
    rr.append(rect);labels.append({'label':text,'source_glyph_dark_pixels':n,'actual_visible_dark_pixels':a,'visible_fraction':a/n})
   # Mask only left half of lower deviation, leaving the glyph source/vector intact.
   rect=rr[1];mid=(rect.x0+rect.x1)/2
   p.draw_rect(fitz.Rect(rect.x0-.5,rect.y0-.3,mid,rect.y1+.3),color=None,fill=(1,1,1),overlay=True);q=t/'masked.pdf';orig.save(q,no_new_id=True)
  with fitz.open(q) as change,fitz.open(tp) as glyph:
   p=change[0];g=glyph[0];assert sum(''.join(chr(c[0]) for c in tr['chars'])=='-0,05' for tr in p.get_texttrace())==1
   ref,ink=pix(g,rr[1]);ref2,actual=pix(p,rr[1]);assert ref==ref2
   mask=ink<128;n=int(mask.sum());a=int((mask&(actual<128)).sum());assert a/n<.85
  import drawing
  old=tuple(drawing.OFFSET);drawing.OFFSET=(*old[:5],128,old[-1])
  oldp=t/'old_offset.pdf'
  try:drawing.render(step,oldp)
  finally:drawing.OFFSET=old
  oldr=review_layer_pair(oldp,oldp);assert len(oldr['overlap_cases'])==1 and oldr['overlap_cases'][0]['text']=='2±0,1' and oldr['overlap_cases'][0]['old_overlap_pixels']==151
  return {'step_sha256':sha(step),'pdf_sha256':sha(pdf),'same_volume_actual_witnesses':same,'actual_addressed_glyphs':labels,'masked_lower_deviation':{'source_glyph_pixels':n,'actual_visible_pixels':a,'visible_fraction':a/n,'retained_text_vector':True,'rejected':True},'old_offset_collision':oldr['overlap_cases'],'manufacturing_release_allowed':False}
if __name__=='__main__':
 r=run(ROOT/'SPURV-0339.step',ROOT/'SPURV-0339.pdf');(ROOT/'independent-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print('PASS',r)
