"""600dpi independent physical contour/section, exact directed arrows, step address and auxiliary ink."""
import fitz,math,json,tempfile,hashlib
from pathlib import Path
from functools import lru_cache
from geometry import ROOT,views
from drawing import F,T,A,B,C,D
import cadquery as cq
U=72/25.4
@lru_cache(maxsize=1)
def source_views():return views(cq.importers.importStep(str(ROOT/'SPURV-0327.step')).val())
def inspect(path):
 p=fitz.open(path)[0];tr=p.get_texttrace()
 def raster(x,y,r=.1):
  q=p.get_pixmap(dpi=600,clip=fitz.Rect(*[v*U for v in (x-r,y-r,x+r,y+r)]),colorspace=fitz.csGRAY,alpha=False);return min(q.samples)<150
 rr=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])=='СПУРВ.0327' and math.dist(q['dir'],(-1,0))<.001];assert len(rr)==1
 for c in rr[0]['chars']:
  q=p.get_pixmap(dpi=600,clip=fitz.Rect(c[3]),colorspace=fitz.csGRAY,alpha=False);assert sum(v<150 for v in q.samples)>3,'masked graph26'
 n=0
 for a,b in ((302,362),(362,422),(444,479),(479,504),(504,529),(529,564),(564,589)):
  for aa,bb in (((8,a),(20,a)),((8,b),(20,b)),((8,a),(8,b)),((20,a),(20,b)),((13,a),(13,b))):
   for j in range(1,10):assert raster(*[x+(y-x)*j/10 for x,y in zip(aa,bb)]),'masked auxiliary grid';n+=1
 for aa,bb in (((20,5),(90,5)),((20,19),(90,19)),((20,5),(20,19)),((90,5),(90,19))):
  for j in range(1,10):assert raster(*[x+(y-x)*j/10 for x,y in zip(aa,bb)]);n+=1
 v=source_views();count=0
 gset=[(v[0]['sharp']+v[0]['silhouette'],F),(v[1]['sharp']+v[1]['silhouette'],T),(v[5]['full']['sharp']+v[5]['full']['silhouette'],D)]+[(g['section'],fn) for g,fn in zip(v[2:5],(A,B,C))]
 for data,fn in gset:
  flat=[(fn(a),fn(b)) for l in data for a,b in zip(l,l[1:]) if math.dist(a,b)>1e-8]
  for aa,bb in flat:
   for j in range(1,10):assert raster(*[x+(y-x)*j/10 for x,y in zip(aa,bb)]),'CAD contour white mask';count+=1
 paths=p.get_drawings()
 def line(a,b,w):
  return any(abs((g.get('width') or 0)/U-w)<.02 and any(it[0]=='l' and min(max(math.dist((it[1].x/U,it[1].y/U),a),math.dist((it[2].x/U,it[2].y/U),b)),max(math.dist((it[1].x/U,it[1].y/U),b),math.dist((it[2].x/U,it[2].y/U),a)))<.03 for it in g['items']) for g in paths)
 def arrow(t,d):
  dx,dy=d;aa,bb=t[0]-dx*2.7,t[1]-dy*2.7
  expected=(t,(aa-.55*dy,bb+.55*dx),(aa+.55*dy,bb-.55*dx))
  assert any(g.get('fill')==(0.,0.,0.) and all(any(math.dist(v,(z.x/U,z.y/U))<.03 for it in g['items'] if it[0]=='l' for z in it[1:]) for v in expected) for g in paths),'actual directed arrow absent'
  assert raster(t[0]-.9*dx,t[1]-.9*dy,.12),'masked directed arrow'
 tips=[]
 for x,X,y in ((80,280,130),(80,180,152),(450,534.8,150),(650,740.8,150),(450,557.2,290)):
  tips.extend((((x,y),(-1,0)),((X,y),(1,0))))
 tips += [((x,y),(-1,0)) for x in (120,170,240) for y in (175,312)]+[((x,90),(0,1)) for x in (65,295)]
 for t,d in tips:arrow(t,d)
 assert line((180,200),(180,208),.6) and line((180,370),(180,378),.6),'actual step face edge missing'
 assert line((180,200),(180,150),.3) and line((80,220),(80,150),.3),'reference extension not anchored on actual step'
 for a,b in (((180,200),(180,208)),((180,370),(180,378)),((180,200),(180,150)),((80,220),(80,150))):
  for j in range(1,10):assert raster(*[x+(y-x)*j/10 for x,y in zip(a,b)]),'actual step address ink masked'
 for x,y in ((472,100),(672,100),(472,240),(102,450)):
  for k in (-8,-4,0,4,8):assert raster(x+k,y) and not raster(x+k+2,y),'physical selected material hatch'
 for aa,bb in (((80,130),(280,130)),((80,152),(180,152)),((450,150),(534.8,150)),((650,150),(740.8,150)),((450,290),(557.2,290))):
  for j in range(1,10):assert raster(*[x+(y-x)*j/10 for x,y in zip(aa,bb)]),'dimension line masked'
 for p0,q0 in (((100,130),(100,110)),((180,152),(180,200)),((470,150),(470,130)),((670,150),(670,130)),((470,290),(470,270))):assert raster(*p0) and raster(*q0) and math.dist(p0,q0)>=10
 rr=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])=='50*'];assert len(rr)==1
 q=p.get_pixmap(dpi=600,clip=fitz.Rect(rr[0]['bbox']),colorspace=fitz.csGRAY,alpha=False);assert sum(v<128 for v in q.samples)>200,'masked reference dimension text'
 return {'aux_grid_raster_witnesses':n,'actual_contour_raster_samples':count,'actual_directed_arrows':len(tips),'step_address_physical_samples':36,'hatch_black_white_witnesses':40,'actual_dimension_line_samples':45,'selected_outer_spacing_mm':[20,48,20,20,20],'dpi':600}
if __name__=='__main__':
 p=ROOT/'SPURV-0327.pdf';r=inspect(p);neg=[]
 with tempfile.TemporaryDirectory() as d:
  for tag,rect in (('graph26_mask',(32,6,78,14)),('aux_grid_mask',(12.7,315,13.3,345)),('contour_mask',(79.5,85,80.5,95)),('arrow_mask',(78,128,84,132)),('step_edge_mask',(179.5,203,180.5,205)),('step_extension_mask',(179.5,175,180.5,180)),('step_text_mask',(124,144.5,136,150.5)),('hatchA_mask',(471,99,473,101)),('hatchB_mask',(671,99,673,101)),('hatchC_mask',(471,239,473,241)),('hatchD_mask',(101,449,103,451))):
   with fitz.open(p) as doc:
    doc[0].draw_rect(fitz.Rect(*[v*U for v in rect]),fill=(1,1,1),color=(1,1,1),overlay=True);m=Path(d)/'m.pdf';doc.save(m)
   try:inspect(m)
   except AssertionError as e:neg.append({'mutation':tag,'rejected':str(e)})
   else:raise AssertionError(('accepted physical white mask',tag))
 r['negative_cases']=neg;r['negative_count']=len(neg);r['pdf_sha256']=hashlib.sha256(p.read_bytes()).hexdigest();r['manufacturing_release_allowed']=False
 (ROOT/'physical-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)
