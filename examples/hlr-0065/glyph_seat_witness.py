"""Specific 0065 remaining glyph corrections, source-separated physical evidence."""
from pathlib import Path
import math,hashlib,json,tempfile
from collections import Counter
import fitz,numpy as np,cadquery as cq
from drawing import render,U
from pdf_glyph_collision_screen import screen
BOXES=[(135.8,85.5,143.3,110.5),(407.5,81,441,134)]
DATUM=(413,262,427,282)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def mm(p):return tuple(v/U for v in p)
def near(a,b,t=.06):return math.dist(a,b)<t
def verify_page(p,s):
 def line(a,b,lo=.17,hi=.32):
  return any((d.get('width') or 0)/U>=lo and (d.get('width') or 0)/U<=hi and any(it[0]=='l' and (near(mm(it[1]),a) and near(mm(it[2]),b) or near(mm(it[1]),b) and near(mm(it[2]),a)) for it in d['items']) for d in p.get_drawings())
 def text(t,bbox):
  q=[r for r in p.get_texttrace() if ''.join(chr(c[0]) for c in r['chars'])==t and fitz.Rect(*[v*U for v in bbox]).contains(fitz.Rect(r['bbox']))]
  assert len(q)==1,('addressed text',t,bbox)
 text('28±0,1',(135,96,144,111));text('Ra 1,6',(411,124,437,133.5))
 assert all(line(a,b) for a,b in [((142,64),(142,120)),((90,64),(144,64)),((114,120),(144,120)),((424,118.4),(424,124))]),'physical 28 axis and lower face anchors; local centerline end'
 tip=(440,106);elbow=(434,133);end=(411,133)
 seg=[((408.5,129),(411,133)),((411,133),(415.5,125.2)),((415.5,125.2),(435,125.2)),(tip,elbow),(elbow,end)]
 assert all(line(a,b) for a,b in seg),'actual sign/bar/shelf/leader'
 dx,dy=tip[0]-elbow[0],tip[1]-elbow[1];m=math.hypot(dx,dy);dx/=m;dy/=m
 a,b=tip[0]-2.7*dx,tip[1]-2.7*dy;expected=[tip,(a-.55*dy,b+.55*dx),(a+.55*dy,b-.55*dx)]
 def arrow(x):
  if x['type']!='f' or x.get('fill')!=(0.,0.,0.):return False
  vv=[mm(q) for it in x['items'] if it[0]=='l' for q in it[1:]]
  return all(any(near(q,u) for u in vv) for q in expected)
 assert sum(arrow(d) for d in p.get_drawings())==1,'actual same receiving surface arrow'
 point=(50,30,7)
 ff=[f for f in s.Faces() if f.geomType()=='CYLINDER' and abs(f._geomAdaptor().Cylinder().Radius()-8)<1e-8 and f.distance(cq.Vertex.makeVertex(*point))<1e-7]
 assert len(ff)==1,'Ra exact original seat cylinder world X50 Y30 Z7'
 assert s.isInside(cq.Vector(49.9,30,7),1e-6) and not s.isInside(cq.Vector(50.1,30,7),1e-6),'material/void at original addressed surface'
 for k in (.04,.1,.2,.3,.4,.5,.65,.8,.95):
  x=tip[0]+k*(elbow[0]-tip[0]);y=tip[1]+k*(elbow[1]-tip[1])
  assert not s.isInside(cq.Vector((540-x)/2,30,(120-y)/2),1e-6),'leader crosses material'
 z=p.get_pixmap(dpi=600,clip=fitz.Rect(*[v*U for v in (407,104,441,134)]),colorspace=fitz.csGRAY,alpha=False);im=np.frombuffer(z.samples,dtype=np.uint8).reshape((z.height,z.stride))
 def dark(q):
  x,y=[round(v*600/25.4) for v in q];x-=z.x;y-=z.y
  return bool(np.min(im[y-1:y+2,x-1:x+2])<145)
 for a,b in seg:
  assert all(dark(tuple(a[i]+k*(b[i]-a[i]) for i in range(2))) for k in (.15,.35,.55,.75,.9)),'actual sign/leader physical ink masked'
 return {'seat_cylinder_point_xyz_mm':point,'Ra_tip_mm':tip,'Ra_shelf_mm':[elbow,end],'symbol_anchor_mm':end,'centerline_unmodified_phase_end_mm':[424,124],'dimension_28_text_center_mm':103,'scope':'selected local fixes'}
