"""Actual equal-volume topology candidate and exact source glyph mask on addressed Ra."""
from pathlib import Path
import tempfile,json,math
import fitz,numpy as np,cadquery as cq
from geometry import ROOT,read,model
from check_model import check_model,sha,classify
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from glyph_audit import layers,pix,U,review_layer_pair
def groups(s,dy):
 vs=cq.Solid.makeBox(124,88,62).cut(s).Solids();cls=[BRepClass3d_SolidClassifier(v.wrapped) for v in vs];out=[[] for _ in cls]
 probes={'A':[(.1,22,18),(123.9,22,18)],'B':[(62,.1,40),(62,87.9,40)],'C':[(.1,66,18),(123.9,66,18)],'D':[(62,dy,61.9),(62,dy,30)],'E':[(29,66,61.9),(29,66,30)]}
 for k,ps in probes.items():
  hits=[i for i,c in enumerate(cls) if all(classify(c,p) for p in ps)];assert len(hits)==1;out[hits[0]].append(k)
 return sorted(sorted(q) for q in out)
def run(step,pdf):
 with tempfile.TemporaryDirectory() as td:
  t=Path(td);mut=t/'group.step';model(mut,'D_swap_group');s=read(step);m=read(mut)
  v1,v2=s.Volume(),m.Volume();assert abs(v1-v2)<.001
  g1=groups(s,22);g2=groups(m,66);assert g1==[['A','B','D'],['C','E']] and g2==[['A'],['B','C','D','E']]
  try:check_model(mut)
  except AssertionError as e:reason=str(e)
  else:raise AssertionError('equal-volume mutated network accepted')
  tp,sp=t/'text.pdf',t/'stroke.pdf';layers(pdf,tp,sp)
  with fitz.open(pdf) as orig,fitz.open(tp) as glyph:
   p=orig[0];g=glyph[0]
   labels=[]
   rr=[]
   for text in ('Ra 1,6','Ra 3,2'):
    tr=[z for z in p.get_texttrace() if ''.join(chr(c[0]) for c in z['chars'])==text];assert len(tr)==1
    rect=fitz.Rect(tr[0]['bbox']);ref,ink=pix(g,rect);ref2,actual=pix(p,rect);assert ref==ref2
    mask=ink<128;n=int(mask.sum());a=int((mask&(actual<128)).sum());assert n>100 and a==n
    rr.append(rect);labels.append({'label':text,'source_glyph_dark_pixels':n,'actual_visible_dark_pixels':a,'visible_fraction':a/n})
   # Mask left ~half of D's exact Ra label while retaining original vector label and sign.
   rect=rr[0];mid=(rect.x0+rect.x1)/2
   p.draw_rect(fitz.Rect(rect.x0-1,rect.y0-1,mid,rect.y1+1),color=None,fill=(1,1,1),overlay=True);q=t/'masked.pdf';orig.save(q,no_new_id=True)
  with fitz.open(q) as change,fitz.open(tp) as glyph:
   p=change[0];g=glyph[0];assert sum(''.join(chr(c[0]) for c in tr['chars'])=='Ra 1,6' for tr in p.get_texttrace())==1
   ref,ink=pix(g,rr[0]);ref2,actual=pix(p,rr[0]);assert ref==ref2
   mask=ink<128;n=int(mask.sum());a=int((mask&(actual<128)).sum());assert a/n<.85
  # Reproduce the actual earlier A-label collision, without touching source geometry.
  import drawing
  old=tuple(drawing.LEADS);drawing.LEADS[1]=('L',(376,118),(390,106),(405,106),'A')
  oldp=t/'old_A.pdf'
  try:drawing.render(step,oldp)
  finally:drawing.LEADS[:]=old
  oldr=review_layer_pair(oldp,oldp);assert len(oldr['overlap_cases'])==1 and oldr['overlap_cases'][0]['text']=='A' and oldr['overlap_cases'][0]['old_overlap_pixels']==422
  return {'old_A_label_negative':oldr['overlap_cases'],'step_sha256':sha(step),'pdf_sha256':sha(pdf),'actual_equal_volume_network_witness':{'original_volume_mm3':v1,'mutant_volume_mm3':v2,'absolute_difference_mm3':abs(v1-v2),'original_groups':g1,'mutant_groups':g2,'checker_rejected':reason},'roughness_glyphs':labels,'masked_Ra_negative':{'source_glyph_pixels':n,'actual_visible_pixels':a,'visible_fraction':a/n,'retained_text_vector':True,'rejected':True},'manufacturing_release_allowed':False}
if __name__=='__main__':
 r=run(ROOT/'SPURV-0349.step',ROOT/'SPURV-0349.pdf');(ROOT/'independent-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print('PASS',r)
