"""Independent actual eight local clear shelf crops and source-state/PDF method negatives."""
from pathlib import Path
import math,json,tempfile
import fitz,numpy as np
from sheet_style import S,U
from geometry import ROOT,sha,V
from check import check_model,check_pdf,reject,need

def rough_crops(path,s):
 specs=[('P.minusX',(120,94),(93,88),118,(96,88),117,'Ra 3,2','machined',(92.5,78.6,119,89.1),(15,-10,18),(-1,0,0)),('P.plusX',(200,94),(205,88),237,(209,88),235,'Ra 3,2','machined',(204,78.6,238,89.1),(55,-10,18),(1,0,0)),('R.minusX',(262,94),(228,68),260,(232,68),258,'Ra 3,2','machined',(227,58.6,261,69.2),(86,-6,18),(-1,0,0)),('R.plusX',(342,94),(343,89),375,(347,89),373,'Ra 12,5','unmachined_cast',(342.6,79.6,376,90.2),(126,-6,18),(1,0,0)),('Q.minusX',(246,191),(208,195),242,(212,195),240,'Ra 12,5','unmachined_cast',(207,185.6,243,196.1),(78,108,21),(-1,0,0)),('Q.plusX',(326,191),(332,195),366,(336,195),364,'Ra 12,5','unmachined_cast',(331.5,185.6,367,196.1),(118,108,21),(1,0,0)),('F1.bottom',(489,157),(490,174),524,(494,174),522,'Ra 1,6','machined',(489,164.6,525,175.2),(22,19.5,-6),(0,0,-1)),('F2.bottom',(548,292),(555,315),589,(559,315),587,'Ra 1,6','machined',(553,305.6,590,316.2),(117,66,-6),(0,0,-1))]
 with tempfile.TemporaryDirectory() as td:
  blank=Path(td)/'reference.pdf';ref=S(blank)
  for sid,tip,b,right,c,end,label,state,crop,p,n in specs:
   inside=tuple(x-.04*y for x,y in zip(p,n));outside=tuple(x+.04*y for x,y in zip(p,n));need(s.isInside(V(*inside),1e-7) and not s.isInside(V(*outside),1e-7),'true CAD surface contact')
   short=(c[0]-3.5/math.sqrt(3),c[1]-3.5);long=(c[0]+8.75/math.sqrt(3),c[1]-8.75)
   for a,v in ((b,(right,b[1])),(b,tip),(short,c),(c,long),(long,(end,long[1]))):ref.line(a,v,.30)
   if state=='machined':ref.line(short,(c[0]+3.5/math.sqrt(3),c[1]-3.5),.30)
   else:ref.c.setLineWidth(.3*U);ref.c.circle(*ref.p(c[0],c[1]-7/3),3.5/3*U,stroke=1,fill=0)
   dx,dy=tip[0]-b[0],tip[1]-b[1];m=math.hypot(dx,dy);ref.arrow(*tip,dx/m,dy/m);ref.text(long[0]+1,long[1]+4.2,label,3.5,False)
  ref.finish();out=[]
  with fitz.open(path) as a,fitz.open(blank) as b:
   for sid,tip,el,right,c,end,label,state,box,p,n in specs:
    rec=fitz.Rect(*[q*U for q in box]);u=a[0].get_pixmap(dpi=600,clip=rec,colorspace=fitz.csGRAY,alpha=False);v=b[0].get_pixmap(dpi=600,clip=rec,colorspace=fitz.csGRAY,alpha=False);aa=np.frombuffer(u.samples_mv,dtype=np.uint8);bb=np.frombuffer(v.samples_mv,dtype=np.uint8);need(aa.shape==bb.shape and np.array_equal(aa,bb),('physical roughness shelf crop extra or missing ink',sid,int(np.count_nonzero(aa!=bb))));out.append({'surface':sid,'state':state,'label':label,'true_contact':tip,'actual_model_probe':p,'crop_mm':box,'pixel_exact':int(aa.size)})
 return out

def main():
 p=ROOT/'SPURV-0354.pdf';step=ROOT/'SPURV-0354.step';s,g,_=check_model(step);out=rough_crops(p,s);neg=[]
 with tempfile.TemporaryDirectory() as td:
  for name,box,color in [('rough_added_crossing',(95,81,104,81.25),(0,0,0)),('rough_bar_mask',(95.6,84.2,96.5,84.8),(1,1,1)),('rough_cast_ring_top_mask',(346.6,85.2,347.4,86),(1,1,1)),('rough_shelf_mask',(360,88.6,362,89.4),(1,1,1)),('sight_head_mask',(364.3,143,365.7,144),(1,1,1))]:
   f=Path(td)/(name+'.pdf')
   with fitz.open(p) as doc:doc[0].draw_rect(fitz.Rect(*[v*U for v in box]),color=None,fill=color,overlay=True);doc.save(str(f),no_new_id=True)
   neg.append(reject(lambda:check_pdf(f,s,g) if name=='sight_head_mask' else rough_crops(f,s),name))
 result={'pdf_sha256':sha(p),'step_sha256':sha(step),'actual_local_roughness_crops':out,'actual_negative_rejections':neg,'manufacturing_release_allowed':False,'scope':'selected local roughness crop and true CAD contour adress, explicit method only, actual sight arrow head; not universal'}
 (ROOT/'supplemental-report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(result)
if __name__=='__main__':main()
