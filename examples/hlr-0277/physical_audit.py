"""Actual PDF role/ink checks for 0277, independent of generator text strings."""
import fitz, math, json, tempfile, hashlib
from pathlib import Path
from geometry import ROOT,views
from drawing import T,F,A,B
import cadquery as cq
U=72/25.4
def inspect(path):
 d=fitz.open(path);p=d[0];tr=p.get_texttrace()
 def raster(x,y,r=.22):
  q=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(*[v*U for v in (x-r,y-r,x+r,y+r)]),colorspace=fitz.csGRAY,alpha=False)
  return min(q.samples)<150
 def label(x,y,a,b,t,dir):
  a0=fitz.Rect(x*U,y*U,a*U,b*U);rr=[q for q in tr if fitz.Rect(q['bbox']).intersects(a0) and ''.join(chr(c[0]) for c in q['chars'])==t and math.dist(q['dir'],dir)<.001]
  assert len(rr)==1,('aux label/rotation',t)
  n=0
  for c in rr[0]['chars']:
   if chr(c[0]).isspace():continue
   q=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(c[3]),colorspace=fitz.csGRAY,alpha=False);assert sum(v<150 for v in q.samples)>3,'masked auxiliary glyph';n+=1
  return n
 rows=((302,362,'Перв. примен.'),(362,422,'Справ. №'),(444,479,'Подп. и дата'),(479,504,'Инв. № дубл.'),(504,529,'Взам. инв. №'),(529,564,'Подп. и дата'),(564,589,'Инв. № подл.'))
 n=0;k=0
 for a,b,t in rows:
  q=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(*[v*U for v in (13.5,a+.5,19.5,b-.5)]),colorspace=fitz.csGRAY,alpha=False);assert min(q.samples)>=200,'invented ink'
  n+=label(8,a,13,b,t,(0,-1))
  for aa,bb in (((8,a),(20,a)),((8,b),(20,b)),((8,a),(8,b)),((20,a),(20,b)),((13,a),(13,b))):
   for j in range(1,10):
    q=[x+(y-x)*j/10 for x,y in zip(aa,bb)];assert raster(*q),'masked grid';k+=1
 n+=label(20,5,90,19,'СПУРВ.0277',(-1,0))
 for aa,bb in (((20,5),(90,5)),((20,19),(90,19)),((20,5),(20,19)),((90,5),(90,19))):
  for j in range(1,10):
   assert raster(*[x+(y-x)*j/10 for x,y in zip(aa,bb)]);k+=1
 # Actual projection ink sampled independently from STEP.
 s=cq.importers.importStep(str(ROOT/'SPURV-0277.step')).val();g,a,b,f=views(s);count=0
 for data,fn in ((g,T),(a['full'],A),(b['full'],B),(f,F)):
  flat=[(fn(a),fn(b)) for l in data['sharp']+data['silhouette'] for a,b in zip(l,l[1:])]
  for aa,bb in flat[::max(1,len(flat)//30)]:
   assert raster(*[(x+y)/2 for x,y in zip(aa,bb)]),'CAD contour white mask';count+=1
 # External straight dimensions must have physical parallel contour and sufficient gap. Measured from vectors.
 line=[]
 for d in p.get_drawings():
  for q in d['items']:
   if q[0]=='l':line.append(([q[1].x/U,q[1].y/U],[q[2].x/U,q[2].y/U],(d['width'] or 0)/U))
 def find(a,b,w):
  m=[(x,y,v) for x,y,v in line if abs(v-w)<.02 and min(max(math.dist(x,a),math.dist(y,b)),max(math.dist(x,b),math.dist(y,a)))<.03];assert m,'spacing line absent';return m[0]
 pairs=[(((110,364),(410,364)),((110,340),(410,340))),(((78,160),(78,340)),((110,160),(110,340)))]
 spaces=[]
 for (a,b),(c,e) in pairs:
  x,y,w=find(a,b,.3);z,v,W=find(c,e,.6);gap=abs(x[0]-z[0]) if abs(x[0]-y[0])<.01 else abs(x[1]-z[1]);assert gap>=10
  assert raster(*[(i+j)/2 for i,j in zip(x,y)]) and raster(*[(i+j)/2 for i,j in zip(z,v)])
  spaces.append(gap)
 # Pointed arrow triangles and physical ink near representative heads (two outer dimensions, two short dims, section).
 tips=[(110,364),(410,364),(78,160),(78,340),(88,460),(88,463),(742,360),(742,368),(100,294),(420,294),(300,150),(300,350)]
 filled=[]
 for d in p.get_drawings():
  if d.get('fill') is None:continue
  for q in d['items']:
   if q[0]=='l':filled.extend([(q[1].x/U,q[1].y/U),(q[2].x/U,q[2].y/U)])
 for t in tips:
  assert any(math.dist(q,t)<.03 for q in filled),('actual arrow absent',t);assert raster(*t,.3)
 return {'aux_glyph_raster_witnesses':n,'aux_grid_raster_witnesses':k,'actual_contour_raster_samples':count,'actual_arrow_tips':len(tips),'selected_outer_spacing_mm':spaces,'dpi':600}
if __name__=='__main__':
 p=ROOT/'SPURV-0277.pdf';r=inspect(p);neg=[]
 with tempfile.TemporaryDirectory() as d:
  for tag,rect in (('graph26_mask',(35,6,75,14)),('aux_row_label_mask',(8.6,315,12.8,349)),('aux_grid_mask',(12.7,315,13.3,349)),('contour_mask',(109.6,160,110.5,340))):
   with fitz.open(p) as doc:
    doc[0].draw_rect(fitz.Rect(*[v*U for v in rect]),fill=(1,1,1),color=(1,1,1),overlay=True);m=Path(d)/'m.pdf';doc.save(m)
   try:inspect(m)
   except AssertionError as e:neg.append({'mutation':tag,'rejected':str(e)})
   else:raise AssertionError(('accepted physical white mask',tag))
  m=Path(d)/'m.pdf'
  with fitz.open(p) as doc:
   doc[0].insert_text((15*U,330*U),'X',fontsize=2.7*U);doc.save(m)
  try:inspect(m)
  except AssertionError as e:neg.append({'mutation':'invent_registration','rejected':str(e)})
  else:raise AssertionError('invented registration accepted')
 r['negative_cases']=neg;r['negative_count']=len(neg);r['pdf_sha256']=hashlib.sha256(p.read_bytes()).hexdigest();r['manufacturing_release_allowed']=False
 (ROOT/'physical-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)
