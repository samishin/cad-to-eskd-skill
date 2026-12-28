"""Recheck vector crossing candidates against physical raster, excluding clipped/dashed false candidates."""
from pathlib import Path
import json,fitz,math,hashlib,collections
R=Path(__file__).resolve().parents[1]/'preview28-exact';H=Path(__file__).resolve().parent;U=72/25.4;dpi=600;s=dpi/25.4

def distance_segment(p,a,b):
 v=tuple(b[i]-a[i] for i in range(2));n=sum(x*x for x in v);t=max(0,min(1,sum((p[i]-a[i])*v[i] for i in range(2))/n));return math.dist(p,tuple(a[i]+v[i]*t for i in range(2)))
reg={x['id']:x for x in json.load(open(R/'examples/corpus-v1.json'))['sheets']};r=json.load(open(H/'report.json'));n=collections.Counter();out=[]
for row in r['rows']:
 if row['status']!='REVIEW_CROSSINGS':continue
 rr=reg[row['id']];path=R/rr['pdf'];assert hashlib.sha256(path.read_bytes()).hexdigest()==row['pdf_sha256'];filehits=[]
 with fitz.open(path) as d:
  p=d[0]
  for mark in row['matches']:
   tip=mark['tip_mm'];a=math.radians(mark['rotation']);c,si=math.cos(a),math.sin(a)
   def q(x,y):return tip[0]+c*x+si*y,tip[1]-si*x+c*y
   seg=[(tip,q(-2.5,-4)),(tip,q(4.5,-7.8)),(q(4.5,-7.8),q(24,-7.8))]
   if not mark['interior_crossing_candidates']:continue
   for hit in mark['interior_crossing_candidates']:
    xy=hit['paper_mm'];a,b=hit['other_segment'];L=math.dist(a,b);v=[(b[i]-a[i])/L for i in range(2)];pts=[]
    for side in (-1,1):
     ps=[]
     for k in (.6,.85,1.1,1.4):
      x=tuple(xy[i]+side*k*v[i] for i in range(2));d0=min(distance_segment(x,u,w) for u,w in seg)
      if d0>.35 and min(math.dist(x,a),math.dist(x,b))>.08 and distance_segment(x,a,b)<.06:ps.append(x)
     pts.append(ps[:2])
    if not all(len(k)>=2 for k in pts):n['UNKNOWN_GEOMETRIC_SEPARATION']+=1;continue
    clip=fitz.Rect(*[(xy[0]-1.8)*U,(xy[1]-1.8)*U,(xy[0]+1.8)*U,(xy[1]+1.8)*U]);pix=p.get_pixmap(dpi=dpi,clip=clip,colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
    def ink(q):
     x,y=round(q[0]*s)-pix.x,round(q[1]*s)-pix.y
     return any(0<=x+i<pix.width and 0<=y+j<pix.height and buf[(y+j)*pix.stride+x+i]<155 for i in (-1,0,1) for j in (-1,0,1))
    vals=[[ink(q) for q in side] for side in pts]
    if all(all(x) for x in vals) and ink(xy):
     n['PHYSICAL_OFF_SIGN_INK_BOTH_SIDES']+=1;filehits.append({'label':mark['label'],'tip_mm':tip,'rotation':mark['rotation'],'paper_mm':xy,'off_sign_samples_mm':pts,'other_width_mm':hit['other_width_mm'],'other_segment':hit['other_segment']})
    else:n['VECTOR_CANDIDATE_NOT_PHYSICALLY_CONFIRMED']+=1
 if filehits:out.append({'id':row['id'],'pdf_sha256':row['pdf_sha256'],'hits':filehits})
print(json.dumps({'scope':'selected standalone shared symbol legs; actual off-symbol raster ink on both sides supports crossing candidate, not full norm/line role approval; unconfirmed is not pass','manufacturing_release_allowed':False,'counts':dict(n),'confirmed_candidate_sheets':len(out),'rows':out},ensure_ascii=False,indent=2))
