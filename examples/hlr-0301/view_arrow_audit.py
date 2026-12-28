"""Actual two independent viewing arrows, ГОСТ 2.305-2008 fig.14."""
import math,json
import fitz,numpy as np
from pathlib import Path
from geometry import ROOT,sha
from drawing import U,co,si
def audit(pdf):
 with fitz.open(str(pdf)) as doc:
  p=doc[0];ds=p.get_drawings();out=[]
  for lab,tip,d in [('В',(320,304),(0,1)),('Г',(369,126),(-co,si))]:
   q=np.array(tip);u=np.array(d);v=np.array([-u[1],u[0]])
   tails=[];heads=[]
   for z in ds:
    if z['type']=='s' and abs((z.get('width') or 0)/U-.3)<.004:
     for it in z['items']:
      if it[0]=='l':
       pts=[np.array([x/U for x in x0]) for x0 in it[1:]]
       if np.linalg.norm(pts[-1]-q)<.02 and abs(np.dot(q-pts[0],v))<.02 and np.dot(q-pts[0],u)>18:tails.append(pts[0])
    if z['type']=='f':
     pts=[]
     for it in z['items']:
      if it[0]=='l':pts.extend(np.array([x/U for x in a]) for a in it[1:])
     if any(np.linalg.norm(x-q)<.02 for x in pts):
      unique=[]
      for x in pts:
       if not any(np.linalg.norm(x-y)<.02 for y in unique):unique.append(x)
      if len(unique)==3:heads.append(unique)
   assert len(tails)==len(heads)==1,('view arrow candidates',lab)
   hp=[x for x in heads[0] if np.linalg.norm(x-q)>.02];assert len(hp)==2
   lengths=[float(np.dot(q-x,u)) for x in hp];half=[float(np.dot(x-q,v)) for x in hp]
   free=float(np.dot(q-tails[0],u))-sum(lengths)/2
   angle=math.degrees(math.atan2(abs(half[0]),lengths[0])+math.atan2(abs(half[1]),lengths[1]))
   assert max(abs(x-5.5) for x in lengths)<.01 and abs(free-14)<.02 and abs(sum(half))<.02 and abs(angle-17.5)<.2
   # Direct visible ink on arrow shaft/head, not just latent geometry.
   clip=fitz.Rect(*[z*U for z in (min(q[0],tails[0][0])-3,min(q[1],tails[0][1])-3,max(q[0],tails[0][0])+3,max(q[1],tails[0][1])+3)])
   pix=p.get_pixmap(matrix=fitz.Matrix(8,8),clip=clip,colorspace=fitz.csGRAY,alpha=False);buf=np.frombuffer(pix.samples,np.uint8).reshape((pix.height,pix.stride))
   for l in np.linspace(.5,19,30):
    point=q-l*u;x,y=(round(point[0]*U*8)-pix.x,round(point[1]*U*8)-pix.y)
    assert (buf[y-1:y+2,x-1:x+2]<150).any(),('actual ink',lab,l)
   out.append({'address':lab,'tip_paper_mm':tip,'actual_head_mm':lengths,'free_shaft_mm':free,'actual_included_angle_deg':angle,'ink_witnesses':30})
 return {'pdf_sha256':sha(pdf),'actual_view_arrows':out,'manufacturing_release_allowed':False}
if __name__=='__main__':
 r=audit(ROOT/'SPURV-0301.pdf');(ROOT/'view-arrow-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(r)
