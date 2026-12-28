"""Conservative PDF witness for explicitly registered leader paths.
No annotation inference: address, role, target type and route are external witness.
Coordinates are mm from page top-left; actual final PDF inspected via PyMuPDF.
"""
import math
import fitz
U=72/25.4
EPS=.06
def mm(p):return (p.x/U,p.y/U)
def sub(a,b):return (a[0]-b[0],a[1]-b[1])
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def dot(a,b):return a[0]*b[0]+a[1]*b[1]
def dist(a,b):return math.hypot(*sub(a,b))
def near(a,b):return dist(a,b)<EPS
def dseg(p,a,b):
 v=sub(b,a);vv=dot(v,v)
 if not vv:return dist(p,a)
 t=max(0,min(1,dot(sub(p,a),v)/vv))
 return dist(p,(a[0]+t*v[0],a[1]+t*v[1]))
def proper_intersection(a,b,c,d):
 v,w=sub(b,a),sub(d,c);det=cross(v,w)
 if abs(det)<1e-8:
  if abs(cross(sub(c,a),v))/max(dist(a,b),.001)>EPS:return None
  vv=dot(v,v)
  if vv<1e-8:return None
  lo,hi=sorted([dot(sub(q,a),v)/vv for q in (c,d)])
  if (min(1,hi)-max(0,lo))*dist(a,b)>2*EPS:
   t=(max(0,lo)+min(1,hi))/2;return (a[0]+t*v[0],a[1]+t*v[1])
  return None
 t=cross(sub(c,a),w)/det;u=cross(sub(c,a),v)/det
 if 0<t<1 and 0<u<1 and min(t,1-t)*dist(a,b)>EPS and min(u,1-u)*dist(c,d)>EPS:return (a[0]+t*v[0],a[1]+t*v[1])
 return None
def extract(page):
 lines=[];tri=[];dots=[]
 for dr in page.get_drawings():
  items=dr['items'];w=(dr.get('width') or 0)/U
  if dr.get('color')==(0.,0.,0.):
   lines.extend((mm(i[1]),mm(i[2]),w) for i in items if i[0]=='l')
  if dr.get('fill')!=(0.,0.,0.):continue
  if len(items)==3 and all(i[0]=='l' for i in items):
   tri.append([mm(i[1]) for i in items])
  if len(items)==4 and all(i[0]=='c' for i in items):
   r=dr['rect'];width,height=r.width/U,r.height/U
   if .4<=width<=2.5 and abs(width-height)<.08:dots.append((mm((r.tl+r.br)/2),width))
 return lines,tri,dots
def audit(page,witness):
 lines,tri,dots=extract(page);errors=[];warnings=[];routes=[]
 pix=page.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY,alpha=False);buf=pix.samples_mv
 def ink(p,rad=1):
  x,y=(round(c*U*2) for c in p)
  return any(buf[(y+dy)*pix.stride+x+dx]<145 for dy in range(-rad,rad+1) for dx in range(-rad,rad+1))
 for spec in witness:
  key=spec['id'];p=[tuple(q) for q in spec['path']];role=spec['role'];target=spec['target']
  if role not in ('note','thread','roughness','gdt','position','radius'):
   errors.append((key,'role_undefined'));continue
  if len(p)<2 or any(len(q)!=2 or not all(math.isfinite(c) for c in q) or not (1<q[0]<page.rect.width/U-1 and 1<q[1]<page.rect.height/U-1) for q in p) or any(dist(a,b)<EPS for a,b in zip(p,p[1:])):
   errors.append((key,'invalid_or_outside_path'));continue
  end=spec['endpoint']
  if end not in ('arrow','dot','plain'):errors.append((key,'endpoint_undefined'));continue
  if role=='note' and end!={'contour':'arrow','surface_interior':'dot','other_line':'plain'}.get(target):
   errors.append((key,'endpoint_rule'))
  seg=list(zip(p,p[1:]));routes.append((key,seg,spec.get('shared_shelf')))
  for a,b in seg:
   matches=[(c,d) for c,d,w in lines if 0<w<=.35 and ((near(a,c) and near(b,d)) or (near(a,d) and near(b,c)))]
   if not matches:errors.append((key,'missing_vector',a,b));continue
   if not all(ink((a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1]))) for t in (.15,.35,.55,.75,.9)):
    errors.append((key,'occluded_segment',a,b))
  arrows=[]
  for t in tri:
   for idx,q in enumerate(t):
    if not near(p[0],q):continue
    a,b=t[(idx+1)%3],t[(idx+2)%3];m=((a[0]+b[0])/2,(a[1]+b[1])/2)
    if 1.5<dist(m,q)<6 and .5<dist(a,b)<3 and dseg(m,p[0],p[1])<.15:
     if dot(sub(m,q),sub(p[1],p[0]))>0:arrows.append(t)
  dot_count=sum(near(p[0],c) for c,_ in dots)
  if end=='arrow' and (not arrows or dot_count):errors.append((key,'wrong_or_missing_arrow'))
  if end=='dot' and (not dot_count or arrows):errors.append((key,'wrong_or_missing_dot'))
  if end=='plain' and (dot_count or arrows):errors.append((key,'unexpected_endpoint_marker'))
  if end!='plain' and not ink(p[0],2):errors.append((key,'occluded_endpoint'))
  if target=='contour':
   distances=[dseg(p[0],a,b) for a,b,w in lines if w>=.45]
   # BRep surface/curve binding is a separate check; PDF contour witness only.
   if not distances or min(distances)>.15:errors.append((key,'no_thick_contour_at_tip'))
  # Broad contour-intersection screen for human review, never a hard failure:
  # clipped path or same feature can make an apparent intersection legitimate.
  for a,b in seg:
   hits=[]
   for c,d,w in lines:
    if w<.45:continue
    q=proper_intersection(a,b,c,d)
    if q is not None and dist(q,p[0])>.4 and not any(dist(q,r)<.3 for r in hits):hits.append(q)
   for q in hits:warnings.append((key,'thick_contour_crossing_candidate',[round(v,3) for v in q]))
  for idx,(a,b) in enumerate(seg):
   # Hatch witnesses are externally declared portions, not all diagonal linework.
   for h in spec.get('hatch_segments',[]):
    c,d=map(tuple,h)
    if idx==0 and abs(cross(sub(b,a),sub(d,c)))/(dist(a,b)*dist(c,d))<math.sin(math.radians(1)):
     errors.append((key,'parallel_to_declared_hatching'))
   for c,d in spec.get('foreign_segments',[]):
    q=proper_intersection(a,b,c,d)
    if q:warnings.append((key,'crosses_declared_foreign',q))
 for i,(k,segs,g) in enumerate(routes):
  for j,others,h in routes[:i]:
   for a,b in segs:
    for c,d in others:
     if g and g==h and ((near(a,c) and near(b,d)) or (near(a,d) and near(b,c))):continue
     q=proper_intersection(a,b,c,d)
     if q:errors.append((k,j,'leader_cross',q))
 return {'registered_count':len(witness),'errors':errors,'warnings':warnings}

if __name__=='__main__':
 import argparse,json
 from pathlib import Path
 cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('pdf',type=Path);cli.add_argument('witness',type=Path);a=cli.parse_args()
 with fitz.open(a.pdf) as d:
  if len(d)!=1:cli.error('Expected one sheet.')
  out=audit(d[0],json.loads(a.witness.read_text()))
 print(json.dumps(out,ensure_ascii=False,indent=2));raise SystemExit(2 if out['errors'] else 0)
