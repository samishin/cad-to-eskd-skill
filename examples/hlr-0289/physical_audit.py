"""600dpi physical contour, section detail, arrow, auxiliary and selected spacing checks."""
import fitz,math,json,tempfile,hashlib
from pathlib import Path
from geometry import ROOT,views
from drawing import F,T,H,R,D,ray
import cadquery as cq
U=72/25.4
def inspect(path):
 p=fitz.open(path)[0];tr=p.get_texttrace()
 def raster(x,y,r=.22):
  q=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(*[v*U for v in (x-r,y-r,x+r,y+r)]),colorspace=fitz.csGRAY,alpha=False);return min(q.samples)<150
 rr=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])=='СПУРВ.0289' and math.dist(q['dir'],(-1,0))<.001];assert len(rr)==1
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
 s=cq.importers.importStep(str(ROOT/'SPURV-0289.step')).val();v=views(s);count=0
 for data,fn in ((v[0]['sharp']+v[0]['silhouette'],F),(v[1]['sharp']+v[1]['silhouette'],T),(v[2]['section'],lambda q:H(0,q)),(v[3]['section'],lambda q:H(1,q)),(v[4]['full']['sharp']+v[4]['full']['silhouette'],lambda q:R(0,q)),(v[5]['full']['sharp']+v[5]['full']['silhouette'],lambda q:R(1,q))):
  flat=[(fn(a),fn(b)) for l in data for a,b in zip(l,l[1:]) if math.dist(a,b)>1e-8]
  for aa,bb in flat[::max(1,len(flat)//35)]:assert raster(*[(x+y)/2 for x,y in zip(aa,bb)]),'CAD contour white mask';count+=1
 for x,y in ((64,100),(216,100),(52,181),(224,181)):assert raster(x,y),'masked main body contour';count+=1
 line=[];fill=[]
 for d in p.get_drawings():
  for q in d['items']:
   if q[0]=='l':
    a,b=[(v.x/U,v.y/U) for v in q[1:]]
    if d.get('fill') is not None:fill.extend((a,b))
    else:line.append((a,b,(d.get('width') or 0)/U))
 def find(a,b,w):
  m=[(x,y,v) for x,y,v in line if abs(v-w)<.02 and min(max(math.dist(x,a),math.dist(y,b)),max(math.dist(x,b),math.dist(y,a)))<.03]
  if m:return m[0]
  assert abs(w-.6)<.01 and (abs(a[0]-b[0])<.01 or abs(a[1]-b[1])<.01)
  axis=1 if abs(a[0]-b[0])<.01 else 0;fixed=a[1-axis];lo,hi=sorted((a[axis],b[axis]))
  ints=sorted((min(x[axis],y[axis]),max(x[axis],y[axis])) for x,y,v in line if abs(v-w)<.02 and abs(x[1-axis]-fixed)<.02 and abs(y[1-axis]-fixed)<.02)
  end=lo
  for l,r in ints:
   if r<end-.03:continue
   if l>end+.03:break
   end=max(end,r)
   if end>=hi-.03:break
  assert end>=hi-.03,('actual contour union absent',a,b,end)
  return a,b,w
 pairs=[(((64,54),(216,54)),((64,70),(216,70))),(((35,70),(35,190)),((52,172),(52,190))),(((251,172),(251,190)),((224,172),(224,190))),(((336,258),(424,258)),((424,270),(456,270)))]
 spaces=[]
 for (a0,b0),(c,e0) in pairs:
  x,y,w=find(a0,b0,.3);z,v,W=find(c,e0,.6);gap=abs(x[0]-z[0]) if abs(x[0]-y[0])<.01 else abs(x[1]-z[1]);assert gap>=10
  assert raster(*[(i+j)/2 for i,j in zip(x,y)]) and raster(*[(i+j)/2 for i,j in zip(z,v)])
  spaces.append(gap)
 # Actual dimension and section arrow heads, four radial angular boundary addresses.
 tips=[(64,54),(216,54),(35,70),(35,190),(251,172),(251,190),(336,258),(424,258)]
 for z in (18,39.5):
  tips.extend((x,F((0,z))[1]) for x in (45,237))
 for theta in (100,200):
  tips.extend(T(ray(theta,r/2)) for r in (-100,100))
 detail=0
 for i,(z,m,w,d) in enumerate(((18,6,10,5),(39.5,8,12,4))):
  cx=(105,300)[i]
  p0,p1,p2,p3=[D(i,q) for q in ((22,z-m/2),(22,z+m/2),(22+d,z-w/2),(22+d,z+w/2))]
  tips.extend(((cx-24,p0[1]),(cx-24,p1[1]),(cx+62,p2[1]),(cx+62,p3[1]),(p1[0],442),(p3[0],442)))
  for aa,bb in ((p0,p2),(p1,p3),(p2,p3)):
   for j in range(1,10):
    q=[a+(b-a)*j/10 for a,b in zip(aa,bb)];assert raster(*q),'masked enlarged undercut';detail+=1
 for t in tips:
  assert any(math.dist(q,t)<.03 for q in fill),('actual arrow absent',t);assert raster(*t,.3),'masked dimension/section arrow'
 return {'aux_grid_raster_witnesses':n,'actual_contour_raster_samples':count,'actual_arrow_tips':len(tips),'actual_enlarged_undercut_raster_samples':detail,'selected_outer_spacing_mm':spaces,'dpi':600}
if __name__=='__main__':
 p=ROOT/'SPURV-0289.pdf';r=inspect(p);neg=[]
 with tempfile.TemporaryDirectory() as d:
  for tag,rect in (('graph26_mask',(32,6,78,14)),('aux_grid_mask',(12.7,315,13.3,349)),('contour_mask',(63.6,70,64.5,172)),('arrow_mask',(33,68,37,72)),('detail_mask',(129,478,131,522))):
   with fitz.open(p) as doc:
    doc[0].draw_rect(fitz.Rect(*[v*U for v in rect]),fill=(1,1,1),color=(1,1,1),overlay=True);m=Path(d)/'m.pdf';doc.save(m)
   try:inspect(m)
   except AssertionError as e:neg.append({'mutation':tag,'rejected':str(e)})
   else:raise AssertionError(('accepted physical white mask',tag))
 r['negative_cases']=neg;r['negative_count']=len(neg);r['pdf_sha256']=hashlib.sha256(p.read_bytes()).hexdigest();r['manufacturing_release_allowed']=False
 (ROOT/'physical-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)
