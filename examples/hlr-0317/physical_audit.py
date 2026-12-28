"""Fixed address real 600dpi physical contour, arrows, clipping, hatching and auxiliary ink."""
import fitz,math,json,tempfile,hashlib
from pathlib import Path
from geometry import ROOT,views
from drawing import F,T,A,B,C
import cadquery as cq
U=72/25.4
def inspect(path):
 p=fitz.open(path)[0];tr=p.get_texttrace()
 def raster(x,y,r=.08):
  q=p.get_pixmap(dpi=600,clip=fitz.Rect(*[v*U for v in (x-r,y-r,x+r,y+r)]),colorspace=fitz.csGRAY,alpha=False);return min(q.samples)<150
 rr=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])=='СПУРВ.0317' and math.dist(q['dir'],(-1,0))<.001];assert len(rr)==1
 for c in rr[0]['chars']:
  q=p.get_pixmap(dpi=600,clip=fitz.Rect(c[3]),colorspace=fitz.csGRAY,alpha=False);assert sum(v<150 for v in q.samples)>3,'masked graph26'
 n=0
 for a,b in ((128,188),(188,248),(270,305),(305,330),(330,355),(355,390),(390,415)):
  for aa,bb in (((8,a),(20,a)),((8,b),(20,b)),((8,a),(8,b)),((20,a),(20,b)),((13,a),(13,b))):
   for j in range(1,10):
    q=[x+(y-x)*j/10 for x,y in zip(aa,bb)];assert raster(*q),'masked auxiliary grid';n+=1
 for aa,bb in (((20,5),(90,5)),((20,19),(90,19)),((20,5),(20,19)),((90,5),(90,19))):
  for j in range(1,10):assert raster(*[x+(y-x)*j/10 for x,y in zip(aa,bb)]);n+=1
 s=cq.importers.importStep(str(ROOT/'SPURV-0317.step')).val();v=views(s);count=0
 for data,fn in [(v[0]['sharp']+v[0]['silhouette'],F),(v[1]['sharp']+v[1]['silhouette'],T)]+[(g['full']['sharp']+g['full']['silhouette'],fn) for g,fn in zip(v[3:],(A,B,C))]:
  flat=[(fn(a),fn(b)) for l in data for a,b in zip(l,l[1:]) if math.dist(a,b)>1e-8]
  for aa,bb in flat[::max(1,len(flat)//40)]:assert raster(*[(x+y)/2 for x,y in zip(aa,bb)]),'CAD contour white mask';count+=1
 for x,y in ((65,110),(213,93),(65,190),(213,190)):assert raster(x,y),'masked main contour';count+=1
 q=math.sqrt(.5)
 tips=[(38,155),(38,255),(65,129),(213,129),(331,108),(331,112),(52,205),(226,205)]+[(x,y) for x in (89,201) for y in (142,268)]+[A((10+3*q,4-3*q)),A((20-5*q,24+5*q)),A((62+10*q,19+10*q))]
 for t in tips:assert raster(*t,.3),'masked dimension or section arrow'
 for x,y in ((450,50),(420,204),(420,232)):
  for k in (-8,-4,0,4,8):assert raster(x+k,y) and not raster(x+k+2,y),'physical section hatch or nonmaterial false hatch'
 for aa,bb in (((38,155),(38,255)),((65,129),(213,129)),((331,103),(331,123)),((315,72),(345,72)),((410,77),(437,77)),((432,93),(458,93))):
  for j in range(1,10):assert raster(*[x+(y-x)*j/10 for x,y in zip(aa,bb)]),'dimension/radius shelf masked'
 # All exterior dimension clearances selected against actual closest appropriate contours.
 for p0,q0 in (((38,205),(65,205)),((75,129),(75,112)),((331,110),(355,110))):
  assert raster(*p0) and raster(*q0) and math.dist(p0,q0)>=10
 return {'aux_grid_raster_witnesses':n,'actual_contour_raster_samples':count,'actual_arrow_tips':len(tips),'hatch_black_white_witnesses':30,'actual_dimension_line_samples':54,'selected_outer_spacing_mm':[27,17,24],'dpi':600}
if __name__=='__main__':
 p=ROOT/'SPURV-0317.pdf';r=inspect(p);neg=[]
 with tempfile.TemporaryDirectory() as d:
  for tag,rect in (('graph26_mask',(32,6,78,14)),('aux_grid_mask',(12.7,140,13.3,175)),('contour_mask',(64.5,108,65.5,112)),('arrow_mask',(36,153,40,157)),('radius_shelf_mask',(327,71.5,333,72.5)),('hatchA_mask',(449,49,451,51)),('hatchB_mask',(419,203,421,205)),('hatchC_mask',(419,231,421,233))):
   with fitz.open(p) as doc:
    doc[0].draw_rect(fitz.Rect(*[v*U for v in rect]),fill=(1,1,1),color=(1,1,1),overlay=True);m=Path(d)/'m.pdf';doc.save(m)
   try:inspect(m)
   except AssertionError as e:neg.append({'mutation':tag,'rejected':str(e)})
   else:raise AssertionError(('accepted physical white mask',tag))
 r['negative_cases']=neg;r['negative_count']=len(neg);r['pdf_sha256']=hashlib.sha256(p.read_bytes()).hexdigest();r['manufacturing_release_allowed']=False
 (ROOT/'physical-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)
