"""Independent actual partial white masks; no source or model modifications."""
import json,tempfile,pathlib,fitz
from tick_proof import inspect,ROOT,U,sha
from numeric_proof import keys
def run():
 pdf=ROOT/'SPURV-0340.pdf';rows=[]
 with tempfile.TemporaryDirectory() as td:
  for mode,bbox in [('partial_left_tick_near',(45.8,391.6,46.6,392.4)),('partial_right_tick_far',(207.2,391.6,208,392.4))]:
   p=pathlib.Path(td)/(mode+'.pdf')
   with fitz.open(pdf)as d:
    old=keys(d[0]);roi=fitz.Rect(*(v*U for v in bbox));b=d[0].get_pixmap(dpi=1200,clip=roi,colorspace=fitz.csGRAY,alpha=False);d[0].draw_rect(roi,color=None,fill=(1,1,1),overlay=True);a=d[0].get_pixmap(dpi=1200,clip=roi,colorspace=fitz.csGRAY,alpha=False);before=sum(v<128 for v in b.samples);after=sum(v<128 for v in a.samples);assert after<before;assert keys(d[0])[:len(old)]==old;d.save(p)
   with fitz.open(p)as d:
    try:inspect(d[0]);raise RuntimeError('false pass')
    except AssertionError:rows.append({'case':mode,'roi_mm':bbox,'local_dark_before':before,'local_dark_after':after,'retained_actual_vectors':len(old),'rejected_by':'tick exact 1200dpi interior ink'})
 return {'pdf_sha256':sha(pdf),'negative_cases':rows,'manufacturing_release_allowed':False}
if __name__=='__main__':
 out=run();print(out);(ROOT/'tick-mask-proof.json').write_text(json.dumps(out,indent=2)+'\n')
