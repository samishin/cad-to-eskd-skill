"""Actual old/current position3 line crossing and selected physical locality."""
from pathlib import Path
import math,json,hashlib
import fitz,numpy as np
from pdf_checks import PDF
from drawing import POS
from sheet_style import U
ROOT=Path(__file__).parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def cross(a,b,c,d):
 def det(x,y):return x[0]*y[1]-x[1]*y[0]
 u=(b[0]-a[0],b[1]-a[1]);v=(d[0]-c[0],d[1]-c[1]);w=(c[0]-a[0],c[1]-a[1]);den=det(u,v)
 if abs(den)<1e-10:return None
 t=det(w,v)/den;z=det(w,u)/den
 return (a[0]+t*u[0],a[1]+t*u[1]) if .0001<t<.9999 and .0001<z<.9999 else None
def prove():
 old=PDF(ROOT/'pre-position.pdf',False);new=PDF(ROOT/'SPURV-0375.pdf',False)
 tip,newbend,newend,n=next(q for q in POS if q[-1]==3);oldbend,oldend=(309,58),(335,58);ext=((159,72),(367,72));dim=((365,72),(365,140))
 for p in (old,new):assert p.has(*ext,.3) and p.has(*dim,.3),'same actual height dimension and extension'
 assert old.has(tip,oldbend,.3) and old.has(oldbend,oldend,.3) and new.has(tip,newbend,.3) and new.has(newbend,newend,.3)
 h=cross(tip,oldbend,*ext);assert h is not None,'old actual position intersects height extension'
 assert all(cross(a,b,*z) is None for a,b in [(tip,newbend),(newbend,newend)] for z in (ext,dim)),'new leader no intersection with unrelated dimension'
 def bbox(p,xy):
  t=next(q for q in p.tr if ''.join(chr(c[0]) for c in q['chars'])=='3' and abs(q['chars'][0][2][1]/U-xy[1])<.1 and abs((q['bbox'][0]+q['bbox'][2])/2/U-xy[0])<.5);return tuple(v/U for v in t['bbox'])
 oldbox=bbox(old,((oldbend[0]+oldend[0])/2,oldbend[1]-1.5));newbox=bbox(new,((newbend[0]+newend[0])/2,newbend[1]-1.5));old.close();new.close()
 segs=[(tip,oldbend),(oldbend,oldend),(tip,newbend),(newbend,newend)]
 def dist(X,Y,a,b):
  dx=b[0]-a[0];dy=b[1]-a[1];t=np.clip(((X-a[0])*dx+(Y-a[1])*dy)/(dx*dx+dy*dy),0,1);return np.hypot(X-a[0]-t*dx,Y-a[1]-t*dy)
 rows=[]
 with fitz.open(ROOT/'pre-position.pdf') as a,fitz.open(ROOT/'SPURV-0375.pdf') as b:
  p,q=a[0],b[0]
  for dpi in (300,600):
   sc=dpi/72.;inside=outside=0
   for x in range(0,841,100):
    for y in range(0,594,100):
     clip=fitz.Rect(x*U,y*U,min((x+100)*U,p.rect.width),min((y+100)*U,p.rect.height))
     A=p.get_pixmap(dpi=dpi,clip=clip,colorspace=fitz.csGRAY,alpha=False);B=q.get_pixmap(dpi=dpi,clip=clip,colorspace=fitz.csGRAY,alpha=False)
     aa=np.frombuffer(A.samples,np.uint8).reshape(A.height,A.stride)[:,:A.width];bb=np.frombuffer(B.samples,np.uint8).reshape(B.height,B.stride)[:,:B.width]
     yy,xx=np.nonzero(aa!=bb)
     if not len(xx):continue
     X=(xx+A.x+.5)/sc/U;Y=(yy+A.y+.5)/sc/U;ok=np.zeros(len(xx),dtype=bool)
     for a0,b0 in segs:ok|=dist(X,Y,a0,b0)<=.45
     for x0,y0,x1,y1 in (oldbox,newbox):ok|=(X>=x0-.65)&(X<=x1+.65)&(Y>=y0-.65)&(Y<=y1+.65)
     inside+=int(ok.sum());outside+=int((~ok).sum())
   assert inside>0 and outside==0,('nonlocal raster changes',dpi,inside,outside)
   rows.append({'dpi':dpi,'pixels_changed_inside_selected_leader_and_glyph_mask':inside,'pixels_changed_outside':outside})
 return {'old_pdf_sha256':sha(ROOT/'pre-position.pdf'),'current_pdf_sha256':sha(ROOT/'SPURV-0375.pdf'),'actual_old_crossing_point_mm':h,'actual_new_crossings':0,'actual_occurrence_tip_unchanged_mm':tip,'current_value':str(n),'unrelated_dimension_vectors_unchanged':True,'raster_locality':rows,'glyph_mask_padding_mm':.65,'measured_trace_bbox_italic_ink_overhang_mm':.50,'line_mask_padding_mm':.45,'historical_archive_library_id':'libfile_79de0072e0b881918c880639a09b4ffd','historical_archive_sha256':'8e2d127afcdafd70b625e00c273c473872bcfb8f84e459232a834a1b78178ac6'}
if __name__=='__main__':
 r=prove();(ROOT/'position-correction-proof.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(r)
