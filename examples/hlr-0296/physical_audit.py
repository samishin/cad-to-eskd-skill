"""600dpi contour, clipped detail, arrow, centerline and auxiliary ink verification."""
import fitz,math,json,tempfile,hashlib
from pathlib import Path
from geometry import ROOT,views
from drawing import F,T,E,A,B,D
from centerlines import center_segments,center_segments_with_breaks
import cadquery as cq
U=72/25.4
def inspect(path):
 p=fitz.open(path)[0];tr=p.get_texttrace()
 def raster(x,y,r=.22):
  q=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(*[v*U for v in (x-r,y-r,x+r,y+r)]),colorspace=fitz.csGRAY,alpha=False);return min(q.samples)<150
 rr=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])=='СПУРВ.0296' and math.dist(q['dir'],(-1,0))<.001];assert len(rr)==1
 for c in rr[0]['chars']:
  if chr(c[0]).isspace():continue
  q=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(c[3]),colorspace=fitz.csGRAY,alpha=False);assert sum(v<150 for v in q.samples)>3,'masked graph26'
 n=0
 for a,b in ((302,362),(362,422),(444,479),(479,504),(504,529),(529,564),(564,589)):
  for aa,bb in (((8,a),(20,a)),((8,b),(20,b)),((8,a),(8,b)),((20,a),(20,b)),((13,a),(13,b))):
   for j in range(1,10):
    q=[x+(y-x)*j/10 for x,y in zip(aa,bb)];assert raster(*q),'masked auxiliary grid';n+=1
 for aa,bb in (((20,5),(90,5)),((20,19),(90,19)),((20,5),(20,19)),((90,5),(90,19))):
  for j in range(1,10):assert raster(*[x+(y-x)*j/10 for x,y in zip(aa,bb)]);n+=1
 s=cq.importers.importStep(str(ROOT/'SPURV-0296.step')).val();v=views(s);count=0
 for data,fn in ((v[0]['sharp']+v[0]['silhouette'],F),(v[1]['sharp']+v[1]['silhouette'],T),(v[2]['sharp']+v[2]['silhouette'],E),(v[3]['full']['sharp']+v[3]['full']['silhouette'],A),(v[4]['full']['sharp']+v[4]['full']['silhouette'],B)):
  flat=[(fn(a),fn(b)) for l in data for a,b in zip(l,l[1:]) if math.dist(a,b)>1e-8]
  for aa,bb in flat[::max(1,len(flat)//35)]:assert raster(*[(x+y)/2 for x,y in zip(aa,bb)]),'CAD contour white mask';count+=1
 for x,y in ((95,110),(213,65),(375,300),(200,345)):assert raster(x,y),'masked main contour';count+=1
 line=[];fill=[]
 for d in p.get_drawings():
  for q in d['items']:
   if q[0]=='l':
    a,b=[(v.x/U,v.y/U) for v in q[1:]]
    if d.get('fill') is not None:fill.extend((a,b))
    else:line.append((a,b,(d.get('width') or 0)/U))
 def find(a,b,w):
  m=[(x,y,v) for x,y,v in line if abs(v-w)<.02 and min(max(math.dist(x,a),math.dist(y,b)),max(math.dist(x,b),math.dist(y,a)))<.03];assert m,('actual line absent',a,b);return m[0]
 right=95+2*110.39322330229
 pairs=[(((70,97),(70,125)),((95,97),(95,125))),(((59,165),(59,345)),((95,165),(95,345))),(((95,367),(375,367)),((95,345),(375,345))),(((398,49),(398,97)),((right,49),(right,97)))]
 spaces=[]
 for (a0,b0),(c,e0) in pairs:
  x,y,w=find(a0,b0,.3);z,v,W=find(c,e0,.6);gap=abs(x[0]-z[0]) if abs(x[0]-y[0])<.01 else abs(x[1]-z[1]);assert gap>=10
  assert raster(*[(i+j)/2 for i,j in zip(x,y)]) and raster(*[(i+j)/2 for i,j in zip(z,v)])
  spaces.append(gap)
 tips=[(95,367),(375,367),(59,165),(59,345),(70,97),(70,125),(398,49),(398,97),(398,464),(398,480),(245,290),(277,290),(700,278),(715,278),(82,247),(388,247),(261,151),(261,354)]
 pts=[(68,39),(101,39),(112,43),(123,43),(123,55),(112,55),(101,59),(68,59),(62,53),(62,45)]
 tips.extend(T(q) for q in pts)
 for t in tips:
  assert any(math.dist(q,t)<.03 for q in fill),('actual arrow absent',t);assert raster(*t,.3),'masked dimension or vertex arrow'
 # New actual boss centerlines: source line types with exact phase and a deliberate label break.
 axes=[*center_segments((265,42),(265,103),anchors=[(265,49),(265,97)]),*center_segments((554,42),(554,103),anchors=[(554,49),(554,97)]),
       *center_segments_with_breaks((265,189),(265,309),anchors=[(265,249)],width=.3,break_boxes=[(252,283,278,289)])]
 for a,b in axes:
  find(a,b,.3);assert raster(*[(x+y)/2 for x,y in zip(a,b)]),'masked axis stroke'
 # 10x chamfer detail exact mark and normal material boundary raster.
 for j in range(1,10):assert raster(700+15*j/10,315+15*j/10),'masked chamfer edge'
 return {'aux_grid_raster_witnesses':n,'actual_contour_raster_samples':count,'actual_arrow_tips':len(tips),'actual_axis_strokes':len(axes),'actual_chamfer_raster_samples':9,'selected_outer_spacing_mm':spaces,'dpi':600}
if __name__=='__main__':
 p=ROOT/'SPURV-0296.pdf';r=inspect(p);neg=[]
 with tempfile.TemporaryDirectory() as d:
  for tag,rect in (('graph26_mask',(32,6,78,14)),('aux_grid_mask',(12.7,315,13.3,349)),('contour_mask',(94.6,100,95.5,120)),('arrow_mask',(57,163,61,167)),('chamfer_mask',(705,320,709,324)),('axis_mask',(264.5,60.5,265.5,61.5))):
   with fitz.open(p) as doc:
    doc[0].draw_rect(fitz.Rect(*[v*U for v in rect]),fill=(1,1,1),color=(1,1,1),overlay=True);m=Path(d)/'m.pdf';doc.save(m)
   try:inspect(m)
   except AssertionError as e:neg.append({'mutation':tag,'rejected':str(e)})
   else:raise AssertionError(('accepted physical white mask',tag))
 r['negative_cases']=neg;r['negative_count']=len(neg);r['pdf_sha256']=hashlib.sha256(p.read_bytes()).hexdigest();r['manufacturing_release_allowed']=False
 (ROOT/'physical-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)
