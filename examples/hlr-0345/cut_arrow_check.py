"""Selected cut arrow source authority, actual positive and independent controlled negatives.
ГОСТ 2.305-2008 §6.5 demands 2–3 mm tick-end offset; §5.8 Fig14 numeric
geometry pertains explicitly to views. This sheet adopts Fig14 as a separate
project convention for cut arrow heads/shafts, not a quoted normative mandate.
Dimension arrows and all other drawing content are outside this verifier.
"""
from pathlib import Path
import copy,json,tempfile,math
import fitz
from cut_arrow_gate import verify,sha,U
ROOT=Path(__file__).resolve().parent
PINS={
 'hlr-0338':('7f510d4f6ebe66632ec38a02a8f1fdcd54b5eb7f00ba026cd5ad0a068b7eca6f','58636113e77e1e9e0fd17aa8604759f4b8dc76e614000ec4493674631aa1a16b'),
 'hlr-0345':('57622b9cc4f1c7f6623439d75bbb8ced82b811d43366fe96c16c1acefb3a4bee','87741e62e6daf4f33506cd5bbe385b5f1aea3533f21c1027f90d6cd6f9ccd5e1')}
PIN,LEGACY=PINS[ROOT.name]
MAN=ROOT/'cut-arrow-manifest.json';N=ROOT.name[-4:];PDF=ROOT/f'SPURV-{N}.pdf';STEP=ROOT/f'SPURV-{N}.step'
def verify_current(pdf=PDF):
 r=verify(pdf,MAN,PIN)
 assert r['selected_clear'] and r['selected']==({'0338':4,'0345':6}[N]),r
 return r

def run():
 import drawing
 j=json.loads(MAN.read_text());positive=verify_current();results={}
 def controlled(p,td):
  # Only test-harness changed bytes get a new hash; retain all expected addresses
  # and roles. It is not a way to rebind an arbitrary input for acceptance.
  m=Path(td)/'mutation-manifest.json';q=copy.deepcopy(j);q['pdf_sha256']=sha(p);m.write_text(json.dumps(q));return verify(p,m,sha(m))
 with tempfile.TemporaryDirectory() as td:
  old=Path(td)/'legacy.pdf';saved=drawing.mark
  def mark(s,p,d,o,lab,pos):
   s.line(drawing.add(p,o,2.5),drawing.add(p,o,-5.5),.8);s.line(drawing.add(p,d,-15),p,.3);s.arrow(*p,*d);s.text(*pos,lab,7)
  try:
   drawing.mark=mark;drawing.render(STEP,old)
  finally:drawing.mark=saved
  assert sha(old)==LEGACY,'legacy exact PDF reconstruction failed'
  r=controlled(old,td);assert not r['selected_clear'] and all('REVIEW_CUT_ARROW_STYLE' in x['issues'] for x in r['rows']),r
  results['legacy_exact_actual_cut_style']={'sha256':sha(old),'rows':[{'id':x['id'],'issues':x['issues'],'head_mm':x['head_mm'],'angle_deg':x['angle_deg']} for x in r['rows']]}
  # After rendering a known true head, cover an inner physical region beyond
  # the shaft. Check eroded raster, not just vector geometry or text labels.
  s=j['arrows'][0];dx,dy=s['direction'];x,y=s['tip_mm'];cx=x-3.5*dx-.30*dy;cy=y-3.5*dy+.30*dx
  mask=Path(td)/'masked.pdf'
  with fitz.open(PDF) as d:
   d[0].draw_rect(fitz.Rect((cx-.36)*U,(cy-.36)*U,(cx+.36)*U,(cy+.36)*U),color=None,fill=(1,1,1),overlay=True);d.save(mask,no_new_id=True)
  assert sha(mask)!=sha(PDF)
  r=controlled(mask,td);assert not r['selected_clear'] and 'HEAD_INK_OCCLUDED' in r['rows'][0]['issues'],r
  results['actual_head_ink_erasure']={'sha256':sha(mask),'id':s['id'],'issues':r['rows'][0]['issues']}
  try:verify(mask,MAN,PIN)
  except ValueError as e:results['wrong_pdf_identity']=str(e)
  else:raise AssertionError('stale bound PDF accepted')
  repeat=verify_current();assert repeat==positive
 return {'scope':'source-pinned selected actual cut arrows only; §5.8 Fig14 is view-specific; cut adopts explicit project convention; §6.5 tick offset direct','step_sha256':sha(STEP),'pdf_sha256':sha(PDF),'manifest_sha256':PIN,'positive':positive,'negatives':results,'negative_count':len(results),'exact_positive_replay':True,'manufacturing_release_allowed':False,'complete_normative_review':False}
if __name__=='__main__':
 (ROOT/'cut-arrow-proof.json').write_text(json.dumps(run(),ensure_ascii=False,indent=2)+'\n')
