"""Actual old projected HLR error and glyph overlap, final analytic projected circles."""
import tempfile,json,math,hashlib
from pathlib import Path
import drawing as dr
from check import check_model,exact_pdf_circle
from pdf_checks import PDF
from pdf_glyph_collision_screen import review
ROOT=Path(__file__).parent
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def main():
 s,gs,g=check_model(ROOT/'SPURV-0393.step');r={}
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);a=x/'old_faceted.pdf';b=x/'old_label.pdf'
  dr.render(ROOT/'SPURV-0393.step',a,'faceted_projection');dr.render(ROOT/'SPURV-0393.step',b,'crowded_label_A')
  old=PDF(a,False);new=PDF(ROOT/'SPURV-0393.pdf',True)
  for n,c,rr in [('T',(136,289),20),('R',(440,110),14),('D',(660,100),8)]:
   row=dr.projected_circle(gs[n],n);fn=dr.MAP[n]
   vals=[]
   for p,q in zip(row,row[1:]):
    p,q=fn(p),fn(q)
    if math.dist(p,q)<1e-8:continue
    assert old.has(p,q,.6),'actual old line segment'
    vals.extend(abs(math.dist(v,c)-rr) for v in (p,q,((p[0]+q[0])/2,(p[1]+q[1])/2)))
   e=exact_pdf_circle(new,c,rr)
   try:exact_pdf_circle(old,c,rr)
   except AssertionError:pass
   else:raise AssertionError('faceted PDF accepted')
   r[n]={'old_actual_polyline_radial_error_mm':max(vals),'actual_final_cubic_radial_error_mm':e,'old_rejected_as_circular_projection':True}
  old.close();new.close()
  assert r['T']['old_actual_polyline_radial_error_mm']>.49 and r['R']['old_actual_polyline_radial_error_mm']>.34
  oldg=review(b);newg=review(ROOT/'SPURV-0393.pdf');assert len(oldg['findings'])==2 and all(q['text']=='А' for q in oldg['findings']) and not newg['findings']
  r['glyph_overlap']={'old':oldg,'final':newg}
  r['old_faceted_pdf_sha256']=sha(a);r['scope']='actual source-specific complete axial circular projections, no claim of general HLR repair; same two tested negatives not additional count'
 (ROOT/'projection-proof.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(r)
if __name__=='__main__':main()
