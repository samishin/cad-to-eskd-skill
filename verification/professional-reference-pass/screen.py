"""Selected shared V-sign physical stroke-crossing screen; not all roughness or full normative review."""
from pathlib import Path
from collections import defaultdict,Counter
import fitz, math, hashlib,re,json
U=72/25.4
R=Path(__file__).resolve().parents[1]/'preview28-exact'

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def delta(a,b):return a[0]-b[0],a[1]-b[1]
def near(a,b,t=.015):return math.dist(a,b)<t

def screen(path):
 with fitz.open(path) as d:
  if len(d)!=1:return {'status':'UNKNOWN_MULTIPAGE'}
  p=d[0];lines=[];pool=defaultdict(list);labels=[]
  for b in p.get_text('dict')['blocks']:
   for ln in b.get('lines',[]):
    for s in ln['spans']:
     if re.match(r'^\s*(Ra|Rz|Rmax)\s*\d',s['text']):labels.append((s['text'],tuple(v/U for v in s['origin'])))
  for dr in p.get_drawings():
   if dr.get('type') not in ('s','fs') or not dr.get('width') or dr.get('color')!=(0.,0.,0.):continue
   for it in dr['items']:
    if it[0]!='l':continue
    a,b=[tuple(round(v/U,3) for v in q) for q in it[1:]]
    if math.dist(a,b)<.1:continue
    w=round(dr['width']/U,3);idx=len(lines);lines.append((a,b,w,dr.get('dashes')));pool[a].append((b,w,idx));pool[b].append((a,w,idx))
  # Spatial bins for unrelated strokes, including actual CAD contours.
  bins=defaultdict(set)
  for i,(a,b,_,_) in enumerate(lines):
   for x in range(math.floor(min(a[0],b[0])/10),math.floor(max(a[0],b[0])/10)+1):
    for y in range(math.floor(min(a[1],b[1])/10),math.floor(max(a[1],b[1])/10)+1):bins[x,y].add(i)
  matches=[]
  for tip,ee in pool.items():
   if not any(.18<=w<=.35 for _,w,_ in ee):continue
   for rot in (0,90,-90,180):
    t=math.radians(rot);c,s=math.cos(t),math.sin(t)
    def target(dx,dy):return tip[0]+c*dx+s*dy,tip[1]-s*dx+c*dy
    label=[v for v,x in labels if near(x,target(5,-2.7),.09)]
    if len(label)!=1:continue
    aa=[(a,w,i) for a,w,i in ee if near(a,target(-2.5,-4)) and .18<=w<=.35];bb=[(b,w,i) for b,w,i in ee if near(b,target(4.5,-7.8)) and .18<=w<=.35]
    if len(aa)!=1 or len(bb)!=1:continue
    a,w,i=aa[0];b,z,j=bb[0]
    if abs(w-z)>.004:continue
    own=[(q,k) for q,k,ix in pool[b] if near(q,target(24,-7.8)) and abs(k-z)<.004]
    if len(own)!=1:continue
    hits=[]
    for idx,leg in ((i,(tip,a)),(j,(tip,b))):
     q,r=leg;v=delta(r,q);n=math.dist(q,r);cand=set()
     for x in range(math.floor(min(q[0],r[0])/10),math.floor(max(q[0],r[0])/10)+1):
      for y in range(math.floor(min(q[1],r[1])/10),math.floor(max(q[1],r[1])/10)+1):cand|=bins[x,y]
     for k in cand-{i,j}:
      u,f,otherw,dashes=lines[k];v2=delta(f,u);den=cross(v,v2)
      if abs(den)<1e-8:continue
      a1=cross(delta(u,q),v2)/den;b1=cross(delta(u,q),v)/den
      # The symbol tip and its endpoints may intentionally join a contour/shelf/leader;
      # only strictly interior transverse crossings are flagged. Method-specific bars excluded by scope.
      if not(.45/n<a1<1-.45/n and .02<b1<.98):continue
      xy=(q[0]+a1*v[0],q[1]+a1*v[1]);hits.append({'leg':idx,'other_path':k,'paper_mm':[round(x,3) for x in xy],'other_width_mm':otherw,'other_dashes':dashes,'other_segment':(u,f)})
    matches.append({'label':label[0],'tip_mm':tip,'rotation':rot,'width_mm':w,'interior_crossing_candidates':hits})
  return {'status':'REVIEW_CROSSINGS' if any(q['interior_crossing_candidates'] for q in matches) else 'SELECTED_NO_CROSSING_CANDIDATES' if matches else 'UNKNOWN_NO_SUPPORTED_V','labels_seen':len(labels),'matched_selected':len(matches),'matches':matches}
if __name__=='__main__':
 m=json.load(open(R/'examples/corpus-v1.json'));rows=[]
 for r in m['sheets']:
  p=R/r['pdf'];assert sha(p)==r['pdf_sha256'];rows.append({'id':r['id'],'pdf_sha256':r['pdf_sha256'],**screen(p)})
 print(json.dumps({'scope':'selected local shared three-stroke V geometry 4/7.8mm, interior vector crossings are review candidates, no arbitrary symbol/curve recognition or manufacturing claim','manufacturing_release_allowed':False,'counts':dict(Counter(x['status'] for x in rows)),'rows':rows},ensure_ascii=False,indent=2))
