"""Physical gap/overlap and old position leader on actual independent mutants."""
import json,tempfile,math,hashlib
from pathlib import Path
from geometry import ROOT,make_model,read_occurrences
from check import check_model
from pdf_glyph_collision_screen import review
import drawing
sha=lambda f:hashlib.sha256(Path(f).read_bytes()).hexdigest()
def main():
 with tempfile.TemporaryDirectory() as td:
  x=Path(td);cases={}
  for n in ('seam_gap','seam_overlap'):
   p=x/(n+'.step');make_model(p,n);a,d=read_occurrences(p);s,t=[d[k] for k in ('LEFT','RIGHT')]
   overlap=s.intersect(t).Volume();contact=sum(f.intersect(h).Area() for f in s.Faces() for h in t.Faces())
   dist=s.distance(t);assert overlap<1e-6 and contact<1e-6 and dist>.9 if n=='seam_gap' else overlap>1199 and overlap<1201
   try:check_model(p,ROOT/'P1.step',ROOT/'P2.step')
   except (AssertionError,ValueError):pass
   else:raise AssertionError(n)
   cases[n]={'overlap_mm3':overlap,'contact_surface_area_sum_mm2':contact,'distance_mm':dist,'actual_SHA':sha(p),'rejected':True}
  old=x/'old_position.pdf';drawing.render(ROOT/'SPURV-0387.step',old,'old_position1');r=review(old);assert r['findings'],r
  rr=review(ROOT/'SPURV-0387.pdf');assert not rr['findings']
  cases['old_position1']={'old':r,'final':rr,'negative_rejected':True}
 (ROOT/'supplemental-proof.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2)+'\n');print(cases)
if __name__=='__main__':main()
