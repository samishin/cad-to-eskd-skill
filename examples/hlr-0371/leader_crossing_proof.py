"""Actual old/current W R36 leader addresses, line-line crossings and narrow ink locality."""
from pathlib import Path
import math,json,hashlib
import fitz,numpy as np
from pdf_checks import PDF
from drawing import MARKS,add,LEADS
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
 old=PDF(ROOT/'pre-leader.pdf',False);new=PDF(ROOT/'SPURV-0371.pdf',False)
 _,tip,newbend,newend,label=next(q for q in LEADS if q[0]=='W_outer');oldbend,oldend=(120,248),(90,248)
 dim=((95,60),(95,260));at,d,*_=MARKS[2];stem=(add(at,d,-15),at)
 # MARKS[2] is the lower-left az222.5 cut mark.
 for p in (old,new):assert p.has(*dim,.3) and p.has(*stem,.3),'same actual dimension and cut arrow stem'
 assert old.has(tip,oldbend,.3) and old.has(oldbend,oldend,.3) and new.has(tip,newbend,.3) and new.has(newbend,newend,.3),'actual independent old/new leader segments'
 oldhits=[cross(oldbend,oldend,*dim),cross(tip,oldbend,*stem)]
 assert all(v is not None for v in oldhits),'both actual old intersections'
 assert all(cross(a,b,*z) is None for a,b in [(tip,newbend),(newbend,newend)] for z in (dim,stem)),'new leader no intersection with the actual unrelated dimension and cut arrow'
 def bbox(p):
  t=next(q for q in p.tr if ''.join(chr(c[0]) for c in q['chars'])==label);return tuple(v/U for v in t['bbox'])
 oldbox,newbox=bbox(old),bbox(new);old.close();new.close()
 segs=[(tip,oldbend),(oldbend,oldend),(tip,newbend),(newbend,newend)]
 def dist(X,Y,a,b):
  dx=b[0]-a[0];dy=b[1]-a[1];t=np.clip(((X-a[0])*dx+(Y-a[1])*dy)/(dx*dx+dy*dy),0,1);return np.hypot(X-a[0]-t*dx,Y-a[1]-t*dy)
 rows=[]
 with fitz.open(ROOT/'pre-leader.pdf') as a,fitz.open(ROOT/'SPURV-0371.pdf') as b:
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
     X=(xx+A.x+.5)/sc/U;Y=(yy+A.y+.5)/sc/U
     ok=np.hypot(X-tip[0],Y-tip[1])<=3.2 # only actual arrow triangle area envelope
     for a0,b0 in segs:ok|=dist(X,Y,a0,b0)<=.45
     for x0,y0,x1,y1 in (oldbox,newbox):ok|=(X>=x0-.45)&(X<=x1+.45)&(Y>=y0-.45)&(Y<=y1+.45)
     inside+=int(ok.sum());outside+=int((~ok).sum())
   assert inside>0 and outside==0,('nonlocal raster changes',dpi,inside,outside)
   rows.append({'dpi':dpi,'pixels_changed_inside_selected_leader_and_glyph_mask':inside,'pixels_changed_outside':outside})
 return {'old_pdf_sha256':sha(ROOT/'pre-leader.pdf'),'current_pdf_sha256':sha(ROOT/'SPURV-0371.pdf'),'actual_old_crossing_points_mm':oldhits,'actual_new_crossings':0,'actual_wall_tip_unchanged_mm':tip,'current_value':label,'unrelated_dimension_and_cut_arrow_vectors_unchanged':True,'raster_locality':rows,'historical_archive_library_id':'libfile_ca23138577b88191a80713af6a044072','historical_archive_sha256':'e6e4262ccfafcc4d2e1c551fcb1fccaa25ad2dab4cdcdc11164934170bc9642d'}
if __name__=='__main__':
 r=prove();(ROOT/'leader-correction-proof.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(r)
