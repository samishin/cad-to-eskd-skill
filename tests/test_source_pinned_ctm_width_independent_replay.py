"""Recreated from independent review's exact fixture recipes (ephemeral source unavailable).
Not independent execution provenance; regressions of the seven observed cases.
"""
from pathlib import Path
import tempfile,sys,json
from reportlab.pdfgen import canvas
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from pdf_source_pinned_ctm_width import inspect,U
cases={
 'duplicate':('REVIEW',0),
 'reversed_duplicate':('REVIEW',0),
 'identical_black_under':('REVIEW',1),
 'prior_black_mid':('REVIEW',1),
 'parallel_overlay_edge':('UNBOUND_NOMINAL',0),
 'between_stations':('UNBOUND_NOMINAL',0),
 'dash_empty':('UNBOUND_NOMINAL',0),
}
results=[]
with tempfile.TemporaryDirectory() as work:
 for case,(state,index) in cases.items():
  p=Path(work)/f'{case}.pdf';c=canvas.Canvas(str(p),pagesize=(100*U,100*U),invariant=True);c.translate(50*U,50*U);c.setLineWidth(.24*U)
  def line():c.line(-20*U,0,20*U,0)
  if case=='identical_black_under':line()
  if case=='prior_black_mid':c.rect(-.5*U,-.5*U,1*U,1*U,fill=1,stroke=0)
  if case=='dash_empty':c.setDash([],0)
  line()
  if case=='duplicate':line()
  if case=='reversed_duplicate':c.line(20*U,0,-20*U,0)
  if case=='parallel_overlay_edge':c.rect(-21*U,.04*U,42*U,.1*U,fill=1,stroke=0)
  if case=='between_stations':c.rect(-4*U,-.5*U,.3*U,1*U,fill=1,stroke=0)
  c.showPage();c.save()
  q=inspect(p,[index]);item=q['selected'][0]
  assert not q['authority_bound'] and item['state']==state,(case,item)
  if state=='REVIEW':assert item['reason']=='AMBIGUOUS_SELECTED_PAINT_CONTRIBUTION',(case,item)
  stations=item['physical']['stations']
  if case in ('duplicate','reversed_duplicate','identical_black_under'):assert all(s['differential_dark_pixels']==0 for s in stations)
  if case=='prior_black_mid':assert stations[1]['center_contributes'] is False
  if case=='parallel_overlay_edge':assert all(s['center_contributes'] and 0.5<=s['differential_dark_pixels']/s['selected_dark_pixels']<1 for s in stations)
  if case in ('between_stations','dash_empty'):assert all(s['differential_dark_pixels']==s['selected_dark_pixels'] for s in stations)
  results.append({'case':case,'expected_state':state,'pdf_sha256':q['pdf_sha256'],'result':item})
print(json.dumps(results,ensure_ascii=False,indent=2))
