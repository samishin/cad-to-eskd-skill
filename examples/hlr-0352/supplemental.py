"""Independent selected local roughness crop and role-specific masked-arrow supplement."""
from pathlib import Path
import math,json,tempfile
import fitz,numpy as np
from sheet_style import S,U
from geometry import ROOT,sha,V
from check import check_model,check_pdf,reject,need
from cut_arrow_gate import inspect

def rough_crops(path,s):
 # Independently pin actual CAD contact, not merely their label positions.
 z=20+7*math.tan(math.radians(15))
 for x,y,z0 in ((31,53.5,29),(97,75,z)):
  need(s.isInside(V(x,y,z0-.04),1e-7) and not s.isInside(V(x,y,z0+.04),1e-7),'actual addressed roughness plane material/void contact')
 specs=[((542,87),(542,37),577,(546,37),575,'Ra 3,2',(540,27.5,578,60.3)),((520,340-4*z),(520,158),555,(524,158),553,'Ra 1,6',(518,148.5,556,171.3))]
 with tempfile.TemporaryDirectory() as td:
  blank=Path(td)/'reference.pdf';ref=S(blank)
  for tip,b,right,c,end,label,crop in specs:
   short=(c[0]-3.5/math.sqrt(3),c[1]-3.5);long=(c[0]+8.75/math.sqrt(3),c[1]-8.75)
   for a,v in ((b,(right,b[1])),(b,tip),(short,c),(c,long),(long,(end,long[1]))):ref.line(a,v,.30)
   ref.arrow(*tip,0,1);ref.text(long[0]+1,long[1]+4.2,label,3.5,False)
  ref.finish();out=[]
  with fitz.open(path) as a,fitz.open(blank) as b:
   for tip,el,right,c,end,label,box in specs:
    rec=fitz.Rect(*[q*U for q in box]);u=a[0].get_pixmap(dpi=600,clip=rec,colorspace=fitz.csGRAY,alpha=False);v=b[0].get_pixmap(dpi=600,clip=rec,colorspace=fitz.csGRAY,alpha=False);aa=np.frombuffer(u.samples_mv,dtype=np.uint8);bb=np.frombuffer(v.samples_mv,dtype=np.uint8);need(aa.shape==bb.shape and np.array_equal(aa,bb),('physical roughness shelf crop extra or missing ink',label,int(np.count_nonzero(aa!=bb))));out.append({'label':label,'true_contact':tip,'crop_mm':box,'pixel_exact':int(aa.size)})
 return out

def main():
 p=ROOT/'SPURV-0352.pdf';step=ROOT/'SPURV-0352.step';s,g,_=check_model(step);out=rough_crops(p,s);neg=[]
 with tempfile.TemporaryDirectory() as td:
  for name,box,color in [('rough_extra_crossing',(544,31,555,31.25),(0,0,0)),('rough_shelf_mask',(561,36.6,564,37.4),(1,1,1)),('rough_V_mask',(546.5,34.4,548,35.9),(1,1,1)),('cut_actual_head_mask',(155.8,183.65,157.15,185.35),(1,1,1))]:
   f=Path(td)/(name+'.pdf')
   with fitz.open(p) as doc:doc[0].draw_rect(fitz.Rect(*[v*U for v in box]),color=None,fill=color,overlay=True);doc.save(str(f),no_new_id=True)
   neg.append(reject(lambda:check_pdf(f,s,g) if name=='cut_actual_head_mask' else rough_crops(f,s),name))
 result={'pdf_sha256':sha(p),'step_sha256':sha(step),'actual_local_roughness_crops':out,'actual_negative_rejections':neg,'manufacturing_release_allowed':False,'scope':'selected clear external roughness shelf local crop, direct CAD contact and physical cut arrow head; not universal'}
 (ROOT/'supplemental-report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(result)
if __name__=='__main__':main()
