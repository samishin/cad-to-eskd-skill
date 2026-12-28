"""Physical vector/raster audit of actual printed contours, leader arrows and form."""
import fitz,math,json,tempfile,hashlib
from pathlib import Path
from geometry import ROOT,views
from drawing import F,T,A,B,C,polar
from centerlines import center_segments
import cadquery as cq
U=72/25.4
def inspect(path):
 p=fitz.open(path)[0];tr=p.get_texttrace()
 def raster(x,y,r=.22):
  q=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(*[v*U for v in (x-r,y-r,x+r,y+r)]),colorspace=fitz.csGRAY,alpha=False);return min(q.samples)<150
 rr=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])=='СПУРВ.0300' and math.dist(q['dir'],(-1,0))<.001];assert len(rr)==1
 for c in rr[0]['chars']:
  q=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(c[3]),colorspace=fitz.csGRAY,alpha=False);assert sum(v<150 for v in q.samples)>3,'masked graph26'
 n=0
 for a,b in ((302,362),(362,422),(444,479),(479,504),(504,529),(529,564),(564,589)):
  for aa,bb in (((8,a),(20,a)),((8,b),(20,b)),((8,a),(8,b)),((20,a),(20,b)),((13,a),(13,b))):
   for j in range(1,10):
    q=[x+(y-x)*j/10 for x,y in zip(aa,bb)];assert raster(*q),'masked auxiliary grid';n+=1
 for aa,bb in (((20,5),(90,5)),((20,19),(90,19)),((20,5),(20,19)),((90,5),(90,19))):
  for j in range(1,10):assert raster(*[x+(y-x)*j/10 for x,y in zip(aa,bb)]);n+=1
 s=cq.importers.importStep(str(ROOT/'SPURV-0300.step')).val();v=views(s);count=0
 for data,fn in [(v[0]['sharp']+v[0]['silhouette'],F),(v[1]['sharp']+v[1]['silhouette'],T)]+[(g['full']['sharp']+g['full']['silhouette'],fn) for g,fn in zip(v[2:],(A,B,C))]:
  flat=[(fn(a),fn(b)) for l in data for a,b in zip(l,l[1:]) if math.dist(a,b)>1e-8]
  for aa,bb in flat[::max(1,len(flat)//35)]:assert raster(*[(x+y)/2 for x,y in zip(aa,bb)]),'CAD contour white mask';count+=1
 for x,y in ((85,102),(345,102),(215,170),(215,430)):assert raster(x,y),'masked main contour';count+=1
 line=[];fill=[]
 for d in p.get_drawings():
  for q in d['items']:
   if q[0]=='l':
    a,b=[(v.x/U,v.y/U) for v in q[1:]]
    if d.get('fill') is not None:fill.extend((a,b))
    else:line.append((a,b,(d.get('width') or 0)/U))
 def find(a,b,w):
  m=[(x,y,v) for x,y,v in line if abs(v-w)<.02 and min(max(math.dist(x,a),math.dist(y,b)),max(math.dist(x,b),math.dist(y,a)))<.03];assert m,('actual line absent',a,b);return m[0]
 pairs=[(((64,94),(64,110)),((85,94),(85,110))),(((85,134),(345,134)),((85,110),(345,110)))]
 spaces=[]
 for (a0,b0),(c,e0) in pairs:
  x,y,w=find(a0,b0,.3)
  if c[1]==e0[1]:
   intervals=sorted(tuple(sorted((a[0],b[0]))) for a,b,W in line if abs(W-.6)<.02 and abs(a[1]-c[1])<.01 and abs(b[1]-c[1])<.01)
   reach=c[0]
   for l,r in intervals:
    if l<=reach+.02:reach=max(reach,r)
   assert reach>=e0[0]-.02,'physical contour interval gap';z,v=c,e0
  else:z,v,W=find(c,e0,.6)
  gap=abs(x[0]-z[0]) if abs(x[0]-y[0])<.01 else abs(x[1]-z[1]);assert gap>=10
  assert raster(*[(i+j)/2 for i,j in zip(x,y)]) and raster(*[(i+j)/2 for i,j in zip(z,v)])
  spaces.append(gap)
 tips=[(64,94),(64,110),(85,134),(345,134)]
 for angle in (45,167.5,280):
  t=math.radians(angle);dx,dy=math.cos(t),-math.sin(t)
  for sg in (-1,1):tips.append((215+sg*146*dx,300+sg*146*dy))
 tips.extend((T(polar(56,45)),T(polar(56,167.5)),T(polar(55,280)),T((-20,11)),T((22,9)),A((56,25)),B((56,30)),C((46,34))))
 for t in tips:
  assert any(math.dist(q,t)<.03 for q in fill),('actual arrow absent',t);assert raster(*t,.3),'masked dimension or address arrow'
 axes=[*center_segments((215,164),(215,436),anchors=[(215,300)]),*center_segments((79,300),(351,300),anchors=[(215,300)])]
 for a,b in axes:
  find(a,b,.3);assert raster(*[(x+y)/2 for x,y in zip(a,b)]),'masked axis stroke'
 return {'aux_grid_raster_witnesses':n,'actual_contour_raster_samples':count,'actual_arrow_tips':len(tips),'actual_axis_strokes':len(axes),'selected_outer_spacing_mm':spaces,'dpi':600}
if __name__=='__main__':
 p=ROOT/'SPURV-0300.pdf';r=inspect(p);neg=[]
 with tempfile.TemporaryDirectory() as d:
  for tag,rect in (('graph26_mask',(32,6,78,14)),('aux_grid_mask',(12.7,315,13.3,349)),('contour_mask',(84.5,100,85.5,105)),('arrow_mask',(62,92,66,96)),('axis_mask',(214.5,294,215.5,306))):
   with fitz.open(p) as doc:
    doc[0].draw_rect(fitz.Rect(*[v*U for v in rect]),fill=(1,1,1),color=(1,1,1),overlay=True);m=Path(d)/'m.pdf';doc.save(m)
   try:inspect(m)
   except AssertionError as e:neg.append({'mutation':tag,'rejected':str(e)})
   else:raise AssertionError(('accepted physical white mask',tag))
 r['negative_cases']=neg;r['negative_count']=len(neg);r['pdf_sha256']=hashlib.sha256(p.read_bytes()).hexdigest();r['manufacturing_release_allowed']=False
 (ROOT/'physical-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)
