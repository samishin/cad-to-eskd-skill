"""Independent actual five basic local roughness crops, merged semantic face and mask supplement."""
from pathlib import Path
import math,json,tempfile
import fitz,numpy as np
from sheet_style import S,U
from geometry import ROOT,sha,V
from check import check_model,check_pdf,reject,need

def rough_crops(path,s):
 specs=[('A.left_merged',(486,77),(486,38),520,(490,38),518,'Ra 1,6',(484.5,28.6,521,39.2),(28,28,24),(0,0,1)),('A.right',(752,77),(752,38),786,(756,38),784,'Ra 1,6',(750.5,28.6,787,39.2),(108,34,24),(0,0,1)),('B.floor',(525,232),(512,198),540,(516,198),539.5,'Ra 3,2',(511,188.6,541,199.2),(84.5,28,14),(0,0,1)),('REF_LOW',(560,390),(620,410),654,(624,410),652,'Ra 0,8',(619,400.6,655,411.2),(84,19,0),(0,0,-1)),('REF_HIGH',(455,378),(437,407),471,(441,407),469,'Ra 3,2',(436,397.6,472,408.2),(84,71.5,6),(0,0,-1))]
 with tempfile.TemporaryDirectory() as td:
  blank=Path(td)/'reference.pdf';ref=S(blank)
  for sid,tip,b,right,c,end,label,crop,p,n in specs:
   inside=tuple(x-.04*y for x,y in zip(p,n));outside=tuple(x+.04*y for x,y in zip(p,n));need(s.isInside(V(*inside),1e-7) and not s.isInside(V(*outside),1e-7),'true CAD surface contact')
   short=(c[0]-3.5/math.sqrt(3),c[1]-3.5);long=(c[0]+8.75/math.sqrt(3),c[1]-8.75)
   for a,v in ((b,(right,b[1])),(b,tip),(short,c),(c,long),(long,(end,long[1]))):ref.line(a,v,.30)
   dx,dy=tip[0]-b[0],tip[1]-b[1];m=math.hypot(dx,dy);ref.arrow(*tip,dx/m,dy/m);ref.text(long[0]+1,long[1]+4.2,label,3.5,False)
  ref.finish();out=[]
  with fitz.open(path) as a,fitz.open(blank) as b:
   for sid,tip,el,right,c,end,label,box,p,n in specs:
    rec=fitz.Rect(*[q*U for q in box]);u=a[0].get_pixmap(dpi=600,clip=rec,colorspace=fitz.csGRAY,alpha=False);v=b[0].get_pixmap(dpi=600,clip=rec,colorspace=fitz.csGRAY,alpha=False);aa=np.frombuffer(u.samples_mv,dtype=np.uint8);bb=np.frombuffer(v.samples_mv,dtype=np.uint8);need(aa.shape==bb.shape and np.array_equal(aa,bb),('physical roughness shelf crop extra or missing ink',sid,int(np.count_nonzero(aa!=bb))));out.append({'surface':sid,'label':label,'true_contact':tip,'actual_model_probe':p,'crop_mm':box,'pixel_exact':int(aa.size)})
 return out

def main():
 p=ROOT/'SPURV-0343.pdf';step=ROOT/'SPURV-0343.step';s,g,_=check_model(step);out=rough_crops(p,s);neg=[]
 with tempfile.TemporaryDirectory() as td:
  for name,box,color in [('rough_added_crossing',(489,32,500,32.25),(0,0,0)),('rough_V_mask',(490.5,35.6,492,37),(1,1,1)),('rough_shelf_mask',(506,37.6,509,38.4),(1,1,1)),('rough_REF_HIGH_mask',(460,406.6,462,407.4),(1,1,1))]:
   f=Path(td)/(name+'.pdf')
   with fitz.open(p) as doc:doc[0].draw_rect(fitz.Rect(*[v*U for v in box]),color=None,fill=color,overlay=True);doc.save(str(f),no_new_id=True)
   neg.append(reject(lambda:rough_crops(f,s),name))
 result={'pdf_sha256':sha(p),'step_sha256':sha(step),'actual_local_roughness_crops':out,'actual_negative_rejections':neg,'manufacturing_release_allowed':False,'scope':'selected local roughness crop and true CAD contour addresses, basic method only; not universal'}
 (ROOT/'supplemental-report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(result)
if __name__=='__main__':main()
