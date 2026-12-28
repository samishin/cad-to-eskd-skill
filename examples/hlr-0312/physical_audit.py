"""Physical vector/raster audit of actual printed contours, leader arrows and form."""
import fitz,math,json,tempfile,hashlib
from pathlib import Path
from geometry import ROOT,views
from drawing import F,T,A,B,E
from centerlines import center_segments
import cadquery as cq
U=72/25.4
def inspect(path):
 p=fitz.open(path)[0];tr=p.get_texttrace()
 def raster(x,y,r=.22):
  q=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(*[v*U for v in (x-r,y-r,x+r,y+r)]),colorspace=fitz.csGRAY,alpha=False);return min(q.samples)<150
 rr=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])=='СПУРВ.0312' and math.dist(q['dir'],(-1,0))<.001];assert len(rr)==1
 for c in rr[0]['chars']:
  q=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(c[3]),colorspace=fitz.csGRAY,alpha=False);assert sum(v<150 for v in q.samples)>3,'masked graph26'
 n=0
 for a,b in ((128,188),(188,248),(270,305),(305,330),(330,355),(355,390),(390,415)):
  for aa,bb in (((8,a),(20,a)),((8,b),(20,b)),((8,a),(8,b)),((20,a),(20,b)),((13,a),(13,b))):
   for j in range(1,10):
    q=[x+(y-x)*j/10 for x,y in zip(aa,bb)];assert raster(*q),'masked auxiliary grid';n+=1
 for aa,bb in (((20,5),(90,5)),((20,19),(90,19)),((20,5),(20,19)),((90,5),(90,19))):
  for j in range(1,10):assert raster(*[x+(y-x)*j/10 for x,y in zip(aa,bb)]);n+=1
 s=cq.importers.importStep(str(ROOT/'SPURV-0312.step')).val();v=views(s);count=0
 for data,fn in [(v[0]['sharp']+v[0]['silhouette'],F),(v[1]['sharp']+v[1]['silhouette'],T),(v[2]['sharp']+v[2]['silhouette'],E)]+[(g['full']['sharp']+g['full']['silhouette'],fn) for g,fn in zip(v[3:],(A,B))]:
  flat=[(fn(a),fn(b)) for l in data for a,b in zip(l,l[1:]) if math.dist(a,b)>1e-8]
  for aa,bb in flat[::max(1,len(flat)//35)]:assert raster(*[(x+y)/2 for x,y in zip(aa,bb)]),'CAD contour white mask';count+=1
 for x,y in ((40,110),(160,110),(100,255),(100,375)):assert raster(x,y),'masked main contour';count+=1
 line=[];fill=[]
 for d in p.get_drawings():
  for q in d['items']:
   if q[0]=='l':
    a,b=[(v.x/U,v.y/U) for v in q[1:]]
    if d.get('fill') is not None:fill.extend((a,b))
    else:line.append((a,b,(d.get('width') or 0)/U))
 def find(a,b,w):
  m=[(x,y,v) for x,y,v in line if abs(v-w)<.02 and min(max(math.dist(x,a),math.dist(y,b)),max(math.dist(x,b),math.dist(y,a)))<.03];assert m,('actual line absent',a,b);return m[0]
 pairs=[(((26,67),(26,195)),((40,77),(40,179))),(((40,43),(160,43)),((50,67),(150,67)))]
 spaces=[]
 for i,((a0,b0),(c,e0)) in enumerate(pairs):
  x,y,w=find(a0,b0,.3)
  if i==1:
   intervals=sorted(tuple(sorted((a[0],b[0]))) for a,b,W in line if abs(W-.6)<.02 and abs(a[1]-c[1])<.01 and abs(b[1]-c[1])<.01)
   reach=c[0]
   for l,r in intervals:
    if l<=reach+.02:reach=max(reach,r)
   assert reach>=e0[0]-.02,'physical contour interval gap';z,v=c,e0
  else:z,v,W=find(c,e0,.6)
  gap=abs(x[0]-z[0]) if abs(x[0]-y[0])<.01 else abs(x[1]-z[1]);assert gap>=10
  assert raster(*[(j+k)/2 for j,k in zip(x,y)]) and raster(*[(j+k)/2 for j,k in zip(z,v)])
  spaces.append(gap)
 tips=[(26,67),(26,195),(40,43),(160,43),(384,182),(384,195),(398,67),(398,74),(300,228),(352,228),(426,38),(480,38),(26,315),(174,315),(100,241),(100,389),(185,175),T((0,10)),A((-22-8/math.sqrt(2),8-8/math.sqrt(2))),B((25+5/math.sqrt(2),59+5/math.sqrt(2)))]
 for t in tips:
  assert any(math.dist(q,t)<.03 for q in fill),('actual arrow absent',t);assert raster(*t,.3),'masked dimension or address arrow'
 axes=[]
 for fn in (F,A,B):
  cx,cy=fn((0,0));axes.extend(center_segments((cx,cy-135),(cx,cy+7),anchors=[(cx,cy),(cx,cy-128)]))
 for fn in (T,E):
  cx,cy=fn((0,0));axes.extend(center_segments((cx-66,cy),(cx+66,cy),anchors=[(cx,cy)]));axes.extend(center_segments((cx,cy-66),(cx,cy+66),anchors=[(cx,cy)]))
 for a,b in axes:
  find(a,b,.3);assert raster(*[(x+y)/2 for x,y in zip(a,b)]),'masked axis stroke'
 for deg in range(5,90,10):
  t=math.radians(deg)
  assert raster(*A((-22-8*math.cos(t),8-8*math.sin(t)))),'masked true lower toroidal arc'
  assert raster(*B((25+5*math.cos(t),59+5*math.sin(t)))),'masked true upper toroidal arc'
 return {'aux_grid_raster_witnesses':n,'actual_contour_raster_samples':count,'actual_arrow_tips':len(tips),'actual_axis_strokes':len(axes),'actual_radius_raster_samples':18,'selected_outer_spacing_mm':spaces,'dpi':600}
if __name__=='__main__':
 p=ROOT/'SPURV-0312.pdf';r=inspect(p);neg=[]
 with tempfile.TemporaryDirectory() as d:
  for tag,rect in (('graph26_mask',(32,6,78,14)),('aux_grid_mask',(12.7,140,13.3,175)),('contour_mask',(39.5,105,40.5,115)),('arrow_mask',(24,65,28,69)),('axis_mask',(99.5,309,100.5,321)),('lower_radius_mask',(242,188,247,193)),('upper_radius_mask',(535,68,540,72))):
   with fitz.open(p) as doc:
    doc[0].draw_rect(fitz.Rect(*[v*U for v in rect]),fill=(1,1,1),color=(1,1,1),overlay=True);m=Path(d)/'m.pdf';doc.save(m)
   try:inspect(m)
   except AssertionError as e:neg.append({'mutation':tag,'rejected':str(e)})
   else:raise AssertionError(('accepted physical white mask',tag))
 r['negative_cases']=neg;r['negative_count']=len(neg);r['pdf_sha256']=hashlib.sha256(p.read_bytes()).hexdigest();r['manufacturing_release_allowed']=False
 (ROOT/'physical-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)
