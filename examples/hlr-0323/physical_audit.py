"""Actual 600dpi assembly sheet, true arrows, axes, position dots, hatches and aux grid."""
from pathlib import Path
import math,json,hashlib,tempfile
from functools import lru_cache
import fitz
from geometry import ROOT,read_occurrences,views
from drawing import F,T,A,B,C
from centerlines import center_segments,check_cross,check_raster_cross
from sheet_style import U
@lru_cache(maxsize=1)
def source_views():return views(*read_occurrences(ROOT/'SPURV-0323.step'))
def inspect(path):
 p=fitz.open(path)[0];tr=p.get_texttrace()
 def raster(x,y,r=.1):
  q=p.get_pixmap(dpi=600,clip=fitz.Rect(*[v*U for v in (x-r,y-r,x+r,y+r)]),colorspace=fitz.csGRAY,alpha=False);return min(q.samples)<150
 rr=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])=='СПУРВ.0323 СБ' and math.dist(q['dir'],(-1,0))<.001];assert len(rr)==1
 for c in rr[0]['chars']:
  if chr(c[0]).isspace():continue
  q=p.get_pixmap(dpi=600,clip=fitz.Rect(c[3]),colorspace=fitz.csGRAY,alpha=False);assert sum(v<150 for v in q.samples)>3,'masked graph26'
 n=0
 for a,b in ((302,362),(362,422),(444,479),(479,504),(504,529),(529,564),(564,589)):
  for aa,bb in (((8,a),(20,a)),((8,b),(20,b)),((8,a),(8,b)),((20,a),(20,b)),((13,a),(13,b))):
   for j in range(1,10):assert raster(*[x+(y-x)*j/10 for x,y in zip(aa,bb)]),'masked auxiliary grid';n+=1
 for aa,bb in (((20,5),(90,5)),((20,19),(90,19)),((20,5),(20,19)),((90,5),(90,19))):
  for j in range(1,10):assert raster(*[x+(y-x)*j/10 for x,y in zip(aa,bb)]);n+=1
 v=source_views();count=0
 for data,fn in zip((v[0],v[1],v[2][0],v[3][0],v[4][0]),(F,T,A,B,C)):
  flat=[(fn(a),fn(b)) for l in data['sharp']+data['silhouette'] for a,b in zip(l,l[1:]) if math.dist(a,b)>1e-8]
  for aa,bb in flat[::max(1,len(flat)//40)]:assert raster(*[(x+y)/2 for x,y in zip(aa,bb)]),'CAD contour white mask';count+=1
 for x,y in ((80,103),(300,103),(80,200),(300,200)):assert raster(x,y),'masked main contour';count+=1
 paths=p.get_drawings()
 def line(a,b,w):
  return any(abs((g.get('width') or 0)/U-w)<.02 and any(it[0]=='l' and min(max(math.dist((it[1].x/U,it[1].y/U),a),math.dist((it[2].x/U,it[2].y/U),b)),max(math.dist((it[1].x/U,it[1].y/U),b),math.dist((it[2].x/U,it[2].y/U),a)))<.03 for it in g['items']) for g in paths)
 def arrow(t,d):
  dx,dy=d;aa,bb=t[0]-dx*2.7,t[1]-dy*2.7
  expected=(t,(aa-.55*dy,bb+.55*dx),(aa+.55*dy,bb-.55*dx))
  assert any(g.get('fill')==(0.,0.,0.) and all(any(math.dist(v,(z.x/U,z.y/U))<.03 for it in g['items'] if it[0]=='l' for z in it[1:]) for v in expected) for g in paths),'actual directed arrow absent'
  assert raster(t[0]-.9*dx,t[1]-.9*dy,.12),'masked directed arrow'
 tips=[((80,350),(-1,0)),((300,350),(1,0)),((48,160),(0,-1)),((48,320),(0,1)),((320,70),(0,-1)),((320,110),(0,1))]+[((x,242),(0,-1)) for x in (65,315)]+[((x,y),(-1,0)) for x in (190,250) for y in (148,332)]
 for t,d in tips:arrow(t,d)
 axes=[]
 for x,y,r in ((190,242,9),(250,224,11)):
  check_cross(p,(x,y));check_raster_cross(p,(x,y))
  axes+=center_segments((x-r,y),(x+r,y),anchors=[(x,y)])
  axes+=center_segments((x,y-r),(x,y+r),anchors=[(x,y)])
 for x,y,n0 in ((190,450,20),(616,310,14),(498,450,20)):
  axes+=center_segments((x,y-2*n0-5),(x,y+7),anchors=[(x,y)])
 for a,b in axes:
  assert line(a,b,.3),'axis stroke absent'
  assert raster(*[(x+y)/2 for x,y in zip(a,b)]),'axis physically masked'
 for xy,e0,ee in ((F((15,4)),(57,65),(42,65)),(F((20,11)),(95,65),(111,65)),(F((55,17)),(220,48),(238,48)),(A((55.75,16)),(246,389),(264,389)),(B((48.75,7)),(708,250),(726,250))):
  assert raster(*xy) and line(xy,e0,.3) and line(e0,ee,.3),'position dot or leader absent'
  assert raster(*[(x+y)/2 for x,y in zip(e0,ee)]),'position shelf masked'
 for x,y in ((100,440),(582,288),(442,426),(550,426),(450,416),(470,428)):
  assert raster(x,y) and not raster(x+2,y),'physical selected material hatch'
 for aa,bb in (((80,350),(300,350)),((48,160),(48,320)),((320,70),(320,110))):
  for j in range(1,10):assert raster(*[x+(y-x)*j/10 for x,y in zip(aa,bb)]),'dimension line masked'
 for p0,q0 in (((48,200),(80,200)),((100,350),(100,320)),((320,102),(300,102))):assert raster(*p0) and raster(*q0) and math.dist(p0,q0)>=10
 return {'aux_grid_raster_witnesses':n,'actual_contour_raster_samples':count,'actual_directed_arrows':len(tips),'actual_axis_strokes':len(axes),'position_leader_dots':5,'hatch_black_white_witnesses':12,'actual_dimension_line_samples':27,'selected_outer_spacing_mm':[32,30,20],'dpi':600}
def spec_phys(path):
 p=fitz.open(path)[0];n=0
 for t in p.get_texttrace():
  text=''.join(chr(c[0]) for c in t['chars'])
  x0,y0,x1,y1=[v/U for v in t['bbox']]
  if 173<x0<x1<183 and 60<y0<y1<100 and text=='1':
   q=p.get_pixmap(dpi=600,clip=fitz.Rect(t['bbox']),colorspace=fitz.csGRAY,alpha=False);assert sum(v<150 for v in q.samples)>10,'spec quantity physically masked';n+=1
 assert n==5
 return n
if __name__=='__main__':
 p=ROOT/'SPURV-0323.pdf';s=ROOT/'specification.pdf';r=inspect(p);r['spec_quantity_glyphs']=spec_phys(s);neg=[]
 with tempfile.TemporaryDirectory() as d:
  for tag,rect,src,test in (
   ('graph26_mask',(32,6,78,14),p,inspect),('aux_grid_mask',(12.7,315,13.3,345),p,inspect),('contour_mask',(79.5,101,80.5,105),p,inspect),('arrow_mask',(47,159,49,164),p,inspect),('axis_mask',(188.5,240.5,191.5,243.5),p,inspect),('position_mask',(109.3,101.3,110.7,102.7),p,inspect),('hatchA_mask',(99,439,101,441),p,inspect),('hatchB_mask',(581,287,583,289),p,inspect),('hatchC_mask',(441,425,443,427),p,inspect),('spec_qty_mask',(175,61,181,67),s,spec_phys)):
   with fitz.open(src) as doc:
    doc[0].draw_rect(fitz.Rect(*[v*U for v in rect]),fill=(1,1,1),color=(1,1,1),overlay=True);m=Path(d)/'m.pdf';doc.save(m)
   try:test(m)
   except AssertionError as e:neg.append({'mutation':tag,'rejected':str(e)})
   else:raise AssertionError(('accepted physical white mask',tag))
 r['negative_cases']=neg;r['negative_count']=len(neg);r['pdf_sha256']=hashlib.sha256(p.read_bytes()).hexdigest();r['spec_pdf_sha256']=hashlib.sha256(s.read_bytes()).hexdigest();r['manufacturing_release_allowed']=False
 (ROOT/'physical-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)
