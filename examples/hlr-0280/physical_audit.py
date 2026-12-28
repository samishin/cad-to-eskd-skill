"""Actual 600dpi physical landing/spacing/aux checks, including white-mask negatives."""
import fitz, math, json, tempfile, hashlib
from pathlib import Path
from geometry import ROOT,read_occurrences,views
from drawing import T,F,A,B
from check import check_csv
U=72/25.4
def inspect(path):
 d=fitz.open(path);p=d[0];tr=p.get_texttrace()
 def raster(x,y,r=.22):
  q=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(*[v*U for v in (x-r,y-r,x+r,y+r)]),colorspace=fitz.csGRAY,alpha=False)
  return min(q.samples)<150
 rr=[q for q in tr if ''.join(chr(c[0]) for c in q['chars'])=='СПУРВ.0280 СБ' and math.dist(q['dir'],(-1,0))<.001]
 assert len(rr)==1,'graph26 rotation or text'
 for c in rr[0]['chars']:
  if chr(c[0]).isspace():continue
  q=p.get_pixmap(matrix=fitz.Matrix(600/72,600/72),clip=fitz.Rect(c[3]),colorspace=fitz.csGRAY,alpha=False);assert sum(v<150 for v in q.samples)>3,'masked graph26'
 rows=((302,362),(362,422),(444,479),(479,504),(504,529),(529,564),(564,589))
 k=0
 for a,b in rows:
  for aa,bb in (((8,a),(20,a)),((8,b),(20,b)),((8,a),(8,b)),((20,a),(20,b)),((13,a),(13,b))):
   for j in range(1,10):
    q=[x+(y-x)*j/10 for x,y in zip(aa,bb)];assert raster(*q),'masked auxiliary grid';k+=1
 for aa,bb in (((20,5),(90,5)),((20,19),(90,19)),((20,5),(20,19)),((90,5),(90,19))):
  for j in range(1,10):assert raster(*[x+(y-x)*j/10 for x,y in zip(aa,bb)]);k+=1
 # Real section/view contours sampled using STEP independently.
 v=views(*read_occurrences(ROOT/'SPURV-0280.step'));count=0;omitted=0
 for data,fn in zip((v[0],v[1],v[2][0],v[3][0]),(F,T,A,B)):
  flat=[]
  for l in data['sharp']+data['silhouette']:
   if fn==T and all(math.dist(x,(112,37))<5.501 for x in l):continue
   flat.extend((fn(a),fn(b)) for a,b in zip(l,l[1:]))
  for aa,bb in flat[::max(1,len(flat)//40)]:
   assert raster(*[(x+y)/2 for x,y in zip(aa,bb)]),'CAD contour white mask';count+=1
 # Physically absent third repeated round head; centerlines present and intersect.
 cx,cy=T((112,37));assert raster(cx,cy)
 for j in range(1,16,2):
  th=j*math.pi/8;assert not raster(cx+11*math.cos(th),cy+11*math.sin(th),.15),'omitted head accidentally rendered';omitted+=1
 # Selected real contour clearance, actual dimension geometry and arrow triangle vertices.
 line=[];fill=[]
 for d in p.get_drawings():
  for q in d['items']:
   if q[0]=='l':
    a,b=[(v.x/U,v.y/U) for v in q[1:]]
    if d.get('fill') is not None:fill.extend((a,b))
    else:line.append((a,b,(d.get('width') or 0)/U))
 def find(a,b,w):
  m=[(x,y,v) for x,y,v in line if abs(v-w)<.02 and min(max(math.dist(x,a),math.dist(y,b)),max(math.dist(x,b),math.dist(y,a)))<.03];assert m,'spacing line absent';return m[0]
 pairs=[(((80,348),(400,348)),((80,310),(400,310))),(((45,170),(45,310)),((80,170),(80,310))),(((420,396),(420,410)),((400,402),(400,410))),(((680,292),(680,310)),((660,302),(660,310)))]
 spaces=[]
 for (a,b),(c,e) in pairs:
  x,y,w=find(a,b,.3);z,v,W=find(c,e,.6);gap=abs(x[0]-z[0]) if abs(x[0]-y[0])<.01 else abs(x[1]-z[1]);assert gap>=10
  assert raster(*[(i+j)/2 for i,j in zip(x,y)]) and raster(*[(i+j)/2 for i,j in zip(z,v)])
  spaces.append(gap)
 tips=[(80,348),(400,348),(45,170),(45,310),(420,396),(420,410),(680,292),(680,310),(65,270),(415,270),(270,156),(270,324)]
 for t in tips:
  assert any(math.dist(q,t)<.03 for q in fill),('actual arrow absent',t);assert raster(*t,.3)
 # Position leader points must have actual dot and line at correct material/solid anchor.
 for q in (T((5,65)),T((15,55)),T((78,50)),T((37.5,50)),T((97.5,44))):assert raster(*q,.3)
 return {'aux_grid_raster_witnesses':k,'actual_contour_raster_samples':count,'actual_arrow_tips':len(tips),'position_dots':5,'absent_repeated_round_head_raster_samples':omitted,'selected_outer_spacing_mm':spaces,'dpi':600}
if __name__=='__main__':
 p=ROOT/'SPURV-0280.pdf';r=inspect(p);neg=[]
 with tempfile.TemporaryDirectory() as d:
  for tag,rect in (('graph26_mask',(32,6,78,14)),('aux_grid_mask',(12.7,315,13.3,349)),('contour_mask',(79.6,170,80.5,310)),('arrow_mask',(42,168,48,173)),('position_mask',(89.4,179.4,90.6,180.6))):
   with fitz.open(p) as doc:
    doc[0].draw_rect(fitz.Rect(*[v*U for v in rect]),fill=(1,1,1),color=(1,1,1),overlay=True);m=Path(d)/'m.pdf';doc.save(m)
   try:inspect(m)
   except AssertionError as e:neg.append({'mutation':tag,'rejected':str(e)})
   else:raise AssertionError(('accepted physical white mask',tag))
  # CSV quantity and named occurrence swaps reject independently.
  for nm,old,new,occ in (('quantity',';3\r\n',';4\r\n',False),('occurrence','P5_B3','P5_B2',True)):
   src=ROOT/('occurrences.csv' if occ else 'specification.csv');m=Path(d)/'m.csv';b=src.read_bytes();assert old.encode() in b
   m.write_bytes(b.replace(old.encode(),new.encode()))
   try:check_csv(m,occ)
   except AssertionError as e:neg.append({'mutation':nm,'rejected':str(e)})
   else:raise AssertionError(('accepted CSV mutation',nm))
 r['negative_cases']=neg;r['negative_count']=len(neg);r['pdf_sha256']=hashlib.sha256(p.read_bytes()).hexdigest();r['manufacturing_release_allowed']=False
 (ROOT/'physical-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)