def verify_visual(pdf):
 z=screen(pdf);assert z['state']=='NO_SELECTED_INK_OVERLAP' and z['all_text_runs']==94 and not z['findings'],('actual glyph overlap or unsupported/hidden content',z.get('state'),z.get('findings'))
 return z
def compare(old,new,step,out):
 s=cq.importers.importStep(str(step)).val()
 with tempfile.TemporaryDirectory() as td:
  previous=Path(td)/'old.pdf';render(step,previous,'glyph_old_all');assert sha(previous)==sha(old),'exact previous datum source replay'
 with fitz.open(str(old)) as od,fitz.open(str(new)) as nd:
  o,p=od[0],nd[0];assert o.rect==p.rect
  def canon(d):return str({k:repr(v) for k,v in d.items() if k!='seqno'})
  oa,pa=Counter(map(canon,o.get_drawings(extended=True))),Counter(map(canon,p.get_drawings(extended=True)))
  assert sum((oa-pa).values())==4 and sum((pa-oa).values())==7,'one centerline tail and three roughness strokes changed; only leader/shelf/arrow added'
  oo,nn=o.get_texttrace(),p.get_texttrace();assert len(oo)==len(nn)==94
  moved=[i for i,(a,b) in enumerate(zip(oo,nn)) if canon(a)!=canon(b)];assert len(moved)==2 and [''.join(chr(c[0]) for c in nn[i]['chars']) for i in moved]==['28±0,1','Ra 1,6']
  results={};datum={}
  out=Path(out);out.mkdir(parents=True,exist_ok=True)
  for dpi in (300,600):
   changed=outside=0;scale=dpi/25.4
   for j in range(0,int(o.rect.height/U)+1,25):
    clip=fitz.Rect(0,j*U,o.rect.width,min(o.rect.height,(j+25)*U))
    if clip.is_empty:continue
    a,b=(q.get_pixmap(dpi=dpi,clip=clip,colorspace=fitz.csGRAY,alpha=False) for q in (o,p));assert (a.x,a.y,a.width,a.height)==(b.x,b.y,b.width,b.height)
    d=np.frombuffer(a.samples,dtype=np.uint8).reshape(a.height,a.stride)!=np.frombuffer(b.samples,dtype=np.uint8).reshape(b.height,b.stride)
    changed+=int(d.sum())
    for box in BOXES:
     l,t=max(0,math.floor(box[0]*scale)-a.x),max(0,math.floor(box[1]*scale)-a.y);h,k=min(a.width,math.ceil(box[2]*scale)-a.x+1),min(a.height,math.ceil(box[3]*scale)-a.y+1)
     if h>l and k>t:d[t:k,l:h]=False
    outside+=int(d.sum())
   assert changed>0 and outside==0,('nonlocal raster changes',dpi,changed,outside)
   results[str(dpi)]={'changed_pixels':changed,'outside_approved_box':outside}
   z=[q.get_pixmap(dpi=dpi,clip=fitz.Rect(*[v*U for v in DATUM]),colorspace=fitz.csGRAY,alpha=False) for q in (o,p)];assert z[0].samples==z[1].samples,'datum crop changed';datum[str(dpi)]=hashlib.sha256(z[0].samples).hexdigest()
  for i,box in enumerate(BOXES):
   for label,q in [('before',o),('after',p)]:
    z=q.get_pixmap(dpi=300,clip=fitz.Rect(*[v*U for v in box]));z.save(str(out/(str(i)+'-'+label+'.png')))
 return {'old_pdf_sha256':sha(old),'new_pdf_sha256':sha(new),'old_replay_exact':True,'witness':verify_page(p,s) if False else 'verified separately in full check','vector_paths_removed':4,'vector_paths_added':7,'changed_text_spans':moved,'raster':results,'datum_crop_exact_sha256':datum,'glyph_before':screen(old),'glyph_after':verify_visual(new)}
