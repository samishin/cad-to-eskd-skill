"""Selected actual center crosses and 1200dpi-only mask for normal thickness glyph."""
from pathlib import Path
import math,json,tempfile
import fitz,numpy as np
from geometry import ROOT,sha
from check import check_model,check_pdf,reject,need,U

def center_crosses(path):
 centers=[('left_rib_center',(170,280)),('right_rib_center',(310,280))];result=[]
 with fitz.open(path) as d:
  p=d[0];lines=[]
  for dr in p.get_drawings():
   if dr['type']=='s' and abs((dr['width'] or 0)/U-.30)<.006:lines.extend(tuple(tuple(z/U for z in v) for v in q[1:]) for q in dr['items'] if q[0]=='l')
  for sid,(x,y) in centers:
   for dx,dy in ((1,0),(0,1)):
    iv=[]
    for a,b in lines:
     proj=lambda q:(q[0]-x)*dx+(q[1]-y)*dy;norm=lambda q:abs((q[0]-x)*dy-(q[1]-y)*dx)
     if max(norm(a),norm(b))<.035:iv.append(sorted((proj(a),proj(b))))
    need(all(sum(lo-.01<=t<=hi+.01 for lo,hi in iv)>=1 for t in np.linspace(-.7,.7,29)),('actual center crossing vector gap',sid,dx,dy));need(all(sum(lo+.02<t<hi-.02 for lo,hi in iv)<=1 for t in np.linspace(-.7,.7,29)),('duplicate center/extension stroke',sid))
   box=fitz.Rect(*[(x-1)*U,(y-1)*U,(x+1)*U,(y+1)*U]);pix=p.get_pixmap(dpi=1200,clip=box,colorspace=fitz.csGRAY,alpha=False);im=np.frombuffer(pix.samples_mv,dtype=np.uint8).reshape((pix.height,pix.stride));scale=1200/25.4
   for t in np.linspace(-.65,.65,27):
    for dx,dy in ((1,0),(0,1)):
     xx=round((x+t*dx)*scale)-pix.x;yy=round((y+t*dy)*scale)-pix.y;need(im[yy,xx]<150,('actual 1200dpi center cross ink gap',sid))
   result.append({'id':sid,'center_mm':[x,y],'actual_vector_and_1200dpi_ink':True,'no_duplicate_center_extension':True})
 return result

def tiny_glyph_mask(path,out):
 with fitz.open(path) as original:
  p=original[0];q=next(q for q in p.get_texttrace() if ''.join(chr(c[0]) for c in q['chars'])=='2' and abs(q['chars'][0][2][0]/U-824.2)<.1);char=q['chars'][0];box=fitz.Rect(char[3]);hi=p.get_pixmap(dpi=1200,clip=box,colorspace=fitz.csGRAY,alpha=False);a=np.frombuffer(hi.samples_mv,dtype=np.uint8).reshape((hi.height,hi.stride));lo=p.get_pixmap(matrix=fitz.Matrix(4,4),clip=box,colorspace=fitz.csGRAY,alpha=False);b=np.frombuffer(lo.samples_mv,dtype=np.uint8)
  for y,x in zip(*np.nonzero(a<70)):
   if not (1<=x<hi.width-1 and 1<=y<hi.height-1 and (a[y-1:y+2,x-1:x+2]<100).all()):continue
   xx=(hi.x+x+.5)/(1200/72)/U;yy=(hi.y+y+.5)/(1200/72)/U;mask=(xx-.020,yy-.020,xx+.020,yy+.020)
   with fitz.open(path) as doc:
    doc[0].draw_rect(fitz.Rect(*[v*U for v in mask]),color=None,fill=(1,1,1),overlay=True);ph=doc[0].get_pixmap(dpi=1200,clip=box,colorspace=fitz.csGRAY,alpha=False);pl=doc[0].get_pixmap(matrix=fitz.Matrix(4,4),clip=box,colorspace=fitz.csGRAY,alpha=False);bh=np.frombuffer(ph.samples_mv,dtype=np.uint8).reshape(a.shape);bl=np.frombuffer(pl.samples_mv,dtype=np.uint8);dh=int(((a<128)&(bh>=128)).sum());dl=int(((b<128)&(bl>=128)).sum())
    if dh>0 and dl==0:doc.save(str(out),no_new_id=True);return {'symbol':'normal thickness 2','white_mask_mm':mask,'actual_coarse_missing_dark_pixels':dl,'actual_1200dpi_missing_dark_pixels':dh}
  raise AssertionError('no tiny mask fixture located')

def main():
 p=ROOT/'SPURV-0347.pdf';step=ROOT/'SPURV-0347.step';s,g,_=check_model(step);out=center_crosses(p);neg=[]
 with tempfile.TemporaryDirectory() as td:
  f=Path(td)/'center_mask.pdf'
  with fitz.open(p) as doc:doc[0].draw_rect(fitz.Rect(*[v*U for v in (309.85,279.85,310.15,280.15)]),color=None,fill=(1,1,1),overlay=True);doc.save(str(f),no_new_id=True)
  neg.append(reject(lambda:center_crosses(f),'actual_rib_center_mask'))
  f=Path(td)/'tiny_thickness.pdf';z=tiny_glyph_mask(p,f);res=reject(lambda:check_pdf(f,s,g),'actual_1200dpi_only_thickness_mask');need('1200dpi' in res[1],'must be rejected by high-resolution glyph witness, not other gate');neg.append(res)
 result={'pdf_sha256':sha(p),'step_sha256':sha(step),'actual_center_crosses':out,'tiny_glyph_mask_witness':z,'actual_negative_rejections':neg,'manufacturing_release_allowed':False,'scope':'selected actual physical cross and tiny thickness glyph high-resolution mask; no deviations present, no universal PDF claim'}
 (ROOT/'supplemental-report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(result)
if __name__=='__main__':main()
